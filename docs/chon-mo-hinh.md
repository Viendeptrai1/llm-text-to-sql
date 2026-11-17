# Chọn mô hình: zero-shot trên tập `tune`

Chạy ngày 17/11/2026. Mục đích: chọn mô hình chính (và mô hình thứ hai để kiểm chứng) cho các thí nghiệm phản hồi thực thi và fine-tune. Chỉ dùng tập `tune`, gồm trọn một số database của tập train (ViSpider 545 câu / 9 database, ViBIRD 560 câu / 7 database; xem README, mục "Dùng tập nào cho việc gì"). Dev và test chưa bị đụng tới.

## Thiết lập

- **Mô hình:** 12 mô hình mở trọng số, tối đa ~10B tham số, mỗi hãng lấy bản nhỏ chủ lực của 2024, 2025, 2026 (danh sách và revision cố định trong `configs/models.yaml`). Meta Llama 3.1 8B nằm trong kế hoạch nhưng tài khoản không có quyền tải repo gated nên được thay bằng Olmo 3 (AI2).
- **Phương pháp:** `zero_shot`, cùng một prompt (schema + evidence nếu có + câu hỏi tiếng Việt), giải mã greedy (`temperature=0`), tối đa 1024 token trả lời. Chế độ suy nghĩ (thinking) tắt ở mọi mô hình có chế độ này.
- **Phần cứng:** 1 × NVIDIA L4 24 GB (Google Colab), vLLM 0.34.0, bf16, `scripts/select_models.py`.
- **Đánh giá:** EX theo tập hợp dòng, timeout 30 s, như mọi thí nghiệm khác của repo.

## Kết quả

Xếp theo trung bình EX hai bộ. Khoảng tin cậy 95% của mỗi EX vào khoảng ±4 điểm.

| # | Mô hình | Hãng | Năm | Cỡ | ViSpider EX | ViBIRD EX | TB | SQL chạy được (Spider / BIRD) |
|---|---|---|---|---|---|---|---|---|
| 1 | Qwen2.5-Coder-7B-Instruct | Alibaba | 2024 | 7,6B | 75,96 | **59,46** | **67,7** | 95,0 / 92,3 |
| 2 | Gemma 4 E4B-it | Google | 2026 | 8,0B | **77,80** | 54,82 | 66,3 | 99,6 / 96,3 |
| 3 | Qwen3.5-9B | Alibaba | 2026 | 9,7B | 73,21 | 53,21 | 63,2 | 98,0 / 93,0 |
| 4 | Qwen3-8B | Alibaba | 2025 | 8,2B | 65,32 | 45,71 | 55,5 | 96,2 / 89,6 |
| 5 | Seed-Coder-8B-Instruct | ByteDance | 2025 | 8,2B | 63,49 | 42,14 | 52,8 | 95,8 / 90,7 |
| 6 | Gemma 2 9B-it | Google | 2024 | 9,2B | 61,65 | 40,36 | 51,0 | 91,6 / 77,9 |
| 7 | Granite 4.2 8B | IBM | 2026 | 8,8B | 59,82 | 38,21 | 49,0 | 93,9 / 89,6 |
| 8 | Nemotron Nano 9B v2 | NVIDIA | 2025 | 8,9B | 59,82 | 38,04 | 48,9 | 94,5 / 80,0 |
| 9 | Ministral 3 8B Instruct | Mistral | 2025 | 8,9B | 56,70 | 38,93 | 47,8 | 93,2 / 83,9 |
| 10 | EXAONE 3.5 7.8B | LG | 2024 | 7,8B | 54,68 | 32,14 | 43,4 | 89,4 / 77,1 |
| 11 | Phi-4-mini-instruct | Microsoft | 2025 | 3,8B | 45,87 | 23,75 | 34,8 | 88,6 / 70,4 |
| 12 | Olmo 3 7B Instruct | AI2 | 2025 | 7,3B | 35,23 | 24,82 | 30,0 | 72,3 / 67,0 |

### Ba mô hình đầu có khác nhau thật không (McNemar, từng câu)

| Bộ | So sánh | Chỉ A đúng | Chỉ B đúng | p |
|---|---|---|---|---|
| ViSpider | Gemma 4 vs Qwen2.5-Coder | 48 | 38 | 0,33 |
| ViSpider | Gemma 4 vs Qwen3.5 | 56 | 31 | **0,010** |
| ViSpider | Qwen2.5-Coder vs Qwen3.5 | 55 | 40 | 0,15 |
| ViBIRD | Gemma 4 vs Qwen2.5-Coder | 46 | 72 | **0,021** |
| ViBIRD | Gemma 4 vs Qwen3.5 | 52 | 43 | 0,41 |
| ViBIRD | Qwen2.5-Coder vs Qwen3.5 | 79 | 44 | **0,002** |

Nếu lấy câu đúng của bất kỳ mô hình nào trong ba mô hình đầu thì EX lên 86,8% (ViSpider) và 70,2% (ViBIRD): ba mô hình sai ở những câu khá khác nhau.

### Tốc độ (vLLM trên 1 × L4)

