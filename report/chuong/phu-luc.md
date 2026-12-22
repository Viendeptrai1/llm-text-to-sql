# PHỤ LỤC

## PHỤ LỤC A. PROMPT VÀ VÍ DỤ VẾT PHẢN HỒI

### A.1. Prompt sinh truy vấn

Mục 4.3.1 trình bày tin nhắn hệ thống và một ví dụ rút gọn của prompt đầu vào D. Các mẫu dưới đây tập trung vào tin nhắn người dùng.

Với zero-shot, nhóm dùng đầu vào D để tạo dữ liệu SFT và thu kết quả chính trên tập kiểm tra ở Chương 5.

```text
Database schema:
<câu lệnh CREATE TABLE của các bảng, kèm khóa ngoại>

Column descriptions:
<mô tả tiếng Anh của từng cột>

External knowledge: <kiến thức ngoài, hoặc "Không có thông tin." / "Not provided." nếu trống>

Question: <câu hỏi tiếng Việt>
```

Với few-shot, nhóm đặt ba ví dụ lấy từ tập huấn luyện giữa lược đồ và câu hỏi hiện tại. Mỗi ví dụ gồm câu hỏi và SQL chuẩn, kèm kiến thức ngoài nếu có. Các ví dụ không kèm lược đồ. Lược đồ của cơ sở dữ liệu đang truy vấn nằm ở đầu prompt để các câu hỏi trên cùng cơ sở dữ liệu dùng chung tiền tố trong bộ nhớ đệm của vLLM.

```text
Database schema:
<lược đồ của cơ sở dữ liệu hiện tại, kèm mô tả cột ở đầu vào D>

Examples of questions and their SQL queries, on other databases:

Question: <câu hỏi mẫu 1>
External knowledge: <kiến thức ngoài mẫu 1, nếu có>
SQL: <SQL chuẩn mẫu 1>

[… tổng cộng 3 ví dụ …]

Now write the query for the database above.

External knowledge: <kiến thức ngoài của câu hỏi hiện tại>

Question: <câu hỏi hiện tại>
```

Điều kiện A dùng tin nhắn hệ thống và tin nhắn người dùng như ở đầu vào D, với các điều chỉnh sau.

- Tin nhắn hệ thống thêm cụm “The question may be in Vietnamese;” trước phần nói về tên bảng, tên cột và giá trị lưu trong cơ sở dữ liệu.
- Tin nhắn người dùng bỏ khối `Column descriptions`.
- Nếu mẫu thiếu kiến thức ngoài, hệ thống bỏ cả dòng `External knowledge`.

### A.2. Lời nhắc của cấu hình tự xem lại

Ở cấu hình tự xem lại, mô hình nhận cùng một lời nhắc cho mọi câu. Lời nhắc này không chứa kết quả chạy thử.

````text
Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.
````

Với PHTT, hệ thống dùng trạng thái thực thi để soạn phần mở đầu theo Bảng 4.7 rồi thêm các khối gợi ý và bằng chứng theo mục 4.4.3. Quy tắc soạn thông điệp chỉ dùng thông tin đã có và không cần gọi mô hình hay đọc truy vấn chuẩn.

### A.3. Hai vết phản hồi trên tập kiểm tra

Hai ví dụ lấy từ lượt chạy Qwen2.5-Coder-7B với PHTT cơ bản trên tập kiểm tra ở Điều kiện A. Mỗi ví dụ ghi lại truy vấn đầu tiên, phản hồi hệ thống gửi và truy vấn sau sửa.

**Ví dụ 1. Gợi ý giá trị** (`bird-dev-00011`, cơ sở dữ liệu `california_schools`)

Mô hình nhận câu hỏi “Đối với trường có điểm trung bình cao nhất trong bài kiểm tra SAT ở môn Reading, số lượng FRPM cho học sinh từ 5 đến 17 tuổi là bao nhiêu?”

Ở lần thử đầu, truy vấn trả về 0 dòng vì cột `rtype` không lưu chuỗi `'Reading'`.

```text
SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
WHERE T2.rtype = 'Reading' ORDER BY T2.AvgScrRead DESC LIMIT 1
```

Phản hồi nêu rằng chuỗi lọc không có trong cột và liệt kê các giá trị được lưu.

````text
I executed your query on the database. It ran but returned 0 rows.

