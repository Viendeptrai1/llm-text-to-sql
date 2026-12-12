# Đối chiếu input SFT và inference Gemma — 02/12/2026

Điều tra sâu hơn theo từng câu, chạy lại SQLite và kiểm tra bộ nạp adapter: [GEMMA_ERROR_INVESTIGATION.md](GEMMA_ERROR_INVESTIGATION.md).

## Kết luận từ bằng chứng

Nội dung đề bài khớp, nhưng lượt inference đã chạy **không giống hệt SFT ở mức token**. vLLM tự nhận định dạng nội dung chat là `openai`, chuyển chuỗi thành danh sách khối văn bản. Chat template Gemma thêm một dấu cách ở cuối system khi nhận dạng danh sách. Tái hiện trên CPU bằng đúng image inference cho thấy cả 551 prompt tune đều bị thêm token `236743` (dấu cách) tại vị trí 65, tính từ 0; không có thay đổi token khác.

Code phục vụ mới cố định `--chat-template-content-format string` trong chế độ `SFT_COMPARISON=1`, cho cả Qwen và Gemma. Đây là sửa định dạng cho những lần deploy sau; endpoint cũ đã dừng. Không sửa prediction, EX, trọng số hoặc chọn lại checkpoint. Chưa đo ảnh hưởng của dấu cách lên SQL/EX bằng một lượt sinh đối chứng trên GPU, nên không kết luận nó là nguyên nhân Gemma cải thiện ít.

## Input thực tế và SQL chuẩn

| Thành phần | SFT | Inference zero-shot hiện tại |
|---|---|---|
| System: hướng dẫn viết SQLite và trả về khối mã SQL | Có | Có |
| User: DDL schema, mô tả cột, external knowledge, câu hỏi tiếng Việt | Có | Có |
| Assistant: SQL chuẩn trong khối mã | Có, chỉ phần này và token kết thúc lượt được chấm loss | Không gửi vào model |
| Mẫu dòng dữ liệu của bảng | Không, `sample_rows=0` | Không, `sample_rows=0` |

`preparation/vietnamese_sft.py::_make_record` tạo đề bài bằng `zero_shot_messages` sau khi bỏ `gold_sql`, rồi mới nối assistant chuẩn. `run_dev.py` cũng bỏ `gold_sql` trước khi gọi `methods.zero_shot`. SQL chuẩn được giữ riêng để bộ chấm thực thi, không dùng làm input sinh SQL.

Đã gọi `_regenerate_prompts` trên gói dữ liệu đóng băng: **8.713/8.713** phần system/user khớp hoàn toàn với bộ tạo prompt hiện tại (8.162 train và 551 tune). Đây là đối chiếu nội dung thật, không chỉ đối chiếu tên hàm. Mã tạo prompt, masking và engine loss hiện tại trùng với nguồn của run thành công sau khi chuẩn hóa LF/CRLF; audit tokenizer giữ nguyên byte.

## Sai khác token đã tái hiện

Model: `google/gemma-4-E4B-it`, revision `4ecc2ba63bcac23ba4a767fc87025b1450f84c9c`.

Image: `vllm/vllm-openai@sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484`.

| Phép đối chiếu | Phạm vi | Kết quả |
|---|---:|---|
| HF tokenizer train 5.24.1 với HF tokenizer 5.22.2 trong image inference | 551 prompt tune | Cùng toàn bộ token ID |
| HF tokenizer với vLLM renderer, định dạng `auto` như lượt cũ | 551 prompt tune | Mỗi prompt thêm một dấu cách cuối system |
| HF tokenizer SFT với vLLM renderer, định dạng `string` sau sửa | 551 prompt tune | Khớp toàn bộ token ID; không có mẫu khác biệt |
| Masking SFT: prompt bị loại khỏi loss, assistant kết thúc bằng token 106 | 551 record tune | Đạt; không cắt chuỗi |

Hai đoạn đầu vào khác nhau tại ranh giới sau đây (`␠` biểu diễn dấu cách):

```text
SFT:          ... code block.<turn|>\n
vLLM auto:    ... code block.␠<turn|>\n
```

Ví dụ `bird-train-01246`: prompt SFT có 1.276 token; prompt vLLM cũ có 1.277 token. Hash chat template giống nhau; sai khác do cách biểu diễn `content`, không phải khác file template hoặc bật thinking. Cả hai đường đều tắt thinking. Qwen không có chênh số token trong 551 log tune đã đối chiếu.

Đối chiếu đã sửa bằng vLLM renderer: **551/551 prompt khớp toàn bộ token ID trên CPU**. Conversation sau chuyển đổi có `content` dạng chuỗi như SFT. Không nạp engine/trọng số base và không dùng GPU trong phép kiểm tra này.

## Adapter và log huấn luyện

Run Gemma thành công: `20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c`; source commit `0c6f0457b9813f4bf6072ee5c61eacc704d3b4c6`. Không lấy attempt cũ dừng ở step 50 làm bằng chứng cho run này.

Checkpoint 1.022 có 516 tensor LoRA trên 42 lớp decoder văn bản, gồm A/B của 258 module. K/V chỉ có ở 24 lớp vì 18 lớp còn lại chia sẻ KV. Không có tensor toàn số 0 hoặc giá trị NaN/Inf. Rank 16, alpha 32, dropout 0,05; base/revision đúng. File adapter lưu F32; base train dùng BF16, còn phục vụ dùng BF16. Đây không phải INT4/INT8.