| Mô hình | Khởi động (s) | Sinh ViSpider / ViBIRD (s) | Câu/phút (ViSpider) | Token ra/s | Token trả lời TB |
|---|---|---|---|---|---|
| Qwen2.5-Coder-7B | 110 | 40 / 58 | 826 | 523 | 38 / 57 |
| Gemma 4 E4B | 140 | 46 / 57 | 719 | 734 | 61 / 77 |
| Qwen3.5-9B | 160 | 115 / 183 | 285 | 203 | 43 / 55 |
| Qwen3-8B | 180 | 52 / 65 | 630 | 422 | 40 / 54 |
| Seed-Coder-8B | 165 | 62 / 77 | 529 | 452 | 51 / 68 |
| Gemma 2 9B | 855* | 158 / 201 | 208 | 165 | 48 / 60 |
| Granite 4.2 8B | 435 | 148 / 113 | 221 | 291 | 79 / 79 |
| Nemotron Nano 9B v2 | 60* | 253 / 272 | 130 | 104 | 48 / 56 |
| Ministral 3 8B | 180 | 69 / 80 | 477 | 466 | 59 / 63 |
| EXAONE 3.5 7.8B | 255 | 88 / 119 | 370 | 428 | 69 / 93 |
| Phi-4-mini | 140 | 33 / 41 | 1006 | 799 | 48 / 61 |
| Olmo 3 7B | 170 | 190 / 277 | 172 | 277 | 97 / 131 |

\* Thời gian khởi động gồm cả tải trọng số: Nemotron đã có sẵn trong cache, Gemma 2 phải tải lại sau một lần lỗi.

Mô hình Transformer thường 7–8B sinh 500–1000 câu/phút; thời gian khởi động (2–4 phút) lớn hơn thời gian chạy hết một tập `tune`. Mô hình lai (Qwen3.5, Nemotron) và các mô hình phải giảm batch cho vừa 24 GB chậm hơn 2–6 lần. Cả buổi tốn khoảng 6 compute unit Colab (L4: 1,94 CU/giờ).

## Những điều chỉnh và lỗi đã gặp

- **Cấu hình phục vụ để vừa 24 GB** (chỉ ảnh hưởng tốc độ, không đổi kết quả): giới hạn số chuỗi chạy đồng thời cho Nemotron, Qwen3.5, Gemma 2, Gemma 4; tăng tỉ lệ VRAM cho Granite, Gemma 2; cấp KV cache cố định 3 GiB cho Gemma 4.
- **Độ dài ngữ cảnh:** mọi mô hình 16 384 token, trừ Gemma 2 (3072) và Gemma 4 (8192) vì thiếu bộ nhớ. Prompt dài nhất trong `tune` là ~2,2k token (tokenizer EXAONE), cộng 1024 token trả lời vẫn nằm trong giới hạn, nên không câu nào bị cắt. Phải kiểm tra lại trước khi chạy dev/test có schema lớn hơn.
- **Tắt suy nghĩ:** Qwen3, Qwen3.5, Gemma 4, Granite qua `enable_thinking: false`; Nemotron bỏ qua tham số này, phải dùng thẻ `/no_think` trong system prompt (template tự xoá thẻ trước khi đưa cho mô hình). Lần chạy đầu của Nemotron vẫn suy nghĩ (TB 565 token, 31 câu bị cắt) nên đã bị hủy và chạy lại.
- **Gemma 2** không nhận system message: nội dung system được ghép vào đầu tin nhắn user (`merge_system`).
- **Lỗi tách SQL (đã sửa):** `extract_sql` khớp ` ```sql ` trước ` ```sqlite `, nên phần `ite` dính vào câu SQL. Chỉ Gemma 4 dùng ` ```sqlite `; sau khi sửa và tách lại SQL từ câu trả lời thô đã lưu (`scripts/reextract_sql.py`), EX của Gemma 4 tăng từ 56,70 → 77,80 (ViSpider) và 36,61 → 54,82 (ViBIRD). 11 mô hình còn lại không đổi.
- **Câu trả lời bị cắt ở 1024 token:** Granite 4 câu, Olmo 3 câu.

## Kết luận đề xuất

1. **Mô hình chính: Qwen2.5-Coder-7B.** Tốt nhất ViBIRD (hơn Gemma 4 và Qwen3.5 có ý nghĩa thống kê), ngang Gemma 4 trên ViSpider, nhanh nhất trong nhóm đầu.
2. **Mô hình thứ hai: Gemma 4 E4B** (khác hãng, khác năm, mạnh nhất ViSpider, gần như mọi câu SQL đều chạy được). Dùng để kiểm chứng rằng hiệu quả của phản hồi thực thi không chỉ đúng với một mô hình. Qwen3.5-9B là phương án dự phòng.
3. Mô hình mới hơn không chắc tốt hơn (Qwen3-8B 2025 thua Qwen2.5-Coder 2024); "coder" không chắc thắng (Seed-Coder xếp thứ 5).

Dữ liệu gốc: `outputs/model_selection/runs.jsonl` (mỗi dòng một cặp mô hình–bộ dữ liệu, gồm cả token và thời gian), `failed_starts.jsonl` (các lần khởi động lỗi), và `outputs/{vispider,vibird}-train.tune-vi/<model>/zero_shot/` (dự đoán, câu trả lời thô, kết quả từng câu). Số EX trong `runs.jsonl` của Gemma 4 là số trước khi sửa lỗi tách SQL; số đúng nằm trong `metrics.json`.
