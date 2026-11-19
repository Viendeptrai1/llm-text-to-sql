# Chương 3. Phương pháp

Chương này mô tả hệ thống thực nghiệm và các phương pháp được đánh giá. Phương pháp chính của đề tài là **phản hồi thực thi lúc suy luận** (mục 3.4): mô hình sinh câu SQL, hệ thống chạy câu SQL đó trên database, và khi kết quả cho thấy câu SQL có vấn đề thì gửi lại cho mô hình một thông điệp mô tả điều đã xảy ra, kèm các gợi ý lấy từ database, để mô hình sửa. Các phương pháp đối chứng (mục 3.5) và phần fine-tune (mục 3.6) dùng chung hạ tầng ở các mục 3.1–3.3; các đối chứng dùng chung cả vòng lặp ở mục 3.4.

## 3.1. Tổng quan hệ thống

Mỗi lần chạy thực nghiệm đi qua cùng một quy trình (Hình 3.1):

1. Đọc các câu hỏi của tập cần chạy, kèm đường dẫn tới file database tương ứng.
2. Với mỗi câu hỏi, gọi một **phương pháp** (zero-shot, phản hồi thực thi, ...). Phương pháp gửi prompt tới mô hình ngôn ngữ, có thể chạy SQL trên database, và trả về câu SQL cuối cùng kèm nhật ký chi tiết.
3. Ghi kết quả từng câu vào file dự đoán ngay khi có.
4. Chấm EX: chạy câu SQL dự đoán và SQL chuẩn trên database, so sánh hai tập kết quả.

```mermaid
flowchart LR
    D[(Câu hỏi<br/>ViSpider / ViBIRD)] --> M
    DB[(Database<br/>SQLite)] --> M
    subgraph M[Phương pháp]
        P[Tạo prompt] --> L[Mô hình ngôn ngữ<br/>vLLM]
        L --> X[Tách SQL]
        X -. phản hồi thực thi .-> E1[Chạy SQL]
        E1 -. thông điệp phản hồi .-> L
    end
    M --> F[predictions.jsonl<br/>SQL + nhật ký]
    F --> C[Chấm EX]
    G[(SQL chuẩn)] --> C
    DB --> C
    C --> R[metrics.json<br/>results.jsonl]
```

**Hình 3.1.** Luồng một lần chạy thực nghiệm. Nét đứt là phần chỉ có ở phương pháp phản hồi thực thi.

Hệ thống được thiết kế theo bốn nguyên tắc:

- **Một hàm chạy SQL duy nhất.** Mọi câu SQL, dù để chấm điểm hay để tạo phản hồi, đều đi qua cùng một hàm (mục 3.2). Nhờ vậy, điều mô hình "thấy" khi nhận phản hồi đúng là điều bộ chấm sẽ thấy.
- **Phương pháp không bao giờ đọc SQL chuẩn.** SQL chuẩn và kết quả của nó chỉ được dùng ở bước chấm. Phản hồi chỉ được tạo từ database và từ chính câu SQL của mô hình. Đây là điều kiện để phương pháp dùng được trong thực tế, nơi không có đáp án.
- **Ghi lại mọi thứ ở mức thô.** Mỗi lần gọi mô hình (prompt, câu trả lời nguyên văn, số token, thời gian) và mỗi lần thử SQL (câu SQL, kết quả chạy, phản hồi đã gửi) đều được lưu. Mọi chỉ số, kể cả các cấu hình suy ra ở mục 4.4, được tính lại từ nhật ký mà không cần gọi lại mô hình.
- **Chạy tiếp được khi bị ngắt.** Chạy lại cùng lệnh sẽ bỏ qua các câu đã có dự đoán. Câu nào lỗi giữa chừng (ví dụ mất kết nối) thì không có dự đoán và vẫn bị tính là sai khi chấm, nên một lần chạy dở dang không thể cho kết quả cao hơn thực tế.

Mô hình được phục vụ bằng vLLM qua giao diện tương thích OpenAI. Chương trình gửi nhiều câu hỏi song song (64 câu trong các thí nghiệm), và vLLM gom các yêu cầu này thành batch trên GPU. Cấu hình của từng mô hình (trọng số, phiên bản, độ dài ngữ cảnh, tham số sinh) nằm trong một file cấu hình dùng chung cho cả phía phục vụ và phía gọi mô hình. Nhờ vậy, hai phía không thể lệch nhau.

<!-- Nguồn: src/vitext2sql/run.py (main), methods/__init__.py (METHODS), configs/models.yaml; CLAUDE.md mục "Architecture". -->

## 3.2. Thực thi SQL an toàn

