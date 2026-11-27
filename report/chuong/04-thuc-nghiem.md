# Chương 4. Thực nghiệm và đánh giá

Chương này trình bày toàn bộ quy trình chuẩn bị dữ liệu trên ViBIRD, thiết lập thực nghiệm cho hai điều kiện đo, kết quả chọn 12 mô hình ứng viên trên `tune`, các thí nghiệm loại bỏ thành phần, kết quả báo cáo trên ViBIRD dev cho cả mô hình gốc lẫn mô hình tinh chỉnh QLoRA kết hợp thang phản hồi L0–L4, các phân tích định lượng chuyên sâu và so sánh với các công trình đã công bố.

## 4.1. Dữ liệu ViBIRD và phân tích khám phá tự động

### 4.1.1. Tổng quan ViBIRD và cơ sở dữ liệu gốc BIRD

Đề tài sử dụng bộ dữ liệu **ViBIRD** (`hoadm/vibird` trên Hugging Face), là bản chuyển ngữ tiếng Việt của bộ chuẩn Text-to-SQL quy mô lớn **BIRD** (Li et al., 2023). Mỗi mẫu gồm câu hỏi tiếng Việt, câu hỏi tiếng Anh gốc, kiến thức ngoài (`evidence`) bằng cả tiếng Việt lẫn tiếng Anh, câu SQL chuẩn, mã cơ sở dữ liệu (`db_id`), nhãn loại câu SQL (`sql_class`), cách dịch (`translation_method`) và nhãn độ khó (`difficulty`, chỉ có ở tập dev). Toàn bộ file SQLite và file CSV mô tả cột (`database_description/*.csv`) được lấy từ bản phát hành gốc của BIRD. Tên bảng, tên cột, giá trị dữ liệu và mô tả cột đều giữ nguyên tiếng Anh, buộc mô hình phải nối trực tiếp câu hỏi tiếng Việt với lược đồ tiếng Anh.

**Bảng 4.1.** Thống kê tổng quan bộ dữ liệu ViBIRD (đếm bảng/cột đã loại bảng nội bộ `sqlite_*`).

| Tập | Số câu | Số DB | Có kiến thức ngoài | Số bảng (tổng / TB / trung vị / tối đa) | Số cột (tổng / trung vị / tối đa) | Từ/câu (Việt / Anh) | Nguồn dịch câu hỏi |
|---|---:|---:|---:|---|---|---|---|
| Train | 9.428 | 69 | 8.769 | 522 / 7,57 / 5 / 65 | 3.272 *(62 DB fit)* | 17,7 / 14,1 | Người 15%, GPT 25%, mô hình mở 60% |
| Dev | 1.534 | 11 | 1.386 | 75 / 6,82 / 7 / 13 | 798 / 64 / 199 | 18,5 / 14,6 | Mô hình mở 100% |

*Ghi chú: Số câu có kiến thức ngoài tính theo các câu có nội dung thực tế không rỗng (trước bước lọc dấu giữ chỗ như `FALSE;`). Ở tập dev, 1.534 câu được BIRD gắn nhãn độ khó gồm 925 câu dễ (`simple`), 464 câu trung bình (`moderate`) và 145 câu khó (`challenging`). Hai tập train và dev không có cơ sở dữ liệu nào trùng nhau.*

Phân tích cấu trúc tự động (`scripts/eda.py`, `vitext2sql.analysis`) cho thấy ba đặc trưng nổi bật của ViBIRD:

- **Câu hỏi tiếng Việt dài hơn tiếng Anh khoảng 25% về số từ** (trung bình 17,7–18,5 từ so với 14,1–14,6 từ), phản ánh khác biệt ngữ pháp và cách tách từ đơn âm tiết.
- **Lược đồ lớn và phức tạp:** Cơ sở dữ liệu lớn nhất ở dev là `european_football_2` (199 cột) và `formula_1` (13 bảng, 94 cột); ở train có cơ sở dữ liệu tới 65 bảng. Nhiều tên cột có khoảng trắng hoặc ký tự đặc biệt (ví dụ `` `Percent (%) Eligible Free (K-12)` ``), và độ phủ mô tả cột trong file CSV chưa hoàn chỉnh: 3.052/3.272 cột (thiếu 220) trên 62 cơ sở dữ liệu `fit` và 652/798 cột (thiếu 146) trên 11 cơ sở dữ liệu dev.
- **Truy vấn SQL dài và nặng về phép nối:** Trung bình mỗi câu SQL chuẩn dài 25,8 token ở train và 25,4 token ở dev; **76,5%** câu train và **74,3%** câu dev chứa `JOIN`; 8,3% (train) và 7,4% (dev) dùng biểu thức `CASE` cho phép tính tỉ lệ; 7,7–8,1% chứa truy vấn lồng; 10,7% (train) và 7,8% (dev) chứa `GROUP BY`. Toàn bộ 9.428 câu train và 1.534 câu dev đều được bộ phân tích AST SQLGlot (dialect SQLite) phân tích cú pháp thành công (0 lỗi parser).

Vì BIRD giữ kín tập test cho bảng xếp hạng chính thức, đề tài dùng toàn bộ 1.534 câu ViBIRD dev làm tập báo cáo duy nhất. Mọi quyết định phát triển (chọn mô hình, thiết kế phản hồi, chọn few-shot, chọn checkpoint SFT) đều chỉ dựa trên phần tách từ tập train (Bảng 4.2).

**Bảng 4.2.** Vai trò của từng tập dữ liệu trong quy trình thực nghiệm.

| Tập | Kích thước | Vai trò | Số lần chạy |
|---|---|---|---|
| `tune` (tách từ train) | 551 câu, 7 DB | Chọn mô hình, ablation phản hồi thực thi, chọn few-shot, chọn checkpoint SFT | Nhiều lần |
| `fit` (tách từ train) | 8.270 câu, 62 DB *(8.162 sau QA SFT)* | Huấn luyện QLoRA SFT và làm kho ví dụ few-shot | Không chấm báo cáo |
| ViBIRD dev | 1.534 câu, 11 DB | Báo cáo kết quả chính thức (giữ nguyên không lọc) | Một lần cho mỗi cấu hình chốt |

### 4.1.2. Chia tập train thành `tune` và `fit`

Tập train (9.428 câu) sau khi loại 607 câu không chấm được bằng thực thi (mục 4.1.3) còn 8.821 câu, được chia theo **nguyên cơ sở dữ liệu** thành `tune` và `fit` sao cho mọi câu hỏi của cùng một cơ sở dữ liệu nằm trọn về một phía. Cách chia này tái tạo đúng kịch bản kiểm thử trên lược đồ chưa từng thấy của tập dev và ngăn hiện tượng mô hình ghi nhớ lược đồ `tune` khi tinh chỉnh trên `fit`.

Để tránh tập `tune` (~500 câu) bị chi phối bởi một cơ sở dữ liệu quá lớn, các cơ sở dữ liệu vượt 120 câu không được chọn vào `tune`. Trong 200 hạt giống ngẫu nhiên (0 đến 199), đề tài chọn hạt giống cho phân bố loại câu SQL (`sql_class`) của `tune` gần toàn bộ train nhất theo khoảng cách biến phân toàn phần:

$$d_{TV}(P, Q) = \frac{1}{2} \sum_{c} \lvert P(c) - Q(c) \rvert$$

Hạt giống được chọn là `123` với $d_{TV} = 2{,}19\%$, gồm 7 cơ sở dữ liệu `tune` (`college_completion`, `craftbeer`, `disney`, `food_inspection`, `human_resources`, `law_episode`, `menu`; 551 câu) và 62 cơ sở dữ liệu `fit` (8.270 câu). Bảng 4.3 và Hình 4.1 cho thấy phân bố loại SQL của `tune` và `fit` bám sát tập train gốc.

**Bảng 4.3.** Phân bố loại câu SQL (%) của ViBIRD train gốc (9.428 câu), `tune` (551 câu) và `fit` (8.270 câu).

| Loại câu SQL (`sql_class`) | Train gốc | `tune` | `fit` |
|---|---:|---:|---:|
| `JOIN` | 55,7 | 56,4 | 55,6 |
| `AGG_ONLY` | 9,2 | 8,7 | 9,6 |
| `JOIN_ORDER` | 8,8 | 9,3 | 8,8 |
| `NESTED` | 7,6 | 6,4 | 7,3 |
| `GROUP_BY` | 7,4 | 8,2 | 7,4 |
| `SELECT_WHERE` | 7,3 | 7,3 | 7,2 |
| `ORDER_LIMIT` | 2,7 | 2,9 | 2,8 |
| `GROUP_HAVING` | 0,9 | 0,9 | 1,0 |
| `SET_OP` | 0,3 | 0,0 | 0,3 |
| `SIMPLE` | 0,1 | 0,0 | 0,1 |

![Phân chia dữ liệu ViBIRD và phân bố loại câu SQL](../hinh/hinh-4-1-chia-du-lieu-vibird.png)

**Hình 4.1.** (a) Quy trình chia tách dữ liệu ViBIRD và phễu sàng lọc gói SFT tiếng Việt; (b) Phân bố loại câu SQL giữa train gốc, `tune` và `fit`.

Một điểm khác biệt giữa `tune` và dev nằm ở nguồn dịch câu hỏi: mỗi cơ sở dữ liệu train có số câu cố định do người dịch (~21 câu) và GPT dịch (~39 câu), phần còn lại do mô hình mở dịch. Do các cơ sở dữ liệu `tune` có kích thước nhỏ hơn trung bình, tỷ lệ câu do mô hình mở dịch ở `tune` là 37,6%, so với 60,4% ở `fit` và 100% ở dev.

### 4.1.3. Loại SQL chuẩn lỗi và phân tích chất lượng dữ liệu tự động

Trước khi chia `tune`/`fit`, toàn bộ 9.428 câu SQL chuẩn của ViBIRD train được thực thi và kiểm tra tự động bằng `scripts/check_gold.py`. Có **607 câu** bị loại vì không thể chấm đáng tin cậy bằng thực thi (Bảng 4.4):

**Bảng 4.4.** Phân loại 607 câu bị loại khỏi ViBIRD train và 108 câu bị loại thêm khi đóng gói SFT.

| Bước lọc | Lý do loại | Số câu |
|---|---|---:|
| Chia tách `tune`/`fit` (607 câu) | SQL chuẩn báo lỗi thực thi (330/350 câu thuộc `retail_world` gọi bảng/cột không có trong SQLite) | 350 |
| | SQL chuẩn quá 30 giây hoặc không ổn định khi chạy lại (4 câu chạy lúc kịp lúc quá hạn) | 129 |
| | SQL chuẩn đọc bảng rỗng (mọi truy vấn trả về rỗng đều bị chấm đúng) | 25 |
| | SQL chuẩn lọc theo giá trị lưu ở dạng khác trong SQLite (khác hoa/thường, khoảng trắng, dấu hoặc chuỗi con) | 103 |
| Sàng lọc QA gói SFT (108 câu từ `fit`) | Nghi vấn câu hỏi / SQL, giá trị không có căn cứ, evidence không hợp lệ, trùng lặp hoặc xung đột SQL (mục 3.6.1) | 108 |

Tập ViBIRD dev (1.534 câu) **không bị lọc** bất kỳ câu nào để bảo đảm so sánh công bằng với các công trình khác; kiểm tra tự động xác nhận dev không có câu nào thuộc dạng bảng rỗng hay lọc sai dạng chuỗi gây rỗng sai lý do (`unscorable = 0`).

