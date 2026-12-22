# PHỤ LỤC

## PHỤ LỤC A. PROMPT VÀ VÍ DỤ VẾT PHẢN HỒI

### A.1. Prompt sinh truy vấn

Prompt có mô tả cột được dùng cho cả huấn luyện SFT và thực nghiệm chính (mục 2.1.3a). Tin nhắn hệ thống (`system`) là:

````text
You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. Table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.
````

Khi không kèm ví dụ (zero-shot), tin nhắn người dùng (`user`) có dạng:

```text
Database schema:
<câu lệnh CREATE TABLE của các bảng, kèm khóa ngoại>

Column descriptions:
<mô tả tiếng Anh của từng cột>

External knowledge: <kiến thức ngoài, hoặc "Không có thông tin." / "Not provided." nếu trống>

Question: <câu hỏi tiếng Việt>
```

Với few-shot, ba ví dụ được đặt giữa lược đồ và câu hỏi. Mỗi ví dụ gồm câu hỏi, kiến thức ngoài (nếu có) và truy vấn chuẩn, không kèm lược đồ của ví dụ đó.

```text
Database schema:
<lược đồ của cơ sở dữ liệu hiện tại, kèm mô tả cột nếu có>

Examples of questions and their SQL queries, on other databases:

Question: <câu hỏi mẫu 1>
External knowledge: <kiến thức ngoài mẫu 1, nếu có>
SQL: <truy vấn chuẩn mẫu 1>

[… tổng cộng 3 ví dụ …]

Now write the query for the database above.

External knowledge: <kiến thức ngoài của câu hỏi hiện tại>

Question: <câu hỏi hiện tại>
```

Prompt không có mô tả cột dùng cùng tin nhắn hệ thống và tin nhắn người dùng, với các điều chỉnh sau.

- Tin nhắn hệ thống thêm cụm “The question may be in Vietnamese;” trước phần nói về tên bảng, tên cột và giá trị lưu trong cơ sở dữ liệu.
- Tin nhắn người dùng bỏ khối `Column descriptions`.
- Nếu mẫu thiếu kiến thức ngoài, hệ thống bỏ cả dòng `External knowledge`.

Prompt đầy đủ của mẫu `bird-train-05001` ở mục 2.1.3a gồm cả 11 bảng của cơ sở dữ liệu `olympics` như sau.

````text
Database schema:
CREATE TABLE city
(
    id        INTEGER not null
            primary key,
    city_name TEXT default NULL
);

CREATE TABLE games
(
    id         INTEGER not null
            primary key,
    games_year INTEGER          default NULL,
    games_name TEXT default NULL,
    season     TEXT default NULL
);

CREATE TABLE games_city
(
    games_id INTEGER default NULL,
    city_id  INTEGER default NULL,
    foreign key (city_id) references city(id),
    foreign key (games_id) references games(id)
);

CREATE TABLE medal
(
    id         INTEGER not null
            primary key,
    medal_name TEXT default NULL
);

CREATE TABLE noc_region
(
    id          INTEGER not null
            primary key,
    noc         TEXT   default NULL,
    region_name TEXT default NULL
);

CREATE TABLE person
(
    id        INTEGER not null
        primary key,
    full_name TEXT default NULL,
    gender    TEXT  default NULL,
    height    INTEGER          default NULL,
    weight    INTEGER          default NULL
);

CREATE TABLE games_competitor
(
    id        INTEGER not null
            primary key,
    games_id  INTEGER default NULL,
    person_id INTEGER default NULL,
    age       INTEGER default NULL,
    foreign key (games_id) references games(id),
    foreign key (person_id) references person(id)
);

CREATE TABLE person_region
(
    person_id INTEGER default NULL,
    region_id INTEGER default NULL,
    foreign key (person_id) references person(id),
    foreign key (region_id) references noc_region(id)
);

CREATE TABLE sport
(
    id         INTEGER not null
            primary key,
    sport_name TEXT default NULL
);