Câu SQL do mô hình viết là đầu vào không đáng tin: có thể sai cú pháp, chạy rất lâu, hoặc về nguyên tắc có thể ghi vào database. Hàm chạy SQL xử lý các trường hợp này như sau:

- **Chỉ đọc.** Database được mở ở chế độ chỉ đọc của SQLite, nên mọi lệnh ghi (INSERT, UPDATE, DROP, ...) đều bị từ chối.
- **Giới hạn thời gian theo đồng hồ thực.** SQLite gọi lại một hàm kiểm tra sau mỗi 10.000 lệnh máy ảo. Khi quá hạn (30 giây khi chấm và khi phản hồi), hàm này yêu cầu dừng câu SQL ngay. Cách này dừng được cả các câu SQL bị kẹt trong vòng lặp tính toán, ví dụ phép nối chéo giữa hai bảng lớn.
- **Không ném lỗi.** Mọi lỗi SQL được trả về dưới dạng kết quả gồm:
  - chạy được hay không;
  - các dòng và tên cột;
  - thông báo lỗi nguyên văn của SQLite;
  - có quá thời gian không;
  - thời gian chạy.

  Phần chấm điểm và phần tạo phản hồi đều đọc từ cấu trúc này.
- **Một câu lệnh.** Chỉ câu lệnh đầu tiên được chạy (mục 3.3).
- **Chịu được dữ liệu bẩn.** Một số database của Spider chứa byte không phải UTF-8. Các byte này được thay bằng ký tự thay thế thay vì làm hỏng cả câu truy vấn.

Khi kết quả chỉ để cho mô hình xem (không phải để chấm), hàm có thể giới hạn số dòng được đọc, để một câu SQL trả về hàng triệu dòng không làm đầy bộ nhớ.

**Chấm EX.** Câu SQL dự đoán được tính là đúng khi chạy được và trả về cùng **tập** dòng với SQL chuẩn (mục 2.5): không xét thứ tự dòng, không xét dòng trùng, nhưng thứ tự cột có ý nghĩa. Kết quả của SQL chuẩn được lưu đệm, nên mỗi câu SQL chuẩn chỉ chạy một lần dù được so với nhiều dự đoán.

<!-- Nguồn: src/vitext2sql/executor.py (execute), evaluation.py (results_match, score). -->

## 3.3. Baseline zero-shot

Baseline zero-shot gọi mô hình một lần với prompt gồm hai tin nhắn.

**Tin nhắn hệ thống** (giữ nguyên tiếng Anh, giống nhau cho mọi mô hình và mọi tập):

> You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. The question may be in Vietnamese; table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a \`\`\`sql code block.

Lời dặn này nói rõ hai điều quan trọng với dữ liệu tiếng Việt:

- câu hỏi có thể là tiếng Việt;
- tên bảng, tên cột và giá trị phải dùng đúng như trong schema, không dịch.

**Tin nhắn người dùng** gồm, theo thứ tự:

1. **Schema:** các câu `CREATE TABLE` gốc của database, lấy trực tiếp từ SQLite, giữ nguyên khóa chính, khóa ngoại và chú thích nếu có. Không kèm dòng dữ liệu mẫu.
2. **Kiến thức ngoài** (chỉ ViBIRD): `External knowledge: ...`, bằng tiếng Việt khi chạy câu hỏi tiếng Việt.
3. **Câu hỏi:** `Question: ...`.

**Tách SQL từ câu trả lời.** Mô hình thường trả lời trong một khối mã, đôi khi kèm giải thích. Câu SQL được tách theo các bước:

1. Nếu có khối mã (\`\`\`sql, \`\`\`sqlite hoặc \`\`\` không nhãn), lấy khối **cuối cùng**, vì mô hình hay viết lại câu đã sửa ở cuối.
2. Nếu không có khối mã, lấy phần văn bản từ từ khóa `SELECT` hoặc `WITH` đầu tiên.
3. Chỉ giữ câu lệnh đầu tiên (SQLite chạy một câu lệnh mỗi lần), và gộp khoảng trắng.

Nếu không tìm được gì giống SQL, dự đoán là chuỗi rỗng và bị tính là sai.

<!-- Nguồn: src/vitext2sql/prompts.py (SYSTEM, question_block, extract_sql), schema.py (schema_text).
Lỗi nhãn ```sqlite được phát hiện khi chọn mô hình: mục 4.3.2. -->

## 3.4. Phản hồi thực thi lúc suy luận

**Ý tưởng.** Mô hình sinh câu SQL như zero-shot. Hệ thống chạy câu SQL đó và xem điều gì xảy ra. Nếu kết quả cho thấy câu SQL có vấn đề, hệ thống gửi tiếp vào cùng cuộc hội thoại một thông điệp mô tả kết quả, kèm các gợi ý lấy từ database, và yêu cầu mô hình sửa. Quá trình lặp lại tối đa một số vòng.

