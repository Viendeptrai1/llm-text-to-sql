# Chọn mô hình: zero-shot trên tập `tune`

Chạy ngày 17/11/2026 để chọn mô hình chính và mô hình thứ hai kiểm chứng cho phản hồi thực thi và fine-tune. Đây là lần chọn lịch sử dựa trên `tune` của **hai bộ dữ liệu**, không phải một lần chọn chỉ dựa trên ViBIRD. Phần ViBIRD khi đó có 560 câu / 7 database; sau khi lọc gold rỗng sai lý do còn 551 câu (xem README). Dev chưa được dùng để chọn.

Thí nghiệm SFT hiện tại dùng câu hỏi/evidence **tiếng Việt** và
`Qwen/Qwen2.5-Coder-7B-Instruct`; xem [kế hoạch lịch sử](https://github.com/Viendeptrai1/llm-text-to-sql/blob/a32a131dbf4e1d7a257833309dcfd1ab044a29b5/notebooks/training/ke-hoach-fine-tuning.md).
Gói dữ liệu đã có 8.162 train và 551 tune với toàn bộ mô tả cột có sẵn.
Điểm 59,46% trên 560 câu tune dưới đây là kết quả lịch sử khác tập và prompt.
Baseline matched trên 551 tune và benchmark dev cùng cấu hình với SFT đã hoàn
tất; số liệu ở [kết quả SFT](ket-qua.md), không trộn với bảng lịch sử này.


## Thiết lập

- **Mô hình:** 12 mô hình mở trọng số, tối đa ~10B tham số, mỗi hãng lấy bản nhỏ chủ lực của 2024, 2025, 2026 (danh sách và revision cố định trong `notebooks/sft/configs/model_registry.yaml`). Meta Llama 3.1 8B nằm trong kế hoạch nhưng tài khoản không có quyền tải repo gated nên được thay bằng Olmo 3 (AI2).
- **Phương pháp:** `zero_shot`, cùng một prompt (schema + evidence nếu có + câu hỏi tiếng Việt), giải mã greedy (`temperature=0`), tối đa 1024 token trả lời. Chế độ suy nghĩ (thinking) tắt ở mọi mô hình có chế độ này.
- **Phần cứng:** 1 × NVIDIA L4 24 GB (Google Colab), vLLM 0.34.0, bf16, `scripts/select_models.py`.
- **Đánh giá:** EX theo tập hợp dòng, timeout 30 s, như mọi thí nghiệm khác của repo.

## Kết quả

Bảng giữ thứ tự xếp hạng lịch sử theo trung bình EX của hai bộ, không phải thứ hạng chỉ theo ViBIRD. Chỉ hiển thị số ViBIRD; khoảng tin cậy 95% của mỗi EX vào khoảng ±4 điểm.

| Thứ tự lịch sử | Mô hình | Hãng | Năm | Cỡ | ViBIRD EX | SQL chạy được (%) |
|---|---|---|---|---|---|---|
| 1 | Qwen2.5-Coder-7B-Instruct | Alibaba | 2024 | 7,6B | **59,46** | 92,3 |
| 2 | Gemma 4 E4B-it | Google | 2026 | 8,0B | 54,82 | 96,3 |
| 3 | Qwen3.5-9B | Alibaba | 2026 | 9,7B | 53,21 | 93,0 |
| 4 | Qwen3-8B | Alibaba | 2025 | 8,2B | 45,71 | 89,6 |
| 5 | Seed-Coder-8B-Instruct | ByteDance | 2025 | 8,2B | 42,14 | 90,7 |
| 6 | Gemma 2 9B-it | Google | 2024 | 9,2B | 40,36 | 77,9 |
| 7 | Granite 4.2 8B | IBM | 2026 | 8,8B | 38,21 | 89,6 |
| 8 | Nemotron Nano 9B v2 | NVIDIA | 2025 | 8,9B | 38,04 | 80,0 |
| 9 | Ministral 3 8B | Mistral | 2025 | 8,9B | 38,93 | 83,9 |
| 10 | EXAONE 3.5 7.8B | LG | 2024 | 7,8B | 32,14 | 77,1 |
| 11 | Phi-4-mini-instruct | Microsoft | 2025 | 3,8B | 23,75 | 70,4 |
| 12 | Olmo 3 7B Instruct | AI2 | 2025 | 7,3B | 24,82 | 67,0 |

### Ba mô hình đầu có khác nhau thật không (McNemar, từng câu)

| Bộ | So sánh | Chỉ A đúng | Chỉ B đúng | p |
|---|---|---|---|---|
| ViBIRD | Gemma 4 vs Qwen2.5-Coder | 46 | 72 | **0,021** |
| ViBIRD | Gemma 4 vs Qwen3.5 | 52 | 43 | 0,41 |
| ViBIRD | Qwen2.5-Coder vs Qwen3.5 | 79 | 44 | **0,002** |

Nếu lấy câu đúng của bất kỳ mô hình nào trong ba mô hình đầu theo thứ tự lịch sử thì EX lên 70,2% trên ViBIRD: ba mô hình sai ở những câu khá khác nhau.

### Tốc độ (vLLM trên 1 × L4)

| Mô hình | Khởi động (s) | Sinh ViBIRD (s) | Token trả lời TB ViBIRD |
|---|---|---|---|
| Qwen2.5-Coder-7B | 110 | 58 | 57 |
| Gemma 4 E4B | 140 | 57 | 77 |
| Qwen3.5-9B | 160 | 183 | 55 |
| Qwen3-8B | 180 | 65 | 54 |
| Seed-Coder-8B | 165 | 77 | 68 |
| Gemma 2 9B | 855* | 201 | 60 |
| Granite 4.2 8B | 435 | 113 | 79 |
| Nemotron Nano 9B v2 | 60* | 272 | 56 |
| Ministral 3 8B | 180 | 80 | 63 |
| EXAONE 3.5 7.8B | 255 | 119 | 93 |
| Phi-4-mini | 140 | 41 | 61 |
| Olmo 3 7B | 170 | 277 | 131 |

\* Thời gian khởi động gồm cả tải trọng số: Nemotron đã có sẵn trong cache, Gemma 2 phải tải lại sau một lần lỗi.

Thời gian khởi động thường lớn hơn thời gian chạy hết một tập `tune`; mô hình lai và các mô hình phải giảm batch cho vừa 24 GB thường chậm hơn. Cả buổi thí nghiệm lịch sử trên hai bộ tốn khoảng 6 compute unit Colab (L4: 1,94 CU/giờ).

## Những điều chỉnh và lỗi đã gặp

- **Cấu hình phục vụ để vừa 24 GB** (chỉ ảnh hưởng tốc độ, không đổi kết quả): giới hạn số chuỗi chạy đồng thời cho Nemotron, Qwen3.5, Gemma 2, Gemma 4; tăng tỉ lệ VRAM cho Granite, Gemma 2; cấp KV cache cố định 3 GiB cho Gemma 4.
- **Độ dài ngữ cảnh:** mọi mô hình 16 384 token, trừ Gemma 2 (3072) và Gemma 4 (8192) vì thiếu bộ nhớ. Prompt dài nhất trong `tune` là ~2,2k token (tokenizer EXAONE), cộng 1024 token trả lời vẫn nằm trong giới hạn, nên không câu nào bị cắt. Phải kiểm tra lại trước khi chạy dev có schema lớn hơn.
- **Tắt suy nghĩ:** Qwen3, Qwen3.5, Gemma 4, Granite qua `enable_thinking: false`; Nemotron bỏ qua tham số này, phải dùng thẻ `/no_think` trong system prompt (template tự xoá thẻ trước khi đưa cho mô hình). Lần chạy đầu của Nemotron vẫn suy nghĩ (TB 565 token, 31 câu bị cắt) nên đã bị hủy và chạy lại.
- **Gemma 2** không nhận system message: nội dung system được ghép vào đầu tin nhắn user (`merge_system`).
- **Lỗi tách SQL (đã sửa):** `extract_sql` khớp ` ```sql ` trước ` ```sqlite `, nên phần `ite` dính vào câu SQL. Chỉ Gemma 4 dùng ` ```sqlite `; sau khi sửa và tách lại SQL từ câu trả lời thô đã lưu (`scripts/reextract_sql.py`), EX của Gemma 4 trên ViBIRD tăng từ 36,61 → 54,82. 11 mô hình còn lại không đổi.
- **Câu trả lời bị cắt ở 1024 token:** Granite 4 câu, Olmo 3 câu.

## Kết luận đề xuất

1. **Mô hình chính: Qwen2.5-Coder-7B.** Tốt nhất trên ViBIRD `tune` lịch sử (hơn Gemma 4 và Qwen3.5 có ý nghĩa thống kê). Quyết định ban đầu vẫn dựa trên cả hai bộ.
2. **Mô hình thứ hai: Gemma 4 E4B** (khác hãng, khác năm, tỉ lệ SQL chạy được cao). Dùng để kiểm chứng rằng hiệu quả của phản hồi thực thi không chỉ đúng với một mô hình. Qwen3.5-9B là phương án dự phòng.
3. Mô hình mới hơn không chắc tốt hơn (Qwen3-8B 2025 thua Qwen2.5-Coder 2024); "coder" không chắc thắng (Seed-Coder có EX thấp hơn).

Dữ liệu gốc: `outputs/model_selection/runs.jsonl` (lần chọn lịch sử, gồm token và thời gian), `failed_starts.jsonl` (các lần khởi động lỗi), và `outputs/vibird-train.tune-vi/<model>/zero_shot/` (dự đoán, câu trả lời thô, kết quả từng câu). Số EX trong `runs.jsonl` của Gemma 4 là số trước khi sửa lỗi tách SQL; số đúng nằm trong `metrics.json`.
