# Phương pháp

Dự án so sánh hai cách cải thiện mô hình Text-to-SQL trên câu hỏi tiếng Việt, cả hai đều so với baseline zero-shot:

1. **Phản hồi thực thi lúc suy luận** (`exec_feedback`): mô hình được xem kết quả chạy câu SQL của chính nó rồi sửa lại.
2. **Fine-tuning có giám sát (SFT)**: huấn luyện LoRA trực tiếp từ câu hỏi tiếng Việt sang SQL đáp án.

Hai hướng được giữ độc lập: SFT không huấn luyện trên trajectory của vòng phản hồi, cũng không dùng SQL tự sinh rồi lọc bằng thực thi.

Tài liệu này đồng thời là dàn ý cho chương phương pháp của tiểu luận. Khi sửa code phải sửa tài liệu cho khớp.

## Prompt và chấm điểm chung

Prompt gồm schema của toàn database (tên giữ tiếng Anh), toàn bộ mô tả cột có sẵn (`--column-descriptions data/processed/vibird_sft_vi/metadata.jsonl`), evidence và câu hỏi tiếng Việt. Code nằm ở `prompts.py` và `schema.py`. Mọi câu SQL đều chạy qua `executor.execute()`: database mở ở chế độ chỉ đọc, có thể đặt giới hạn thời gian, lỗi được trả về dưới dạng `ExecResult` thay vì ném exception.

**EX**: dự đoán đúng khi chạy được và trả về **cùng tập dòng** với SQL đáp án (định nghĩa chính thức của BIRD). Không xét thứ tự dòng và dòng trùng, có xét thứ tự cột. Mẫu số là mọi câu thuộc lần chạy; câu thiếu dự đoán bị tính là sai. Khoảng tin cậy dùng Wilson, so sánh từng câu giữa hai cấu hình dùng McNemar (`statistics.py`).

**Soft F1** (độ đo phụ, `evaluation.soft_f1`): cài lại đúng mã chấm của BIRD Mini-Dev. Sau khi bỏ dòng trùng, dòng thứ i của kết quả dự đoán so với dòng thứ i của kết quả chuẩn theo thứ tự SQLite trả về; trong mỗi cặp, đếm giá trị khớp không xét thứ tự cột. Câu lỗi hoặc quá hạn được 0, hai bên cùng rỗng được 1. `metrics.json` ghi trung bình × 100 cạnh EX.

## 1. Phản hồi thực thi

Code gồm ba phần: [`feedback.py`](../src/vitext2sql/feedback.py) không gọi mô hình, chỉ phân loại kết quả, tìm gợi ý và soạn thông điệp; [`diagnostics.py`](../src/vitext2sql/diagnostics.py) chẩn đoán nguyên nhân và kiểm tra kết quả đáng ngờ; hàm `exec_feedback` trong [`methods/__init__.py`](../src/vitext2sql/methods/__init__.py) chạy vòng lặp sửa. Phản hồi chỉ được tạo từ database và từ câu SQL của mô hình, không bao giờ dùng SQL đáp án.

### Phân loại kết quả

| Trạng thái | Nghĩa |
|---|---|
| `error` | SQLite báo lỗi, hoặc câu trả lời không chứa SQL |
| `timeout` | chạy quá thời gian cho phép |
| `empty` | chạy được nhưng trả về 0 dòng |
| `null` | chạy được nhưng mọi ô đều NULL |
| `ok` | chạy được và có dữ liệu (chưa chắc đã đúng) |

### Các trục thiết kế (`FeedbackConfig`)

| Trục | Cờ | Giá trị | Mặc định |
|---|---|---|---|
| Điều kiện kích hoạt | `--fb-trigger` | `error` ⊂ `empty` ⊂ `always` | `empty` |
| Gợi ý giá trị | `--fb-value-hints` / `--no-…` | bật, tắt | bật |
| Gợi ý schema | `--fb-schema-hints` / `--no-…` | bật, tắt | bật |
| Số dòng kết quả cho mô hình xem | `--fb-rows` | 0, 1, … (`always` cần > 0) | 0 |
| Số vòng sửa tối đa | `--fb-rounds` | 0, 1, … (0 = zero-shot) | 2 |
| Nội dung phản hồi | `--fb-content` | `full`, `signal`, `none` | `full` |
| Chẩn đoán nguyên nhân | `--fb-diagnostics` / `--no-…` | bật, tắt | tắt |
| Kiểm tra kết quả đáng ngờ | `--fb-suspect` | danh sách trong `zero_result`, `vi_literal`, `int_division` (chỉ đi với `empty`) | không |