Hai đặc điểm phân biệt phương pháp này với việc chỉ gửi lại thông báo lỗi của SQLite:

- **Phản hồi cả khi câu SQL chạy được nhưng trả về rỗng.** Trên database thực tế, kết quả rỗng thường do giá trị lọc không khớp với giá trị được lưu.
- **Kèm gợi ý giá trị và gợi ý schema.** Các gợi ý được tính từ database để chỉ ra chỗ sai, thay vì chỉ báo là có sai.

Toàn bộ phần tạo phản hồi là tất định, không dùng mô hình, và không đọc SQL chuẩn.

### 3.4.1. Phân loại kết quả thực thi

Mỗi lần chạy một câu SQL được xếp vào một trong năm trạng thái (Bảng 3.1).

**Bảng 3.1.** Trạng thái của một lần chạy SQL.

| Trạng thái | Điều kiện |
|---|---|
| `error` | SQLite báo lỗi (sai cú pháp, sai tên bảng hoặc cột, ...), hoặc câu trả lời không chứa SQL |
| `timeout` | Chạy quá thời gian cho phép |
| `empty` | Chạy được nhưng trả về 0 dòng |
| `null` | Chạy được nhưng mọi ô đều là NULL |
| `ok` | Chạy được và có dữ liệu |

`ok` không có nghĩa là đúng: câu SQL có thể chạy ra kết quả trông hợp lý mà vẫn trả lời sai câu hỏi. Ngược lại, `empty` không chắc là sai, vì có những câu hỏi mà đáp án đúng là rỗng (ví dụ hỏi về một đối tượng không có trong database). Phản hồi cho `empty` vì vậy phải cho phép mô hình giữ nguyên câu SQL.

### 3.4.2. Các trục thiết kế

Phương pháp có năm trục thiết kế, mỗi trục bật tắt hoặc chỉnh được độc lập. Mỗi trục là một chiều của thí nghiệm loại bỏ thành phần ở mục 4.4.

**Bảng 3.2.** Các trục thiết kế của phản hồi thực thi.

| Trục | Các giá trị | Cấu hình chọn (mục 4.4) |
|---|---|---|
| Điều kiện kích hoạt | `error`, `empty`, `always` | `empty` |
| Gợi ý giá trị | bật / tắt | bật |
| Gợi ý schema | bật / tắt | bật |
| Số dòng kết quả cho mô hình xem | 0, 1, 2, ... | 0 |
| Số vòng sửa tối đa | 0, 1, 2, ... | 2 |

#### Điều kiện kích hoạt

Ba mức lồng nhau, mức sau bao gồm mức trước:

- **`error`**: chỉ phản hồi khi trạng thái là `error` hoặc `timeout`;
- **`empty`**: thêm `empty` và `null`;
- **`always`**: phản hồi cả khi trạng thái là `ok`. Mô hình được xem vài dòng đầu của kết quả và được hỏi kết quả đó có trả lời đúng câu hỏi không. Mức này cần số dòng kết quả lớn hơn 0.

Tính lồng nhau này là cơ sở để suy ra kết quả của mức thấp từ một lần chạy ở mức cao (mục 3.4.4).

#### Gợi ý giá trị

Khi kết quả là `empty` hoặc `null`, nguyên nhân thường gặp là một chuỗi trong điều kiện lọc không khớp với giá trị lưu trong database: `'narrator'` so với `'Narrator'`, `'San Bruno'` so với `'SAN BRUNO'`, `'Female'` so với `'F'`. Gợi ý giá trị được tạo như sau:

1. **Tìm các phép so sánh.** Tìm trong câu SQL của mô hình các phép so sánh dạng `cột = 'chuỗi'` (cùng với `!=`, `<>`, `LIKE`, và phần tử đầu của `IN (...)`), tối đa 5 chuỗi mỗi câu. Bỏ qua các chuỗi chứa ký tự đại diện của `LIKE`.
2. **Xác định cột thuộc bảng nào.** Đọc các bảng sau `FROM` và `JOIN`, giải bí danh (ví dụ `T2` → `Credit`). Nếu cột không có tiền tố, xét mọi bảng trong câu SQL có cột đó.
3. **Kiểm tra chuỗi có trong cột không.** Nếu có ở bất kỳ cột ứng viên nào, không gợi ý gì: chuỗi đúng, nguyên nhân rỗng nằm ở chỗ khác.
4. **Nếu không, tìm giá trị gần giống, dừng ở bước đầu tiên tìm được:**
   1. giống nhau nếu bỏ qua hoa thường và khoảng trắng hai đầu;
   2. giá trị chứa chuỗi đó (`'Little Mermaid'` → `'The Little Mermaid'`);
   3. gần giống về ký tự (sai chính tả, viết tắt), so với tối đa 1.000 giá trị văn bản của cột theo tỉ lệ giống nhau của chuỗi, ngưỡng 0,6;
   4. nếu không có gì gần giống, đưa tối đa 5 giá trị mẫu của cột, để mô hình thấy giá trị được lưu theo dạng nào;
   5. nếu bảng không có dòng nào, báo thẳng là bảng rỗng, để mô hình hiểu kết quả rỗng là hợp lý.

