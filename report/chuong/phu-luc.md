# Phụ lục

## Phụ lục A. Prompt đầy đủ và ví dụ vết phản hồi trên ViBIRD dev

### A.1. Prompt hệ thống và prompt người dùng (Điều kiện A)

Prompt zero-shot trong Điều kiện A (`src/vitext2sql/prompts.py`) gồm một tin nhắn hệ thống (`system`) và một tin nhắn người dùng (`user`). Toàn bộ câu trả lời của mô hình được trích xuất bằng biểu thức chính quy ưu tiên khối ```` ```sqlite ```` / ```` ```sql ```` cuối cùng, sau đó lấy câu lệnh đầu tiên trước dấu chấm phẩy.

**Tin nhắn hệ thống (`SYSTEM` — Điều kiện A):**

```text
You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. The question may be in Vietnamese; table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.
```

**Mẫu tin nhắn người dùng zero-shot (Điều kiện A):**

```text
Database schema:
<DDL các bảng và khóa ngoại đọc từ sqlite_master>

External knowledge: <kiến thức ngoài tiếng Việt (bỏ qua dòng này nếu rỗng)>

Question: <câu hỏi tiếng Việt>
```

**Mẫu tin nhắn người dùng few-shot (`random-k3`, Điều kiện A):** lược đồ được đặt lên đầu để tận dụng bộ nhớ đệm tiền tố (prefix caching) của vLLM, tiếp theo là 3 ví dụ từ các cơ sở dữ liệu khác trong tập `fit`, sau đó mới đến câu hỏi cần giải:

```text
Database schema:
<DDL cơ sở dữ liệu hiện tại>

Examples of questions and their SQL queries, on other databases:

Question: <câu hỏi mẫu 1>
External knowledge: <kiến thức ngoài mẫu 1 (nếu có)>
SQL: <SQL chuẩn mẫu 1>

... (tổng cộng 3 ví dụ) ...

Now write the query for the database above.

External knowledge: <kiến thức ngoài hiện tại (nếu có)>

Question: <câu hỏi hiện tại>
```

### A.2. Prompt người dùng bổ sung mô tả cột (Điều kiện B — SFT và đối chứng)

Trong Điều kiện B (`src/vitext2sql/prompts.py` và `column_descriptions.py` trên nhánh SFT), tin nhắn hệ thống được chuẩn hóa gọn (bỏ câu *"The question may be in Vietnamese;"*) và tin nhắn người dùng chèn thêm khối `Column descriptions:` chứa toàn bộ mô tả cột đã đối chiếu với SQLite cùng dòng `External knowledge:` tường minh (khi thiếu sẽ ghi `Not provided.` hoặc `Không có thông tin.`):

```text
Database schema:
<DDL các bảng và khóa ngoại đọc từ sqlite_master>

Column descriptions:
<mô tả tiếng Anh cho từng bảng.cột đã xác thực từ metadata.jsonl>

External knowledge: <kiến thức ngoài hoặc "Not provided." / "Không có thông tin.">

Question: <câu hỏi tiếng Việt>
```

### A.3. Các mẫu thông điệp phản hồi thực thi (L1–L4)

Mọi thông điệp phản hồi trong `src/vitext2sql/feedback.py` đều hoàn toàn tất định, không dùng mô hình ngôn ngữ và không bao giờ truy cập SQL chuẩn:

- **L1 (tự xem lại mọi câu) và L2 (tự xem lại câu thất bại) — dùng chung `REVIEW_MESSAGE`:** L1 gọi lại trên mọi câu hỏi và không dùng quy tắc fallback thực thi; L2 chỉ gọi lại khi lần thử rơi vào `error`, `timeout`, `empty`, hoặc `null`.

```text
Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.
```

- **L3 — Chỉ tín hiệu sai nhị phân (`SIGNAL_MESSAGE`):** chỉ gọi lại khi lần thử rơi vào `error`, `timeout`, `empty`, hoặc `null`, thông báo đã chạy SQL và kết quả có dấu hiệu sai nhưng không cung cấp chi tiết lỗi hay gợi ý.