CREATE TABLE event
(
    id         INTEGER not null
            primary key,
    sport_id   INTEGER          default NULL,
    event_name TEXT default NULL,
    foreign key (sport_id) references sport(id)
);

CREATE TABLE competitor_event
(
    event_id      INTEGER default NULL,
    competitor_id INTEGER default NULL,
    medal_id      INTEGER default NULL,
    foreign key (competitor_id) references games_competitor(id),
    foreign key (event_id) references event(id),
    foreign key (medal_id) references medal(id)
);

Column descriptions:
- "city"."city_name": the name of the city
- "city"."id": the unique identifier of the city
- "competitor_event"."competitor_id": the id of the competitor Maps to games_competitor(id)
- "competitor_event"."event_id": the id of the event Maps to event(id)
- "competitor_event"."medal_id": the id of the medal Maps to medal(id)
- "event"."event_name": the name of the event
- "event"."id": the unique identifier of the event
- "event"."sport_id": the id of the sport Maps to sport(id)
- "games"."games_name": the name of the game
- "games"."games_year": the year of the game
- "games"."id": the unique identifier of the game
- "games"."season": the season of the game
- "games_city"."city_id": the id of the city that held the game Maps to city(id)
- "games_city"."games_id": the id of the game Maps to games(id)
- "games_competitor"."age": the age of the person when he/she participated in the game
- "games_competitor"."games_id": the id of the game Maps to games(id)
- "games_competitor"."id": the unique identifier of the record
- "games_competitor"."person_id": the id of the person Maps to person(id)
- "medal"."id": the unique identifier of the metal
- "medal"."medal_name": the name of the medal
- "noc_region"."id": the unique identifier of the noc region
- "noc_region"."noc": the NOC code of the region
- "noc_region"."region_name": the name of the region
- "person"."full_name": the full name of the person
- "person"."gender": the gender of the person
- "person"."height": the height of the person
- "person"."id": the unique identifier of the person
- "person"."weight": the weight of the person
- "person_region"."person_id": the id of the person Maps to person(id)
- "person_region"."region_id": the id of the noc region Maps to noc_region(id)
- "sport"."id": the unique identifier of the sport
- "sport"."sport_name": the name of the sport

External knowledge: tên môn thể thao tương ứng với sport_name

Question: Nêu tên môn thể thao có id 19.
````

### A.2. Lời nhắc của cấu hình tự xem lại

Ở cấu hình tự xem lại, mô hình nhận cùng một lời nhắc cho mọi câu. Lời nhắc này không chứa kết quả chạy thử.

````text
Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.
````

### A.3. Hai vết phản hồi trên tập kiểm tra

Hai ví dụ lấy từ lượt chạy Qwen2.5-Coder-7B với PHTT cơ bản trên tập kiểm tra với prompt không có mô tả cột. Mỗi ví dụ ghi lại truy vấn đầu tiên, phản hồi hệ thống gửi và truy vấn sau sửa.

**Ví dụ 1. Gợi ý giá trị** (`bird-dev-00011`, cơ sở dữ liệu `california_schools`)

Mô hình nhận câu hỏi “Đối với trường có điểm trung bình cao nhất trong bài kiểm tra SAT ở môn Reading, số lượng FRPM cho học sinh từ 5 đến 17 tuổi là bao nhiêu?”

Truy vấn đầu tiên trả về 0 dòng vì cột `rtype` không lưu chuỗi `'Reading'`.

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

Ở lượt sửa thứ nhất, mô hình dùng giá trị `'S'`. Truy vấn trả về 1 dòng và khớp với truy vấn chuẩn.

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

Ở lượt sửa thứ nhất, mô hình dùng tên cột trong lược đồ. Truy vấn chạy được và cho cùng kết quả với truy vấn chuẩn.

```text
SELECT CDSCode FROM frpm
WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500
```

### A.4. Quy tắc tra cứu và chẩn đoán lỗi