Mỗi truy vấn tìm kiếm bị giới hạn 5 giây. Gợi ý là thông tin bổ sung "cố gắng hết sức": nếu không tìm được hoặc quá thời gian thì thông điệp đơn giản là không có gợi ý.

Việc tìm phép so sánh dùng biểu thức chính quy, không dùng bộ phân tích SQL đầy đủ. Một số dạng không được nhận ra, ví dụ chuỗi đứng bên trái phép so sánh, hoặc phần tử thứ hai trở đi trong `IN (...)`. Với các dạng đó sẽ không có gợi ý, nhưng cũng không gây lỗi.

#### Gợi ý schema

Khi câu SQL lỗi vì một tên không có trong schema, thông báo của SQLite chỉ nói tên đó không tồn tại (`no such column: T1.episode`). Gợi ý schema bổ sung thông tin lấy từ schema của database (Bảng 3.3).

**Bảng 3.3.** Các trường hợp của gợi ý schema.

| Lỗi | Gợi ý |
|---|---|
| `no such column: T.x`, bảng ứng với `T` không có cột `x` | bảng đó không có cột `x`; các bảng có cột `x`; danh sách cột của bảng đó (tối đa 30) |
| `no such column: x` (không có tiền tố), có bảng chứa `x` | các bảng có cột `x`; nhắc JOIN bảng đó và ghi tiền tố |
| Không bảng nào có cột `x` | tối đa 3 tên cột gần giống nhất, kèm bảng chứa chúng |
| `no such table: t` | các tên bảng gần giống |
| `ambiguous column name: x` | các bảng trong câu SQL cùng có cột `x`; nhắc ghi tiền tố |

#### Số dòng kết quả và số vòng sửa

- **Số dòng kết quả** chỉ có tác dụng khi trạng thái là `ok`, tức là chỉ với mức kích hoạt `always`. Khi đó, thông điệp kèm tên cột và vài dòng đầu của kết quả. Thông điệp cho các trạng thái thất bại cố ý không phụ thuộc tham số này (mục 3.4.4).
- **Số vòng sửa** là số lần tối đa được gọi thêm mô hình. 0 vòng cho kết quả giống hệt zero-shot.

#### Thông điệp phản hồi

Thông điệp gửi lại cho mô hình được ghép từ các phần sau, theo thứ tự:

1. **Điều đã xảy ra:** thông báo lỗi nguyên văn, hoặc "quá N giây", hoặc "chạy được nhưng trả về 0 dòng" / "chỉ toàn NULL".
2. **Vài dòng kết quả:** chỉ với `ok` và khi số dòng lớn hơn 0.
3. **Gợi ý schema:** nếu có.
4. **Gợi ý giá trị:** nếu có.
5. **Yêu cầu.** Nội dung tùy trạng thái:
   - với lỗi: sửa câu SQL;
   - với kết quả rỗng: kiểm tra giá trị lọc và phép nối, nhưng **nếu chắc chắn kết quả rỗng là đáp án đúng thì trả lại nguyên câu cũ**;
   - với `always`: kiểm tra kết quả có đúng cột, đúng thứ tự, đúng dòng không.

Hai ví dụ thật lấy từ tập `tune` với Qwen2.5-Coder-7B (Hình 3.2). Trong cả hai trường hợp, câu SQL sau một vòng sửa là đúng.

