# Baseline few-shot (19/11/2026)

Few-shot là baseline "chỉ sửa prompt": cho mô hình xem vài câu đã giải trước câu thật. Câu hỏi đặt ra: phản hồi thực thi có hơn một baseline rẻ như vậy không, và ghép hai cách có cộng dồn được không.

## Thiết kế

- **Nguồn ví dụ:** tập `fit` của train cùng bộ dữ liệu (database không nằm trong `tune` hay dev/test, đã loại gold lỗi). Không bao giờ dùng gold của chính câu đang hỏi.
- **Một ví dụ** gồm câu hỏi (kèm evidence với ViBIRD) và SQL gold, không kèm schema của database ví dụ: schema BIRD có thể dài hàng nghìn token.
- **Cách chọn:** `random` (k ví dụ ngẫu nhiên, seed theo id câu hỏi) hoặc `similar` (k câu gần nhất theo TF-IDF trên từ đơn + cặp từ của câu hỏi, câu gần nhất đặt sát câu thật).
- **Thứ tự prompt:** schema → các ví dụ → câu hỏi. Code: `src/vitext2sql/fewshot.py`, `prompts.few_shot_messages`.
- **Ghép với phản hồi:** `exec_feedback --shots K` dùng prompt few-shot cho lần sinh đầu, các vòng sửa giữ nguyên như phản hồi v2.

## Quy trình

1. **Pha A (`tune`):** random-k3, similar-k3, similar-k5 cho cả hai mô hình trên hai tập `tune`. Quy tắc chọn định trước khi chạy: EX trung bình cao nhất trên 4 ô; hòa thì ít ví dụ hơn, rồi `similar`.
2. **Pha B:** cấu hình được chọn, một mình (FS) và làm lần sinh đầu của phản hồi v2 (FS+FB), trên `tune` và trên ViSpider dev/test, ViBIRD dev. Chạy một lần.

Bản chạy đầu đặt các ví dụ trước schema. Vì phần đầu prompt khác nhau giữa các câu, vLLM gần như không dùng lại được prefix cache (tỉ lệ trúng 8% so với khoảng 72% của zero-shot) và chạy chậm khoảng 4 lần. Bản đó bị dừng và bỏ; thứ tự được đổi thành schema → ví dụ (commit `bc3eb4c`) chỉ vì tốc độ, không dựa trên EX. Mọi số dưới đây đến từ commit `bc3eb4c`. Pha A chạy trên hai phiên Colab (phiên đầu bị dừng giữa chừng); lần chạy tiếp bỏ qua các câu đã có kết quả, cùng phiên bản vLLM và mô hình, giải mã greedy.

## Pha A trên `tune` (EX %)

| Mô hình | Tập | Zero-shot | random-k3 | similar-k3 | similar-k5 |
|---|---|---|---|---|---|
| Qwen2.5-Coder-7B | ViSpider tune | 75,96 | 77,06 | 74,68 | 73,03 |
| Qwen2.5-Coder-7B | ViBIRD tune | 58,80 | 57,71 | 54,08 | 54,45 |
| Gemma 4 E4B | ViSpider tune | 77,80 | 77,80 | 80,55 | 80,18 |
| Gemma 4 E4B | ViBIRD tune | 54,08 | 51,91 | 53,18 | 54,26 |
| | **Trung bình 4 ô** | 66,66 | **66,12** | 65,62 | 65,48 |

Quy tắc chọn **random-k3**, hơn hai cấu hình còn lại khoảng 0,5–0,6 điểm. Không cấu hình few-shot nào vượt zero-shot về trung bình. Hai mô hình phản ứng khác nhau: Qwen hợp với ví dụ ngẫu nhiên, Gemma trên ViSpider hợp với ví dụ giống câu hỏi.

## Pha B (EX %, McNemar chính xác)

ZS = zero-shot; FS = few-shot random-k3; FB = phản hồi v2 (trên `tune` là lần chạy lại cùng phiên với các đối chứng); FS+FB = few-shot rồi phản hồi v2.

| Mô hình | Tập | ZS | FS | FB | FS+FB |
|---|---|---|---|---|---|
| Qwen2.5-Coder-7B | ViSpider dev | 70,60 | 71,57 | 72,53 | 73,21 |
| | ViSpider test | 72,05 | 72,24 | 74,85 | 75,64 |
| | ViBIRD dev | 47,59 | 44,78 | 51,56 | 50,72 |
| Gemma 4 E4B | ViSpider dev | 72,82 | 73,50 | 74,47 | 74,47 |
| | ViSpider test | 76,80 | 76,76 | 79,46 | 79,41 |
| | ViBIRD dev | 51,37 | 48,57 | 56,58 | 55,80 |

Kiểm định trên cùng câu (+ chỉ vế trái đúng / − chỉ vế phải đúng, p):

| Mô hình | Tập | FS so với ZS | FB so với FS | FS+FB so với FB |
|---|---|---|---|---|
| Qwen2.5-Coder-7B | ViSpider dev | +51/−41, p = 0,35 | +64/−54, p = 0,41 | +48/−41, p = 0,53 |
| | ViSpider test | +86/−82, p = 0,82 | +135/−79, p < 0,001 | +86/−69, p = 0,20 |
| | ViBIRD dev | +89/−132, **p = 0,005** | +172/−68, p < 0,001 | +89/−102, p = 0,39 |
| Gemma 4 E4B | ViSpider dev | +46/−39, p = 0,52 | +63/−53, p = 0,40 | +37/−37, p = 1 |
| | ViSpider test | +76/−77, p = 1 | +120/−62, p < 0,001 | +64/−65, p = 1 |
| | ViBIRD dev | +88/−131, **p = 0,004** | +194/−71, p < 0,001 | +91/−103, p = 0,43 |

- **Few-shot một mình không giúp:** ngang zero-shot trên ViSpider, kém 2,8 điểm có ý nghĩa trên ViBIRD dev ở cả hai mô hình.
- **Phản hồi thực thi hơn few-shot** có ý nghĩa ở 4/6 tổ hợp (không có ý nghĩa trên ViSpider dev), với thêm 0,1–0,3 lần gọi mô hình mỗi câu.
- **Ghép không cộng dồn:** FS+FB không khác FB có ý nghĩa ở tổ hợp nào. Phản hồi kéo FS+FB lên gần FB kể cả trên ViBIRD, nơi FS kém ZS.

Giải thích khả dĩ (chưa kiểm chứng): ví dụ đến từ database khác và không kèm schema, nên trên BIRD (schema đặc thù, giá trị và evidence riêng từng database) chúng gợi cấu trúc SQL không hợp với database đang hỏi.

Số liệu gốc: `outputs/*/<mô hình>/few_shot-*` và `exec_feedback-*-fs-random-k3`; tổng hợp: `outputs/fewshot/report.json` (`uv run python scripts/report_fewshot.py`).
