# Ví dụ chạy thử toàn bộ quy trình: câu bird-dev-01429

Tài liệu này là ví dụ thật để đưa vào Chương 3 (phần "Mã giả mô phỏng toàn bộ workflow" trong gợi ý mục lục của khoa). Một câu của tập kiểm tra đi qua đủ các bước: dữ liệu → tinh chỉnh LoRA → dựng prompt → sinh SQL → chạy thử → phản hồi thực thi → chọn câu nộp → chấm EX. Mọi câu SQL, kết quả và thông điệp dưới đây là nguyên văn, không sửa.

## 1. Câu hỏi được chọn và vì sao

| Thành phần | Nội dung |
|:---|:---|
| Mã câu | bird-dev-01429 (tập kiểm tra), độ khó trung bình, loại truy vấn JOIN |
| Cơ sở dữ liệu | student_club (8 bảng) |
| Câu hỏi | *Liệt kê thành phố và bang của các thành viên đã đăng ký thuộc khoa Khoa Điện tử và Công nghệ Phần mềm.* |
| Kiến thức ngoài | *'Khoa Điện tử và Công nghệ Phần mềm' là department; các thành viên đã đăng ký tương ứng với position = 'Member'* |
| SQL chuẩn | `SELECT city, state FROM member AS T1 INNER JOIN major AS T2 ON T2.major_id = T1.link_to_major INNER JOIN zip_code AS T3 ON T3.zip_code = T1.zip WHERE department = 'Electrical and Computer Engineering Department' AND position = 'Member'` |
| Kết quả chuẩn | (Georgetown, South Carolina), (Fargo, North Dakota) |

Với Qwen2.5-Coder-7B, có 28 câu của tập kiểm tra mà zero-shot, PHTT và SFT đều sai, chỉ SFT + PHTT đúng. Câu này được chọn trong số đó. Nó cho thấy đúng ý chính của đề tài trong một câu:

- Kiến thức ngoài đã dịch tên khoa sang tiếng Việt ('Khoa Điện tử và Công nghệ Phần mềm'), trong khi cơ sở dữ liệu lưu tên tiếng Anh 'Electrical and Computer Engineering Department'. Bản dịch còn không sát nghĩa ("Computer Engineering" thành "Công nghệ Phần mềm"). Đây là khó khăn riêng của câu hỏi tiếng Việt trên lược đồ tiếng Anh.
- Mô hình gốc chép nguyên chuỗi tiếng Việt vào SQL. PHTT phát hiện kết quả rỗng nhưng không tìm được giá trị nào giống chuỗi tiếng Việt, nên mô hình đoán sai.
- Mô hình SFT tự viết tên tiếng Anh, chỉ thiếu chữ "Department". Lúc này gợi ý giá trị của PHTT tìm đúng giá trị đang lưu, và mô hình sửa đúng.

Lưu ý khi viết: đây là một câu minh họa, không phải bằng chứng thống kê. Số liệu tổng thể vẫn lấy từ Chương 4.

## 2. Bước 1–2: dữ liệu và tinh chỉnh (làm một lần, trước khi suy luận)

Bước này không chạy riêng cho câu hỏi, nhưng quyết định mô hình nào trả lời ở bước 4:

- Dữ liệu SFT gồm 8.162 hội thoại lấy từ tập huấn luyện. Mỗi hội thoại có cùng lời dặn hệ thống và cùng dạng tin nhắn người dùng như prompt ở bước 3, lượt trả lời là SQL chuẩn trong khối ```sql. Cơ sở dữ liệu `student_club` thuộc phần dev của BIRD nên **không có câu nào của nó trong dữ liệu huấn luyện**.
- Adapter LoRA của Qwen dùng checkpoint 511 (cuối epoch 1) với α = 32, cả hai được chọn trên tập kiểm định trước khi chạy tập kiểm tra (mục 3.5.3). Adapter được nạp cạnh mô hình gốc trên cùng máy chủ vLLM (tên phục vụ `qwen2.5-coder-7b-sft-a32`).

## 3. Bước 3: dựng prompt (đầu vào D)

Prompt gồm hai tin nhắn. Tin nhắn hệ thống giống nhau cho mọi câu:

> You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. Table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.

Tin nhắn người dùng ghép bốn phần theo thứ tự: lược đồ (các câu lệnh `CREATE TABLE` lấy từ tệp SQLite), toàn bộ mô tả cột của cơ sở dữ liệu (48 dòng), kiến thức ngoài và câu hỏi. Bản rút gọn để đưa vào báo cáo:

```text
Database schema:
CREATE TABLE major (major_id TEXT primary key, major_name TEXT, department TEXT, college TEXT);
CREATE TABLE member (member_id TEXT primary key, ..., position TEXT, ..., zip INTEGER,
    link_to_major TEXT, foreign key (link_to_major) references major(major_id),
    foreign key (zip) references zip_code(zip_code));