```text
I executed your query on the database, and the outcome suggests that it does not answer the question. Check the query and fix it so that it answers the question. If you are sure it is correct, return the same query unchanged. Return only the SQL query inside a ```sql code block.
```

- **L4 — Thông điệp phản hồi đầy đủ (`build_feedback`):**
  - Khi lỗi SQLite (`error`): *"I executed your query on the database and it failed: `<res.error>`"*, kèm khối `About the names in the error, from the database schema:` nếu mô-đun `schema_hints` phát hiện lỗi tên cột/tên bảng/mơ hồ, kết thúc bằng *"Fix the query so that it answers the question. Return only the SQL query inside a ```sql code block."*
  - Khi quá thời gian (`timeout`): *"I executed your query on the database and it did not finish within 30 seconds. Write a more efficient query."*
  - Khi trả về 0 dòng (`empty`) hoặc toàn `NULL` (`null`): *"I executed your query on the database. It ran but returned 0 rows."* (hoặc *"returned only NULL"*), kèm khối `Literals in your query that do not match the stored values:` từ mô-đun `value_hints`, kết thúc bằng *"Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block."*

### A.4. Hai ví dụ vết phản hồi đầy đủ trên ViBIRD dev

Hai ví dụ dưới đây được trích trực tiếp từ tệp `predictions.jsonl` của cấu hình `Qwen2.5-Coder-7B` L4 trên ViBIRD dev (Điều kiện A), minh họa lần lượt tác dụng của **gợi ý giá trị** và **gợi ý schema**.

**Ví dụ 1 — Sửa lệch giá trị lưu trữ bằng gợi ý giá trị (`bird-dev-00011`, cơ sở dữ liệu `california_schools`, mức `simple`):**
- *Câu hỏi tiếng Việt:* "Đối với trường có điểm trung bình cao nhất trong bài kiểm tra SAT ở môn Reading, số lượng FRPM cho học sinh từ 5 đến 17 tuổi là bao nhiêu?" (không có kiến thức ngoài).
- *Lần thử 0 (trạng thái `empty`, 0 dòng, 5 ms):*
  ```sql
  SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
  INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
  WHERE T2.rtype = 'Reading' ORDER BY T2.AvgScrRead DESC LIMIT 1
  ```
- *Thông điệp phản hồi L4 gửi lại mô hình:*
  ```text
  I executed your query on the database. It ran but returned 0 rows.

  Literals in your query that do not match the stored values:
  - satscores.rtype has no value 'Reading'. Stored values include: 'D', 'S'.

  Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
  ```
- *Lần thử 1 (trạng thái `ok`, 1 dòng, 2 ms — **khớp chính xác SQL chuẩn**):*
  ```sql
  SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
  INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
  WHERE T2.rtype = 'S' ORDER BY T2.AvgScrRead DESC LIMIT 1
  ```

**Ví dụ 2 — Sửa tên cột không tồn tại bằng gợi ý schema (`bird-dev-00012`, cơ sở dữ liệu `california_schools`, mức `simple`):**
- *Câu hỏi tiếng Việt:* "Vui lòng liệt kê các mã trường có tổng số học sinh vượt quá 500."
- *Kiến thức ngoài:* "Tổng số học sinh có thể được biểu diễn bởi `` `Enrollment (K-12)` + `Enrollment (Ages 5-17)` ``".
- *Lần thử 0 (trạng thái `error`, 0 ms — mô hình tự thay khoảng trắng và dấu ngoặc thành dấu gạch dưới):*
  ```sql
  SELECT CDSCode FROM frpm
  WHERE Enrollment_K_12 + Enrollment_Ages_5_17 > 500
  ```