SHA-256 adapter local: `b6712e510f5be0a1c4a621e3c8f0adaccc2176b57f7028a101665f0a423c911e`, khớp provenance của lượt dev. Kiểm tra file và metadata không chứng minh tương đương số học của toàn bộ runtime GPU; đợt audit này không nạp model để so logits giữa Transformers và vLLM.

| Mốc | Train NLL theo token trong epoch | Tune NLL |
|---|---:|---:|
| Step 300 | — | 0,173936 (thấp nhất trong lịch đo) |
| Cuối epoch 1, step 511 | 0,153076 | 0,175254 |
| Cuối epoch 2, step 1.022 | 0,091497 | 0,191720 |

Train loss giảm trong khi tune loss tăng về cuối là dấu hiệu có thể khớp train quá mức. Tuy nhiên, tune EX checkpoint 1.022 là 325/551 (58,98%), cao hơn checkpoint 511 là 312/551 (56,62%); việc chọn 1.022 đúng quy tắc đã chốt. NLL không thay thế EX. Chưa đo EX checkpoint 300 nên không khẳng định nó tốt hơn, và không dùng dev để chọn lại checkpoint.

## Vì sao mức tăng EX Gemma nhỏ trong kết quả đang lưu?

**Bảng này là kết quả đang lưu trước khi hoàn tất lượt chấm SQL không deadline.** Ba prediction từng timeout của Gemma base đang được chạy lại trên CPU; giữ nguyên SQL và mẫu số. Xem [DEV_RESULTS.md](../history/DEV_RESULTS.md#lịch-sử-chính-sách-chấm) để lấy bảng cuối. Không trình bày các số dưới đây là kết quả đã hoàn tất theo chính sách mới.

| Model | Base đúng | SFT đúng | Sai → đúng | Đúng → sai | Tăng ròng |
|---|---:|---:|---:|---:|---:|
| Gemma | 835/1.534 | 845/1.534 | 148 | 138 | 10 câu, 0,65 điểm % |
| Qwen | 730/1.534 | 822/1.534 | 206 | 114 | 92 câu, 6,00 điểm % |

Gemma có học thay đổi hành vi, nhưng nhiều lợi ích bị bù bởi các câu vốn đúng trở thành sai. Database `financial` giảm 62 → 44 câu đúng; `card_games` tăng 90 → 101. Nhóm `NESTED` giảm 52 → 43, trong khi `AGG_ONLY` tăng 90 → 100. Đây là mô tả kết quả, không phải bằng chứng xác định nguyên nhân của mỗi thay đổi.

Ví dụ hồi quy rõ: `bird-dev-00607` lọc ngày giờ trên `badges`. Base dùng literal đúng `'2010-07-19 19:39:08.0'`; SFT đổi thành `'2010-07-19 19:39:08'`, dẫn đến kết quả khác. Ví dụ cải thiện: `bird-dev-00510`, SFT chọn đúng `id` và sắp xếp `baseSetSize`, thay vì `code` và `totalSetSize`. Không suy từ một vài ví dụ rằng toàn bộ lỗi cùng một nguyên nhân.

## Bằng chứng và giới hạn thực thi

Artifact audit nằm ở `outputs/training/prompt_parity/`:

- `gemma_inference_cpu.json`: token ID HF trong image inference cho 551 prompt.
- `gemma_train_token_audit.json`: hash token ID và kiểm tra masking SFT.
- `gemma_vllm_renderer_cpu.json`: token ID, template và nguồn renderer thực tế trong image; tái hiện sai khác cũ.
- `gemma_vllm_string_cpu.json`: phép đối chiếu định dạng chuỗi sau sửa.
- `parity_summary.json`, `gemma_adapter_audit.json`, `paired_dev_audit.json`: tóm tắt token, trọng số và kết quả từng nhóm.
- `audit_runtime_cpu.py`, `audit_train_tokens.py`: mã kiểm tra; Modal function không khai báo GPU, không khởi tạo engine hay cập nhật trọng số.

Đã upload gói bằng chứng `gemma_prompt_parity_audit.zip` (2.749.736 byte) lên volume `vits-sft-backups`, profile `ayaka-cursor4`, environment `main`, tại `/20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c/audits/gemma_prompt_parity_audit.zip`. SHA-256 ZIP: `159bfda8c187c25562e4932e10eba03ade756690e0c285b789d5f968171c6986`; receipt local ở `outputs/training/prompt_parity/backup_receipt.json`. Các app kiểm tra CPU đều đã dừng, task 0.

Kiểm tra code sau sửa: 27 test trong `test_sft_inference_setup.py` và `test_sft_dev_controller.py` đạt; Ruff đạt cho hai file thay đổi. Các test local kiểm tra cấu hình/điều phối; phép tái hiện tokenizer/renderer dùng CPU trong image thật là bằng chứng riêng.

Nếu đo lại ảnh hưởng của bản sửa, cần sinh lại cả base và SFT với cùng định dạng mới và lưu lượt kết quả riêng. Chấm lại SQL đã lưu không đo được ảnh hưởng của input mới. Không nối prediction từ hai định dạng vào một lượt; không ghi đè hoặc đổi nhãn kết quả cũ thành kết quả đã sửa. Chưa chạy phép đo GPU này, chưa retrain và chưa thay checkpoint.