CREATE TABLE zip_code (zip_code INTEGER primary key, type TEXT, city TEXT, county TEXT,
    state TEXT, short_state TEXT);
... (5 bảng khác)

Column descriptions:
- "major"."college": The name college that houses the department that offers the major
- "major"."department": The name of the department that offers the major
- "major"."major_id": A unique identifier for each major
- "major"."major_name": major name
- "member"."position": The position the member holds in the club
- "zip_code"."city": The city to which the ZIP pertains
- "zip_code"."state": The name of the state to which the ZIP pertains
... (41 dòng khác)

External knowledge: 'Khoa Điện tử và Công nghệ Phần mềm' là department; các thành viên đã đăng ký tương ứng với position = 'Member'

Question: Liệt kê thành phố và bang của các thành viên đã đăng ký thuộc khoa Khoa Điện tử và Công nghệ Phần mềm.
```

Prompt (cả hai tin nhắn, sau khi áp mẫu hội thoại của Qwen) dài 1.444 token và giống hệt nhau cho mô hình gốc và mô hình SFT. Nguyên văn đầy đủ ở cuối tài liệu.

## 4. Bước 4: sinh SQL đầu tiên (giải mã tham lam)

| | Mô hình gốc (Qwen) | Mô hình SFT (Qwen-SFT) |
|:---|:---|:---|
| Giá trị lọc của `department` | `'Khoa Điện tử và Công nghệ Phần mềm'` (chép từ kiến thức ngoài) | `'Electrical and Computer Engineering'` (đã đổi sang tiếng Anh, thiếu "Department") |
| Phần còn lại của câu SQL | Nối đúng 3 bảng, lọc đúng `position = 'Member'` | Như mô hình gốc |
| Token sinh ra | 79 | 71 |

SQL đầu tiên của mô hình SFT:

```sql
SELECT T1.city, T1.state
FROM zip_code AS T1
INNER JOIN member AS T2 ON T1.zip_code = T2.zip
INNER JOIN major AS T3 ON T2.link_to_major = T3.major_id
WHERE T3.department = 'Electrical and Computer Engineering'
  AND T2.position = 'Member'
```

## 5. Bước 5: chạy thử và phân loại kết quả

Hàm thực thi mở SQLite ở chế độ chỉ đọc, giới hạn 30 giây. Cả hai câu SQL đầu tiên đều chạy được nhưng trả về **0 dòng**, nên được xếp vào trạng thái `empty` (Bảng 3.3). Đây là dấu hiệu kích hoạt vòng sửa. Nếu dừng ở đây, cả hai cấu hình zero-shot và SFT đều chấm sai câu này.

## 6. Bước 6: tạo phản hồi thực thi

Phản hồi được tạo bằng quy tắc, không gọi thêm mô hình và không đọc SQL chuẩn. Với trạng thái rỗng, hệ thống làm hai việc:

- **Chẩn đoán nguyên nhân** (mã `filter_empty`): chạy từng điều kiện lọc riêng bằng truy vấn thăm dò, thấy chỉ riêng điều kiện trên `department` đã không khớp dòng nào.
- **Gợi ý giá trị**: so hằng chuỗi trong điều kiện lọc với các giá trị đang lưu trong cột `major.department` (47 giá trị khác nhau).

Hai thông điệp có cùng cấu trúc, chỉ khác ở chuỗi bị chẩn đoán và phần gợi ý giá trị. Nguyên văn thông điệp gửi cho mô hình SFT:

```text
I executed your query on the database. It ran but returned 0 rows.

What the database shows:
- The condition T3.department = 'Electrical and Computer Engineering' alone matches no row.