Để gợi ý giá trị, hệ thống xét tối đa 5 hằng chuỗi trong các phép so sánh với cột (`=`, `!=`, `LIKE` không có ký tự đại diện và phần tử đầu của `IN`). Quy tắc cũng áp dụng khi truy vấn tham chiếu cột qua bí danh bảng. Mỗi truy vấn thăm dò chạy tối đa 5 giây. Nếu chưa tìm được giá trị đủ gần theo thứ tự ở mục 2.3.3b, hệ thống gửi tối đa 5 giá trị mẫu của cột. Bảng A.1 liệt kê thông tin gợi ý lược đồ, còn Bảng A.2 liệt kê các mã chẩn đoán.

**Bảng A.1.** Thông tin gợi ý lược đồ theo từng loại lỗi SQLite

| Lỗi SQLite | Thông tin bổ sung |
|:---|:---|
| no such column: T.x (bảng của T không có x) | Các bảng thực sự có x và các cột của bảng T |
| no such column: x (bảng khác có x) | Các bảng chứa x, nhắc nối bảng và ghi rõ tiền tố |
| no such column: x (không bảng nào có x) | Tối đa 3 tên cột gần giống nhất kèm tên bảng |
| no such table: t | Các tên bảng gần giống nhất |
| ambiguous column name: x | Các bảng trong truy vấn cùng có x, nhắc ghi rõ tiền tố |

Với lỗi tên bảng hoặc tên cột, hệ thống đã có gợi ý lược đồ và chỉ lưu thêm mã chẩn đoán. Phản hồi nêu trạng thái thực thi trước, tiếp đến là gợi ý lược đồ, bằng chứng chẩn đoán, gợi ý giá trị và yêu cầu sửa. Nếu một phần thiếu thông tin, hệ thống bỏ qua phần đó.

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

### A.5. Khảo sát cấu hình phản hồi trên tập kiểm định

Nhóm thử các cấu hình PHTT trên 551 câu của tập kiểm định. Mục 3.2.2c giải thích lý do chọn từng thành phần, còn Bảng A.3 liệt kê các lựa chọn đã thử.

Trước khi chọn quy tắc cảnh báo, nhóm đếm số câu mà mỗi quy tắc bắt được. `zero_result` bắt được 22 câu sai và nhầm 3 câu đúng ở Qwen, 34 câu sai và nhầm 2 câu đúng ở Gemma. `vi_literal` bắt được 1 câu sai ở Qwen và 3 câu sai ở Gemma. Quy tắc về phép chia số nguyên không bắt được câu nào nên bị loại.

**Bảng A.3.** Các lựa chọn đã thử khi thiết kế PHTT

| Thành phần | Các lựa chọn đã thử | Lựa chọn cuối cùng |
|:---|:---|:---|
| Khi nào gửi phản hồi | Chỉ khi truy vấn lỗi hoặc quá thời gian, thêm cả khi kết quả rỗng hoặc toàn NULL, hoặc với mọi truy vấn | Khi truy vấn lỗi, quá thời gian, rỗng hoặc toàn NULL |
| Gợi ý giá trị | Có hoặc không | Có |
| Gợi ý lược đồ | Có hoặc không | Có |
| Cảnh báo kết quả bất thường | Không dùng, kết quả chỉ là số 0, chuỗi tiếng Việt không có trong cột, phép chia số nguyên | Kết quả chỉ là số 0 và chuỗi tiếng Việt không có trong cột |
| Chẩn đoán nguyên nhân | Có hoặc không | Có |
| Số dòng kết quả gửi kèm phản hồi | Từ 0 đến 5 dòng | 0 dòng |
| Số lượt sửa tối đa | Từ 0 đến 4 lượt | 2 lượt |

Bảng A.4 không cần chạy riêng từng dòng. Nhóm chạy một lượt yêu cầu xem lại mọi truy vấn và lưu lại từng lượt sửa. Chẳng hạn, một câu có truy vấn đầu tiên trả về rỗng. Nếu chỉ sửa khi có lỗi, câu này dừng ở truy vấn đầu tiên. Nếu sửa cả khi rỗng, câu này được tính theo truy vấn sau khi sửa. Riêng dòng không có gợi ý giá trị phải chạy lại, vì nội dung gửi cho mô hình đã khác.