> **Ví dụ 1: gợi ý giá trị** (`bird-train-01354`). Câu hỏi: *Nơi sinh của diễn viên có số nm0007064 chưa được ghi nhận cho vai trò "Narrator" là ở đâu?*
>
> SQL ban đầu: `... WHERE T1.person_id = 'nm0007064' AND T2.role = 'narrator' AND T2.credited = 'false'` → 0 dòng.
>
> Phản hồi:
> ~~~
> I executed your query on the database. It ran but returned 0 rows.
>
> Literals in your query that do not match the stored values:
> - Credit.role has no value 'narrator'. Stored values include: 'Narrator'.
>
> Check the filter values and the joins, and fix the query so that it answers the
> question. If you are sure this result is the correct answer, return the same query
> unchanged. Return only the SQL query inside a ```sql code block.
> ~~~
> SQL sau khi sửa: `... AND T2.role = 'Narrator' AND T2.credited = 'false'`.

> **Ví dụ 2: gợi ý schema** (`bird-train-01289`). Câu hỏi: *Ai là stunt coordinator trong tập số 3?*
>
> SQL ban đầu: `SELECT T2.name FROM Credit AS T1 INNER JOIN Person AS T2 ON T1.person_id = T2.person_id WHERE T1.episode = 3 AND T1.role = 'stunt coordinator'` → lỗi.
>
> Phản hồi:
> ~~~
> I executed your query on the database and it failed:
> OperationalError: no such column: T1.episode
>
> About the names in the error, from the database schema:
> - Table Credit (alias T1) has no column episode. Tables that have it: Episode.
> - Columns of Credit: episode_id, person_id, category, role, credited.
>
> Fix the query so that it answers the question. Return only the SQL query inside a
> ```sql code block.
> ~~~
> SQL sau khi sửa: `... WHERE T1.episode_id IN (SELECT episode_id FROM Episode WHERE episode = 3) AND T1.role = 'stunt coordinator'`.

**Hình 3.2.** Hai ví dụ phản hồi thực thi trên tập `tune` (Qwen2.5-Coder-7B, câu hỏi tiếng Việt).

<!-- Nguồn: src/vitext2sql/feedback.py (diagnose, value_hints, _similar_values, schema_hints, build_feedback);
ví dụ: outputs/vibird-train.tune-vi/qwen2.5-coder-7b/exec_feedback-empty-hints-schema-rows0-r2/predictions.jsonl (trường trace). -->

### 3.4.3. Vòng lặp sửa

Thuật toán 3.1 mô tả vòng lặp sửa cho một câu hỏi.

```
Thuật toán 3.1. Phản hồi thực thi cho một câu hỏi
Đầu vào: câu hỏi q, database D, mô hình M, cấu hình (kích hoạt, gợi ý, số dòng, R vòng)
 1  H ← prompt zero-shot của q                 // lịch sử hội thoại
 2  s ← tách SQL từ M(H);  T ← []              // T: danh sách các lần thử
 3  for r = 0, 1, ..., R:
 4      kq ← chạy s trên D;  tt ← trạng thái(kq);  thêm (s, tt) vào T
 5      if không kích hoạt(tt):  dừng ("accepted")
 6      if r = R:  dừng ("max_rounds")
 7      p ← thông điệp phản hồi(kq, gợi ý giá trị nếu tt ∈ {empty, null},
                                     gợi ý schema nếu tt = error)
 8      H ← H + [câu trả lời của M, p]
 9      s' ← tách SQL từ M(H)
10      if s' = s:  dừng ("unchanged")         // mô hình xác nhận câu cũ
11      if s' ∈ T:  dừng ("repeated")          // mô hình quay lại câu đã thử
12      s ← s'
13  nộp lần thử được chọn theo quy tắc dưới đây
```

Có bốn lý do dừng:

- **`accepted`:** kết quả không thuộc điều kiện kích hoạt.
- **`max_rounds`:** hết số vòng.
- **`unchanged`:** mô hình trả lại đúng câu cũ. Đây cũng là cách mô hình xác nhận rằng kết quả rỗng là đúng.
- **`repeated`:** mô hình quay lại một câu đã thử trước đó. Chạy tiếp chỉ lặp lại đúng đoạn hội thoại cũ, vì giải mã tham lam.

**Chọn câu nộp.** Câu được nộp là câu mô hình dừng lại ở đó: câu cuối cùng, hoặc câu cũ mà nó quay về. Có một ngoại lệ: nếu câu đó chạy lỗi mà có lần thử khác chạy được, nộp lần thử chạy được gần nhất. Quy tắc này bảo đảm một lần sửa hỏng không bao giờ làm câu trả lời tệ hơn từ "chạy được" thành "lỗi". Quy tắc chỉ dùng thông tin thực thi, không dùng SQL chuẩn.

**Chi phí.** Mỗi vòng là một lần gọi mô hình thêm, với lịch sử hội thoại dài dần. Câu có kết quả `ok` ở lần thử đầu (đa số câu) không tốn thêm gì. Vì vậy chi phí trung bình chỉ tăng 10–30% với cấu hình đã chọn (mục 4.6.5).

**Nhật ký.** Mỗi câu hỏi lưu toàn bộ danh sách lần thử. Mỗi lần thử gồm:

- câu SQL và trạng thái;
- thông báo lỗi, số dòng, tên cột;
- mã băm của tập kết quả, để so các lần thử với nhau mà không lưu kết quả;
- thời gian chạy;
- các gợi ý và thông điệp đã gửi.

Ngoài ra còn lưu từng lần gọi mô hình (câu trả lời nguyên văn, số token, thời gian, có bị cắt không), lý do dừng và lần thử được nộp.

<!-- Nguồn: src/vitext2sql/methods/__init__.py (exec_feedback), feedback.py (should_trigger, pick_final); docs/phan-hoi-thuc-thi.md mục "Vòng lặp", "Dữ liệu ghi lại". -->

### 3.4.4. Quy trình phát triển trên tập `tune`

Thiết kế ở các mục trên không có ngay từ đầu, mà được xây dựng qua một vòng lặp phát triển (Hình 3.3). Vòng lặp này chỉ dùng tập `tune` lấy từ train (mục 4.1.2); dev và test không được dùng cho tới khi thiết kế được chốt.

```mermaid
flowchart LR
    A[Thiết kế /<br/>sửa phản hồi] --> B[Chạy trên tune<br/>cả hai mô hình]
    B --> C[Chấm từng lần thử,<br/>suy ra các cấu hình]
    C --> D[Đọc câu sửa hỏng<br/>và câu còn sai]
    D --> A
    D --> E[Chốt cấu hình] --> F[Chạy dev/test<br/>một lần]
```

**Hình 3.3.** Vòng lặp phát triển phản hồi thực thi trên tập `tune`.

**Suy ra nhiều cấu hình từ một lần chạy.** Thiết kế có một tính chất giúp vòng lặp này rẻ: thông điệp phản hồi cho các trạng thái thất bại (`error`, `timeout`, `empty`, `null`) không phụ thuộc vào mức kích hoạt hay số dòng kết quả.

Với giải mã tham lam, một cấu hình yếu hơn đi đúng con đường của cấu hình mạnh nhất cho tới lần thử đầu tiên mà nó không kích hoạt, rồi dừng ở đó:

- yếu hơn vì mức kích hoạt thấp hơn: dừng ở lần thử đầu tiên không kích hoạt;
- yếu hơn vì ít vòng hơn: chỉ lấy đoạn đầu của danh sách lần thử.

Do đó, chạy cấu hình mạnh nhất (`always`, nhiều vòng) một lần là đủ để chấm mọi tổ hợp mức kích hoạt × số vòng nhỏ hơn, bằng cách chấm lại từng lần thử đã lưu. Tính chất này được kiểm tra bằng test tự động.

Vì vLLM không hoàn toàn tất định khi gom batch (mục 4.2.5), cấu hình được chọn cuối cùng vẫn được chạy thật lại một lần để xác nhận.

**Các phiên bản thiết kế.** Ba phiên bản lần lượt ra đời qua vòng lặp này. Số liệu cụ thể ở mục 4.4.

- **Phiên bản 1:** ba mức kích hoạt, gợi ý giá trị, số dòng kết quả, số vòng. Vòng thí nghiệm đầu cho ra hai kết quả:
  - chọn mức `empty` có gợi ý giá trị, 2 vòng;
  - phát hiện các câu train có SQL chuẩn lọc theo giá trị lưu ở dạng khác. Các câu này bị loại khỏi `tune` và `fit` (mục 4.1.3).
- **Phiên bản 1.1:** sửa lỗi nhận diện bảng trong câu dạng `FROM a JOIN b` (không có bí danh). Lỗi này làm gợi ý giá trị bỏ sót bảng `b`.
- **Phiên bản 2:** thêm gợi ý schema. Lý do: sau phiên bản 1, lỗi tên cột là nhóm lỗi còn sót nhiều nhất. Phiên bản 1.1 và 2 được chạy trong cùng một phiên máy để so sánh trực tiếp.

Phiên bản 2 với cấu hình ở Bảng 3.2 là phương pháp được báo cáo trên dev/test (mục 4.5).

<!-- Nguồn: docs/phan-hoi-thuc-thi.md mục "Một lần chạy cho nhiều cấu hình", "Vòng 1", "Vòng 2"; src/vitext2sql/analyze.py (derive); tests/test_feedback.py. -->

## 3.5. Các phương pháp đối chứng

### 3.5.1. Thang thông tin: tự xem lại và tín hiệu sai

Phản hồi thực thi khác zero-shot ở hai điểm cùng lúc:

- mô hình được gọi thêm một lần để sửa;
- mô hình được cho biết điều đã xảy ra khi chạy câu SQL.