Literals in your query that do not match the stored values:
- major.department has no value 'Electrical and Computer Engineering'. Stored values include: 'Electrical and Computer Engineering Department'.

Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
```

Với mô hình gốc, chuỗi tiếng Việt không giống giá trị tiếng Anh nào, nên gợi ý giá trị chỉ đưa được 5 giá trị mẫu của cột để mô hình thấy cách mã hóa:

```text
Literals in your query that do not match the stored values:
- major.department has no value 'Khoa Điện tử và Công nghệ Phần mềm'. Stored values include: 'School of Applied Sciences, Technology and Education', 'Watershed Sciences Department', 'Economics and Finance Department', 'Wildland Resources Department', 'Biological Engineering Department'.
```

## 7. Bước 7: mô hình sửa, chạy lại và chọn câu nộp

| | Mô hình gốc + PHTT | SFT + PHTT |
|:---|:---|:---|
| SQL lần sửa thứ nhất | Đổi sang `'School of Applied Sciences, Technology and Education'`, giá trị mẫu đứng đầu trong gợi ý | Đổi sang `'Electrical and Computer Engineering Department'`, đúng giá trị được gợi ý |
| Chạy lại | ok, 5 dòng: (Saint Paul, Minnesota), (Lincolnton, North Carolina), (Evansville, Indiana), (Lafayette, Indiana), (American Fork, Utah) | ok, 2 dòng: (Georgetown, South Carolina), (Fargo, North Dakota) |
| Dừng vì | Trạng thái ok, không có dấu hiệu đáng ngờ (`accepted`) | Như bên trái (`accepted`) |
| Câu được nộp | Lần thử thứ 2 | Lần thử thứ 2 |
| Số lần gọi mô hình / tổng token | 2 / 3.295 | 2 / 3.237 |

SQL được nộp của SFT + PHTT:

```sql
SELECT T1.city, T1.state
FROM zip_code AS T1
INNER JOIN member AS T2 ON T1.zip_code = T2.zip
INNER JOIN major AS T3 ON T2.link_to_major = T3.major_id
WHERE T3.department = 'Electrical and Computer Engineering Department'
  AND T2.position = 'Member'
```

Ở mô hình gốc, PHTT biến một câu **sai có dấu hiệu** (kết quả rỗng) thành một câu **lỗi im lặng**: câu SQL chạy ra 5 dòng trông hợp lý nên vòng sửa dừng, nhưng đó là thành viên của khoa khác. Hai dấu hiệu đáng ngờ (một số 0, chuỗi tiếng Việt không có trong cột) cũng không bắt được trường hợp này, vì giá trị mới là tiếng Anh và có thật trong cột.

## 8. Bước 8: chấm điểm EX

So tập dòng trả về với tập dòng của SQL chuẩn trên cùng cơ sở dữ liệu (bỏ qua thứ tự dòng):

| Cấu hình | Câu SQL được chấm | Kết quả | EX |
|:---|:---|:---|:---:|
| Zero-shot | Lần đầu của mô hình gốc | 0 dòng | 0 |
| PHTT | Câu nộp của mô hình gốc + PHTT | 5 dòng của khoa khác | 0 |
| SFT | Lần đầu của mô hình SFT | 0 dòng | 0 |
| SFT + PHTT | Câu nộp của SFT + PHTT | (Georgetown, South Carolina), (Fargo, North Dakota) | **1** |

Bốn cấu hình lấy từ hai lượt chạy, giống cách báo cáo tính các bảng chính: lần thử đầu của lượt PHTT là zero-shot, lần thử đầu của lượt SFT + PHTT là SFT (mục 3.6).

## 9. Gắn với mã giả

Theo Thuật toán 3.1 hiện tại (vòng sửa), lượt SFT + PHTT đi như sau:

| Vòng | Dòng thuật toán | Diễn biến |
|:---:|:---|:---|
| r = 0 | 3–4 | Chạy SQL đầu tiên, trạng thái empty |
| r = 0 | 5 | Có dấu hiệu cần sửa và r < R = 2, nên không dừng |
| r = 0 | 6–8 | Tạo phản hồi (chẩn đoán + gợi ý giá trị), gọi mô hình, trích SQL mới |
| r = 0 | 9 | SQL mới chưa từng thử, đi tiếp |
| r = 1 | 3–5 | Chạy SQL mới, trạng thái ok, không có dấu hiệu, dừng |
| | 10–13 | Lần thử cuối chạy được nên nộp chính nó |

Gợi ý mục lục yêu cầu thêm mã giả cho **toàn bộ** quy trình. Bản báo cáo trước (commit f9e01e5) đã có thuật toán này, có thể dùng lại:

```text
Đầu vào: phần train và dev của ViBIRD, mô hình gốc M, có dùng SFT hay không, có dùng PHTT hay không

 1  (Tr, Tu) ← làm sạch và chia phần train;  Te ← phần dev
 2  if dùng SFT:
 3      S ← đóng gói hội thoại SFT từ Tr
 4      huấn luyện adapter LoRA trên S, lưu các checkpoint
 5      (c*, α*) ← checkpoint và hệ số α có EX cao nhất trên Tu
 6      M ← M kèm adapter c* với hệ số α*
 7  for mỗi câu x ∈ Te:
 8      H ← prompt(câu hỏi, kiến thức ngoài, lược đồ, mô tả cột)
 9      s ← tách SQL từ M(H)