**Bảng A.4.** EX theo thời điểm gửi phản hồi và gợi ý giá trị (tập kiểm định, prompt không có mô tả cột)

| Khi nào gửi phản hồi | Gợi ý giá trị | Qwen EX (%) | Gemma EX (%) | Lần gọi mỗi câu |
|:---|:---:|:---:|:---:|:---:|
| Không sửa (lần sinh đầu) | — | 58,44 | 53,90 | 1,00 |
| Khi lỗi hoặc quá thời gian | — | 60,44 | 55,54 | 1,04–1,10 |
| Thêm khi rỗng hoặc toàn NULL | Không | 60,62 | 56,99 | 1,19–1,21 |
| Thêm khi rỗng hoặc toàn NULL | Có | **60,98** | **57,89** | 1,19–1,20 |
| Mọi truy vấn | Có | 59,17 | 57,53 | 2,22–2,42 |

*Cột cuối ghi khoảng giữa hai mô hình. Dòng không dùng gợi ý giá trị thuộc một lượt chạy riêng, có lần sinh đầu đạt 58,62% ở Qwen và 54,08% ở Gemma.*

Nhóm đánh giá gợi ý lược đồ trong một lượt chạy đối chứng riêng, ứng với cột “+ gợi ý lược đồ” ở Hình 3.4. Khi thêm gợi ý, EX của Qwen tăng từ 60,80% lên 62,43% ($p=0{,}004$). Với Gemma, EX lần lượt là 57,89% và 57,71% ($p=1{,}000$).

Cuối cùng, nhóm chuyển sang prompt có mô tả cột và thêm cảnh báo, chẩn đoán vào PHTT cơ bản (Bảng A.5).

**Bảng A.5.** EX theo cảnh báo và chẩn đoán (tập kiểm định, prompt có mô tả cột)

| Cấu hình | Qwen EX (%) | Gemma EX (%) | Lần gọi mỗi câu |
|:---|:---:|:---:|:---:|
| PHTT cơ bản | 61,89 | 57,53 | 1,19–1,20 |
| Thêm chẩn đoán | 61,71 | 57,35 | 1,19 |
| Thêm cảnh báo | 63,52 | **60,25** | 1,24–1,28 |
| Thêm cả hai (PHTT đầy đủ) | **64,07** | 60,07 | 1,25–1,29 |

*Mỗi cấu hình là một lượt chạy riêng. Lần sinh đầu của các lượt đạt 57,53–58,26% ở Qwen và 52,99–53,36% ở Gemma.*

### A.6. Khảo sát few-shot trên tập kiểm định

**Bảng A.6.** EX theo cách chọn ví dụ few-shot (tập kiểm định, prompt không có mô tả cột)

| Cách chọn ví dụ | Qwen EX (%) | Gemma EX (%) |
|:---|:---:|:---:|
| Không dùng ví dụ (zero-shot) | **58,80** | 54,08 |
| 3 ví dụ ngẫu nhiên | 57,71 | 51,91 |
| 3 ví dụ gần nhất theo TF-IDF | 54,08 | 53,18 |
| 5 ví dụ gần nhất theo TF-IDF | 54,45 | **54,26** |

*Dòng zero-shot lấy từ một lượt chạy riêng, nên lệch vài câu so với lần sinh đầu ở Bảng A.4.*

Ở Qwen, EX giảm ở cả ba cách chọn ví dụ trong Bảng A.6. Ở Gemma, cách chọn năm ví dụ gần nhất theo TF-IDF chỉ thêm một câu đúng so với zero-shot ($p=1{,}000$).

Cách chọn ví dụ được quyết định theo EX trung bình của hai mô hình trên ViBIRD và ViSpider, bản dịch tiếng Việt của Spider, chỉ dùng ở bước này. Ba ví dụ ngẫu nhiên đạt 66,12%, cao hơn ba ví dụ gần nhất (65,62%) và năm ví dụ gần nhất (65,48%), nên được dùng cho tập kiểm tra.