- *Thông điệp phản hồi L4 gửi lại mô hình:*
  ```text
  I executed your query on the database and it failed:
  OperationalError: no such column: Enrollment_K_12

  About the names in the error, from the database schema:
  - No table has a column named Enrollment_K_12. Similar names: Enrollment (K-12) (frpm); enroll12 (satscores).

  Fix the query so that it answers the question. Return only the SQL query inside a ```sql code block.
  ```
- *Lần thử 1 (trạng thái `ok`, 7.806 dòng, 75 ms — **khớp chính xác SQL chuẩn**):*
  ```sql
  SELECT CDSCode FROM frpm
  WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500
  ```

---

## Phụ lục B. Cấu hình chi tiết 12 mô hình ứng viên

Toàn bộ 12 mô hình được cố định mã revision trong `configs/models.yaml` và chạy cùng chế độ giải mã tham lam (`temperature = 0,0`, `max_tokens = 1.024`) trên 1 × NVIDIA L4 24 GB bằng vLLM 0.34.0 (bf16). Do tài khoản Hugging Face không có quyền tải kho gated `Llama-3.1-8B-Instruct` của Meta, nhóm đã thay thế bằng `Olmo-3-7B-Instruct` (AI2). Chế độ suy nghĩ (thinking mode) được tắt ở toàn bộ mô hình có hỗ trợ.

**Bảng B.1.** Cấu hình phục vụ vLLM và điều chỉnh kỹ thuật cho 12 mô hình ứng viên trong bước chọn mô hình trên ViBIRD `tune`.

| Tên mô hình | Hugging Face ID | Revision (10 ký tự đầu) | Ngữ cảnh tối đa | Cờ vLLM / tham số request riêng | Ghi chú điều chỉnh kỹ thuật |
|---|---|---|---|---|---|
| `qwen2.5-coder-7b` | `Qwen/Qwen2.5-Coder-7B-Instruct` | `c03e6d3582` | 16.384 | Mặc định | Chạy trực tiếp, không cần điều chỉnh |
| `gemma-4-e4b` | `google/gemma-4-E4B-it` | `4ecc2ba63b` | 8.192 | `--language-model-only`, `--max-num-seqs 64`, `--max-num-batched-tokens 2048`, `--kv-cache-memory-bytes 3221225472`; `enable_thinking: false` | Cấp cố định 3 GiB KV cache để tránh profiler giữ 5,2 GB; sửa regex `extract_sql` khớp ```` ```sqlite ```` trước ```` ```sql ```` |
| `qwen3.5-9b` | `Qwen/Qwen3.5-9B` | `c202236235` | 16.384 | `--reasoning-parser qwen3`, `--language-model-only`, `--max-num-seqs 64`; `enable_thinking: false` | Kiến trúc lai linear-attention giới hạn số chuỗi đồng thời trên 24 GB |
| `qwen3-8b` | `Qwen/Qwen3-8B` | `b968826d9c` | 16.384 | `enable_thinking: false` | Tắt suy nghĩ qua `chat_template_kwargs` |
| `seed-coder-8b` | `ByteDance-Seed/Seed-Coder-8B-Instruct` | `1c5af72afa` | 16.384 | Mặc định | Chạy trực tiếp, không cần điều chỉnh |
| `gemma-2-9b` | `google/gemma-2-9b-it` | `11c9b309ab` | 3.072 | `gpu_memory_utilization: 0.97`, `--max-num-seqs 64`, `--max-num-batched-tokens 2048`; `merge_system: true` | 9,2B bf16 còn ít VRAM cho KV cache; template không nhận vai `system` nên ghép vào đầu `user` |
| `ministral-3-8b` | `mistralai/Ministral-3-8B-Instruct-2512-BF16` | `f6fae97957` | 16.384 | `--language-model-only` | Phục vụ chỉ nhánh ngôn ngữ của bản đa phương thức |
| `granite-4.2-8b` | `ibm-granite/granite-4.2-8b` | `a704214412` | 16.384 | `gpu_memory_utilization: 0.95`; `enable_thinking: false` | Tăng tỷ lệ VRAM lên 0,95 để đủ 2,5 GB KV cache cho ngữ cảnh 16k |
| `nemotron-nano-9b-v2` | `nvidia/NVIDIA-Nemotron-Nano-9B-v2` | `6533e8de2c` | 16.384 | `--trust-remote-code`, `--mamba-ssm-cache-dtype float32`, `--max-num-seqs 64`; `system_suffix: " /no_think"` | Template bỏ qua `enable_thinking`, cần gắn thẻ `/no_think` vào cuối tin nhắn hệ thống |
| `exaone-3.5-7.8b` | `LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct` | `553ea250b9` | 16.384 | `--trust-remote-code` | Cần cho phép mã kiến trúc tùy biến của LG AI Research |
| `olmo-3-7b` | `allenai/Olmo-3-7B-Instruct` | `6e5971d9eb` | 16.384 | Mặc định | Thay thế Llama 3.1 8B (repo gated); ghi nhận 3 câu bị cắt ở 1.024 token |
| `phi-4-mini` | `microsoft/Phi-4-mini-instruct` | `cfbefacb99` | 16.384 | Mặc định | Mô hình nhỏ nhất (3,8B), tốc độ sinh cao nhất trên L4 |

---

## Phụ lục C. Bảng kết quả chi tiết trên ViBIRD dev

Các bảng dưới đây cung cấp phân rã đầy đủ độ chính xác thực thi (EX, %) trên toàn bộ 1.534 câu ViBIRD dev theo loại câu SQL (`sql_class`), theo 11 cơ sở dữ liệu (`db_id`) và theo mức độ khó (`difficulty`). Xin lưu ý giữ nguyên nguyên tắc tách biệt hai điều kiện thực nghiệm: tám cột đầu thuộc **Điều kiện A** (vLLM bf16, không mô tả cột, timeout 30 s), cột cuối `Qwen SFT L4 (vi)` thuộc **Điều kiện B** (Transformers + PEFT NF4/fp16, có đầy đủ mô tả cột, không giới hạn thời gian).

**Bảng C.1.** EX (%) theo 9 loại câu SQL (`sql_class`) trên ViBIRD dev (1.534 câu).

| Loại câu SQL | Số câu | Qwen vi L0 | Qwen vi L4 | Qwen en L0 | Qwen en L4 | Gemma 4 vi L0 | Gemma 4 vi L4 | Gemma 4 en L0 | Gemma 4 en L4 | Qwen SFT vi L4 (ĐK B) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `JOIN` | 843 | 49,11 | 53,38 | 54,80 | 60,38 | 52,19 | 57,30 | 57,89 | 63,23 | 58,36 |
| `JOIN_ORDER` | 160 | 40,62 | 45,62 | 48,75 | 53,12 | 45,62 | 55,62 | 41,88 | 49,38 | 55,00 |
| `AGG_ONLY` | 150 | 64,00 | 66,00 | 66,67 | 70,00 | 61,33 | 63,33 | 66,67 | 67,33 | 63,33 |
| `NESTED` | 123 | 34,96 | 36,59 | 38,21 | 38,21 | 38,21 | 43,90 | 37,40 | 42,28 | 43,09 |
| `SELECT_WHERE` | 119 | 51,26 | 57,14 | 53,78 | 61,34 | 59,66 | 66,39 | 62,18 | 68,91 | 61,34 |
| `GROUP_BY` | 76 | 32,89 | 35,53 | 36,84 | 36,84 | 43,42 | 46,05 | 42,11 | 44,74 | 38,16 |
| `ORDER_LIMIT` | 49 | 44,90 | 48,98 | 51,02 | 53,06 | 55,10 | 57,14 | 48,98 | 53,06 | 55,10 |
| `GROUP_HAVING` | 11 | 27,27 | 36,36 | 45,45 | 45,45 | 36,36 | 36,36 | 45,45 | 45,45 | 36,36 |
| `SET_OP` | 3 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 0,00 |
| **Tổng** | **1.534** | **47,59** | **51,56** | **52,80** | **57,30** | **51,37** | **56,58** | **54,56** | **59,52** | **56,13** |

**Bảng C.2.** EX (%) theo 11 cơ sở dữ liệu (`db_id`) trên ViBIRD dev (1.534 câu).

| Cơ sở dữ liệu (`db_id`) | Số câu | Qwen vi L0 | Qwen vi L4 | Qwen en L0 | Qwen en L4 | Gemma 4 vi L0 | Gemma 4 vi L4 | Gemma 4 en L0 | Gemma 4 en L4 | Qwen SFT vi L4 (ĐK B) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `california_schools` | 89 | 24,72 | 30,34 | 34,83 | 38,20 | 25,84 | 32,58 | 25,84 | 33,71 | 34,83 |
| `card_games` | 191 | 43,46 | 47,64 | 50,26 | 56,02 | 44,50 | 50,26 | 50,26 | 57,07 | 59,16 |
| `codebase_community` | 186 | 54,84 | 58,06 | 57,53 | 61,29 | 53,76 | 60,22 | 60,22 | 66,67 | 55,91 |
| `debit_card_specializing` | 64 | 34,38 | 39,06 | 46,88 | 50,00 | 57,81 | 62,50 | 56,25 | 62,50 | 56,25 |
| `european_football_2` | 129 | 57,36 | 61,24 | 66,67 | 67,44 | 62,02 | 65,89 | 62,02 | 64,34 | 60,47 |
| `financial` | 106 | 38,68 | 42,45 | 38,68 | 43,40 | 42,45 | 53,77 | 40,57 | 47,17 | 52,83 |
| `formula_1` | 174 | 40,80 | 45,98 | 44,25 | 50,57 | 45,40 | 48,85 | 45,98 | 50,57 | 41,95 |
| `student_club` | 158 | 66,46 | 68,99 | 70,89 | 74,68 | 63,29 | 65,82 | 68,35 | 70,25 | 72,15 |
| `superhero` | 129 | 79,07 | 85,27 | 78,29 | 85,27 | 76,74 | 84,50 | 80,62 | 86,82 | 87,60 |
| `thrombosis_prediction` | 163 | 34,36 | 38,65 | 42,94 | 47,85 | 47,85 | 52,15 | 57,67 | 60,12 | 53,37 |
| `toxicology` | 145 | 35,86 | 37,24 | 40,69 | 44,83 | 42,76 | 45,52 | 42,07 | 46,90 | 38,62 |

**Bảng C.3.** EX (%) theo 3 mức độ khó chính thức của BIRD trên ViBIRD dev (tiếng Việt và tiếng Anh gốc).

| Mức độ khó | Số câu | Qwen vi L0 | Qwen vi L4 | Qwen en L0 | Qwen en L4 | Gemma 4 vi L0 | Gemma 4 vi L4 | Gemma 4 en L0 | Gemma 4 en L4 | Qwen SFT vi L4 (ĐK B) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `simple` | 925 | 55,14 | 59,03 | 60,76 | 65,30 | 57,30 | 62,05 | 59,68 | 64,11 | 62,16 |
| `moderate` | 464 | 37,28 | 40,52 | 42,67 | 46,34 | 44,61 | 49,78 | 46,98 | 53,02 | 50,86 |
| `challenging` | 145 | 32,41 | 39,31 | 34,48 | 41,38 | 35,17 | 43,45 | 46,21 | 51,03 | 34,48 |

---

## Phụ lục D. Tóm tắt các câu bị loại khỏi ViBIRD train và gói SFT

Mọi bước loại mẫu đều chỉ áp dụng trên tập ViBIRD train (9.428 câu) để đảm bảo chất lượng thiết kế (`tune`) và huấn luyện (`fit`). Tập ViBIRD dev (1.534 câu) được giữ nguyên vẹn 100% không lọc bất kỳ câu nào. Danh sách định danh từng câu và lý do chi tiết được lưu đầy đủ trong kho mã nguồn tại `splits/vibird_train.json` và `fit_exclusions.jsonl` (trên nhánh SFT `research/huy-final-v01`).

**Bảng D.1.** Tóm tắt 607 câu bị loại khi chia ViBIRD train gốc (9.428 câu) thành `tune` (551 câu) và `fit` (8.270 câu) theo `splits/vibird_train.json`.

| Nhóm lý do loại | Số câu | Tỷ lệ trên train gốc (%) | Đặc điểm chính |
|---|---:|---:|---|
| SQL chuẩn báo lỗi thực thi SQLite (`OperationalError`) | 350 | 3,71 | Tập trung 330 câu tại `retail_world` (sai tên bảng `Order Details`, `EmployeeTerritories` hoặc sai tên cột `CompanyName`, `Salary`) |
| SQL chuẩn vượt quá thời gian 30 giây (`timeout`) | 125 | 1,33 | Truy vấn ghép bảng lớn hoặc thiếu chỉ mục làm mất ổn định đánh giá |
| Giá trị lọc trong SQL chuẩn lệch định dạng lưu trữ | 103 | 1,09 | Chênh chữ hoa/thường (`'Russell'` vs `'RUSSELL'`), thiếu hậu tố `.0` ở mốc thời gian, hoặc thiếu dấu `\` trong đường dẫn |
| SQL chuẩn đọc bảng không có dòng dữ liệu nào | 25 | 0,27 | Chủ yếu bảng `mountain` (22 câu) và `Customer` (3 câu) rỗng |
| Chạy lại SQL chuẩn không ổn định (timeout lần hai) | 4 | 0,04 | Không đảm bảo kết quả tham chiếu tái lập |
| **Tổng số câu bị loại bước chia tập** | **607** | **6,44** | **Còn lại 8.821 câu hợp lệ (551 `tune` + 8.270 `fit`)** |

**Bảng D.2.** Tóm tắt 108 câu bị loại thêm khỏi tập `fit` chính thức (8.270 câu) để tạo gói huấn luyện SFT tiếng Việt (8.162 mẫu) theo `fit_exclusions.jsonl`.

| Giai đoạn kiểm tra | Lý do loại | Số câu |
|---|---|---:|
| Sàng lọc SQL nguồn | Câu hỏi và SQL có điểm cần xác minh ngữ nghĩa/cấu trúc | 66 |
| Sàng lọc SQL nguồn | Giá trị hằng trong SQL chưa có căn cứ từ câu hỏi hoặc kiến thức ngoài | 18 |
| Sàng lọc SQL nguồn | Kiến thức ngoài (evidence) tiếng Anh không hợp lệ | 12 |
| Sàng lọc SQL nguồn | Trùng hoàn toàn cả đầu vào và SQL chuẩn | 4 |
| Sàng lọc SQL nguồn | Cùng đầu vào tiếng Anh nhưng gán SQL chuẩn khác nhau | 2 |
| Sàng lọc SQL nguồn | Chưa xác nhận lại được SQL chuẩn khi chạy lại (kết quả rỗng) | 1 |
| Sàng lọc SQL nguồn | Chưa xác nhận lại được SQL chuẩn khi chạy lại (lệch tập kết quả) | 1 |
| Kiểm tra bản tiếng Việt | Cùng đầu vào tiếng Việt nhưng gán SQL chuẩn khác nhau | 4 |
| **Tổng số câu bị loại bước đóng gói SFT** | **8 lý do tự động kiểm chứng** | **108** |

Ngoài 8.162 mẫu đưa vào huấn luyện SFT trên 62 cơ sở dữ liệu của `fit`, quá trình đóng gói ghi nhận 106 câu đạt chuẩn sạch nhưng nằm ngoài danh sách `fit` chính thức (thuộc nhóm cơ sở dữ liệu tách riêng) và cố ý không đưa vào tập huấn luyện nhằm ngăn rò rỉ dữ liệu sang `tune`. Tập `tune` (551 câu) được giữ nguyên đủ số lượng để chọn checkpoint công bằng.