10      if dùng PHTT:  s ← vòng lặp phản hồi(x, M, H, s)
11      lưu s cùng nhật ký
12  for mỗi câu x ∈ Te:
13      đúng(x) ← tập dòng của chạy(s) = tập dòng của chạy(SQL chuẩn)
14  return EX = số câu đúng / |Te|
```

Với câu ví dụ: dòng 2–6 cho ra Qwen-SFT (checkpoint 511, α = 32), dòng 8 là bước 3, dòng 9 là bước 4, dòng 10 là bước 5–7, dòng 13 là bước 8.

## 10. Gợi ý cách đưa vào báo cáo

- Đặt thành một mục ngắn ở cuối Chương 3, ngay sau mã giả toàn quy trình, ví dụ "Ví dụ minh họa toàn bộ quy trình". Dùng prompt rút gọn ở mục 3, bảng ở mục 7 và bảng EX ở mục 8; phần nguyên văn để ở phụ lục.
- Mục 3.4.4 hiện tại (bird-dev-00012) lấy ở Điều kiện A, prompt chưa có mô tả cột, và chỉ minh họa gợi ý lược đồ. Có thể giữ để minh họa riêng lỗi sai tên cột, hoặc chuyển xuống Phụ lục A.4.
- Đoạn văn gợi ý (viết theo giọng của báo cáo):

> Với câu bird-dev-01429, kiến thức ngoài ghi tên khoa bằng tiếng Việt, trong khi cột major.department lưu tên tiếng Anh. Mô hình gốc chép nguyên chuỗi tiếng Việt vào điều kiện lọc nên truy vấn trả về 0 dòng. Vì chuỗi này không giống giá trị nào trong cột, phản hồi chỉ đưa được năm giá trị mẫu, và mô hình chọn một khoa khác. Truy vấn sau khi sửa chạy ra năm dòng nên vòng sửa dừng, nhưng câu trả lời vẫn sai. Mô hình SFT viết tên tiếng Anh nhưng thiếu chữ Department. Lần này gợi ý giá trị tìm được đúng giá trị đang lưu, và truy vấn sau một lượt sửa trả về đúng hai dòng của kết quả chuẩn.

## 11. Nguồn và cách kiểm chứng

- Nhật ký gốc (chạy trên GPU L40S, vLLM, giải mã tham lam):
  - Mô hình gốc + PHTT: `outputs/vibird-dev-vi/qwen2.5-coder-7b/exec_feedback-empty-hints-schema-diag-sus-zero+vi-rows0-r2-with-descriptions/`
  - SFT + PHTT: `outputs/vibird-dev-vi/qwen2.5-coder-7b/exec_feedback-sft-cp511-a32-with-descriptions/`
- Chạy lại trên máy: `python3 scripts/replay_example.py bird-dev-01429`. Script chạy thật mọi bước của hàm `exec_feedback` (dựng prompt, chạy SQLite, chẩn đoán, gợi ý, tạo phản hồi, dừng, chọn câu nộp, chấm EX). Riêng câu trả lời của mô hình được phát lại từ nhật ký, nên không cần GPU. Kết quả chạy lại khớp hoàn toàn với nhật ký ở cả hai lượt: mã băm prompt, từng câu SQL, từng thông điệp phản hồi, lý do dừng và câu được nộp.
- Cùng script dùng được cho câu khác, ví dụ `python3 scripts/replay_example.py bird-dev-00840` (lỗi viết thường 'brown' thay vì 'Brown').

## Phụ lục: prompt nguyên văn

<details>
<summary>Tin nhắn người dùng đầy đủ (đầu vào D)</summary>

```text
Database schema:
CREATE TABLE event
(
    event_id   TEXT
        constraint event_pk
            primary key,
    event_name TEXT,
    event_date TEXT,
    type       TEXT,
    notes      TEXT,
    location   TEXT,
    status     TEXT
);

CREATE TABLE major
(
    major_id   TEXT
        constraint major_pk
            primary key,
    major_name TEXT,
    department TEXT,
    college    TEXT
);

CREATE TABLE zip_code
(
    zip_code    INTEGER
        constraint zip_code_pk
            primary key,
    type        TEXT,
    city        TEXT,
    county      TEXT,
    state       TEXT,
    short_state TEXT
);

CREATE TABLE "attendance"
(
    link_to_event  TEXT,
    link_to_member TEXT,
    primary key (link_to_event, link_to_member),
    foreign key (link_to_event) references event(event_id),
    foreign key (link_to_member) references member(member_id)
);