## PHỤ LỤC B. CẤU HÌNH MÔ HÌNH VÀ HUẤN LUYỆN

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

**Bảng B.2.** Cấu hình huấn luyện LoRA đầy đủ

| Nhóm | Tham số | Giá trị |
|:---|:---|:---|
| Mô hình và LoRA | Trọng số mô hình gốc | BF16, không lượng tử hóa, giữ cố định khi huấn luyện |
|  | Lớp gắn LoRA | `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj` |
|  | Hạng $r$, hệ số $\alpha$, dropout | 16, 32, 0,05 |
|  | Số tham số được huấn luyện | 40,37 triệu (0,53%) ở Qwen, 34,88 triệu (0,44%) ở Gemma |
| Tối ưu | Bộ tối ưu | AdamW với $\beta_1=0{,}9$, $\beta_2=0{,}999$, $\epsilon=10^{-8}$ |
|  | Tốc độ học tối đa | $10^{-4}$ |
|  | Lịch tốc độ học | Tăng tuyến tính trong 31 bước đầu (3% số bước), sau đó giảm về 0 theo hàm cosine |
|  | Weight decay | 0,01 |
|  | Cắt gradient | Chuẩn $\ell_2$ tối đa bằng 1 |
| Dữ liệu và lô | Số mẫu huấn luyện | 8.162, xáo trộn lại ở mỗi epoch |
|  | Kích thước lô | 1 mẫu mỗi lô nhỏ, tích lũy gradient qua 16 lô nhỏ cho mỗi lần cập nhật |
|  | Độ dài chuỗi tối đa | 16.384 token, không cắt bớt và không ghép nhiều mẫu vào một chuỗi |
|  | Token tính hàm mất mát | Chỉ các token của câu trả lời SQL và token kết thúc lượt |
| Lịch huấn luyện | Số epoch | 2 |
|  | Số bước cập nhật | 511 bước mỗi epoch, tổng cộng 1.022 bước |
|  | Đánh giá hàm mất mát | Trên 551 câu của tập kiểm định, trước khi huấn luyện, sau mỗi 100 bước và ở cuối mỗi epoch (13 lần) |
|  | Lưu checkpoint | Sau mỗi 50 bước để chạy tiếp khi bị gián đoạn, chỉ giữ 2 bản gần nhất. Checkpoint cuối mỗi epoch (bước 511 và 1.022) được giữ lại để đánh giá |
| Môi trường | Độ chính xác số và bộ nhớ | BF16, gradient checkpointing |
|  | Phần cứng | Một GPU NVIDIA A100 80 GB |
|  | Thư viện | PyTorch 2.9.1. Qwen dùng Transformers 4.57.6 và PEFT 0.17.1, Gemma dùng Transformers 5.24.1 và PEFT 0.22.0 |
|  | Hạt giống ngẫu nhiên | 42 |

*Mỗi epoch có 8.162 = 510 × 16 + 2 mẫu, nên lần cập nhật cuối của mỗi epoch chỉ gồm 2 mẫu. Gemma cần Transformers 5 nên dùng phiên bản thư viện khác với Qwen.*

Bộ nhớ GPU dùng nhiều nhất là 24,35 GiB với Qwen và 24,55 GiB với Gemma. Mỗi epoch, Qwen đọc khoảng 18,8 triệu token, trong đó 466.795 token được tính hàm mất mát. Với Gemma, hai con số này là 20,6 triệu và 521.121.

## PHỤ LỤC C. KẾT QUẢ CHI TIẾT TRÊN TẬP KIỂM TRA

Mục C.1 dùng prompt không có mô tả cột, mục C.2 dùng prompt có mô tả cột. Cả hai được chấm theo giới hạn thời gian ở mục 3.2.4.

### C.1. Kết quả với prompt không có mô tả cột

Các số liệu ở mục này lấy từ những lượt chạy đầu, khi prompt chưa có mô tả cột, nên không so trực tiếp với Chương 3.