Literals in your query that do not match the stored values:
- satscores.rtype has no value 'Reading'. Stored values include: 'D', 'S'.

Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
````

Ở lần thử thứ hai, mô hình dùng giá trị `'S'`. Truy vấn trả về 1 dòng và khớp với truy vấn chuẩn.

```text
SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
WHERE T2.rtype = 'S' ORDER BY T2.AvgScrRead DESC LIMIT 1
```

**Ví dụ 2. Gợi ý lược đồ** (`bird-dev-00012`, cơ sở dữ liệu `california_schools`)

Mô hình nhận câu hỏi “Vui lòng liệt kê các mã trường có tổng số học sinh vượt quá 500.” Phần kiến thức ngoài định nghĩa tổng số học sinh là `Enrollment (K-12)` + `Enrollment (Ages 5-17)`.

Truy vấn đầu tiên báo lỗi vì mô hình thay khoảng trắng và dấu ngoặc trong tên cột bằng dấu gạch dưới.

```text
SELECT CDSCode FROM frpm
WHERE Enrollment_K_12 + Enrollment_Ages_5_17 > 500
```

Phản hồi chỉ ra tên cột không tồn tại và đưa ra các tên gần giống trong lược đồ.

````text
I executed your query on the database and it failed:
OperationalError: no such column: Enrollment_K_12

About the names in the error, from the database schema:
- No table has a column named Enrollment_K_12. Similar names: Enrollment (K-12) (frpm); enroll12 (satscores).