CREATE TABLE "budget"
(
    budget_id     TEXT
            primary key,
    category      TEXT,
    spent         REAL,
    remaining     REAL,
    amount        INTEGER,
    event_status  TEXT,
    link_to_event TEXT,
    foreign key (link_to_event) references event(event_id)
);

CREATE TABLE "expense"
(
    expense_id          TEXT
            primary key,
    expense_description TEXT,
    expense_date        TEXT,
    cost                REAL,
    approved            TEXT,
    link_to_member      TEXT,
    link_to_budget      TEXT,
    foreign key (link_to_budget) references budget(budget_id),
    foreign key (link_to_member) references member(member_id)
);

CREATE TABLE "income"
(
    income_id      TEXT
        constraint income_pk
            primary key,
    date_received  TEXT,
    amount         INTEGER,
    source         TEXT,
    notes          TEXT,
    link_to_member TEXT,
    foreign key (link_to_member) references member(member_id)
);

CREATE TABLE "member"
(
    member_id     TEXT
        constraint member_pk
            primary key,
    first_name    TEXT,
    last_name     TEXT,
    email         TEXT,
    position      TEXT,
    t_shirt_size  TEXT,
    phone         TEXT,
    zip           INTEGER,
    link_to_major TEXT,
    foreign key (link_to_major) references major(major_id),
    foreign key (zip) references zip_code(zip_code)
);

Column descriptions:
- "attendance"."link_to_event": The unique identifier of the event which was attended
- "attendance"."link_to_member": The unique identifier of the member who attended the event
- "budget"."amount": The amount budgeted for the specified category and event
- "budget"."budget_id": A unique identifier for the budget entry
- "budget"."category": The area for which the amount is budgeted, such as, advertisement, food, parking
- "budget"."event_status": the status of the event
- "budget"."link_to_event": The unique identifier of the event to which the budget line applies.
- "budget"."remaining": A value calculated as the amount budgeted minus the amount spent
- "budget"."spent": The total amount spent in the budgeted category for an event.
- "event"."event_date": The date the event took place or is scheduled to take place
- "event"."event_id": A unique identifier for the event
- "event"."event_name": event name
- "event"."location": Address where the event was held or is to be held or the name of such a location
- "event"."notes": A free text field for any notes about the event
- "event"."status": One of three values indicating if the event is in planning, is opened, or is closed
- "event"."type": The kind of event, such as game, social, election
- "expense"."approved": A true or false value indicating if the expense was approved
- "expense"."cost": The dollar amount of the expense
- "expense"."expense_date": The date the expense was incurred
- "expense"."expense_description": A textual description of what the money was spend for
- "expense"."expense_id": unique id of income
- "expense"."link_to_budget": The unique identifier of the record in the Budget table that indicates the expected total expenditure for a given category and event.
- "expense"."link_to_member": The member who incurred the expense
- "income"."amount": amount of funds
- "income"."date_received": the date that the fund received
- "income"."income_id": A unique identifier for each record of income
- "income"."link_to_member": link to member
- "income"."notes": A free-text value giving any needed details about the receipt of funds
- "income"."source": A value indicating where the funds come from such as dues, or the annual university allocation
- "major"."college": The name college that houses the department that offers the major
- "major"."department": The name of the department that offers the major
- "major"."major_id": A unique identifier for each major
- "major"."major_name": major name
- "member"."email": member's email
- "member"."first_name": member's first name
- "member"."last_name": member's last name
- "member"."link_to_major": The unique identifier of the major of the member. References the Major table
- "member"."member_id": unique id of member
- "member"."phone": The best telephone at which to contact the member
- "member"."position": The position the member holds in the club
- "member"."t_shirt_size": The size of tee shirt that member wants when shirts are ordered
- "member"."zip": the zip code of the member's hometown
- "zip_code"."city": The city to which the ZIP pertains
- "zip_code"."county": The county to which the ZIP pertains
- "zip_code"."short_state": The abbreviation of the state to which the ZIP pertains
- "zip_code"."state": The name of the state to which the ZIP pertains
- "zip_code"."type": The kind of ZIP code
- "zip_code"."zip_code": The ZIP code itself. A five-digit number identifying a US post office.

External knowledge: 'Khoa Điện tử và Công nghệ Phần mềm' là department; các thành viên đã đăng ký tương ứng với position = 'Member'

Question: Liệt kê thành phố và bang của các thành viên đã đăng ký thuộc khoa Khoa Điện tử và Công nghệ Phần mềm.
```

</details>