Trên tập kiểm tra, Qwen có 29 truy vấn và Gemma có 26 truy vấn lọc theo nguyên chuỗi tiếng Việt. PHTT cơ bản chỉ yêu cầu sửa 8 và 10 truy vấn trong số đó. Vì vậy, nhóm thêm quy tắc `vi_literal` (mục 2.3.3a).

Để biết mô hình cần thông tin gì khi sửa, Bảng C.1 so năm cách, từ không sửa đến PHTT cơ bản. Cùng sửa những câu lỗi, rỗng hoặc toàn `NULL`, PHTT cơ bản cho EX cao hơn lời nhắc tự xem lại 3,13 điểm phần trăm ở Qwen và 3,32 điểm ở Gemma. Nếu nhắc tự xem lại mọi câu, mô hình làm sai 34 câu vốn đúng ở Qwen và 24 câu ở Gemma. Các cách còn lại không làm sai câu nào.

**Bảng C.1.** EX (%) theo thông tin gửi cho mô hình (tập kiểm tra, prompt không có mô tả cột)

| Thông tin gửi cho mô hình | Qwen | Gemma |
|:---|:---:|:---:|
| Không sửa (zero-shot) | 47,59 | 51,43 |
| Lời nhắc tự xem lại cho mọi câu | 46,61 | 53,52 |
| Lời nhắc tự xem lại cho câu lỗi, rỗng hoặc toàn `NULL` | 48,50 | 53,32 |
| Chỉ báo câu có vấn đề, không nêu chi tiết | 49,15 | 54,69 |
| PHTT cơ bản | **51,63** | **56,65** |

### C.2. Chi tiết của phản hồi thực thi và lỗi im lặng

Bảng C.2 cho biết PHTT sửa đúng bao nhiêu câu sai ở từng trạng thái. Chẳng hạn, Qwen có 128 câu sai trả về kết quả rỗng, PHTT sửa đúng 24 câu.

**Bảng C.2.** Số câu sửa đúng trên số câu sai có dấu hiệu, theo trạng thái ban đầu (tập kiểm tra, prompt có mô tả cột)

| Trạng thái ban đầu | Qwen | Gemma |
|:---|:---:|:---:|
| SQLite báo lỗi | 43/180 | 29/82 |
| Quá thời gian | 0/1 | 0/7 |
| Kết quả rỗng | 24/128 | 42/126 |
| Kết quả toàn `NULL` | 9/35 | 15/29 |
| Có dữ liệu nhưng bị cảnh báo | 16/74 | 26/63 |
| **Tổng** | **92/418 (22,0%)** | **112/307 (36,5%)** |

*Trạng thái được ghi nhận trong vòng sửa với giới hạn 30 giây. Khi chấm điểm với giới hạn 300 giây, 6 trong 7 truy vấn ban đầu quá thời gian của Gemma chạy xong.*

Hình C.1 theo dõi từng câu hỏi khi cả mô hình gốc lẫn mô hình sau SFT đều dùng PHTT. Hàng ghi nhóm kết quả ở mô hình gốc, cột ghi nhóm sau SFT. Ô nằm trên đường chéo là những câu không đổi nhóm. Màu đậm hơn tương ứng với nhiều câu hơn.

![Hình C.1. Số câu chuyển giữa các nhóm kết quả sau SFT trên tập kiểm tra](../hinh/phu-luc-c-chuyen-nhom-sft.png)

*Hình C.1. Số câu chuyển giữa các nhóm kết quả sau SFT trên tập kiểm tra*

Trong các nhóm đổi trạng thái, nhóm đông nhất là lỗi im lặng ở mô hình gốc chuyển sang đúng ngay sau SFT, với 112 câu của Qwen và 68 câu của Gemma. Ở chiều ngược lại, 71 câu Qwen và 44 câu Gemma vốn đúng ngay trở thành lỗi im lặng. Các thay đổi theo hai chiều khiến tỷ lệ lỗi im lặng gần như giữ nguyên (mục 3.3.4).

Bảng C.3 phân loại các câu còn sai sau khi dùng PHTT trên mô hình gốc. Trong các lượt chạy này, mọi truy vấn sai mà không có dấu hiệu đều chạy được và trả về dữ liệu. Vì vậy, hai dòng đầu của cột “lỗi im lặng” có giá trị 0.

