# PHỤ LỤC

## PHỤ LỤC A. PROMPT VÀ VÍ DỤ VẾT PHẢN HỒI

### A.1. Prompt ở Điều kiện A

Tin nhắn hệ thống, dùng chung cho mọi mô hình:

```text
You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. The question may be in Vietnamese; table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.
```

Tin nhắn người dùng ở chế độ zero-shot:

```text
Database schema:
<DDL các bảng và khóa ngoại đọc từ sqlite_master>

External knowledge: <kiến thức ngoài tiếng Việt (bỏ qua dòng này nếu rỗng)>

Question: <câu hỏi tiếng Việt>
```

Tin nhắn người dùng ở chế độ few-shot (3 ví dụ ngẫu nhiên). Lược đồ được đặt lên đầu để tận dụng bộ nhớ đệm tiền tố của vLLM:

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

### A.2. Prompt đầu vào D

Đầu vào D dùng cho mọi kết quả trên tập kiểm tra và cho dữ liệu SFT. So với Điều kiện A, tin nhắn hệ thống bỏ câu “The question may be in Vietnamese;”, và tin nhắn người dùng có thêm khối mô tả cột cùng dòng kiến thức ngoài luôn hiện diện:

```text
Database schema:
<DDL các bảng và khóa ngoại đọc từ sqlite_master>

Column descriptions:
<mô tả tiếng Anh cho từng bảng.cột đã xác thực từ metadata.jsonl>

External knowledge: <kiến thức ngoài hoặc "Not provided." / "Không có thông tin.">

Question: <câu hỏi tiếng Việt>
```

### A.3. Thông điệp của các cấu hình

Mọi thông điệp đều tất định, không dùng thêm mô hình và không đọc SQL chuẩn. Cấu hình tự xem lại gửi cùng một lời nhắc rà soát cho mọi câu, không kèm kết quả chạy:

```text
Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.
```

Các cấu hình PHTT dựng thông điệp theo trạng thái của lần chạy. Cấu hình + báo lỗi/rỗng gửi phần mô tả trạng thái, cấu hình + gợi ý giá trị thêm khối gợi ý giá trị, và PHTT đầy đủ thêm khối gợi ý lược đồ:

- Khi lỗi: “I executed your query on the database and it failed: <lỗi SQLite>”, kèm khối gợi ý lược đồ nếu lỗi liên quan đến tên, rồi yêu cầu sửa câu SQL.
- Khi quá hạn: “I executed your query on the database and it did not finish within 30 seconds. Write a more efficient query.”
- Khi rỗng hoặc toàn NULL: “It ran but returned 0 rows.” (hoặc “returned only NULL”), kèm khối gợi ý giá trị nếu có, rồi yêu cầu kiểm tra giá trị lọc và phép nối, cho phép giữ nguyên câu cũ nếu chắc chắn đáp án rỗng.

### A.4. Hai vết phản hồi trên tập kiểm tra

Hai ví dụ dưới đây lấy từ nhật ký của Qwen2.5-Coder-7B với PHTT đầy đủ trên tập kiểm tra, trong đợt chạy với prompt chưa có mô tả cột.

**Ví dụ 1: gợi ý giá trị** (bird-dev-00011, california_schools). Câu hỏi: “Đối với trường có điểm trung bình cao nhất trong bài kiểm tra SAT ở môn Reading, số lượng FRPM cho học sinh từ 5 đến 17 tuổi là bao nhiêu?”. Lần thử đầu trả về 0 dòng vì cột rtype không lưu chuỗi 'Reading':

```text
SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
WHERE T2.rtype = 'Reading' ORDER BY T2.AvgScrRead DESC LIMIT 1
```

Thông điệp phản hồi gửi lại mô hình:

```text
I executed your query on the database. It ran but returned 0 rows.

Literals in your query that do not match the stored values:
- satscores.rtype has no value 'Reading'. Stored values include: 'D', 'S'.

Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
```

Lần thử thứ hai chạy được, trả về 1 dòng và khớp SQL chuẩn:

```text
SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
WHERE T2.rtype = 'S' ORDER BY T2.AvgScrRead DESC LIMIT 1
```

**Ví dụ 2: gợi ý lược đồ** (bird-dev-00012, california_schools). Câu hỏi: “Vui lòng liệt kê các mã trường có tổng số học sinh vượt quá 500.”, với kiến thức ngoài cho biết tổng số học sinh là `Enrollment (K-12)` + `Enrollment (Ages 5-17)`. Ở lần thử đầu, mô hình tự thay khoảng trắng và dấu ngoặc bằng dấu gạch dưới:

```text
SELECT CDSCode FROM frpm
WHERE Enrollment_K_12 + Enrollment_Ages_5_17 > 500
```

Thông điệp phản hồi gửi lại mô hình:

```text
I executed your query on the database and it failed:
OperationalError: no such column: Enrollment_K_12

About the names in the error, from the database schema:
- No table has a column named Enrollment_K_12. Similar names: Enrollment (K-12) (frpm); enroll12 (satscores).

Fix the query so that it answers the question. Return only the SQL query inside a ```sql code block.
```

Lần thử thứ hai chạy được và khớp SQL chuẩn:

```text
SELECT CDSCode FROM frpm
WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500
```

### A.5. Quy tắc tra cứu và chẩn đoán lỗi

**Gợi ý giá trị.** Mỗi truy vấn thăm dò có giới hạn 5 giây.

- Tìm tối đa 5 hằng chuỗi trong các phép so sánh với cột (=, !=, LIKE không có ký tự đại diện, phần tử đầu của IN) và xác định cột tương ứng, kể cả khi cột viết qua bí danh bảng.
- Nếu chuỗi đã có trong cột thì bỏ qua. Nếu không, tìm giá trị gần nhất theo thứ tự: trùng khi bỏ qua hoa/thường và khoảng trắng, rồi giá trị chứa chuỗi đó, rồi giá trị gần giống về ký tự. Nếu vẫn không có, đưa tối đa 5 giá trị mẫu của cột để mô hình thấy cách mã hóa.

**Bảng A.1.** Thông tin gợi ý lược đồ theo từng loại lỗi SQLite

| Lỗi SQLite | Thông tin bổ sung |
|:---|:---|
| no such column: T.x (bảng của T không có x) | Các bảng thực sự có x và các cột của bảng T |
| no such column: x (bảng khác có x) | Các bảng chứa x, nhắc nối bảng và ghi rõ tiền tố |
| no such column: x (không bảng nào có x) | Tối đa 3 tên cột gần giống nhất kèm tên bảng |
| no such table: t | Các tên bảng gần giống nhất |
| ambiguous column name: x | Các bảng trong truy vấn cùng có x, nhắc ghi rõ tiền tố |

**Bảng A.2.** Các mã chẩn đoán và bằng chứng gửi cho mô hình

| Trạng thái | Mã | Bằng chứng gửi cho mô hình |
|:---|:---|:---|
| error | unknown_function | Hàm không có trong SQLite (YEAR, CONCAT, DATEDIFF, ...) và dạng tương đương |
|  | unquoted_name | Tên cột có khoảng trắng hoặc ký hiệu chưa đặt trong dấu nháy ngược |
|  | dialect_syntax | Cú pháp của hệ quản trị khác (TOP, ILIKE, ::, INTERVAL, EXTRACT) |
|  | aggregate_misuse | Hàm gộp đặt trong WHERE, gợi ý HAVING hoặc truy vấn con |
| timeout | cross_join | Bảng được nối mà không có điều kiện nối |
|  | correlated_subquery | Truy vấn con chạy lại cho từng dòng (đọc từ EXPLAIN QUERY PLAN) |
| empty | filter_empty | Điều kiện lọc tự nó không khớp dòng nào, kèm khoảng giá trị hoặc định dạng của cột |
|  | filters_conflict | Từng điều kiện đều khớp, nhưng không dòng nào thỏa tất cả |
|  | join_empty | Phép nối làm mất hết dòng, kèm khóa ngoại đúng giữa hai bảng |
|  | having_empty, empty_table | HAVING loại hết nhóm, hoặc bảng không có dữ liệu |
| null | aggregate_empty | Hàm gộp chạy trên 0 dòng, kèm điều kiện gây rỗng |
|  | divide_by_zero | Mẫu số bằng 0 (SQLite trả NULL thay vì báo lỗi) |
|  | null_column | Cột được chọn để trống ở các dòng khớp |

Các lỗi về tên bảng hoặc cột đã có gợi ý lược đồ nên hệ thống chỉ lưu mã chẩn đoán tương ứng. Thông điệp lần lượt gồm trạng thái thực thi, gợi ý lược đồ, bằng chứng chẩn đoán, gợi ý giá trị và yêu cầu sửa truy vấn. Các phần không có thông tin được bỏ qua.

### A.6. Khảo sát cấu hình phản hồi từ nhật ký

**Bảng A.3.** Các lựa chọn khảo sát trên tập kiểm định

| Thành phần | Các giá trị đã thử | Cấu hình được chọn |
|:---|:---|:---|
| Điều kiện kích hoạt | error ⊂ empty ⊂ always | empty (lỗi, quá hạn, rỗng, toàn NULL) |
| Gợi ý giá trị | bật / tắt | bật |
| Gợi ý lược đồ | bật / tắt | bật |
| Kết quả đáng ngờ | tắt / một số 0 / chuỗi tiếng Việt / chia số nguyên | một số 0 và chuỗi tiếng Việt |
| Chẩn đoán nguyên nhân | bật / tắt | bật |
| Số dòng kết quả gửi kèm | 0–5 | 0 |
| Số vòng sửa tối đa | 0–4 | 2 |

Ở mức error, hệ thống chỉ yêu cầu sửa khi truy vấn lỗi hoặc quá hạn. Mức empty bổ sung trường hợp kết quả rỗng và toàn NULL. Mức always còn yêu cầu mô hình xem lại các truy vấn có trạng thái ok.

Khi các cấu hình chỉ khác điều kiện dừng và có cùng thông điệp cho mọi lượt trước khi dừng, nhóm có thể đánh giá cấu hình hẹp hơn từ nhật ký của cấu hình rộng hơn. Chẳng hạn, nếu lần đầu truy vấn trả về 0 dòng, cấu hình error dừng ngay ở lần này dù cấu hình empty tiếp tục sửa. Với giới hạn ít lượt sửa hơn, nhóm áp dụng lại quy tắc chọn truy vấn cuối cùng trên phần nhật ký tương ứng.

Ở Điều kiện A, cấu hình rộng nhất dùng mức always, tối đa 5 dòng kết quả và 4 lượt sửa. Nhóm kiểm tra quy tắc suy ra cấu hình con bằng kiểm thử đơn vị. Phép phân tích này dùng lại các dự đoán đã ghi nhận trong cùng lượt chạy. Hai lượt chạy độc lập vẫn có thể cho kết quả khác nhau (mục 4.1). Khi thay đổi nội dung phản hồi hoặc bổ sung điều kiện có thể tạo ra một lượt sửa mới, nhóm chạy riêng cấu hình đó.

## PHỤ LỤC B. CẤU HÌNH 12 MÔ HÌNH ỨNG VIÊN

Cả 12 mô hình được ghim phiên bản trọng số, chạy bằng vLLM 0.34.0 (bf16) trên một GPU NVIDIA L4 24 GB, giải mã tham lam với tối đa 1.024 token và tắt chế độ suy nghĩ ở mọi mô hình có hỗ trợ.

**Bảng B.1.** Cấu hình phục vụ vLLM của 12 mô hình ứng viên

| Tên mô hình | Hugging Face ID | Revision | Ngữ cảnh tối đa | Cờ vLLM / tham số request riêng | Ghi chú điều chỉnh kỹ thuật |
|:---|:---|:---|:---:|:---|:---|
| qwen2.5-coder-7b | Qwen/Qwen2.5-Coder-7B-Instruct | c03e6d3582 | 16.384 | Mặc định | Chạy trực tiếp, không cần điều chỉnh |
| gemma-4-e4b | google/gemma-4-E4B-it | 4ecc2ba63b | 8.192 | --language-model-only, --max-num-seqs 64, --max-num-batched-tokens 2048, --kv-cache-memory-bytes 3221225472, enable_thinking: false | Cấp cố định 3 GiB KV cache để tránh profiler giữ 5,2 GB. Sửa regex extract_sql khớp ```sqlite trước ```sql |
| qwen3.5-9b | Qwen/Qwen3.5-9B | c202236235 | 16.384 | --reasoning-parser qwen3, --language-model-only, --max-num-seqs 64, enable_thinking: false | Kiến trúc lai linear-attention giới hạn số chuỗi đồng thời trên 24 GB |
| qwen3-8b | Qwen/Qwen3-8B | b968826d9c | 16.384 | enable_thinking: false | Tắt suy nghĩ qua chat_template_kwargs |
| seed-coder-8b | ByteDance-Seed/Seed-Coder-8B-Instruct | 1c5af72afa | 16.384 | Mặc định | Chạy trực tiếp, không cần điều chỉnh |
| gemma-2-9b | google/gemma-2-9b-it | 11c9b309ab | 3.072 | gpu_memory_utilization: 0.97, --max-num-seqs 64, --max-num-batched-tokens 2048, merge_system: true | 9,2B bf16 còn ít VRAM cho KV cache. Template không nhận vai system nên ghép vào đầu user |
| ministral-3-8b | mistralai/Ministral-3-8B-Instruct-2512-BF16 | f6fae97957 | 16.384 | --language-model-only | Phục vụ chỉ nhánh ngôn ngữ của bản đa phương thức |
| granite-4.2-8b | ibm-granite/granite-4.2-8b | a704214412 | 16.384 | gpu_memory_utilization: 0.95, enable_thinking: false | Tăng tỷ lệ VRAM lên 0,95 để đủ 2,5 GB KV cache cho ngữ cảnh 16k |
| nemotron-nano-9b-v2 | nvidia/NVIDIA-Nemotron-Nano-9B-v2 | 6533e8de2c | 16.384 | --trust-remote-code, --mamba-ssm-cache-dtype float32, --max-num-seqs 64, system_suffix: " /no_think" | Template bỏ qua enable_thinking, cần gắn thẻ /no_think vào cuối tin nhắn hệ thống |
| exaone-3.5-7.8b | LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct | 553ea250b9 | 16.384 | --trust-remote-code | Cần cho phép mã kiến trúc tùy biến của LG AI Research |
| olmo-3-7b | allenai/Olmo-3-7B-Instruct | 6e5971d9eb | 16.384 | Mặc định | Thay thế Llama 3.1 8B (repo gated). Ghi nhận 3 câu bị cắt ở 1.024 token |
| phi-4-mini | microsoft/Phi-4-mini-instruct | cfbefacb99 | 16.384 | Mặc định | Mô hình nhỏ nhất (3,8B), tốc độ sinh cao nhất trên L4 |

## PHỤ LỤC C. KẾT QUẢ Ở ĐIỀU KIỆN A VÀ KẾT QUẢ CHI TIẾT TRÊN TẬP KIỂM TRA

Trước khi có đầu vào D, hai mô hình gốc được đánh giá trên tập kiểm tra ở Điều kiện A (prompt không có mô tả cột, vLLM bf16 trên L4, giới hạn 30 giây khi chạy) theo thang thông tin L0–L4. L0 là zero-shot. L1 gọi lại mọi câu với lời nhắc tự xem lại. L2 gọi lại chỉ những câu lỗi, rỗng hoặc toàn NULL với cùng lời nhắc. L3 báo cho mô hình biết câu đó có vấn đề mà không nêu chi tiết. L4 là PHTT cơ bản (lỗi SQLite, gợi ý giá trị, gợi ý lược đồ). Các lượt này được chấm lại như mọi kết quả trên tập kiểm tra (mục 4.1). Bảng C.1 giữ lại các kết quả này, Bảng C.2 tóm tắt các kết quả phụ khác ở Điều kiện A. Các kết luận rút ra từ chúng trùng với kết quả chính ở mục 4.3: phần quyết định là nội dung thông điệp, few-shot không giúp, và câu hỏi tiếng Việt thấp hơn tiếng Anh.

**Bảng C.1.** EX (%) trên tập kiểm tra theo thang thông tin L0–L4 (Điều kiện A)

| Mô hình | L0 | L1 | L2 | L3 | L4 | L4 − L0 | Gọi/câu (L4) |
|:---|:---:|:---:|:---:|:---:|:---:|---:|:---:|
| Qwen2.5-Coder-7B | 47,59 | 46,61<br>(18/34) | 48,50<br>(13/0) | 49,15<br>(23/0) | 51,63<br>(60/0) | +4,04 | 1,30 |
| Gemma 4 E4B | 51,43 | 53,52<br>(58/24) | 53,32<br>(31/0) | 54,69<br>(50/0) | 56,65<br>(84/0) | +5,22 | 1,24 |

*Trong ngoặc: số câu sửa đúng / số câu làm sai so với lần thử đầu trong cùng lượt chạy. Ở Điều kiện A, L0 là một lượt chạy zero-shot riêng. L1 tốn 2,10–2,28 lần gọi mỗi câu, L2–L4 tốn 1,19–1,30.*

**Bảng C.2.** Các kết quả phụ trên tập kiểm tra ở Điều kiện A, EX (%)

| So sánh | Qwen2.5-Coder-7B | Gemma 4 E4B |
|:---|:---:|:---:|
| Few-shot (3 ví dụ ngẫu nhiên) / L0 | 44,78 / 47,59 (p = 0,005) | 48,63 / 51,43 (p = 0,004) |
| Few-shot + L4 / L4 | 50,78 / 51,63 (p = 0,39) | 55,87 / 56,65 (p = 0,43) |
| Tiếng Anh / tiếng Việt, L0 | 52,80 / 47,59 | 54,56 / 51,43 |
| Tiếng Anh / tiếng Việt, L4 | 57,37 / 51,63 | 59,52 / 56,65 |
| L4 chỉ báo lỗi/rỗng, so với L0 (cùng phiên) | +2,80 điểm | +3,85 điểm |
| Thêm gợi ý giá trị (cùng phiên) | +1,04 điểm (p = 0,002) | +1,17 điểm (p = 0,003) |
| Thêm gợi ý lược đồ (cùng phiên) | khoảng +0,5 điểm (p = 0,077) | khoảng +0,5 điểm (p = 0,057) |

Các bảng C.3–C.5 phân rã EX (%) trên 1.534 câu của tập kiểm tra ở Điều kiện A. “Qwen” và “Gemma” là Qwen2.5-Coder-7B và Gemma 4 E4B với câu hỏi tiếng Việt (vi) hoặc tiếng Anh gốc (en). Ở các bảng này, L0 là lượt chạy zero-shot riêng. Phân rã theo độ khó và theo loại câu SQL với đầu vào D ở mục 4.4.3 và 4.4.1.

**Bảng C.3.** EX (%) theo loại câu SQL trên tập kiểm tra (Điều kiện A)

| Loại câu SQL | Số câu | Qwen<br>vi L0 | Qwen<br>vi L4 | Qwen<br>en L0 | Qwen<br>en L4 | Gemma<br>vi L0 | Gemma<br>vi L4 | Gemma<br>en L0 | Gemma<br>en L4 |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| JOIN | 843 | 49,11 | 53,38 | 54,80 | 60,38 | 52,19 | 57,30 | 57,89 | 63,23 |
| JOIN_ORDER | 160 | 40,62 | 45,62 | 48,75 | 53,12 | 45,62 | 55,62 | 41,88 | 49,38 |
| AGG_ONLY | 150 | 64,00 | 66,00 | 66,67 | 70,00 | 61,33 | 63,33 | 66,67 | 67,33 |
| NESTED | 123 | 34,96 | 37,40 | 38,21 | 39,02 | 39,02 | 44,72 | 37,40 | 42,28 |
| SELECT_WHERE | 119 | 51,26 | 57,14 | 53,78 | 61,34 | 59,66 | 66,39 | 62,18 | 68,91 |
| GROUP_BY | 76 | 32,89 | 35,53 | 36,84 | 36,84 | 43,42 | 46,05 | 42,11 | 44,74 |
| ORDER_LIMIT | 49 | 44,90 | 48,98 | 51,02 | 53,06 | 55,10 | 57,14 | 48,98 | 53,06 |
| GROUP_HAVING | 11 | 27,27 | 36,36 | 45,45 | 45,45 | 36,36 | 36,36 | 45,45 | 45,45 |
| SET_OP | 3 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 |
| **Tổng** | **1.534** | **47,59** | **51,63** | **52,80** | **57,37** | **51,43** | **56,65** | **54,56** | **59,52** |

**Bảng C.4.** EX (%) theo cơ sở dữ liệu trên tập kiểm tra (Điều kiện A)

| Cơ sở dữ liệu (db_id) | Số câu | Qwen<br>vi L0 | Qwen<br>vi L4 | Qwen<br>en L0 | Qwen<br>en L4 | Gemma<br>vi L0 | Gemma<br>vi L4 | Gemma<br>en L0 | Gemma<br>en L4 |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| california_schools | 89 | 24,72 | 30,34 | 34,83 | 38,20 | 25,84 | 32,58 | 25,84 | 33,71 |
| card_games | 191 | 43,46 | 47,64 | 50,26 | 56,02 | 44,50 | 50,26 | 50,26 | 57,07 |
| codebase_community | 186 | 54,84 | 58,60 | 57,53 | 61,83 | 54,30 | 60,75 | 60,22 | 66,67 |
| debit_card_specializing | 64 | 34,38 | 39,06 | 46,88 | 50,00 | 57,81 | 62,50 | 56,25 | 62,50 |
| european_football_2 | 129 | 57,36 | 61,24 | 66,67 | 67,44 | 62,02 | 65,89 | 62,02 | 64,34 |
| financial | 106 | 38,68 | 42,45 | 38,68 | 43,40 | 42,45 | 53,77 | 40,57 | 47,17 |
| formula_1 | 174 | 40,80 | 45,98 | 44,25 | 50,57 | 45,40 | 48,85 | 45,98 | 50,57 |
| student_club | 158 | 66,46 | 68,99 | 70,89 | 74,68 | 63,29 | 65,82 | 68,35 | 70,25 |
| superhero | 129 | 79,07 | 85,27 | 78,29 | 85,27 | 76,74 | 84,50 | 80,62 | 86,82 |
| thrombosis_prediction | 163 | 34,36 | 38,65 | 42,94 | 47,85 | 47,85 | 52,15 | 57,67 | 60,12 |
| toxicology | 145 | 35,86 | 37,24 | 40,69 | 44,83 | 42,76 | 45,52 | 42,07 | 46,90 |

**Bảng C.5.** EX (%) theo độ khó trên tập kiểm tra (Điều kiện A)

| Mức độ khó | Số câu | Qwen<br>vi L0 | Qwen<br>vi L4 | Qwen<br>en L0 | Qwen<br>en L4 | Gemma<br>vi L0 | Gemma<br>vi L4 | Gemma<br>en L0 | Gemma<br>en L4 |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| simple | 925 | 55,14 | 59,03 | 60,76 | 65,30 | 57,30 | 62,05 | 59,68 | 64,11 |
| moderate | 464 | 37,28 | 40,52 | 42,67 | 46,34 | 44,61 | 49,78 | 46,98 | 53,02 |
| challenging | 145 | 32,41 | 40,00 | 34,48 | 42,07 | 35,86 | 44,14 | 46,21 | 51,03 |

## PHỤ LỤC D. TÊN CÁC TẬP DỮ LIỆU VÀ CÁC CÂU BỊ LOẠI

Bảng D.1 đối chiếu tên các tập trong báo cáo với tên gốc của ViBIRD và tên dùng trong mã nguồn, thư mục kết quả. Mọi bước loại câu chỉ áp dụng trên phần train của ViBIRD (mục 3.2), còn tập kiểm tra giữ nguyên. Danh sách từng câu và lý do được lưu trong kho mã nguồn (splits/vibird_train.json và tệp loại trừ của dữ liệu SFT).

**Bảng D.1.** Tên các tập dữ liệu

| Tên trong báo cáo | Tên gốc trong ViBIRD | Tên trong mã nguồn | Số câu | Số CSDL |
|:---|:---|:---|:---:|:---:|
| Tập huấn luyện | train (một phần) | fit (dữ liệu SFT: vibird_sft_vi) | 8.270 (8.162 cho SFT) | 62 |
| Tập kiểm định | train (một phần) | tune, thư mục vibird-train.tune-* | 551 | 7 |
| Tập kiểm tra | dev | dev, thư mục vibird-dev-* | 1.534 | 11 |
| (bị loại, mục 3.2.2) | train (một phần) | excluded trong splits/vibird_train.json | 607 | — |

**Bảng D.2.** Các câu bị loại khỏi phần train trước khi chia tập huấn luyện và tập kiểm định

| Nhóm lý do loại | Số câu | Tỷ lệ trên tập nguồn (%) | Đặc điểm chính |
|:---|:---:|:---:|:---|
| SQL chuẩn báo lỗi thực thi SQLite (OperationalError) | 350 | 3,71 | Tập trung 330 câu tại retail_world (sai tên bảng Order Details, EmployeeTerritories hoặc sai tên cột CompanyName, Salary) |
| SQL chuẩn vượt quá thời gian 30 giây (timeout) | 125 | 1,33 | Truy vấn ghép bảng lớn hoặc thiếu chỉ mục làm mất ổn định đánh giá |
| Giá trị lọc trong SQL chuẩn lệch định dạng lưu trữ | 103 | 1,09 | Chênh chữ hoa/thường ('Russell' vs 'RUSSELL'), thiếu hậu tố .0 ở mốc thời gian, hoặc thiếu dấu \ trong đường dẫn |
| SQL chuẩn đọc bảng không có dòng dữ liệu nào | 25 | 0,27 | Chủ yếu bảng mountain (22 câu) và Customer (3 câu) rỗng |
| Chạy lại SQL chuẩn không ổn định (timeout lần hai) | 4 | 0,04 | Không đảm bảo kết quả tham chiếu tái lập |
| **Tổng số câu bị loại bước chia tập** | **607** | **6,44** | **Còn lại 8.821 câu hợp lệ (551 câu kiểm định + 8.270 câu huấn luyện)** |

**Bảng D.3.** Các câu bị loại thêm khi đóng gói dữ liệu SFT

| Giai đoạn kiểm tra | Lý do loại | Số câu |
|:---|:---|:---:|
| Sàng lọc SQL nguồn | Câu hỏi và SQL có điểm cần xác minh ngữ nghĩa/cấu trúc | 66 |
| Sàng lọc SQL nguồn | Giá trị hằng trong SQL chưa có căn cứ từ câu hỏi hoặc kiến thức ngoài | 18 |
| Sàng lọc SQL nguồn | Kiến thức ngoài (evidence) tiếng Anh không hợp lệ | 12 |
| Sàng lọc SQL nguồn | Trùng hoàn toàn cả đầu vào và SQL chuẩn | 4 |
| Sàng lọc SQL nguồn | Cùng đầu vào tiếng Anh nhưng gán SQL chuẩn khác nhau | 2 |
| Sàng lọc SQL nguồn | Chưa xác nhận lại được SQL chuẩn khi chạy lại (kết quả rỗng) | 1 |
| Sàng lọc SQL nguồn | Chưa xác nhận lại được SQL chuẩn khi chạy lại (lệch tập kết quả) | 1 |
| Kiểm tra bản tiếng Việt | Cùng đầu vào tiếng Việt nhưng gán SQL chuẩn khác nhau | 4 |
| **Tổng số câu bị loại bước đóng gói SFT** | **8 lý do tự động kiểm chứng** | **108** |