Nếu chỉ so với zero-shot thì không biết phần tăng đến từ điểm nào. Các nghiên cứu trước cho thấy LLM tự sửa mà không có phản hồi từ bên ngoài thường không cải thiện được, thậm chí còn kém đi [cần trích dẫn]. Vì vậy cần một đối chứng được gọi thêm số lần tương đương nhưng không có thông tin thực thi.

Đề tài xây dựng một **thang thông tin** gồm năm nấc. Mỗi nấc cho mô hình biết nhiều hơn nấc trước một chút về kết quả thực thi (Bảng 3.4). Mọi nấc dùng chung vòng lặp ở Thuật toán 3.1, cùng prompt ban đầu và cùng số vòng sửa tối đa (2). Chỉ khác nhau ở hai điểm:

- **khi nào** mô hình được gọi lại (điều kiện kích hoạt);
- **thông điệp** gửi cho mô hình.

**Bảng 3.4.** Thang thông tin.

| Nấc | Tên | Khi nào gọi lại | Mô hình được biết gì |
|---|---|---|---|
| L0 | Zero-shot | không | |
| L1 | Tự xem lại mọi câu | mọi câu | không gì cả |
| L2 | Tự xem lại câu thất bại | câu lỗi, quá thời gian hoặc rỗng | không gì cả (cùng thông điệp với L1) |
| L3 | Tín hiệu sai | câu lỗi, quá thời gian hoặc rỗng | chỉ biết là kết quả cho thấy câu SQL chưa đúng |
| L4 | Phản hồi thực thi đầy đủ (mục 3.4) | câu lỗi, quá thời gian hoặc rỗng | thông báo lỗi, số dòng, gợi ý giá trị, gợi ý schema |

Thông điệp của L1 và L2 (giữ nguyên tiếng Anh như khi gửi cho mô hình):

> Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a \`\`\`sql code block.

Thông điệp của L3:

> I executed your query on the database, and the outcome suggests that it does not answer the question. Check the query and fix it so that it answers the question. If you are sure it is correct, return the same query unchanged. Return only the SQL query inside a \`\`\`sql code block.

Đọc dọc thang, mỗi bước trả lời một câu hỏi:

- **L0 → L1:** chỉ được làm thêm một lần, không có thông tin gì mới, thì có tốt hơn không?
- **L1 → L2:** chọn đúng những câu cần xem lại, bằng cách chạy SQL, thì có tốt hơn xem lại mọi câu không?
- **L2 → L3:** thêm việc cho mô hình biết là câu của nó có vấn đề thì có giúp không?
- **L3 → L4:** cho biết vấn đề cụ thể là gì (thông báo lỗi, gợi ý giá trị, gợi ý schema) thì có giúp không? Bước này đo phần đóng góp riêng của phương pháp đề xuất.

Để so sánh công bằng, các đối chứng tuân theo ba quy tắc:

- **L1 không dùng thực thi ở bất kỳ đâu.** Câu SQL vẫn được chạy, nhưng chỉ để ghi nhật ký phục vụ phân tích. Câu được nộp luôn là câu mô hình dừng lại ở đó; quy tắc "nộp lần thử chạy được gần nhất" (mục 3.4.3) bị tắt, vì quy tắc đó dựa vào kết quả thực thi. Ở L2, L3, L4, thực thi đã được dùng để chọn câu cần sửa, nên quy tắc này được giữ.
- **Thông điệp đối chứng không đổi theo kết quả.** Thông điệp của L1/L2 và của L3 giống hệt nhau dù câu SQL báo lỗi, trả về rỗng hay chạy bình thường, và không chứa thông báo lỗi, số dòng hay giá trị nào. Điều này được kiểm tra bằng test tự động.
- **L2 được suy ra từ lần chạy L1, không chạy riêng.** L1 và L2 gửi cùng một thông điệp, chỉ khác điều kiện kích hoạt, nên L2 đi đúng con đường của L1 cho tới lần thử đầu tiên chạy ra dữ liệu, rồi dừng ở đó. Đây là cùng cách suy ra đã dùng ở mục 3.4.4.

Trong chương trình, các nấc là một trục thứ sáu của cấu hình, gọi là nội dung phản hồi, với ba giá trị: đầy đủ (L4), tín hiệu (L3), không có (L1, L2). Nhờ vậy, các đối chứng dùng đúng vòng lặp, cách ghi nhật ký và công cụ phân tích của phương pháp chính.

<!-- Nguồn: src/vitext2sql/feedback.py (CONTENTS, REVIEW_MESSAGE, SIGNAL_MESSAGE, allows_fallback), methods/__init__.py, analyze.py (derive với content), tests/test_feedback.py (các test "control"); docs/phan-hoi-thuc-thi.md mục "Đối chứng".
Trích dẫn cần kiểm tra: Huang et al., "Large Language Models Cannot Self-Correct Reasoning Yet". -->

### 3.5.2. Few-shot

Few-shot là cách cải thiện rẻ nhất, chỉ cần sửa prompt: trước câu hỏi thật, mô hình được xem vài câu hỏi đã có lời giải. Đối chứng này trả lời hai câu hỏi:

- phản hồi thực thi có hơn một baseline chỉ sửa prompt không;
- nếu ghép hai cách, các mức tăng có cộng dồn được không.

**Nguồn ví dụ.** Ví dụ lấy từ tập `fit` của cùng bộ dữ liệu (mục 4.1.2). Database trong `fit` không xuất hiện trong `tune`, dev hay test, và câu có SQL chuẩn lỗi đã bị loại. SQL chuẩn của `fit` là dữ liệu huấn luyện nên được phép cho mô hình xem. SQL chuẩn của chính câu đang hỏi không bao giờ được dùng.

**Một ví dụ** gồm câu hỏi (kèm kiến thức ngoài với ViBIRD), cùng ngôn ngữ với lần chạy, và SQL chuẩn, đã gộp khoảng trắng. Ví dụ **không kèm schema** của database mà nó thuộc về. Lý do là schema của BIRD có thể dài hàng nghìn token, và ba ví dụ có schema sẽ làm prompt dài gấp nhiều lần.

**Cách chọn ví dụ.** Có hai cách, cho k ví dụ mỗi câu hỏi:

- **Ngẫu nhiên** (`random`): rút k ví dụ từ `fit`. Hạt giống ngẫu nhiên suy ra từ mã câu hỏi, nên chạy lại cho đúng các ví dụ cũ.
- **Gần nhất** (`similar`): k câu trong `fit` có câu hỏi gần câu đang hỏi nhất, đo bằng độ tương đồng cosin trên vectơ TF-IDF của từ đơn và cặp từ liền nhau. Câu gần nhất được đặt sát câu hỏi thật.

**Prompt.** Tin nhắn hệ thống giữ nguyên như zero-shot (mục 3.3). Tin nhắn người dùng gồm, theo thứ tự:

1. schema của database đang hỏi;
2. dòng `Examples of questions and their SQL queries, on other databases:`, rồi các ví dụ;
3. dòng `Now write the query for the database above.`;
4. kiến thức ngoài (ViBIRD) và câu hỏi, như zero-shot.

Câu dẫn ở bước 2 và 3 nhắc mô hình rằng ví dụ thuộc database khác, còn câu SQL phải viết cho database ở trên.

**Ghép với phản hồi thực thi.** Prompt few-shot được dùng cho lần sinh đầu tiên của vòng lặp ở Thuật toán 3.1. Các vòng sửa sau đó giữ nguyên như phản hồi thực thi phiên bản 2 (Bảng 3.2).

**Chọn cấu hình.** Ba cấu hình được thử trên `tune`: ngẫu nhiên với 3 ví dụ, gần nhất với 3 ví dụ, gần nhất với 5 ví dụ. Quy tắc chọn được định trước khi chạy: lấy cấu hình có EX trung bình cao nhất trên bốn ô (2 mô hình × 2 bộ `tune`); nếu hòa thì chọn cấu hình ít ví dụ hơn, rồi đến cách chọn gần nhất. Cấu hình được chọn chạy một lần trên các tập báo cáo, một mình và ghép với phản hồi (mục 4.4.6, 4.5.2).

<!-- Nguồn: src/vitext2sql/fewshot.py (Retriever, choose_shots, shots_for), prompts.py (few_shot_messages, shot_block), methods/__init__.py (few_shot, exec_feedback với --shots); tests/test_fewshot.py; docs/few-shot.md. -->

## 3.6. Fine-tune với tín hiệu thực thi

### 3.6.1. SFT trên SQL chuẩn

<!-- CẦN CHẠY. Dữ liệu: `fit`; prompt huấn luyện giống prompt suy luận. -->

### 3.6.2. Sinh dữ liệu và lọc bằng thực thi

<!-- CẦN CHẠY. Sinh nhiều SQL cho mỗi câu trong `fit`, giữ câu có kết quả trùng SQL chuẩn. Báo cáo kích thước dữ liệu sau lọc. -->

### 3.6.3. Cấu hình huấn luyện

<!-- CẦN CHẠY. Siêu tham số LoRA cố định trước, giống nhau cho hai mô hình; chọn checkpoint trên `tune`. -->