Ngoài bước lọc trên, phân tích EDA tự động (`scripts/eda.py`) trên toàn bộ ViBIRD phát hiện bốn đặc tính chất lượng quan trọng ảnh hưởng trực tiếp tới việc thiết kế và diễn giải thực nghiệm:

1. **Tên cột viết tắt khó hiểu trên ViBIRD dev:** Có 94/656 cột trên dev có tên gốc không chia sẻ từ nào với mô tả cột chính thức (như `A2` nghĩa là `district_name`, `GOT` là chỉ số men gan), tập trung ở `thrombosis_prediction` (32 cột), `financial` (19 cột) và `california_schools` (17 cột). Có 632/1.534 câu dev sử dụng ít nhất một cột như vậy, trong đó **300 câu (19,6%)** không được kiến thức ngoài nêu tên cột trực tiếp. Đây là động lực trực tiếp cho quyết định đưa **toàn bộ mô tả cột** vào prompt ở nhánh SFT (Điều kiện B).
2. **Đáp án chuẩn không tất định:** Khi chạy lại toàn bộ SQL chuẩn của ViBIRD dev với `PRAGMA reverse_unordered_selects = ON` (đảo ngược thứ tự quét bảng của SQLite), có **7 câu dev** trả về tập dòng khác so với lần chạy mặc định (cận dưới của số câu không tất định). Ngoài ra, có **109 câu train** và **3 câu dev** dùng `LIMIT n` ($n > 1$) không kèm `ORDER BY` (lấy $n$ dòng tùy ý).
3. **Kiểm tra hình thức tự động bản dịch:** Áp dụng các luật đối chiếu tự động giữa câu hỏi tiếng Việt và bản gốc tiếng Anh (phát hiện chữ Hán/Nhật/Hàn, câu chứa đoạn SQL, giá trị lọc trong `evidence` bị mất hoặc đổi, sai lệch độ dài bất thường), hệ thống gắn cờ **132/9.428 câu train (1,40%; KTC 95%: 1,18–1,66%)** — gồm 11 câu lẫn chữ Hán và 22 câu mất giá trị lọc trong evidence — và **20/1.534 câu dev (1,30%; KTC 95%: 0,85–2,01%)**, gồm 3 câu lẫn chữ Hán, 3 câu chứa đoạn SQL và 3 câu mất giá trị lọc trong evidence.
4. **Không có rò rỉ dữ liệu giữa train và dev:** Kiểm tra trùng lặp nguyên văn xác nhận có **0 câu hỏi trùng** giữa ViBIRD train và ViBIRD dev. Trong nội bộ từng tập chỉ có 6 cặp ở train và 1 cặp ở dev trùng câu hỏi trên cùng cơ sở dữ liệu với nhiều câu SQL chuẩn khác nhau.

### 4.1.4. Kiểm tra bộ chấm bằng SQL chuẩn

Trước khi chạy bất kỳ mô hình nào, toàn bộ đường ống đọc dữ liệu, ánh xạ SQLite và chấm EX được kiểm định bằng phương pháp oracle (`--method gold` — nộp chính SQL chuẩn).

- Ở **Điều kiện A** (timeout 30 giây): ViBIRD dev đạt **99,87%** (1.532/1.534 câu đúng; 2 câu SQL chuẩn chạy quá 30 giây và vẫn được giữ trong mẫu số làm mức trần thực tế của Điều kiện A).
- Ở **Điều kiện B** (`--timeout none`): ViBIRD dev đạt **100,00%** (1.534/1.534, `gold_errors = 0`).

## 4.2. Thiết lập thực nghiệm

### 4.2.1. Phần cứng và phần mềm theo hai điều kiện đo

Do thí nghiệm mô hình gốc và thí nghiệm tinh chỉnh QLoRA sử dụng hạ tầng GPU và chính sách prompt khác nhau, Bảng 4.5 liệt kê tách biệt hai điều kiện đo để người đọc đối chiếu chính xác.

**Bảng 4.5.** Thiết lập phần cứng, phần mềm và giao thức suy luận của Điều kiện A và Điều kiện B.

| Thành phần | Điều kiện A (Mô hình gốc) | Điều kiện B (SFT QLoRA và đối chứng Base) |
|---|---|---|
| Phạm vi thí nghiệm | Chọn 12 mô hình, ablation `tune`, dev L0–L4 (Qwen gốc, Gemma 4), few-shot, hint ablation, đối chứng Anh–Việt | Huấn luyện QLoRA (Modal A100), chấm `tune` chọn checkpoint, đối chứng Base vs SFT L0 và SFT L1–L4 trên dev |
| GPU huấn luyện | Không áp dụng | 1 × NVIDIA A100-SXM4-80GB (Modal; driver 620.70.06, CUDA 12.8) |
| GPU suy luận | 1 × NVIDIA L4 24 GB (Google Colab; 12 vCPU, 52 GB RAM; driver 580.82.07, CUDA 13.0) | 1 × NVIDIA Tesla T4 (Kaggle; suy luận tuần tự, `--workers 2` chống nghẽn SQL lâu) |
| Thư viện & Backend | vLLM 0.34.0 (Python 3.12), PyTorch 2.14.0 | PyTorch 2.9.1+cu128 (train) / 2.11.0+cu130 (Kaggle eval), Transformers 4.57.6, PEFT 0.17.1, bitsandbytes 0.48.2 |
| Độ chính xác / Lượng tử hóa | `bf16` nguyên bản (không lượng tử hóa) | NF4 4-bit double quantization; compute `bf16` (train A100) / `fp16` (suy luận T4) |
| Mô tả cột trong prompt | Không kèm mô tả cột | Kèm toàn bộ mô tả cột có sẵn (`metadata.jsonl`) |
| Giới hạn chạy SQL | SQLite 3.53.1 chỉ đọc, timeout **30 giây** | SQLite chỉ đọc, **không giới hạn thời gian** (`--timeout none`) |

### 4.2.2. Cấu hình sinh và khả năng tái lập

Bảng 4.6 tóm tắt các tham số sinh thống nhất giữa mọi mô hình và mọi phương pháp.

**Bảng 4.6.** Tham số sinh dùng chung cho tất cả thí nghiệm.

| Tham số | Giá trị | Ghi chú |
|---|---|---|
| Chiến lược giải mã | Tham lam (`temperature = 0`, `do_sample = False`, `num_beams = 1`, `repetition_penalty = 1.0`) | Bảo đảm khả năng tái lập và suy luận cấu hình con từ cùng nhật ký |
| Số token sinh tối đa | 1.024 token | Đủ cho mọi câu SQL (chỉ 2 câu của Gemma 4 trên ViBIRD dev chạm giới hạn; 0 câu ở Qwen và SFT) |
| Chế độ suy nghĩ (thinking) | Tắt đồng bộ | Cô lập hiệu quả của phản hồi thực thi bên ngoài; giữ chi phí hợp lý |
| Độ dài ngữ cảnh | 16.384 token *(Gemma 4 trên L4: 8.192; Gemma 2: 3.072)* | Không cắt câu nào (prompt dài nhất trên dev Điều kiện A là 3.622 token; Điều kiện B là 4.344 token khi lặp 2 vòng) |
| Trọng số mô hình | Ghim mã commit Hugging Face cố định | `Qwen2.5-Coder-7B-Instruct`: `c03e6d35…`; `Gemma 4 E4B-it`: `4ecc2ba6…` |

Riêng `Gemma 4 E4B-it` trên L4 24 GB cần nạp ở chế độ chỉ ngôn ngữ (`--language-model-only`), giới hạn 64 chuỗi đồng thời, 2.048 token/bước và cấp cố định 3 GiB KV cache để tránh bộ ước lượng bộ nhớ của vLLM chiếm hết VRAM cho phần đa phương thức; các cờ này không làm thay đổi ngữ nghĩa đầu ra (chi tiết cả 12 mô hình ở Phụ lục B).

Về tính tái lập, vLLM gom batch động trên GPU nên hai lần chạy độc lập ở Điều kiện A có thể lệch tối đa 0,3–0,4 điểm EX (chẳng hạn lần thử đầu của lượt chạy L4 lệch nhẹ so với lượt chạy zero-shot riêng). Vì vậy, các thí nghiệm so sánh vi mô như Vòng 2 gợi ý schema (mục 4.4.3) và ablation nội dung thông điệp trên dev (mục 4.6.1) được chạy trong **cùng một phiên máy** và so sánh bằng kiểm định McNemar từng câu. Ở Điều kiện B, suy luận chạy tuần tự nên 1.534/1.534 câu SQL lần thử đầu của SFT L1–L4 trùng khớp hoàn toàn với lần chạy SFT L0.

## 4.3. Chọn mô hình trên ViBIRD `tune`

Đề tài khảo sát 12 mô hình mã nguồn mở có kích thước tối đa khoảng 10 tỉ tham số, phát hành giai đoạn 2024–2026 từ 9 đơn vị nghiên cứu (Meta Llama 3.1 8B bị giới hạn quyền truy cập kho trọng số nên được thay bằng Olmo 3 7B). Tất cả 12 mô hình được đánh giá zero-shot trên tập ViBIRD `tune` (551 câu tiếng Việt, Điều kiện A). Kết quả được trình bày ở Bảng 4.7 và Hình 4.2.

**Bảng 4.7.** Kết quả EX zero-shot, tỷ lệ SQL chạy được và thời gian sinh của 12 mô hình ứng viên trên ViBIRD `tune` (551 câu tiếng Việt, sắp xếp theo EX giảm dần).

| # | Mô hình | Hãng | Năm | Tham số | EX (%) | SQL chạy được (%) | Thời gian sinh `tune` (s) | Token trả lời TB |
|---:|---|---|---:|---|---:|---:|---:|---:|
| 1 | **Qwen2.5-Coder-7B-Instruct** | Alibaba | 2024 | 7,6B | **58,80** | 92,2 | 58 | 57 |
| 2 | **Gemma 4 E4B-it** | Google | 2026 | 8,0B *(4,5B hiệu dụng)* | **54,08** | **96,2** | 57 | 77 |
| 3 | Qwen3.5-9B | Alibaba | 2026 | 9,7B | 52,81 | 93,3 | 183 | 55 |
| 4 | Qwen3-8B | Alibaba | 2025 | 8,2B | 45,01 | 89,7 | 65 | 54 |
| 5 | Seed-Coder-8B-Instruct | ByteDance | 2025 | 8,2B | 41,20 | 90,6 | 77 | 68 |
| 6 | Gemma 2 9B-it | Google | 2024 | 9,2B | 39,56 | 77,7 | 201 | 60 |
| 7 | Ministral 3 8B Instruct | Mistral AI | 2025 | 8,9B | 38,11 | 83,8 | 80 | 63 |
| 8 | Granite 4.2 8B | IBM | 2026 | 8,8B | 37,39 | 89,7 | 113 | 79 |
| 8 | Nemotron Nano 9B v2 | NVIDIA | 2025 | 8,9B | 37,39 | 80,0 | 272 | 56 |
| 10 | EXAONE 3.5 7.8B | LG AI Research | 2024 | 7,8B | 31,22 | 77,0 | 119 | 93 |
| 11 | Olmo 3 7B Instruct | AI2 | 2025 | 7,3B | 24,14 | 67,0 | 277 | 131 |
| 12 | Phi-4-mini-instruct | Microsoft | 2025 | 3,8B | 22,87 | 70,2 | 41 | 61 |