Tên cấu hình được dùng làm tag cho thư mục kết quả. **PHTT** (cấu hình cuối, phiên bản 3) là `--fb-diagnostics --fb-suspect zero_result,vi_literal`, tag `exec_feedback-empty-hints-schema-diag-sus-zero+vi-rows0-r2`. Giá trị mặc định giữ nguyên phiên bản 2 (**PHTT cơ bản**, tag `exec_feedback-empty-hints-schema-rows0-r2`) để các lượt chạy cũ tái lập được.

- `error` chỉ phản hồi khi trạng thái là `error` hoặc `timeout`; `empty` phản hồi thêm khi là `empty` hoặc `null`; `always` phản hồi cả khi `ok`, cho mô hình xem vài dòng kết quả và hỏi kết quả đó đã trả lời đúng câu hỏi chưa.
- **Gợi ý giá trị** (khi kết quả `empty` hoặc `null`): tìm các phép so sánh dạng `cột = 'chuỗi'`, xác định cột thuộc bảng nào (có xử lý bí danh), rồi kiểm tra chuỗi có thật sự xuất hiện trong cột không. Nếu không có, đưa ra lần lượt: giá trị trùng khi bỏ qua hoa thường và khoảng trắng → giá trị chứa chuỗi đó → giá trị gần giống về ký tự → vài giá trị mẫu của cột → báo bảng rỗng. Phần nhận diện dùng regex, nên trường hợp nào không nhận ra thì chỉ bỏ qua gợi ý, không gây lỗi.
- **Gợi ý schema** (khi gặp lỗi tên): với `no such column: T2.x`, cho biết bảng của `T2` không có `x`, những bảng nào có `x`, và liệt kê cột của bảng đó; với `x` không có tiền tố, nhắc JOIN bảng chứa `x`; không bảng nào có `x` thì đưa các tên cột gần giống; `no such table` thì đưa các tên bảng gần giống; `ambiguous column` thì nhắc ghi rõ tiền tố bảng.
- `--fb-content signal` chỉ báo "kết quả cho thấy câu SQL chưa đúng"; `none` chỉ yêu cầu "xem lại câu SQL". Hai mức này là đối chứng.
- **Kiểm tra kết quả đáng ngờ** (`--fb-suspect`, khi trạng thái `ok`): `zero_result` khi kết quả chỉ là một số 0, `vi_literal` khi câu SQL lọc theo chuỗi tiếng Việt mà cột không lưu, `int_division` khi phép chia hai số nguyên làm tròn kết quả. Câu bị gắn cờ được xử lý như trạng thái thất bại: thông điệp nêu dấu hiệu, điều kiện gây ra số 0 và gợi ý giá trị, và vẫn cho phép giữ câu cũ. Trên `tune`, `int_division` không gắn cờ câu nào nên không dùng.
- **Chẩn đoán nguyên nhân** (`--fb-diagnostics`): dựa trên cây cú pháp sqlglot và truy vấn thăm dò chỉ đọc (mỗi truy vấn tối đa 5 giây) để chỉ ra vì sao thất bại, gửi dưới mục "What the database shows". Mỗi nguyên nhân có một mã trong `diagnostics.CODES`, ghi vào `trace` (`diagnosis`, `suspect`, `evidence`): `error` (hàm không có trong SQLite kèm dạng tương đương, tên có khoảng trắng chưa quote, cú pháp của hệ khác, hàm gộp trong WHERE), `timeout` (nối thiếu điều kiện, truy vấn con tương quan, quét bảng lớn lồng nhau), `empty` (điều kiện lọc hoặc phép nối nào làm mất hết dòng, kèm khoảng giá trị của cột hoặc khóa ngoại đúng), `null` (gộp trên 0 dòng, chia cho 0, cột để trống). Chẩn đoán chỉ đưa bằng chứng, không viết sẵn SQL đúng.

### Vòng lặp