Fix the query so that it answers the question. Return only the SQL query inside a ```sql code block.
````

Ở lần thử thứ hai, mô hình dùng tên cột trong lược đồ. Truy vấn chạy được và cho cùng kết quả với truy vấn chuẩn.

```text
SELECT CDSCode FROM frpm
WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500
```

### A.4. Quy tắc tra cứu và chẩn đoán lỗi

Để gợi ý giá trị, hệ thống xét tối đa 5 hằng chuỗi trong các phép so sánh với cột (`=`, `!=`, `LIKE` không có ký tự đại diện và phần tử đầu của `IN`). Quy tắc cũng áp dụng khi truy vấn tham chiếu cột qua bí danh bảng. Mỗi truy vấn thăm dò chạy tối đa 5 giây. Nếu chưa tìm được giá trị đủ gần theo thứ tự ở mục 4.4.2, hệ thống gửi tối đa 5 giá trị mẫu của cột.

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

Với lỗi tên bảng hoặc tên cột, hệ thống đã có gợi ý lược đồ và chỉ lưu thêm mã chẩn đoán. Phản hồi nêu trạng thái thực thi trước, tiếp đến là gợi ý lược đồ, bằng chứng chẩn đoán, gợi ý giá trị và yêu cầu sửa. Nếu một phần thiếu thông tin, hệ thống bỏ qua phần đó.

### A.5. Khảo sát cấu hình phản hồi trên tập kiểm định

Nhóm thử các cấu hình PHTT trên 551 câu của tập kiểm định. Mục 5.3.1 giải thích lý do chọn từng thành phần.

**Bảng A.3.** Các lựa chọn đã thử khi thiết kế PHTT

| Thành phần | Các lựa chọn đã thử | Lựa chọn cuối cùng |
|:---|:---|:---|
| Khi nào gửi phản hồi | Chỉ khi truy vấn lỗi hoặc quá hạn, thêm cả khi kết quả rỗng hoặc toàn NULL, hoặc với mọi truy vấn | Khi truy vấn lỗi, quá hạn, rỗng hoặc toàn NULL |
| Gợi ý giá trị | Có hoặc không | Có |
| Gợi ý lược đồ | Có hoặc không | Có |
| Cảnh báo kết quả bất thường | Không dùng, kết quả chỉ là số 0, chuỗi tiếng Việt không có trong cột, phép chia số nguyên | Kết quả chỉ là số 0 và chuỗi tiếng Việt không có trong cột |
| Chẩn đoán nguyên nhân | Có hoặc không | Có |
| Số dòng kết quả gửi kèm phản hồi | Từ 0 đến 5 dòng | 0 dòng |
| Số lượt sửa tối đa | Từ 0 đến 4 lượt | 2 lượt |

Khi hai cấu hình chỉ khác thời điểm dừng và gửi cùng thông điệp trước thời điểm đó, nhóm dùng nhật ký của cấu hình cho phép tiếp tục để tính kết quả cho cấu hình dừng sớm hơn. Chẳng hạn, ở câu có kết quả rỗng ngay lần đầu, cấu hình chỉ sửa khi lỗi sẽ dừng, còn cấu hình sửa cả kết quả rỗng sẽ gọi mô hình tiếp. Lượt chạy rộng nhất ở Điều kiện A yêu cầu xem lại mọi truy vấn, gửi tối đa 5 dòng kết quả và cho phép 4 lượt sửa. Nhóm kiểm tra cách truy lại kết quả bằng kiểm thử đơn vị. Nếu thay đổi nội dung phản hồi, nhóm chạy riêng cấu hình mới.

Ở biểu đồ bên trái Hình 5.2, yêu cầu xem lại mọi truy vấn làm số lần gọi tăng gấp đôi mà EX không tăng. Bảng A.4 ghi kết quả của từng cấu hình trong phép so sánh này.

**Bảng A.4.** EX theo thời điểm gửi phản hồi và gợi ý giá trị (tập kiểm định, Điều kiện A)

| Khi nào gửi phản hồi | Gợi ý giá trị | Qwen EX (%) | Gemma EX (%) | Lần gọi mỗi câu |
|:---|:---:|:---:|:---:|:---:|
| Không sửa (lần sinh đầu) | — | 58,44 | 53,90 | 1,00 |
| Khi lỗi hoặc quá hạn | — | 60,44 | 55,54 | 1,04–1,10 |
| Thêm khi rỗng hoặc toàn NULL | Không | 60,62 | 56,99 | 1,19–1,21 |
| Thêm khi rỗng hoặc toàn NULL | Có | **60,98** | **57,89** | 1,19–1,20 |
| Mọi truy vấn | Có | 59,17 | 57,53 | 2,22–2,42 |

*Cột cuối ghi khoảng giữa hai mô hình. Dòng không dùng gợi ý giá trị thuộc một lượt chạy riêng, có lần sinh đầu đạt 58,62% ở Qwen và 54,08% ở Gemma.*

Nhóm đánh giá gợi ý lược đồ trong một lượt chạy đối chứng riêng, tương ứng với cột cuối ở biểu đồ bên trái Hình 5.2. Khi thêm gợi ý, EX của Qwen tăng từ 60,80% lên 62,43% ($p=0{,}004$). Với Gemma, EX lần lượt là 57,89% và 57,71% ($p=1{,}000$).

Với đầu vào D, nhóm so sánh PHTT cơ bản với ba biến thể có cảnh báo, có chẩn đoán hoặc có cả hai (Bảng A.5). Mục 5.3.1 ghi số truy vấn được gắn cờ theo từng quy tắc.

**Bảng A.5.** EX theo cảnh báo và chẩn đoán (tập kiểm định, đầu vào D)

| Cấu hình | Qwen EX (%) | Gemma EX (%) | Lần gọi mỗi câu |
|:---|:---:|:---:|:---:|
| PHTT cơ bản | 61,89 | 57,53 | 1,19–1,20 |
| Thêm chẩn đoán | 61,71 | 57,35 | 1,19 |
| Thêm cảnh báo | 63,52 | **60,25** | 1,24–1,28 |
| Thêm cả hai (PHTT đầy đủ) | **64,07** | 60,07 | 1,25–1,29 |

*Mỗi cấu hình là một lượt chạy riêng. Lần sinh đầu của các lượt đạt 57,53–58,26% ở Qwen và 52,99–53,36% ở Gemma.*

Khi đối chiếu các câu vẫn sai sau khi sửa, nhóm phát hiện 9 truy vấn chuẩn dùng giá trị lọc không khớp với dữ liệu. Các câu này được loại theo tiêu chí ở mục 3.2.

### A.6. Khảo sát few-shot trên tập kiểm định

**Bảng A.6.** EX theo cách chọn ví dụ few-shot (tập kiểm định, Điều kiện A)

| Cách chọn ví dụ | Qwen EX (%) | Gemma EX (%) |
|:---|:---:|:---:|
| Không dùng ví dụ (zero-shot) | **58,80** | 54,08 |
| 3 ví dụ ngẫu nhiên | 57,71 | 51,91 |
| 3 ví dụ gần nhất theo TF-IDF | 54,08 | 53,18 |
| 5 ví dụ gần nhất theo TF-IDF | 54,45 | **54,26** |

Ở Qwen, EX giảm ở cả ba cách chọn ví dụ trong Bảng A.6. Ở Gemma, cách chọn năm ví dụ gần nhất theo TF-IDF chỉ thêm một câu đúng so với zero-shot ($p=1{,}000$).

Đợt khảo sát ban đầu dùng EX trung bình của Qwen và Gemma trên hai tập kiểm định ViBIRD và ViSpider làm tiêu chí chọn ví dụ. Ba ví dụ ngẫu nhiên cho EX trung bình 66,12%. Hai cấu hình dùng ba và năm ví dụ gần nhất lần lượt đạt 65,62% và 65,48%. Nhóm dùng ba ví dụ ngẫu nhiên cho tập kiểm tra.

## PHỤ LỤC B. CẤU HÌNH 12 MÔ HÌNH ỨNG VIÊN

Nhóm cố định phiên bản trọng số của 12 mô hình và chạy bằng vLLM 0.34.0 (BF16) trên một GPU NVIDIA L4 24 GB. Các lượt chạy dùng giải mã tham lam, tối đa 1.024 token. Nhóm tắt chế độ suy nghĩ ở những mô hình có hỗ trợ. Bảng B.1 ghi phiên bản trọng số và cấu hình cần thiết để chạy từng mô hình trên L4.

**Bảng B.1.** Phiên bản và cấu hình phục vụ của 12 mô hình ứng viên

| Mô hình | Hugging Face ID | Tham số (tỉ) | Revision | Ngữ cảnh (token) | Điều chỉnh khi phục vụ |
|:---|:---|:---:|:---|:---:|:---|
| Qwen2.5-Coder-7B-Instruct | Qwen/Qwen2.5-Coder-7B-Instruct | 7,6 | c03e6d3582 | 16.384 | Không |
| Gemma 4 E4B-it | google/gemma-4-E4B-it | 8,0 | 4ecc2ba63b | 8.192 | Chỉ nạp phần ngôn ngữ, cố định 3 GiB bộ nhớ KV cache |
| Qwen3.5-9B | Qwen/Qwen3.5-9B | 9,7 | c202236235 | 16.384 | Chỉ nạp phần ngôn ngữ, tối đa 64 chuỗi đồng thời |
| Qwen3-8B | Qwen/Qwen3-8B | 8,2 | b968826d9c | 16.384 | Không |
| Seed-Coder-8B-Instruct | ByteDance-Seed/Seed-Coder-8B-Instruct | 8,2 | 1c5af72afa | 16.384 | Không |
| Gemma 2 9B-it | google/gemma-2-9b-it | 9,2 | 11c9b309ab | 3.072 | Ghép tin nhắn hệ thống vào tin nhắn người dùng, dùng 97% bộ nhớ GPU |
| Ministral 3 8B Instruct | mistralai/Ministral-3-8B-Instruct-2512-BF16 | 8,9 | f6fae97957 | 16.384 | Chỉ nạp phần ngôn ngữ |
| Granite 4.2 8B | ibm-granite/granite-4.2-8b | 8,8 | a704214412 | 16.384 | Dùng 95% bộ nhớ GPU |
| Nemotron Nano 9B v2 | nvidia/NVIDIA-Nemotron-Nano-9B-v2 | 8,9 | 6533e8de2c | 16.384 | Tắt suy nghĩ bằng thẻ `/no_think` ở cuối tin nhắn hệ thống, cho phép mã kiến trúc tùy biến |
| EXAONE 3.5 7.8B | LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct | 7,8 | 553ea250b9 | 16.384 | Cho phép mã kiến trúc tùy biến |
| Olmo 3 7B Instruct | allenai/Olmo-3-7B-Instruct | 7,3 | 6e5971d9eb | 16.384 | Không |
| Phi-4-mini-instruct | microsoft/Phi-4-mini-instruct | 3,8 | cfbefacb99 | 16.384 | Không |

*Revision là 10 ký tự đầu của mã phiên bản trên Hugging Face. Olmo 3 7B được dùng thay Llama 3.1 8B vì kho trọng số của Llama bị giới hạn truy cập.*

## PHỤ LỤC C. KẾT QUẢ CHI TIẾT TRÊN TẬP KIỂM TRA

Các lượt chạy ở Điều kiện A dùng prompt chưa có mô tả cột. Các lượt chạy theo đầu vào D ở mục C.2 bổ sung số liệu cho các mục 5.3.3 và 5.6.1. Hai nhóm kết quả được chấm theo cùng giới hạn thời gian ở mục 5.1.5.

### C.1. Kết quả ở Điều kiện A

Các số liệu ở mục C.1 chỉ được so sánh trong Điều kiện A để giữ nhất quán về prompt.

Cả hai mô hình có EX cao hơn khi câu hỏi và kiến thức ngoài dùng tiếng Anh gốc. Với zero-shot, chênh lệch giữa hai ngôn ngữ là 5,22 điểm phần trăm ở Qwen và 3,13 điểm ở Gemma. Với PHTT cơ bản, chênh lệch lần lượt là 5,74 và 2,87 điểm.

**Bảng C.1.** EX (%) với câu hỏi tiếng Việt và tiếng Anh (tập kiểm tra, Điều kiện A)

| Cấu hình | Qwen: tiếng Việt | Qwen: tiếng Anh | Gemma: tiếng Việt | Gemma: tiếng Anh |
|:---|:---:|:---:|:---:|:---:|
| Zero-shot | 47,59 | 52,80 | 51,43 | 54,56 |
| PHTT cơ bản | 51,63 | 57,37 | 56,65 | 59,52 |

Năm mức ở Bảng C.2 dùng câu hỏi tiếng Việt. L2 và L4 cùng điều kiện kích hoạt vòng sửa. L2 chỉ gửi lời nhắc tự xem lại, còn L4 dùng PHTT cơ bản. Khi thêm thông tin chạy thử ở L4, EX tăng 3,13 điểm phần trăm ở Qwen và 3,32 điểm ở Gemma so với L2. Chỉ ở L1, tức tự xem lại mọi câu, mô hình mới làm sai một số câu vốn đúng, gồm 34 câu ở Qwen và 24 câu ở Gemma.

**Bảng C.2.** EX (%) theo mức thông tin phản hồi (tập kiểm tra, Điều kiện A)

| Mức | Thông tin gửi cho mô hình | Qwen | Gemma |
|:---:|:---|:---:|:---:|
| L0 | Không có lượt sửa (zero-shot) | 47,59 | 51,43 |
| L1 | Lời nhắc tự xem lại cho mọi câu | 46,61 | 53,52 |
| L2 | Lời nhắc tự xem lại cho câu lỗi, rỗng hoặc toàn NULL | 48,50 | 53,32 |
| L3 | Chỉ báo câu có vấn đề, không nêu chi tiết | 49,15 | 54,69 |
| L4 | PHTT cơ bản | 51,63 | 56,65 |

### C.2. Chi tiết của phản hồi thực thi và lỗi im lặng

Bảng C.3 trình bày số câu sửa đúng và tổng số câu sai kích hoạt PHTT ở từng trạng thái. Hình 5.3 dùng các số liệu này để tính tỷ lệ sửa đúng.

**Bảng C.3.** Số câu sửa đúng trên số câu sai kích hoạt PHTT theo trạng thái ban đầu (tập kiểm tra, đầu vào D)

| Trạng thái ban đầu | Qwen | Gemma |
|:---|---:|---:|
| SQLite báo lỗi | 43/180 | 29/82 |
| Quá hạn | 0/1 | 0/7 |
| Kết quả rỗng | 24/128 | 42/126 |
| Kết quả toàn `NULL` | 9/35 | 15/29 |
| Có dữ liệu nhưng bị cảnh báo | 16/74 | 26/63 |
| **Tổng** | **92/418 (22,0%)** | **112/307 (36,5%)** |

*Trạng thái được ghi nhận trong vòng sửa với giới hạn 30 giây. Khi chấm điểm với giới hạn 300 giây, 6 trong 7 truy vấn ban đầu quá hạn của Gemma chạy xong.*

Hình C.1 theo dõi từng câu hỏi khi cả mô hình gốc lẫn mô hình sau SFT đều dùng PHTT. Hàng ghi nhóm kết quả ở mô hình gốc, cột ghi nhóm sau SFT. Ô nằm trên đường chéo là những câu không đổi nhóm. Màu đậm hơn tương ứng với nhiều câu hơn.

![Hình C.1. Số câu chuyển giữa các nhóm kết quả sau SFT trên tập kiểm tra](../hinh/phu-luc-c-chuyen-nhom-sft.png)

*Hình C.1. Số câu chuyển giữa các nhóm kết quả sau SFT trên tập kiểm tra*

Trong các nhóm đổi trạng thái, nhóm đông nhất là lỗi im lặng ở mô hình gốc chuyển sang đúng ngay sau SFT, với 112 câu của Qwen và 68 câu của Gemma. Ở chiều ngược lại, 71 câu Qwen và 44 câu Gemma vốn đúng ngay trở thành lỗi im lặng. Các thay đổi theo hai chiều khiến tỷ lệ lỗi im lặng gần như giữ nguyên (mục 5.6.1).

Bảng C.4 phân loại các câu còn sai sau khi dùng PHTT trên mô hình gốc. Trong các lượt chạy này, mọi truy vấn sai không kích hoạt vòng sửa đều chạy được và trả về dữ liệu. Vì vậy, hai dòng đầu của cột “không kích hoạt” có giá trị 0.

**Bảng C.4.** Câu còn sai sau PHTT theo kết quả thực thi (tập kiểm tra, mô hình gốc)

| Kết quả so với đáp án | Qwen: không kích hoạt | Qwen: kích hoạt, sửa trượt | Gemma: không kích hoạt | Gemma: kích hoạt, sửa trượt |
|:---|:---:|:---:|:---:|:---:|
| Không chạy được | 0 | 26 | 0 | 10 |
| Rỗng | 0 | 75 | 0 | 39 |
| Sai số cột | 87 | 26 | 73 | 22 |
| Đúng số cột, sai số dòng | 120 | 47 | 126 | 38 |
| Cùng kích thước, sai giá trị | 199 | 152 | 196 | 86 |
| **Tổng** | **406** | **326** | **395** | **195** |

## PHỤ LỤC D. TÊN CÁC TẬP DỮ LIỆU VÀ CÁC CÂU BỊ LOẠI

Nhóm chia phần train của ViBIRD thành tập huấn luyện và tập kiểm định. Toàn bộ phần dev của ViBIRD được dùng làm tập kiểm tra của đề tài.

**Bảng D.1.** Tên các tập dữ liệu

| Tên trong báo cáo | Lấy từ ViBIRD | Số câu | Số cơ sở dữ liệu |
|:---|:---|:---:|:---:|
| Tập huấn luyện | train | 8.270 | 62 |
| Tập kiểm định | train | 551 | 7 |
| Tập kiểm tra | dev | 1.534 | 11 |

Nhóm chọn cách chia trên phần train gốc rồi loại 607 câu khỏi hai tập (mục 3.3). Khi chuẩn bị dữ liệu cho SFT, nhóm loại thêm 108 câu khỏi tập huấn luyện và giữ lại 8.162 mẫu. Tập kiểm tra giữ nguyên số câu. Bảng D.2 ghi lý do loại ở từng bước.

**Bảng D.2.** Các câu bị loại khỏi phần train của ViBIRD

| Bước | Lý do | Số câu |
|:---|:---|:---:|
| Làm sạch dữ liệu (mục 3.2) | Truy vấn chuẩn báo lỗi khi chạy | 350 |
|  | Truy vấn chuẩn chạy quá 30 giây hoặc thời gian chạy không ổn định | 129 |
|  | Giá trị lọc không khớp với dữ liệu | 103 |
|  | Truy vấn chuẩn đọc bảng rỗng | 25 |
|  | Tổng | 607 |
| Đóng gói SFT (mục 3.4) | Câu hỏi và truy vấn chuẩn không khớp | 66 |
|  | Giá trị lọc thiếu căn cứ trong câu hỏi hoặc kiến thức ngoài | 18 |
|  | Kiến thức ngoài không hợp lệ | 12 |
|  | Trùng hoặc xung đột đầu vào | 10 |
|  | Không xác nhận lại được kết quả khi chạy lại | 2 |
|  | Tổng | 108 |