*Ghi chú: Tại thời điểm chạy chọn mô hình (17/11/2026), tập ViBIRD `tune` có 560 câu; sau khi loại thêm 9 câu có SQL chuẩn lọc sai dạng giá trị (mục 4.1.3), Bảng 4.7 tính lại EX trên đủ 551 câu cuối cùng (EX giảm 0,4–0,9 điểm ở mọi mô hình và không đổi thứ hạng top 3). Thời gian sinh là thời gian đo nguyên phiên cho 560 câu trên 1 × L4.*

![EX và tỷ lệ SQL chạy được của 12 mô hình trên ViBIRD tune](../hinh/hinh-4-2-chon-mo-hinh-tune.png)

**Hình 4.2.** Độ chính xác thực thi (EX) và tỷ lệ câu SQL chạy được của 12 mô hình mở ứng viên trên ViBIRD `tune` (551 câu tiếng Việt).

Kiểm định McNemar từng cặp giữa ba mô hình dẫn đầu trên 551 câu ViBIRD `tune` cho thấy:

**Bảng 4.8.** So sánh từng cặp trong ba mô hình dẫn đầu trên ViBIRD `tune` (McNemar chính xác hai phía).

| Mô hình A | Mô hình B | Chỉ A đúng | Chỉ B đúng | $p$ |
|---|---|---:|---:|---:|
| Qwen2.5-Coder-7B | Gemma 4 E4B | 72 | 46 | **0,021** |
| Qwen2.5-Coder-7B | Qwen3.5-9B | 77 | 44 | **0,003** |
| Gemma 4 E4B | Qwen3.5-9B | 50 | 43 | 0,53 |

Từ kết quả chọn mô hình rút ra năm nhận xét:

- **Nhóm dẫn đầu tách biệt rõ rệt:** Ba mô hình đầu đạt 52,8–58,8% EX, bỏ xa vị trí thứ tư (Qwen3-8B, 45,01%) gần 8 điểm.
- **Mô hình mới hơn hay gắn nhãn chuyên mã chưa chắc tốt hơn:** Qwen3-8B (2025) thua Qwen2.5-Coder-7B (2024) tới 13,8 điểm; Seed-Coder-8B đứng thứ năm (41,20%).
- **Khả năng bổ trợ giữa các mô hình lớn:** Nếu tính đúng khi ít nhất một trong ba mô hình đầu trả lời đúng, EX hợp nhất lên tới **69,7%** trên ViBIRD `tune`, cao hơn mô hình tốt nhất 10,9 điểm.
- **Tỷ lệ SQL chạy được cao chưa bảo đảm EX cao nhất:** Gemma 4 đạt tỷ lệ chạy được cao nhất (96,2%), nhưng vẫn thua Qwen2.5-Coder (92,2%) trên `tune` ($p = 0{,}021$).
- **Phát hiện và sửa lỗi tách SQL cho Gemma 4:** Ở lần chấm đầu, Gemma 4 chỉ đạt 36,61% (trên 560 câu) vì mô hình thường bọc câu trả lời bằng khối ` ```sqlite ` trong khi regex cũ khớp `sql` trước nên để sót chuỗi `ite` ở đầu câu SQL. Sau khi sửa hàm `extract_sql` và tách lại từ câu trả lời thô đã lưu (`scripts/reextract_sql.py`), EX của Gemma 4 tăng ngay lên 54,82% (54,08% trên 551 câu); 11 mô hình còn lại không đổi.

**Lựa chọn mô hình:** Đề tài chọn **Qwen2.5-Coder-7B-Instruct** làm **mô hình chính** (EX cao nhất có ý nghĩa thống kê trên ViBIRD `tune`, tốc độ sinh nhanh) và **Gemma 4 E4B-it** làm **mô hình thứ hai** (khác hãng, khác thế hệ, tỷ lệ SQL chạy được cao nhất, tốc độ tương đương) để kiểm chứng tính tổng quát của phản hồi thực thi qua nhiều họ mô hình.

## 4.4. Thiết kế phản hồi thực thi và chọn đối chứng trên ViBIRD `tune`

Mọi thí nghiệm trong mục này chỉ thực hiện trên ViBIRD `tune` (551 câu tiếng Việt, Điều kiện A).

### 4.4.1. Vòng 1: điều kiện kích hoạt và gợi ý giá trị

Sử dụng tính chất suy ra cấu hình con từ một lần chạy rộng nhất (`always`, 5 dòng kết quả, 4 vòng sửa; mục 3.4.4), Bảng 4.9 và Hình 4.3(a) so sánh các mức kích hoạt và tác dụng của gợi ý giá trị tại giới hạn tối đa 2 vòng sửa.

**Bảng 4.9.** EX (%) trên ViBIRD `tune` (551 câu) theo điều kiện kích hoạt và gợi ý giá trị (tối đa 2 vòng). Trong ngoặc là số câu sửa đúng / sửa hỏng so với lần thử đầu của cùng lần chạy.

| Cấu hình | Qwen2.5-Coder-7B | Gemma 4 E4B | Số lần gọi / câu |
|---|---:|---:|---:|
| Không phản hồi (lần thử đầu) | 58,44 | 53,90 | 1,00 |
| `error` (chỉ khi lỗi hoặc quá hạn) | 60,44 (11 / 0) | 55,54 (9 / 0) | 1,05–1,10 |
| `empty`, không gợi ý giá trị | 60,62 (11 / 0) | 56,99 (16 / 0) | 1,18–1,21 |
| **`empty`, có gợi ý giá trị** | **60,98 (15 / 1)** | **57,89 (22 / 0)** | **1,19–1,20** |
| `always`, không gợi ý giá trị | 58,98 (15 / 13) | 56,08 (23 / 12) | 2,13–2,41 |
| `always`, có gợi ý giá trị | 59,17 (18 / 14) | 57,53 (31 / 11) | 2,15–2,43 |

*Ghi chú: Lần chạy không gợi ý có lần thử đầu lệch 0,18 điểm (Qwen 58,62%; Gemma 54,08%) do vLLM gom batch động; cặp sửa đúng/sửa hỏng tính theo lần thử đầu của chính lần chạy đó. Với `empty` có gợi ý giá trị, $p < 0{,}001$ so với lần thử đầu ở cả hai mô hình.*

Ba kết luận rõ ràng từ Vòng 1:
- Kích hoạt `error` luôn có lợi (+1,6 đến +2,0 điểm) và **không làm hỏng bất kỳ câu nào** (0 câu sửa hỏng).
- Mở rộng sang `empty` kèm **gợi ý giá trị** đạt EX cao nhất ở cả hai mô hình (60,98% và 57,89%, $p < 0{,}001$), trong khi chỉ tốn khoảng 1,19–1,20 lần gọi mỗi câu.
- Kích hoạt `always` (cho xem 5 dòng kết quả cả khi `ok`) tiêu tốn hơn gấp đôi số lần gọi (2,15–2,43 lần/câu) nhưng lại **kém hơn `empty`** ở cả hai mô hình vì làm hỏng 11–14 câu vốn đã đúng.

Đáng chú ý, khi chạy Vòng 1 trên phiên bản `tune` cũ (560 câu), gợi ý giá trị ban đầu tạo ra 9 câu "sửa hỏng" ở mỗi mô hình. Kiểm tra thủ công phát hiện **17/18 trường hợp đó rơi vào đúng 9 câu có SQL chuẩn lọc sai dạng giá trị** (ví dụ `'Little Mermaid'` thay vì `'The Little Mermaid'`): gợi ý giá trị đã giúp mô hình truy vấn đúng dữ liệu thật, nhưng EX thưởng cho kết quả rỗng của SQL chuẩn lỗi. Phát hiện này trực tiếp dẫn tới bước kiểm tra tự động `check_gold.py` ở mục 4.1.3.

### 4.4.2. Số vòng sửa tối đa

Bảng 4.10 và Hình 4.3(b) khảo sát ảnh hưởng của số vòng sửa tối đa từ 0 đến 4 với cấu hình `empty` + gợi ý giá trị trên ViBIRD `tune`.

**Bảng 4.10.** EX (%) trên ViBIRD `tune` theo số vòng sửa tối đa (`empty` + gợi ý giá trị).

| Số vòng tối đa | 0 (Zero-shot) | 1 | **2 (chọn)** | 3 | 4 |
|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | 58,44 | 60,62 | **60,98** | 61,16 | 61,16 |
| Gemma 4 E4B | 53,90 | 57,17 | **57,89** | 57,89 | 57,89 |

Phần lớn mức tăng đến ngay từ vòng sửa thứ nhất (+2,18 và +3,27 điểm); vòng thứ hai đóng góp thêm +0,36 đến +0,72 điểm; vòng thứ ba và thứ tư gần như bão hòa (nhiều nhất +0,18 điểm ở Qwen và +0,00 ở Gemma 4). Do đó, cấu hình chính chốt tối đa **2 vòng sửa**.

![Thí nghiệm ablation phản hồi thực thi trên ViBIRD tune](../hinh/hinh-4-3-ablation-tune.png)

**Hình 4.3.** Kết quả thiết kế phản hồi thực thi trên ViBIRD `tune` (551 câu): (a) điều kiện kích hoạt, gợi ý giá trị (vòng 1) và gợi ý schema (vòng 2); (b) tiến triển EX theo số vòng sửa từ 0 đến 4.

### 4.4.3. Vòng 2: bổ sung gợi ý schema

Sau Vòng 1, nhóm lỗi còn sót nhiều nhất ở Qwen2.5-Coder-7B trên ViBIRD `tune` là lỗi thiếu cột (`no such column`, còn 28 câu). Trong quá trình xây dựng gợi ý schema, một lỗi regex ở phiên bản 1 khi nhận diện bảng không bí danh (`FROM a JOIN b`) cũng được sửa (tạo thành phiên bản 1.1). Để đánh giá công bằng đóng góp của gợi ý schema mà không bị ảnh hưởng bởi biến thiên giữa các phiên vLLM, phiên bản 1.1 (chỉ gợi ý giá trị) và phiên bản 2 (gợi ý giá trị + gợi ý schema) được chạy thật song song trong cùng một phiên máy (Bảng 4.11).

**Bảng 4.11.** Tác dụng của gợi ý schema trên ViBIRD `tune` (551 câu, chạy cùng phiên máy, `empty`, tối đa 2 vòng).

| Mô hình | Lần thử đầu | Phiên bản 1.1 (chỉ giá trị) | Phiên bản 2 (+ schema) | Chỉ bản 2 đúng / chỉ bản 1.1 đúng | McNemar $p$ |
|---|---:|---:|---:|---|---:|
| Qwen2.5-Coder-7B | 58,62 | 60,80 | **62,43** | **9 / 0** | **0,004** |
| Gemma 4 E4B | 53,90 | 57,89 | 57,71 | 1 / 2 | 1,00 |

Trên Qwen2.5-Coder-7B, gợi ý schema sửa thêm 9 câu đúng và không làm hỏng câu nào ($p = 0{,}004$), nâng số câu báo lỗi lần đầu được cứu từ 10 lên 19 câu mà không tăng thêm số lần gọi mô hình (giữ 1,19 gọi/câu). Trên Gemma 4, do mô hình rất ít viết nhầm tên cột nên kết quả giữ nguyên trong biên dao động. **Phiên bản 2** (`empty`, bật cả gợi ý giá trị và gợi ý schema, 0 dòng kết quả, tối đa 2 vòng) được chốt làm phương pháp phản hồi thực thi chính thức (**L4**), đạt mức tăng +3,8 điểm EX so với lần thử đầu ở cả hai mô hình trên ViBIRD `tune`.

### 4.4.4. Thang đối chứng thông tin và khảo sát few-shot trên ViBIRD `tune`

Trước khi chạy trên tập báo cáo dev, thang đối chứng L0–L4 và ba biến thể few-shot (`random-k3`, `similar-k3`, `similar-k5` rút từ tập `fit`) được kiểm tra trên ViBIRD `tune` (Bảng 4.12 và Bảng 4.13).

**Bảng 4.12.** Thang thông tin L0–L4 trên ViBIRD `tune` (551 câu): EX (%), cặp sửa đúng/làm sai so với L0 và số lần gọi/câu (`*` chỉ $p < 0{,}05$ theo McNemar so với L0).

| Mô hình | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại câu thất bại | L3 tín hiệu sai | L4 phản hồi đầy đủ |
|---|---|---|---|---|---|
| Qwen2.5-Coder-7B | 58,80 | 58,26 (11/14) · 2,20 | 59,53 (6/2) · 1,19 | 58,62 (3/4) · 1,19 | **62,43 (23/3)* · 1,19** |
| Gemma 4 E4B | 54,08 | 55,35 (15/8) · 2,26 | 55,54 (9/1)* · 1,18 | 56,62 (15/1)* · 1,22 | **57,89 (23/2)* · 1,19** |

**Bảng 4.13.** Khảo sát ba cấu hình few-shot trên ViBIRD `tune` (551 câu): EX (%) và cặp bất đồng so với zero-shot (`*` chỉ $p < 0{,}05$).

| Mô hình | Zero-shot | Ngẫu nhiên, 3 ví dụ (`random-k3`) | Gần nhất TF-IDF, 3 ví dụ (`similar-k3`) | Gần nhất TF-IDF, 5 ví dụ (`similar-k5`) |
|---|---|---|---|---|
| Qwen2.5-Coder-7B | **58,80** | 57,71 (29/35) | 54,08 (28/54)* | 54,45 (30/54)* |
| Gemma 4 E4B | 54,08 | 51,91 (20/32) | 53,18 (30/35) | **54,26** (35/34) |

Trên ViBIRD `tune`, L4 đứng cao nhất ở cả hai mô hình (vượt mọi đối chứng có ý nghĩa ở Qwen với $p \le 0{,}024$; vượt L1 và L2 có ý nghĩa ở Gemma 4 với $p \le 0{,}029$). Ngược lại, không có cấu hình few-shot nào vượt zero-shot một cách đáng kể trên ViBIRD `tune`; thậm chí chọn ví dụ gần nhất theo TF-IDF còn làm Qwen2.5-Coder giảm mạnh có ý nghĩa thống kê (−4,72 và −4,35 điểm). Cấu hình `random-k3` (3 ví dụ ngẫu nhiên) được giữ làm đại diện few-shot để chạy đối chứng trên dev cùng với L4.

Một ghi nhận kỹ thuật quan trọng từ bước này: bản thử đầu tiên đặt các ví dụ few-shot **trước** lược đồ khiến tỷ lệ tận dụng bộ nhớ đệm tiền tố (prefix cache) của vLLM tụt từ ~72% xuống 8% và tốc độ chậm hơn khoảng 4 lần. Việc đảo lại thứ tự `schema → ví dụ → câu hỏi` (commit `bc3eb4c`) khắc phục hoàn toàn nút thắt tốc độ này.

## 4.5. Kết quả chính trên ViBIRD dev

Toàn bộ kết quả trong mục này được đo trên đủ **1.534 câu hỏi tiếng Việt của ViBIRD dev** (11 cơ sở dữ liệu, không lọc câu nào, không thiếu dự đoán nào).

### 4.5.1. Zero-shot và phản hồi thực thi trên hai mô hình gốc (Điều kiện A)

Hai mô hình được chọn (`Qwen2.5-Coder-7B` và `Gemma 4 E4B`) được chạy đúng một lần trên ViBIRD dev cho zero-shot (L0) và phản hồi thực thi đầy đủ (L4) tại commit `e7d08fc` (Bảng 4.14 và Bảng 4.15).

**Bảng 4.14.** Kết quả chính trên ViBIRD dev (1.534 câu tiếng Việt, Điều kiện A).

| Mô hình | Phương pháp | Số câu đúng | EX (%) | KTC Wilson 95% | SQL chạy được (%) | Lần gọi / câu |
|---|---|---:|---:|---|---:|---:|
| Qwen2.5-Coder-7B | Zero-shot (L0) | 730 | 47,59 | [45,10 – 50,09] | 88,79 | 1,00 |
| | **+ Phản hồi thực thi (L4)** | **791** | **51,56** | **[49,06 – 54,06]** | **98,57** | **1,30** |
| Gemma 4 E4B | Zero-shot (L0) | 788 | 51,37 | [48,87 – 53,86] | 93,48 | 1,00 |
| | **+ Phản hồi thực thi (L4)** | **868** | **56,58** | **[54,09 – 59,04]** | **99,15** | **1,24** |

**Bảng 4.15.** Kiểm định McNemar từng câu trên ViBIRD dev (Điều kiện A).

| Phép so sánh | Chỉ vế sau đúng | Chỉ vế đầu đúng | Chênh lệch EX (điểm) | McNemar $p$ |
|---|---:|---:|---:|---:|
| Qwen2.5-Coder: L4 so với L0 | 66 | 5 | **+3,98** | **< 0,001** |
| Gemma 4 E4B: L4 so với L0 | 83 | 3 | **+5,22** | **< 0,001** |
| Gemma 4 so với Qwen2.5-Coder (L0) | 213 | 155 | +3,78 | **0,003** |
| Gemma 4 so với Qwen2.5-Coder (L4) | 210 | 133 | +5,02 | **< 0,001** |

*Ghi chú: Chênh lệch EX trong Bảng 4.15 tính từ $(b - c)/1534$ có thể chênh 0,01 điểm làm tròn so với hiệu hai số làm tròn ở Bảng 4.14. Số câu "chỉ L0 đúng" (5 và 3 câu) phát sinh do so hai lần chạy vLLM độc lập; trong nội bộ chính lần chạy L4, số câu bị vòng sửa làm hỏng là **0** cho cả hai mô hình (mục 4.6.1).*

Hai kết quả nổi bật:
1. **Phản hồi thực thi cải thiện mạnh và chắc chắn trên cả hai họ mô hình:** Qwen2.5-Coder tăng **+3,97 điểm** (từ 47,59% lên 51,56%) và Gemma 4 E4B tăng **+5,21 điểm** (từ 51,37% lên 56,58%), cả hai đều có $p < 0{,}001$. Tỷ lệ SQL chạy được nhảy vọt lên **98,57%** và **99,15%**. So với mức tăng +3,8 điểm trên `tune`, hiệu quả của phương pháp được giữ vững và thậm chí lớn hơn khi tổng quát sang 11 cơ sở dữ liệu mới của dev.
2. **Đảo thứ hạng giữa hai mô hình từ `tune` sang dev:** Trên `tune` (7 cơ sở dữ liệu), Qwen2.5-Coder dẫn trước Gemma 4 (+4,72 điểm), nhưng trên dev (11 cơ sở dữ liệu, 100% dịch bằng mô hình mở), Gemma 4 lại vượt Qwen2.5-Coder tới +3,78 điểm ở L0 ($p = 0{,}003$) và +5,02 điểm ở L4 ($p < 0{,}001$). Kết quả này khẳng định sự cần thiết của việc giữ cả hai mô hình khác họ trong toàn bộ thực nghiệm thay vì chỉ đánh giá một mô hình duy nhất.

### 4.5.2. So sánh với thang thông tin L0–L4 và baseline few-shot (Điều kiện A)

Bảng 4.16 và Bảng 4.17 trình bày kết quả đối chứng thang thông tin L0–L4 trên ViBIRD dev (trực quan hóa ở Hình 4.4(a)).

**Bảng 4.16.** Thang thông tin L0–L4 trên ViBIRD dev (1.534 câu tiếng Việt, Điều kiện A). Trong ngoặc là cặp sửa đúng / làm sai so với L0 riêng; `*` là $p < 0{,}05$ (McNemar so với L0).

| Mô hình | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại câu thất bại | L3 tín hiệu sai | L4 phản hồi đầy đủ |
|---|---|---|---|---|---|
| Qwen2.5-Coder-7B | 47,59 | 46,61 (23/38) · 2,25 gọi | 48,50 (18/4)* · 1,29 gọi | 49,15 (29/5)* · 1,30 gọi | **51,56 (66/5)* · 1,30 gọi** |
| Gemma 4 E4B | 51,37 | 53,46 (57/25)* · 2,28 gọi | 53,26 (33/4)* · 1,22 gọi | 54,63 (52/2)* · 1,26 gọi | **56,58 (83/3)* · 1,24 gọi** |

**Bảng 4.17.** Kiểm định McNemar từng câu giữa L4 và từng nấc đối chứng L1, L2, L3 trên ViBIRD dev (Điều kiện A).

| Mô hình | L4 so với L1 | L4 so với L2 | L4 so với L3 |
|---|---|---|---|
| Qwen2.5-Coder-7B | 90 / 14, **$p < 0{,}001$** | 58 / 11, **$p < 0{,}001$** | 48 / 11, **$p < 0{,}001$** |
| Gemma 4 E4B | 87 / 39, **$p < 0{,}001$** | 61 / 10, **$p < 0{,}001$** | 47 / 17, **$p < 0{,}001$** |

Phân rã mức tăng dọc theo thang thông tin trên ViBIRD dev cho thấy đóng góp riêng của từng bước:
- **L0 → L1 (gọi lại mọi câu không thông tin thực thi):** Không ổn định và tốn kém gấp đôi (2,25–2,28 lần gọi/câu). Với Qwen2.5-Coder, L1 làm **giảm EX 0,98 điểm** (38 câu hỏng so với 23 câu sửa đúng); mô hình giữ nguyên câu cũ ở khoảng 90% số câu và trong 10% còn lại sửa hỏng nhiều hơn sửa đúng. Với Gemma 4, L1 tăng 2,09 điểm nhưng vẫn thua L4 tới 3,12 điểm ($p < 0{,}001$) trong khi tốn gần gấp đôi chi phí. Kết quả này củng cố phát hiện của Huang et al. (2024) trên bài toán Text-to-SQL tiếng Việt.
- **L0 → L2 (chọn lọc câu lỗi/rỗng bằng thực thi):** Đóng góp +0,91 điểm ở Qwen và +1,89 điểm ở Gemma 4 với chỉ 1,22–1,29 lần gọi/câu.
- **L2 → L3 (thêm một bit tín hiệu báo sai):** Đóng góp thêm +0,65 điểm (Qwen) và +1,37 điểm (Gemma 4).
- **L3 → L4 (nội dung phản hồi cụ thể: lỗi SQLite, gợi ý giá trị và gợi ý schema):** Đóng góp lớn nhất ở Qwen (**+2,41 điểm**) và cao tương đương cả hai bước trước cộng lại ở Gemma 4 (**+1,95 điểm**), vượt L3 với $p < 0{,}001$ ở cả hai mô hình.

![Kết quả chính trên ViBIRD dev theo thang thông tin L0–L4](../hinh/hinh-4-4-ket-qua-chinh-thang-thong-tin.png)

**Hình 4.4.** So sánh EX (%) cùng khoảng tin cậy Wilson 95% dọc theo thang thông tin L0–L4 trên ViBIRD dev (1.534 câu): (a) hai mô hình gốc ở Điều kiện A; (b) mô hình SFT checkpoint 1022 so với đường đối chứng Base L0 ở Điều kiện B (chi tiết ở mục 4.5.3).

Tiếp theo, Bảng 4.18 và Hình 4.5(a) đối chiếu phản hồi thực thi với baseline **few-shot** (`random-k3`) và tổ hợp **few-shot + phản hồi thực thi** trên ViBIRD dev.

**Bảng 4.18.** Đối chứng few-shot (`random-k3`) và kết hợp few-shot + phản hồi trên ViBIRD dev (1.534 câu, Điều kiện A).

| Mô hình | Zero-shot (ZS) | Few-shot (FS) | Phản hồi (L4) | FS + L4 | FS vs ZS ($p$) | L4 vs FS ($p$) | FS+L4 vs L4 ($p$) |
|---|---:|---:|---:|---:|---|---|---|
| Qwen2.5-Coder-7B | 47,59 | 44,78 | **51,56** | 50,72 | 89/132 (**0,005**) | 172/68 (**< 0,001**) | 89/102 (0,39) |
| Gemma 4 E4B | 51,37 | 48,57 | **56,58** | 55,80 | 88/131 (**0,004**) | 194/71 (**< 0,001**) | 91/103 (0,43) |

![So sánh few-shot và thí nghiệm loại bỏ thành phần gợi ý trên ViBIRD dev](../hinh/hinh-4-5-fewshot-va-ablation-goi-y.png)

**Hình 4.5.** Hai thí nghiệm phân tích trên ViBIRD dev (Điều kiện A): (a) đối chứng few-shot và ghép few-shot + phản hồi thực thi; (b) loại bỏ từng thành phần thông điệp phản hồi chạy trong cùng phiên máy.

Kết quả few-shot trên ViBIRD dev nhất quán với tập `tune`:
- **Few-shot không kèm lược đồ làm giảm EX có ý nghĩa thống kê (−2,8 điểm ở cả hai mô hình, $p \le 0{,}005$).** Nguyên nhân thể hiện rõ ở số câu SQL báo lỗi tăng vọt: từ 172 lên 246 câu ở Qwen2.5-Coder và từ 100 lên 129 câu ở Gemma 4, chủ yếu do lỗi tên bảng/cột. Kiểm tra nhật ký cho thấy mô hình hiếm khi chép trực tiếp tên cột từ ví dụ (chỉ 12/119 câu lỗi mới ở Qwen và 1/57 ở Gemma 4); phần lớn là tự bịa tên cột (như viết `NSLP_Provision_Status` thay cho `` `NSLP Provision Status` ``), cho thấy các ví dụ thuộc cơ sở dữ liệu khác làm giảm độ bám lược đồ mục tiêu của mô hình cỡ nhỏ.
- **Phản hồi thực thi vượt trội few-shot mạnh (+6,78 và +8,01 điểm, $p < 0{,}001$)** trong khi tốn ít token đầu vào hơn (mục 4.6.5).
- **Ghép few-shot với phản hồi không cộng dồn** (50,72% so với 51,56% ở Qwen, $p = 0{,}39$; 55,80% so với 56,58% ở Gemma 4, $p = 0{,}43$). Phản hồi vẫn cứu được 93 câu lỗi/rỗng của few-shot ở Qwen (66 câu là lỗi thực thi) và 118 câu ở Gemma 4, kéo kết quả về sát mức L4 một mình.

### 4.5.3. Tinh chỉnh có giám sát QLoRA (SFT) và kết hợp với phản hồi thực thi (Điều kiện B)

Khác với few-shot, tinh chỉnh có giám sát QLoRA cập nhật trực tiếp adapter 40,37 triệu tham số (0,53% tổng tham số) trên gói 8.162 hội thoại tiếng Việt đã sàng lọc (mục 3.6). Toàn bộ lần huấn luyện chính thức (`run 20261124T080437815915Z-e465ccb5…`) hoàn tất trọn vẹn **2 epoch (1.022 optimizer update, 16.324 lượt mẫu)** trên 1 GPU NVIDIA A100 80 GB với **0 OOM, 0 NaN/Inf, 0 bước bị bỏ qua và 0,0% bước bị cắt gradient**, peak VRAM được cấp phát là 20,8 GiB.

#### Chọn checkpoint trên ViBIRD `tune`

Bảng 4.19 và Hình 4.6(a) tổng hợp kết quả đánh giá mô hình gốc đối chứng và hai checkpoint cuối epoch trên đủ 551 câu ViBIRD `tune` trong Điều kiện B (toàn bộ mô tả cột, NF4, `--timeout none`).

**Bảng 4.19.** Chọn checkpoint SFT QLoRA trên ViBIRD `tune` (551 câu, Điều kiện B).

| Mốc đánh giá | Loss `tune` (NLL) | Số câu đúng | EX `tune` (%) | SQL chạy được (%) | SQL lỗi | Sửa đúng / làm sai so với Base |
|---|---:|---:|---:|---:|---:|---|
| Base đối chứng (trước train) | 0,188135 | 315 | 57,17 | 92,74 | 40 | — |
| SFT Epoch 1 (step 511) | 0,118156 | 353 | 64,07 | 96,37 | 20 | 64 / 26 (+38 câu) |
| **SFT Epoch 2 (step 1022 — chọn)** | 0,128711 | **356** | **64,61** | **97,10** | **16** | **67 / 26 (+41 câu)** |

Một quan sát phương pháp luận đáng chú ý là **eval loss đạt đáy rất sớm** (`0,114994` tại step 100) rồi nhích nhẹ lên `0,118156` ở cuối epoch 1 và `0,128711` ở cuối epoch 2, nhưng **EX thực thi trên `tune` vẫn tiếp tục tăng** từ 57,17% → 64,07% → **64,61%** (+7,44 điểm so với Base), đồng thời số câu SQL lỗi giảm 60% (từ 40 xuống 16 câu). Điều này chứng minh rằng trong Text-to-SQL, không nên chọn checkpoint chỉ bằng cross-entropy teacher-forcing mà phải chọn trực tiếp bằng EX trên tập `tune`. **Checkpoint 1022** được chọn cố định (SHA-256 adapter `66ca5fea…aab4`) trước khi đánh giá trên dev.

#### Đánh giá trước và sau SFT trên ViBIRD dev (Điều kiện B)

Bảng 4.20 đối chiếu trực tiếp mô hình gốc `Qwen2.5-Coder-7B` (tắt adapter) và bản `SFT` (bật adapter checkpoint 1022) trên đủ 1.534 câu ViBIRD dev trong **cùng Điều kiện B** (cùng prompt 1.918,7 token đầu vào trung bình, cùng backend Transformers + PEFT NF4/fp16 trên Kaggle T4, cùng chính sách không timeout).

**Bảng 4.20.** So sánh đối chứng trước và sau SFT QLoRA trên ViBIRD dev (1.534 câu tiếng Việt, Điều kiện B, L0).

| Chỉ số | Qwen2.5-Coder-7B gốc (Base L0) | Qwen2.5-Coder-7B SFT (ckpt 1022, L0) | Chênh lệch (SFT − Base) |
|---|---:|---:|---:|
| Số câu đúng / 1.534 | 723 | **807** | **+84** |
| **EX (%)** | 47,13 | **52,61** | **+5,48** |
| KTC Wilson 95% (%) | [44,64 – 49,63] | **[50,11 – 55,10]** | không chồng nhau |
| Sửa đúng / Làm sai (McNemar) | — | **193 / 109** | **$p = 1{,}54 \times 10^{-6}$** |
| Tỷ lệ SQL chạy được (%) | 89,37 | **94,98** | **+5,61** |
| Tỷ lệ SQL lỗi (%) | 10,63 (163 câu) | **5,02 (77 câu)** | **−5,61** |
| Chạy được nhưng sai (%) | 42,24 | 42,37 | +0,13 |
| Token đầu vào TB / Token đầu ra TB | 1.918,69 / 55,29 | 1.918,69 / 53,24 | 0,00 / −2,05 |
| Thời gian sinh TB / Trung vị (giây/câu) | 7,62 / 7,00 | 9,89 / 9,51 | +2,27 / +2,51 |

![Hiệu quả SFT QLoRA trên tune, dev và theo độ dài prompt](../hinh/hinh-4-6-sft-huan-luyen-va-dev.png)

**Hình 4.6.** Hiệu quả tinh chỉnh QLoRA trên Qwen2.5-Coder-7B (Điều kiện B): (a) tiến trình EX từ chọn checkpoint trên `tune` (551 câu) sang đối chứng dev (1.534 câu) và kết hợp phản hồi L4; (b) EX theo bốn tứ phân vị độ dài prompt trên ViBIRD dev.

Bốn phát hiện chính từ so sánh đối chứng trước/sau SFT:
1. **SFT tăng EX rõ rệt và có ý nghĩa thống kê cao:** EX tăng **+5,48 điểm** (từ 47,13% lên 52,61%, thêm 84 câu đúng ròng; McNemar trên 193 sửa đúng / 109 làm sai cho $p = 1{,}54 \times 10^{-6}$; hai khoảng tin cậy 95% tách rời hoàn toàn). Mức tăng trên dev (5,48 điểm) nhỏ hơn mức tăng trên `tune` (7,44 điểm), phản ánh đúng mức tổng quát hóa sang 11 cơ sở dữ liệu mới.
2. **Động lực tăng điểm chủ yếu đến từ việc giảm mạnh lỗi thực thi:** Tỷ lệ SQL lỗi giảm hơn một nửa (từ 10,63% xuống 5,02%, tương đương giảm 86 câu lỗi; riêng lỗi sai tên cột giảm từ 139 xuống 68 câu), trong khi tỷ lệ "chạy được nhưng sai ngữ nghĩa" gần như không đổi (42,24% → 42,37%). SFT giúp mô hình sử dụng đúng cú pháp SQLite và đọc chuẩn tên cột/mô tả cột tốt hơn hẳn, nhưng vẫn chưa giải quyết triệt để lỗi hiểu sai ngữ nghĩa phức tạp.
3. **Hiệu quả phân hóa rõ theo độ dài prompt và độ khó:** Như Hình 4.6(b) thể hiện, SFT tăng mạnh nhất ở hai nhóm prompt ngắn và trung bình (`1.372–1.962` token: **+10,70 điểm**, từ 47,52% lên 58,22%; `526–1.372` token: **+5,99 điểm**), còn ở hai nhóm prompt dài hơn (`1.962–2.472` và `2.472–3.913` token) mức tăng khiêm tốn hơn (+1,56 và +3,66 điểm). Theo độ khó, SFT tăng mạnh ở `moderate` (+9,70 điểm) và `simple` (+5,62 điểm), nhưng lại **giảm 8,97 điểm ở nhóm `challenging`** (145 câu, còn 28,97%). Theo cơ sở dữ liệu, `thrombosis_prediction` và `debit_card_specializing` tăng khoảng 20 điểm, trong khi `formula_1`, `toxicology` và `european_football_2` giảm 3–4 điểm.
4. **Hao tổn tốc độ suy luận do adapter chưa gộp:** Trên cùng GPU T4, SFT sinh chậm hơn bản gốc khoảng 2,3 giây/câu (tốc độ trung vị giảm từ 7,56 xuống 5,64 token/giây) vì các phép nhân ma trận của adapter LoRA được cộng thêm ở từng bước giải mã trên trọng số gốc NF4.

#### Kết hợp SFT với thang phản hồi thực thi L0–L4 trên ViBIRD dev (Điều kiện B)

Để trả lời câu hỏi nghiên cứu **RQ4**, toàn bộ thang thông tin L1–L4 được chạy trực tiếp trên mô hình SFT checkpoint 1022 trong đúng Điều kiện B (lần thử đầu tiên của cả 1.534 câu trùng khớp hoàn toàn với kết quả SFT L0 = 52,61%). Kết quả chi tiết nằm ở Bảng 4.21 và Hình 4.4(b).

**Bảng 4.21.** Thang thông tin L0–L4 áp dụng trên mô hình `Qwen2.5-Coder-7B SFT` (checkpoint 1022, 1.534 câu ViBIRD dev, Điều kiện B).

| Cấu hình | EX (%) | KTC 95% (%) | Sửa đúng / Làm sai (so với SFT L0) | McNemar $p$ | SQL chạy được (%) | Lần gọi / câu | Tổng token / câu |
|---|---:|---|---:|---:|---:|---:|---:|
| L0 · SFT zero-shot | 52,61 | [50,11 – 55,10] | 0 / 0 | — | 94,98 | 1,00 | 1.971,9 |
| L1 · Tự xem lại mọi câu | 51,76 | [49,26 – 54,25] | 8 / **21** | **0,024** *(giảm)* | 94,72 | 2,10 | 4.329,7 |
| L2 · Tự xem lại câu thất bại | 52,80 | [50,30 – 55,29] | 3 / 0 | 0,25 | — *(suy ra)* | 1,19 | 2.385,8 |
| L3 · Chỉ báo tín hiệu sai | 52,80 | [50,30 – 55,29] | 3 / 0 | 0,25 | 95,18 | 1,19 | 2.374,6 |
| **L4 · SFT + Phản hồi đầy đủ** | **56,13** | **[53,63 – 58,59]** | **54 / 0** | **$1{,}1 \times 10^{-16}$** | **98,96** | **1,21** | **2.437,3** |

Kết quả này đem lại ba bằng chứng thuyết phục:
- **SFT và phản hồi thực thi L4 cộng dồn rất tốt:** Dù SFT đã giảm một nửa số lỗi SQL so với mô hình gốc, vòng phản hồi đầy đủ L4 vẫn cộng thêm **+3,52 điểm EX** (đạt **56,13%**, tức tăng tổng cộng **+9,00 điểm** so với Base đối chứng 47,13% cùng Điều kiện B), sửa đúng thêm **54 câu** và **không làm hỏng bất kỳ câu nào** ($p = 1{,}1 \times 10^{-16}$). Tỷ lệ SQL chạy được nâng tiếp từ 94,98% lên **98,96%**.
- **Trên mô hình đã SFT, nội dung phản hồi cụ thể càng mang tính quyết định:** L2 và L3 gần như bất lực trên mô hình SFT (chỉ sửa được 3 câu, +0,19 điểm, $p = 0{,}25$ không có ý nghĩa), còn L1 thậm chí làm hỏng có ý nghĩa thống kê (−0,85 điểm, $p = 0{,}024$: mô hình đổi câu SQL ở 138 câu, trong đó phá hỏng 21 câu vốn đã đúng trong khi chỉ cứu được 8 câu). Như vậy, **gần như toàn bộ mức tăng trên SFT (51 trong 54 câu sửa đúng) đến từ nội dung chi tiết của L4** (thông báo lỗi SQLite + gợi ý giá trị + gợi ý schema).
- **Hội tụ nhanh trong 2 vòng:** 51/54 câu sửa đúng của SFT + L4 hoàn thành ngay ở vòng 1 (55,93% EX, 1,17 lần gọi/câu) và vòng 2 thêm 3 câu (56,13%, 1,21 lần gọi/câu). Số câu dừng ở trạng thái `accepted` đạt 1.408/1.534, `unchanged` 113, `repeated` 6 và `max_rounds` 7.

#### Tổng hợp toàn cảnh trên ViBIRD dev

Bảng 4.22 và Hình 4.4 đặt song song cả ba hàng kết quả trên ViBIRD dev để nhìn rõ tính nhất quán của thang thông tin L0–L4, đồng thời tách rạch ròi Điều kiện A và Điều kiện B.

**Bảng 4.22.** Bảng tổng hợp EX (%) trên ViBIRD dev (1.534 câu tiếng Việt) theo năm mức phản hồi L0–L4.

| Mô hình | Điều kiện đo | L0 | L1 | L2 | L3 | **L4** | $\Delta$ (L4 − L0) |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B (gốc) | A *(vLLM bf16, L4, không mô tả cột, ≤30s)* | 47,59 | 46,61 | 48,50 | 49,15 | **51,56** | **+3,97** |
| Gemma 4 E4B (gốc) | A *(vLLM bf16, L4, không mô tả cột, ≤30s)* | 51,37 | 53,46 | 53,26 | 54,63 | **56,58** | **+5,21** |
| Qwen2.5-Coder-7B (Base đối chứng) | B *(NF4/PEFT, T4, có mô tả cột, không timeout)* | 47,13 | — | — | — | — | — |
| Qwen2.5-Coder-7B SFT (ckpt 1022) | B *(NF4/PEFT, T4, có mô tả cột, không timeout)* | 52,61 | 51,76 | 52,80 | 52,80 | **56,13** | **+3,52** *(+9,00 vs Base B)* |

*Cảnh báo so sánh: Các hàng thuộc Điều kiện A không được so chéo trực tiếp với các hàng thuộc Điều kiện B do khác nhau về mô tả cột, lượng tử hóa NF4/bf16 và giới hạn thời gian SQL. Mọi so sánh trong cùng hàng và giữa Base đối chứng với SFT trong Điều kiện B đều hoàn toàn đồng nhất. Xem trực quan hóa tổng hợp cả hai điều kiện trên Hình 4.4.*

## 4.6. Phân tích chuyên sâu trên ViBIRD dev

### 4.6.1. Phản hồi thực thi giúp ở đâu và đóng góp của từng loại gợi ý

**Phân tích theo trạng thái lần thử đầu tiên.** Bảng 4.23 và Hình 4.7(b) theo dõi kết quả sửa lỗi trong chính nhật ký lượt chạy L4 của cả ba mô hình.

**Bảng 4.23.** Số câu sai lúc đầu, số câu sửa đúng, số câu sửa hỏng và tỷ lệ cứu được của L4 theo trạng thái lần thử đầu trên ViBIRD dev.

| Mô hình | Trạng thái lần đầu | Sai lúc đầu | Sửa đúng | Sửa hỏng | Tỷ lệ cứu (%) |
|---|---|---:|---:|---:|---:|
| Qwen2.5-Coder-7B (A) | SQL lỗi / Quá hạn | 172 *(171 + 1)* | 36 | 0 | 20,9 |
| | Trả về rỗng (`empty`) | 135 | 19 | 0 | 14,1 |
| | Toàn `NULL` (`null`) | 45 | 4 | 0 | 8,9 |
| | Có dữ liệu (`ok`, không phản hồi) | 450 | 0 | 0 | 0,0 |
| Gemma 4 E4B (A) | SQL lỗi / Quá hạn | 98 *(96 + 2)* | 33 | 0 | **33,7** |
| | Trả về rỗng (`empty`) | 141 | 44 | 0 | **31,2** |
| | Toàn `NULL` (`null`) | 32 | 7 | 0 | **21,9** |
| | Có dữ liệu (`ok`, không phản hồi) | 479 | 0 | 0 | 0,0 |
| Qwen2.5-Coder-7B SFT (B) | SQL lỗi | 77 | 19 | 0 | 24,7 |
| | Trả về rỗng (`empty`) | 136 | 30 | 0 | 22,1 |
| | Toàn `NULL` (`null`) | 46 | 5 | 0 | 10,9 |
| | Có dữ liệu (`ok`, không phản hồi) | 468 | 0 | 0 | 0,0 |

Ba điểm nhất quán trên cả ba hàng:
- **Không làm hỏng bất kỳ câu đúng nào (0 sửa hỏng) và chạm đúng mức trần oracle:** EX nộp cuối bằng đúng EX trần (tỷ lệ câu có ít nhất một lần thử đúng trong trace): 51,56% ở Qwen gốc, 56,58% ở Gemma 4 và 56,13% ở Qwen SFT. Quy tắc chọn câu nộp ở Thuật toán 3.1 không bỏ lỡ một lần sửa đúng nào trên ViBIRD dev.
- **SFT cải thiện năng lực tự tiếp thu phản hồi của chính Qwen2.5-Coder:** Tỷ lệ cứu nhóm `SQL lỗi` tăng từ 20,9% (Qwen gốc) lên 24,7% (SFT) và tỷ lệ cứu nhóm `Trả về rỗng` tăng từ 14,1% lên 22,1% (dù có thêm khác biệt mô tả cột ở Điều kiện B).
- **Cả hai nhánh `error` và `empty` đều đóng góp đáng kể:** Suy ra từ nhật ký L4, riêng kích hoạt `error` (2 vòng) mang lại +2,35 điểm cho Qwen gốc (47,72 → 50,07%, 36 câu), +2,08 điểm cho Gemma 4 (51,11 → 53,19%, 32 câu) và +1,24 điểm cho SFT (52,61 → 53,85%, 19 câu); mở rộng sang `empty`/`null` với gợi ý giá trị cộng thêm tương ứng +1,49, +3,39 và +2,28 điểm nữa.

**Thí nghiệm loại bỏ thành phần thông điệp trên ViBIRD dev (Điều kiện A).** Để cô lập đóng góp của thông báo lỗi thuần, gợi ý giá trị và gợi ý schema, bốn biến thể của L4 được chạy lại trong **cùng một phiên máy** (Bảng 4.24 và Hình 4.5(b)).

**Bảng 4.24.** Ablation nội dung thông điệp phản hồi trên ViBIRD dev (chạy cùng phiên máy, Điều kiện A). Các cột McNemar ghi `chỉ biến thể sau đúng / chỉ biến thể trước đúng` và giá trị $p$.

| Mô hình | Zero-shot | Không gợi ý | + Schema | + Giá trị | **Cả hai** | Không gợi ý vs ZS | + Giá trị vs Không gợi ý | Cả hai vs + Giá trị |
|---|---:|---:|---:|---:|---:|---|---|---|
| Qwen2.5-Coder | 47,59 | 50,33 | 50,78 | 51,37 | **51,89** | 47/5 (**<0,001**) | 20/4 (**0,002**) | 12/4 (0,077) |
| Gemma 4 E4B | 51,37 | 55,22 | 55,67 | 56,39 | **56,91** | 62/3 (**<0,001**) | 26/8 (**0,003**) | 11/3 (0,057) |

*Ghi chú: Do vLLM không hoàn toàn tất định giữa các phiên, bản "Cả hai" chạy lại trong phiên ablation này cao hơn 0,33 điểm so với Bảng 4.14 (51,89 vs 51,56 và 56,91 vs 56,58); mọi so sánh McNemar trong bảng đều so trong cùng phiên.*

Phân rã cho thấy trật tự đóng góp rất rõ trên ViBIRD dev:
1. **Thông báo lỗi/rỗng thuần (không gợi ý)** đã đem lại phần lớn mức tăng (+2,74 điểm ở Qwen và +3,85 điểm ở Gemma 4, $p < 0{,}001$).
2. **Gợi ý giá trị** là thành phần bổ sung hiệu quả nhất, cộng thêm chắc chắn **+1,04 điểm (Qwen, $p = 0{,}002$)** và **+1,17 điểm (Gemma 4, $p = 0{,}003$)**, và tiếp tục giữ nguyên hiệu lực có ý nghĩa khi thêm vào bản đã có gợi ý schema (20/3, $p = 0{,}001$ ở Qwen; 25/6, $p = 0{,}001$ ở Gemma 4). Phân tích gán gợi ý (`hint_attribution`) trên ViBIRD dev giải thích cơ chế này: ở nhóm lần đầu trả về rỗng/NULL, khi thông điệp **có gợi ý giá trị**, tỷ lệ sửa đúng đạt **18,8%** ở Qwen (19/101), **36,7%** ở Gemma 4 (40/109) và **28,6%** ở SFT (34/119); còn khi **không có gợi ý**, tỷ lệ sửa đúng tụt xuống chỉ còn **5,3%** (4/76), **17,5%** (11/63) và **3,1%** (2/64).
3. **Gợi ý schema** đóng góp đều đặn thêm **+0,52 điểm** trên cả hai mô hình khi cộng vào bản đã có gợi ý giá trị (12/4, $p = 0{,}077$ ở Qwen; 11/3, $p = 0{,}057$ ở Gemma 4 — sát ngưỡng ý nghĩa 0,05 vì số câu lỗi tên cột trên dev ít hơn trên tổng tập).

### 4.6.2. Phân tích theo độ khó và loại câu SQL

Bảng 4.25 và Hình 4.7(a) so sánh hiệu quả của phản hồi thực thi L4 theo ba mức độ khó chính thức của BIRD (`simple`, `moderate`, `challenging`).

**Bảng 4.25.** EX (%) theo độ khó trên ViBIRD dev (L0 và L4 cho cả ba hàng).

| Mô hình | Điều kiện | Phương pháp | Dễ (`simple`, 925) | Trung bình (`moderate`, 464) | Khó (`challenging`, 145) |
|---|---|---|---:|---:|---:|
| Qwen2.5-Coder-7B | A | Zero-shot (L0) | 55,14 | 37,28 | 32,41 |
| | | + Phản hồi (L4) | 59,03 | 40,52 | 39,31 |
| | | $\Delta$ (L4 − L0) | +3,89 | +3,24 | **+6,90** |
| Gemma 4 E4B | A | Zero-shot (L0) | 57,30 | 44,61 | 35,17 |
| | | + Phản hồi (L4) | 62,05 | 49,78 | 43,45 |
| | | $\Delta$ (L4 − L0) | +4,75 | +5,17 | **+8,28** |
| Qwen2.5-Coder-7B SFT | B | SFT L0 | 59,46 | 46,34 | 28,97 |
| | | SFT + L4 | **62,16** | **50,86** | 34,48 |
| | | $\Delta$ (L4 − L0) | +2,70 | +4,53 | **+5,52** |

![Phân tích theo độ khó và tỷ lệ cứu lỗi theo trạng thái lần đầu](../hinh/hinh-4-7-do-kho-va-loi-thuc-thi.png)

**Hình 4.7.** (a) EX theo ba mức độ khó của BIRD trên ViBIRD dev; (b) Tỷ lệ L4 cứu thành công các câu thất bại ở lần thử đầu theo trạng thái `SQL lỗi`, `Trả về rỗng` và `Toàn NULL`.

Một kết quả rất đồng nhất trên cả ba hàng là **phản hồi thực thi giúp mạnh nhất ở nhóm câu hỏi khó (`challenging`)**: +6,90 điểm ở Qwen gốc, +8,28 điểm ở Gemma 4 và +5,52 điểm ở Qwen SFT (gần gấp đôi mức tăng ở nhóm dễ). Câu hỏi khó thường có truy vấn dài, nhiều phép `JOIN` và nhiều điều kiện lọc chuỗi, nên dễ dính lỗi tên cột hoặc sai dạng giá trị — đúng hai điểm mạnh của gợi ý schema và gợi ý giá trị. Đặc biệt, trên mô hình SFT, nơi nhóm `challenging` bị giảm so với Base ở L0 (còn 28,97%), phản hồi L4 kéo ngược nhóm này tăng thêm +5,52 điểm lên 34,48%, đồng thời đưa hai nhóm `simple` (62,16%) và `moderate` (50,86%) lên mức cao nhất trong toàn bảng.

Theo loại câu SQL (`sql_class`, bảng đầy đủ ở Phụ lục C), nhóm `JOIN` chiếm tỷ trọng lớn nhất (843/1.534 câu) ghi nhận mức tăng rõ rệt nhất ở cả ba hàng: Qwen gốc 49,11% → 53,38% (+4,27), Gemma 4 52,19% → 57,30% (+5,11) và SFT L0 54,33% (458/843) → SFT L4 **58,36%** (492/843, +4,03). Nhóm `JOIN_ORDER` (160 câu) ở Gemma 4 tăng tới +10,00 điểm (45,62% → 55,62%).

### 4.6.3. Phân tích lỗi thực thi tự động

Bảng 4.26 thống kê chi tiết toàn bộ các câu SQL nộp cuối không thực thi được trên SQLite ở L0 và L4 trên ViBIRD dev.

**Bảng 4.26.** Phân rã số câu SQL nộp cuối báo lỗi thực thi trên ViBIRD dev (1.534 câu).

| Loại lỗi SQLite | Qwen gốc (L0 → L4) | Gemma 4 gốc (L0 → L4) | Qwen SFT (L0 → L4) |
|---|---:|---:|---:|
| `no such column` (sai tên cột) | 146 → 18 | 78 → 9 | *(68 ở L0)* → phần lớn trong 16 lỗi |
| `no such table` (sai tên bảng) | 8 → 2 | 3 → 0 | — |
| `ambiguous column` (cột mơ hồ) | 7 → 0 | 2 → 0 | — |
| `misuse of aggregate` (sai hàm gộp) | 5 → 1 | 2 → 1 | — |
| `no such function` (hàm không tồn tại) | 4 → 0 | 4 → 0 | — |
| `syntax error` / `incomplete input` | 1 → 0 | 8 → 2 | — |
| `timeout` / lỗi khác | 1 → 1 | 3 → 1 | 0 *(không timeout)* |
| **Tổng câu SQL không chạy được** | **172 → 22 (−87,2%)** | **100 → 13 (−87,0%)** | **77 → 16 (−79,2%)** |

Ở zero-shot (Điều kiện A), lỗi `no such column` chiếm áp đảo: **84,9%** (146/172) tổng lỗi thực thi của Qwen2.5-Coder và **78,0%** (78/100) của Gemma 4. Sau khi áp dụng phản hồi L4, tổng số câu SQL không chạy được giảm **79–87%** trên cả ba mô hình, chỉ còn 13–22 câu trên toàn bộ 1.534 câu dev (tỷ lệ lỗi xuống 0,85–1,43%). Riêng trên mô hình SFT (Điều kiện B), bước tinh chỉnh đã tự cắt giảm hơn một nửa số lỗi SQL so với Base đối chứng (163 → 77 câu), và L4 tiếp tục cắt tiếp gần 80% số lỗi còn lại (77 → 16 câu).

Tuy nhiên, phân tích trạng thái lần thử đầu cũng chỉ rõ **giới hạn cấu trúc của phản hồi thực thi lúc suy luận**: phần lớn câu còn sai sau L4 là những câu có lần thử đầu chạy thành công và trả về dữ liệu (`ok`) nên không bao giờ kích hoạt vòng sửa:
- Qwen2.5-Coder-7B gốc (A): **450 / 743** câu còn sai (**60,6%**);
- Gemma 4 E4B gốc (A): **479 / 666** câu còn sai (**71,9%**);
- Qwen2.5-Coder-7B SFT (B): **468 / 673** câu còn sai (**69,5%**).

Đây là các lỗi về mặt ngữ nghĩa (chọn sai cột có thật, hiểu sai điều kiện lọc hoặc phép đếm/gộp nhóm) mà chỉ kiểm tra khả năng thực thi SQLite không thể phát hiện nếu thiếu đáp án chuẩn.

### 4.6.4. Khoảng cách ngôn ngữ tiếng Việt – tiếng Anh

Để lượng hóa riêng ảnh hưởng của tiếng Việt so với tiếng Anh gốc của BIRD (RQ1), hai mô hình gốc ở Điều kiện A được chạy đối chứng bằng câu hỏi và kiến thức ngoài tiếng Anh gốc trên đúng 1.534 câu và 11 cơ sở dữ liệu ViBIRD dev (Bảng 4.27 và Hình 4.8(a)).

**Bảng 4.27.** So sánh EX (%) giữa câu hỏi tiếng Việt (ViBIRD) và câu hỏi tiếng Anh gốc (BIRD) trên cùng 1.534 câu dev (Điều kiện A, McNemar hai phía).

| Mô hình | Phương pháp | EX tiếng Việt (%) | EX tiếng Anh (%) | Khoảng cách (Anh − Việt) | McNemar $p$ |
|---|---|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | Zero-shot (L0) | 47,59 | 52,80 | +5,22 | **< 0,001** |
| | Phản hồi thực thi (L4) | 51,56 | 57,30 | +5,74 | **< 0,001** |
| Gemma 4 E4B | Zero-shot (L0) | 51,37 | 54,56 | +3,19 | **0,001** |
| | Phản hồi thực thi (L4) | **56,58** | **59,52** | +2,93 | **0,003** |

Ba nhận xét chính từ đối chứng ngôn ngữ:
1. **Khoảng cách ngôn ngữ có ý nghĩa thống kê ở cả bốn tổ hợp:** Câu hỏi tiếng Việt thua câu hỏi tiếng Anh **5,2–5,7 điểm EX** ở Qwen2.5-Coder-7B và **2,9–3,2 điểm EX** ở Gemma 4 E4B ($p \le 0{,}003$). Gemma 4 xử lý câu hỏi tiếng Việt cân bằng hơn so với Qwen2.5-Coder (khoảng cách hẹp hơn khoảng 2–2,8 điểm).
2. **Phản hồi thực thi mang lại mức tăng tương đương cho cả hai ngôn ngữ:** Ở tiếng Việt là +3,97 và +5,21 điểm; ở tiếng Anh là +4,50 và +4,96 điểm. Vì vậy, phản hồi thực thi không tự xóa khoảng cách ngôn ngữ (vì lỗi nối ngữ nghĩa tiếng Việt – tên cột tiếng Anh chủ yếu rơi vào nhóm chạy ra dữ liệu nhưng sai), nhưng **giúp bù lại toàn bộ hoặc phần lớn khoảng cách so với mốc zero-shot tiếng Anh**: Gemma 4 tiếng Việt + L4 đạt **56,58%**, vượt mức zero-shot tiếng Anh của chính nó (54,56%); Qwen2.5-Coder tiếng Việt + L4 đạt 51,56%, áp sát zero-shot tiếng Anh (52,80%).
3. **Liên hệ với kiểm tra EDA tự động:** Kiểm tra hình thức tự động bản dịch ở mục 4.1.3 chỉ đánh dấu 1,30% (20/1.534, KTC 95%: 0,85–2,01%) câu ViBIRD dev có lỗi bề mặt (chữ Hán, đoạn SQL, mất giá trị lọc trong evidence). Mặc dù kiểm tra hình thức không bắt được mọi lỗi dịch nghĩa tinh vi, tỷ lệ nhỏ này cho thấy khoảng cách 2,9–5,7 điểm EX bắt nguồn chủ yếu từ khả năng liên kết ngôn ngữ chéo của mô hình cỡ nhỏ khi câu hỏi tiếng Việt phải ánh xạ sang tên bảng/cột và giá trị tiếng Anh.

### 4.6.5. Phân tích chi phí suy luận và chi phí huấn luyện

Bảng 4.28 tổng hợp đầy đủ chi phí suy luận trên ViBIRD dev cho cả thang L0–L4 và few-shot, đặt cạnh hiệu quả thu được trên Hình 4.8(b).

**Bảng 4.28.** Chi phí suy luận trung bình cho một câu hỏi trên ViBIRD dev (1.534 câu).

| Mô hình (Điều kiện) | Cấu hình | EX (%) | Lần gọi / câu | Token vào / câu | Token ra / câu | Tổng token / câu | Token / câu sửa đúng ròng | Thời gian chờ TB (s/câu) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5-Coder (A) | L0 zero-shot | 47,59 | 1,00 | 961,4 | 56,4 | 1.017,8 | — | 6,55 |
| | Few-shot (`random-k3`) | 44,78 | 1,00 | 1.323,0 | 57,0 | 1.380,0 | *(âm)* | — |
| | L1 tự xem mọi câu | 46,61 | 2,25 | 2.393,7 | 230,0 | 2.623,7 | *(âm)* | 23,33 |
| | L2 tự xem chọn lọc | 48,50 | 1,29 | 1.306,7 | 103,6 | 1.410,3 | 166.417 | 10,55 |
| | L3 tín hiệu sai | 49,15 | 1,30 | 1.297,4 | 77,3 | 1.374,7 | 91.683 | 8,65 |
| | **L4 phản hồi đầy đủ** | **51,56** | **1,30** | **1.319,2** | **78,9** | **1.398,1** | **36.351** | **9,22** |
| Gemma 4 E4B (A) | L0 zero-shot | 51,37 | 1,00 | 1.094,4 | 76,5 | 1.170,9 | — | 5,28 |
| | Few-shot (`random-k3`) | 48,57 | 1,00 | 1.478,1 | 72,1 | 1.550,2 | *(âm)* | — |
| | L1 tự xem mọi câu | 53,46 | 2,28 | 2.752,7 | 181,1 | 2.933,8 | 132.364 | 13,82 |
| | L2 tự xem chọn lọc | 53,26 | 1,22 | 1.390,2 | 98,7 | 1.488,9 | 73.674 | 7,53 |
| | L3 tín hiệu sai | 54,63 | 1,26 | 1.434,8 | 102,2 | 1.537,0 | 47.157 | 7,18 |
| | **L4 phản hồi đầy đủ** | **56,58** | **1,24** | **1.423,3** | **98,5** | **1.521,8** | **27.792** | **7,20** |
| Qwen2.5-Coder (B) | Base đối chứng L0 | 47,13 | 1,00 | 1.918,7 | 55,3 | 1.974,0 | — | 7,62 *(1 luồng)* |
| Qwen2.5-Coder SFT (B) | SFT L0 | 52,61 | 1,00 | 1.918,7 | 53,2 | 1.971,9 | — | 19,15 *(2 luồng chờ)* |
| | SFT L1 | 51,76 | 2,10 | 4.217,1 | 112,6 | 4.329,7 | *(âm)* | 42,88 |
| | SFT L2 | 52,80 | 1,19 | 2.321,1 | 64,7 | 2.385,8 | 1.219.938 | 24,25 |
| | SFT L3 | 52,80 | 1,19 | 2.310,2 | 64,4 | 2.374,6 | 1.214.215 | 22,33 |
| | **SFT + L4** | **56,13** | **1,21** | **2.371,4** | **65,9** | **2.437,3** | **69.238** | **23,47** |

*Ghi chú: Token đếm theo tokenizer riêng của từng mô hình. Thời gian chờ TB gồm thời gian xếp hàng (64 luồng trên vLLM L4 ở Điều kiện A; 2 luồng gọi máy chủ tuần tự T4 ở Điều kiện B nên cao hơn gấp đôi thời gian sinh thuần 9,89 s/câu ở Bảng 4.20); dùng tổng token/câu để so chi phí tính toán.*

![Khoảng cách ngôn ngữ Việt–Anh và đánh đổi EX theo chi phí token](../hinh/hinh-4-8-viet-anh-va-chi-phi.png)

**Hình 4.8.** (a) So sánh EX tiếng Việt và tiếng Anh gốc trên ViBIRD dev (Điều kiện A); (b) Đường đánh đổi Độ chính xác (EX) theo tổng token trung bình mỗi câu dọc theo thang L0–L4 cho cả ba mô hình.

Bốn điểm nổi bật về hiệu quả chi phí:
- **L4 tối ưu nhất về biên hiệu quả chi phí (Pareto) trên mọi mô hình:** So với L0, L4 chỉ tăng tổng token thêm **+37,4%** (Qwen gốc), **+30,0%** (Gemma 4) và **+23,6%** (Qwen SFT), nhưng đạt hiệu suất mỗi câu sửa đúng ròng tốt hơn hẳn L2 và L3 (27.792–69.238 token/câu sửa đúng ròng so với 47.157–1.219.938 ở L2/L3).
- **L4 rẻ hơn cả few-shot trên ViBIRD dev:** Few-shot `random-k3` tăng token đầu vào trên **mọi** câu hỏi (+361,6 token ở Qwen và +383,7 token ở Gemma 4), làm tổng token gần bằng hoặc vượt L4 (1.380 và 1.550 token/câu) nhưng lại giảm EX 2,8 điểm.
- **L1 lãng phí nặng nhất:** Gọi lại mọi câu đẩy tổng token tăng gấp 2,2–2,6 lần (2.624–4.330 token/câu) mà làm giảm EX ở Qwen gốc và SFT.
- **Chi phí huấn luyện SFT QLoRA một lần ở mức chấp nhận được:** Bảng 4.29 tóm tắt tài nguyên thực đo của toàn bộ phiên huấn luyện QLoRA trên 1 × NVIDIA A100 80 GB (Modal).

**Bảng 4.29.** Tài nguyên thực đo của phiên huấn luyện SFT QLoRA (`Qwen2.5-Coder-7B-Instruct`, 2 epoch, 8.162 mẫu).

| Chỉ số vận hành | Giá trị thực đo |
|---|---|
| GPU & tham số huấn luyện | 1 × NVIDIA A100-SXM4-80GB (Modal); 40.370.176 tham số LoRA (0,53%) |
| Tổng token đã xử lý / token tính loss | 37.606.420 token vào / 933.590 token SQL+EOS (2,5%) |
| Thời gian train (1.022 step) / tốc độ TB | 5,81 giờ (forward + backward 5,76 giờ; nạp dữ liệu 2,6 phút) / 1.847 token/giây |
| Thời gian đánh giá & sao lưu trong phiên | Đo tune loss 13 lần: 23,0 phút; chấm EX tune: 98,2 phút; checkpoint + backup: 11,3 phút |
| Tổng thời gian phiên chạy (mở → đóng) | 8,67 giờ |
| Bộ nhớ & công suất GPU | Peak VRAM allocated 20,8 GiB; mức dùng GPU TB 95% (103 lần đo); công suất TB 352 W |

## 4.7. So sánh với các công trình đã công bố

Bảng 4.30 đặt kết quả của đề tài trong bối cảnh các công trình tiêu biểu đã công bố trên bộ chuẩn **BIRD dev** (1.534 câu, cùng định nghĩa EX theo tập dòng kết quả). Do chưa có nhiều công trình công bố bảng điểm đầy đủ trên bản tiếng Việt **ViBIRD dev** với mô hình mở ≤10B (nghiên cứu gần nhất của Dinh & Tran, 2026 chủ yếu tập trung vào chiến lược chọn ví dụ few-shot ViR²), bảng so sánh đồng thời đưa cả hai mốc tiếng Anh đối chứng và tiếng Việt của đề tài để đối chiếu khách quan.

**Bảng 4.30.** Đối chiếu kết quả EX (%) trên BIRD dev / ViBIRD dev (1.534 câu) với các công trình đã công bố.

| Công trình / Hệ thống | Ngôn ngữ câu hỏi | Mô hình nền (kích thước) | Phương pháp chính | EX dev (%) |
|---|---|---|---|---:|
| BIRD vanilla (Li et al., 2023) | Tiếng Anh | GPT-4 (thương mại) | Zero-shot + evidence | 46,35 |
| DIN-SQL (Pourreza & Rafiei, 2023) | Tiếng Anh | GPT-4 (thương mại) | Phân rã 4 bước + tự sửa theo luật | 50,72 |
| DAIL-SQL (Gao et al., 2024) | Tiếng Anh | GPT-4 (thương mại) | Chọn ví dụ few-shot theo cấu trúc SQL | 54,76 |
| CodeS-7B SFT (Li et al., 2024) | Tiếng Anh | CodeS-7B (mở, 7B) | Tiền huấn luyện SQL + lọc schema + SFT | 57,00 |
| SQL-R1 (Ma et al., 2025) | Tiếng Anh | Qwen2.5-Coder-7B (mở, 7B) | Học tăng cường RL + suy luận dài | 67,10 |
| Arctic-Text2SQL-R1 (Yao et al., 2025) | Tiếng Anh | Mô hình mở 32B | GRPO phần thưởng thực thi + suy luận dài | 70,47 |
| **Đề tài này — đối chứng tiếng Anh (A)** | **Tiếng Anh** | **Qwen2.5-Coder-7B (7,6B)** | **Zero-shot + Phản hồi thực thi L4 (tắt thinking)** | **57,30** |
| **Đề tài này — đối chứng tiếng Anh (A)** | **Tiếng Anh** | **Gemma 4 E4B (4,5B hiệu dụng)** | **Zero-shot + Phản hồi thực thi L4 (tắt thinking)** | **59,52** |
| **Đề tài này — tiếng Việt (Điều kiện A)** | **Tiếng Việt** | **Qwen2.5-Coder-7B (7,6B)** | **Zero-shot + Phản hồi thực thi L4 (tắt thinking)** | **51,56** |
| **Đề tài này — tiếng Việt (Điều kiện A)** | **Tiếng Việt** | **Gemma 4 E4B (4,5B hiệu dụng)** | **Zero-shot + Phản hồi thực thi L4 (tắt thinking)** | **56,58** |
| **Đề tài này — tiếng Việt (Điều kiện B)** | **Tiếng Việt** | **Qwen2.5-Coder-7B SFT (7,6B NF4)** | **QLoRA SFT + mô tả cột + Phản hồi L4** | **56,13** |

*Lưu ý khi đối chiếu:* Các công trình trên khác nhau đáng kể về ngôn ngữ câu hỏi (tiếng Anh vs tiếng Việt), kích thước mô hình (4,5B–7,6B chạy trên 1 GPU so với GPT-4 hay 32B), chế độ sinh (tắt thinking so với chuỗi suy luận dài tốn nhiều nghìn token/câu ở SQL-R1 và Arctic-Text2SQL-R1) và kỹ thuật lọc lược đồ đầu vào. Dù vậy, bảng đối chiếu cho thấy hai nhận định có giá trị thực tiễn:

1. Ở cùng bài toán tiếng Anh, chỉ với mô hình mở gọn nhẹ (4,5B–7,6B hiệu dụng, tắt chế độ suy nghĩ) và vòng phản hồi thực thi gọn nhẹ trung bình 1,21–1,24 lần gọi/câu, hệ thống đạt **57,30–59,52% EX**, vượt các hệ thống prompt đa bước trên GPT-4 đời đầu (DIN-SQL 50,72%, DAIL-SQL 54,76%) và tương đương CodeS-7B SFT (57,00%).
2. Ở bài toán khó hơn là **Text-to-SQL tiếng Việt (ViBIRD)**, tổ hợp QLoRA SFT + phản hồi L4 (**56,13%**) và Gemma 4 E4B + phản hồi L4 (**56,58%**) thu hẹp mạnh khoảng cách với các mốc chuẩn tiếng Anh và vẫn giữ khoảng trống rõ rệt so với nhóm học tăng cường có suy luận dài (67–70% tiếng Anh), gợi mở trực tiếp hướng phát triển ở Chương Kết luận.