1. Sinh SQL như zero-shot, chạy câu SQL và phân loại kết quả; nếu trạng thái là `ok`, chạy các kiểm tra đáng ngờ đã bật.
2. Nếu trạng thái không thuộc điều kiện kích hoạt và không có dấu hiệu đáng ngờ thì dừng (`accepted`); nếu đã hết số vòng thì dừng (`max_rounds`). Nếu bật chẩn đoán, tính bằng chứng cho trạng thái thất bại.
3. Gửi thông điệp phản hồi vào cùng cuộc hội thoại và lấy câu SQL mới. Nếu câu mới giống hệt câu cũ thì dừng (`unchanged`); nếu trùng một câu đã thử trước đó thì dừng (`repeated`).
4. Quay lại bước 1 với câu SQL mới.

Câu được nộp là câu mà mô hình dừng lại. Ngoại lệ: nếu câu đó lỗi mà có một lần thử khác chạy được, nộp lần thử chạy được gần nhất. Với `empty`/`null`, thông điệp cho phép mô hình giữ nguyên câu SQL nếu chắc rằng đáp án đúng là rỗng.

Mỗi câu trong `predictions.jsonl` ghi `sql_initial`, `stop`, `answer_attempt`, `chosen_attempt`, `llm_calls`, `prompt_sha`, `trace` (từng lần thử: trạng thái, lỗi, số dòng, `result_hash`, gợi ý, phản hồi) và `calls` (từng lần gọi: câu trả lời thô, token, `finish_reason`, thời gian). Vì giải mã tham lam và các mức kích hoạt lồng nhau, một lần chạy `always` với nhiều vòng đã chứa sẵn kết quả của mọi mức yếu hơn và số vòng ít hơn; có test kiểm tra tính chất này. `vits-analyze` chấm từng lần thử và xuất `attempts.jsonl` + `analysis.json` (EX trước/sau, số câu sửa đúng/sửa hỏng, McNemar, chi phí, lý do dừng, trần trên).

### Quá trình phát triển trên `tune`

- **Phiên bản 1 (17/11/2026):** mức `error` có lợi và không làm hỏng câu nào; mức `always` tốn hơn 2 lần gọi mỗi câu mà không tốt hơn; 2 vòng là đủ. Phần lớn các câu mà gợi ý giá trị "làm hỏng" thật ra là câu có gold rỗng sai lý do. Sau đó các câu này bị loại khỏi `tune`/`fit`, nên `tune` còn 551 câu.
- **Phiên bản 2 (17–18/11):** thêm gợi ý schema. Qwen2.5-Coder sửa thêm 9 câu, không hỏng câu nào (p = 0,004); Gemma 4 không đổi. Cấu hình chính được chốt: `empty` + gợi ý giá trị + gợi ý schema, 2 vòng, khoảng 1,1–1,2 lần gọi mỗi câu.
- **Phiên bản 3 (29/11, đầu vào D):** thêm kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân, chọn trên `tune`: kiểm tra đáng ngờ tăng EX +1,63 (Qwen, p = 0,022) và +2,72 điểm (Gemma, p = 0,001); chẩn đoán không đổi EX có ý nghĩa nhưng được giữ vì gần như không tốn thêm (khoảng 15 token mỗi thông điệp) và cho mã nguyên nhân để phân tích lỗi. `scripts/analyze_diagnostics.py` đo trước, không cần mô hình, mỗi dấu hiệu gắn cờ bao nhiêu câu sai và câu đúng.
- **Đối chứng (19/11):** thang thông tin từ L0 đến L4, gồm L0 zero-shot, L1 tự xem lại mọi câu, L2 tự xem lại các câu lỗi hoặc rỗng, L3 chỉ báo tín hiệu, L4 phản hồi đầy đủ. Mục đích là tách phần cải thiện do có thông tin thực thi khỏi phần chỉ do được gọi thêm một lần. Kết quả ở [ket-qua.md](ket-qua.md).

Số liệu chi tiết của từng vòng nằm trong [nhật ký lịch sử](ket-qua-dev-test.md) và [chọn mô hình](chon-mo-hinh.md).

Giới hạn: 70–85% số câu còn sai là câu chạy được nhưng sai nghĩa, mà cấu hình chính không phản hồi những câu đó. Tên cột trong kết quả cũng không cho biết cột đến từ lần JOIN nào.

## 2. Fine-tuning có giám sát (LoRA)