**Bảng C.3.** Câu còn sai sau PHTT theo kết quả thực thi (tập kiểm tra, mô hình gốc)

| Kết quả so với đáp án | Qwen: lỗi im lặng | Qwen: có dấu hiệu, sửa chưa đúng | Gemma: lỗi im lặng | Gemma: có dấu hiệu, sửa chưa đúng |
|:---|:---:|:---:|:---:|:---:|
| Không chạy được | 0 | 26 | 0 | 10 |
| Rỗng | 0 | 75 | 0 | 39 |
| Sai số cột | 87 | 26 | 73 | 22 |
| Đúng số cột, sai số dòng | 120 | 47 | 126 | 38 |
| Cùng kích thước, sai giá trị | 199 | 152 | 196 | 86 |
| **Tổng** | **406** | **326** | **395** | **195** |

## PHỤ LỤC D. CHI TIẾT VỀ DỮ LIỆU

Bảng D.1 ghi số câu bị loại khỏi phần train theo từng lý do. Bước đầu loại 607 câu khỏi tập huấn luyện và tập kiểm định. Bước sau loại thêm 108 câu khỏi tập huấn luyện, còn 8.162 mẫu cho SFT.

**Bảng D.1.** Các câu bị loại khỏi phần train của ViBIRD

| Bước | Lý do | Số câu |
|:---|:---|:---:|
| Làm sạch dữ liệu (mục 3.1.1) | Truy vấn chuẩn báo lỗi khi chạy | 350 |
|  | Truy vấn chuẩn chạy quá 30 giây ở lần chạy đầu hoặc khi chạy lại | 129 |
|  | Giá trị lọc không khớp với dữ liệu | 103 |
|  | Truy vấn chuẩn đọc bảng rỗng | 25 |
|  | **Tổng** | **607** |
| Chuẩn bị dữ liệu SFT (mục 3.1.3) | Câu hỏi và truy vấn chuẩn không khớp | 66 |
|  | Giá trị lọc thiếu căn cứ trong câu hỏi hoặc kiến thức ngoài | 18 |
|  | Kiến thức ngoài không hợp lệ | 12 |
|  | Trùng hoặc xung đột đầu vào | 10 |
|  | Không xác nhận lại được kết quả khi chạy lại | 2 |
|  | **Tổng** | **108** |

**Cách chọn 7 cơ sở dữ liệu cho tập kiểm định.** Nhóm xếp 69 cơ sở dữ liệu của phần train theo thứ tự ngẫu nhiên rồi lấy lần lượt cho đến khi đủ 500 câu, bỏ qua cơ sở dữ liệu có hơn 120 câu. Gọi $a_c$ và $b_c$ là tỷ lệ truy vấn loại $c$ trong tập được lấy và trong toàn bộ phần train. Độ lệch giữa hai bên được đo bằng khoảng cách biến phân toàn phần:

$$
d_{\mathrm{TV}}=\frac{1}{2}\sum_c |a_c-b_c|.
$$

Trong 200 cách chọn, $d_{\mathrm{TV}}$ có trung vị 6,92% và lớn nhất 16,88% (Hình D.1). Cách được dùng có $d_{\mathrm{TV}}$ nhỏ nhất, bằng 2,19%, ứng với hạt giống ngẫu nhiên 123. Cách này lấy 561 câu của `disney`, `law_episode`, `menu`, `food_inspection`, `college_completion`, `human_resources` và `craftbeer`. Sau khi loại 10 câu lỗi (9 câu sai giá trị lọc và 1 câu quá thời gian), tập kiểm định còn 551 câu.

![Hình D.1. Khoảng cách biến phân toàn phần của 200 cách chọn tập kiểm định](../hinh/ch3-so-sanh-cach-chia.png)

*Hình D.1. Khoảng cách biến phân toàn phần của 200 cách chọn tập kiểm định*