Recipe hiện tại là [`configs/sft_qwen25_coder_7b_vi_lora_bf16.yaml`](../configs/sft_qwen25_coder_7b_vi_lora_bf16.yaml): LoRA trên mô hình gốc bf16, đúng trọng số mà vLLM phục vụ khi đánh giá. Lần chạy đầu (checkpoint 1022) dùng QLoRA với [`configs/sft_qwen25_coder_7b_vi.yaml`](../configs/sft_qwen25_coder_7b_vi.yaml); hai recipe chỉ khác mục `quantization`. Adapter QLoRA nạp lên mô hình bf16 trong vLLM mất khoảng 5 điểm EX (56,13 → 51,37 với phản hồi), nên lần chạy đầu không đánh giá được cùng điều kiện với hai mô hình gốc. Code nằm ở `vitext2sql.training`.

| Thành phần | Giá trị |
|---|---|
| Mô hình gốc | `Qwen/Qwen2.5-Coder-7B-Instruct`, revision `c03e6d35…` |
| Dữ liệu | 8.162 mẫu train của gói SFT tiếng Việt; 551 mẫu tune dùng để chọn checkpoint |
| Lượng tử hóa | không (mô hình gốc bf16); lần chạy đầu: NF4 4-bit, double quantization |
| LoRA | r = 16, α = 32, dropout 0,05, đủ 7 projection của attention và MLP |
| Tối ưu | AdamW, LR 1e-4 theo cosine, warmup 3%, weight decay 0,01, clip 1,0 |
| Batch | 1 × gradient accumulation 16; 2 epoch = 1.022 update |
| Context | 16.384 token; không cắt schema hay mô tả; không packing |
| Loss | NLL chỉ trên SQL, code fence và EOS (mask phần prompt), chuẩn hóa theo tổng số token có nhãn của cả cửa sổ accumulation |
| Chọn checkpoint | theo EX zero-shot trên `tune`, phục vụ bằng vLLM bf16 như hai mô hình gốc; mọi checkpoint (mỗi 50 update) đều được backup nên chấm được sau khi train ([`scripts/select_sft_checkpoint.py`](../scripts/select_sft_checkpoint.py)); không dùng dev |
| Sinh khi đánh giá | greedy, tối đa 1.024 token mới, không giới hạn thời gian chạy SQL |

**Gemma 4 E4B** dùng cùng recipe ([`configs/sft_gemma4_e4b_vi_lora_bf16.yaml`](../configs/sft_gemma4_e4b_vi_lora_bf16.yaml), chỉ khác `model_key`) và cùng gói dữ liệu. Những gì riêng của từng mô hình nằm ở `SFT_MODELS` trong `vitext2sql.training.config`:

- **Thư viện:** Gemma 4 cần transformers 5, nên huấn luyện bằng nhóm phụ thuộc `train-gemma` (`preflight-gemma` cho bước kiểm tra trên CPU); Qwen vẫn dùng `train`.
- **Nhãn kết thúc:** template của Gemma đóng lượt trả lời bằng `<turn|>` chứ không phải `<eos>`, nên token có nhãn cuối cùng là `<turn|>`.
- **Vị trí LoRA:** Gemma 4 là mô hình đa phương thức; tháp ảnh và âm thanh cũng có các module tên `q_proj`…, nên LoRA chỉ gắn vào 42 lớp của bộ giải mã văn bản (258 module, 34,9 triệu tham số; Qwen: 40,4 triệu).
- **Attention:** tháp văn bản dùng SDPA như recipe; tháp âm thanh không hỗ trợ SDPA nên dùng eager (tháp này không chạy khi huấn luyện).
- **Độ dài:** đếm theo tokenizer của Gemma (`token_audit_gemma.json`), mẫu dài nhất 14.590 token, vẫn trong 16.384.

Smoke (20 update trên 160 mẫu, A100 80 GB, 30/11/2026) chạy được cho cả hai mô hình: bộ nhớ đỉnh khoảng 24,5 GiB với mẫu dài nhất; loss trên tune giảm 0,167 → 0,104 (Qwen) và 0,615 → 0,208 (Gemma); vLLM nạp được adapter của cả hai.

Trainer viết trực tiếp bằng PyTorch + PEFT, không dùng TRL. Logits chỉ được tính tại các vị trí có nhãn, để tiết kiệm bộ nhớ với schema dài khoảng 13k token. Mỗi checkpoint lưu cả trạng thái optimizer/scheduler, RNG và con trỏ dữ liệu, nên resume ra đúng từng bit như khi chạy liên tục. Cách chạy ở [vận hành](van-hanh.md); kế hoạch và các bước kiểm tra gốc ở [notebooks/training/](../notebooks/training/ke-hoach-fine-tuning.md).