**Khác biệt giữa ba tập.** Câu hỏi của tập kiểm tra đều do mô hình mở dịch, còn 23% câu hỏi của tập kiểm định do người dịch (Hình D.2). Tập huấn luyện có mô tả cho 3.052 trên 3.272 cột, tập kiểm tra có mô tả cho 652 trên 798 cột. Ở tập kiểm tra, 300 câu (19,6%) liên quan đến ít nhất một cột có tên khó hiểu như `A2` mà kiến thức ngoài không giải thích. Tập huấn luyện có 582 câu thiếu kiến thức ngoài ngay từ bản tiếng Anh.

Tập kiểm tra có 20 câu có dấu hiệu bất thường trong bản dịch và 7 truy vấn chuẩn cho kết quả phụ thuộc thứ tự quét bảng. Nhóm giữ nguyên các câu này khi đánh giá.

![Hình D.2. Nguồn dịch, kiến thức ngoài và loại truy vấn SQL của ba tập dữ liệu](../hinh/hinh-3-2-dac-diem-du-lieu.png)

*Hình D.2. Nguồn dịch, kiến thức ngoài và loại truy vấn SQL của ba tập dữ liệu*

## PHỤ LỤC E. CÔNG THỨC THỐNG KÊ

### E.1. Khoảng tin cậy Wilson

Khoảng tin cậy Wilson (Wilson, 1927) biểu thị độ bất định khi ước lượng một tỷ lệ. Nếu có $k$ truy vấn đúng trong $n$ câu, tỷ lệ quan sát là $\hat{p}=k/n$. Gọi $z$ là giá trị tới hạn của phân phối chuẩn tắc ở mức tin cậy đã chọn. Hai cận Wilson được tính theo công thức sau.

$$
\frac{\hat{p}+\frac{z^2}{2n}
\ \pm\ z\sqrt{\frac{\hat{p}(1-\hat{p})}{n}+\frac{z^2}{4n^2}}}
{1+\frac{z^2}{n}}.
$$

Dùng dấu trừ cho cận dưới và dấu cộng cho cận trên. Cả hai cận đều nằm trong khoảng từ 0 đến 1. Với cùng tỷ lệ quan sát và mức tin cậy, mẫu nhỏ hơn cho khoảng rộng hơn.

### E.2. Kiểm định McNemar

Khi A và B trả lời cùng một tập câu hỏi, mỗi câu cho một cặp kết quả đúng hoặc sai. Kiểm định McNemar (McNemar, 1947) xét các câu mà hai cấu hình cho kết quả khác nhau. Bảng E.1 đặt tên cho bốn nhóm câu.

**Bảng E.1.** Kết quả theo cặp của hai cấu hình A và B

| Kết quả | B đúng | B sai |
|:---|:---:|:---:|
| A đúng | a | c |
| A sai | b | d |

Từ A sang B, $b$ đếm số câu từ sai thành đúng và $c$ đếm số câu từ đúng thành sai. Các câu thuộc $a$ và $d$ giữ nguyên kết quả. Với $N=a+b+c+d$, chênh lệch $\mathrm{EX}_B-\mathrm{EX}_A$ bằng $(b-c)/N$.

Giả thuyết $H_0$ cho rằng hai chiều thay đổi có cùng xác suất. Với $m=b+c$ cặp bất đồng cố định, số câu từ sai thành đúng có phân phối nhị thức với $m$ phép thử và xác suất $1/2$. Kiểm định chính xác hai phía cộng xác suất từ 0 đến số đếm nhỏ hơn trong hai chiều, nhân đôi rồi giới hạn kết quả ở 1.

$$
p=\min\left(1,\ 2\sum_{j=0}^{\min(b,c)}
\binom{m}{j}\left(\frac{1}{2}\right)^m\right).
$$

Giá trị $p$ nhỏ cho biết mức mất cân bằng giữa $b$ và $c$ khó xảy ra theo $H_0$. Hiệu $(b-c)/N$ cho biết EX thay đổi bao nhiêu và theo chiều nào. Khi $b=c$, hai cấu hình có cùng EX dù có thể sai ở những câu khác nhau.
