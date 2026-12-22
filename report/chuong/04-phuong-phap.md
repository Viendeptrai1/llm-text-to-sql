# CHƯƠNG 4: PHƯƠNG PHÁP ĐỀ XUẤT

## 4.1. KIẾN TRÚC TỔNG THỂ CỦA HỆ THỐNG TEXT-TO-SQL

Để tăng độ chính xác khi sinh SQL từ câu hỏi tiếng Việt, nhóm tinh chỉnh mô hình trên các cặp câu hỏi và truy vấn chuẩn. Khi có câu hỏi mới, hệ thống dùng SQLite để chạy thử câu SQL vừa sinh. Thông báo lỗi hoặc dấu hiệu bất thường trong kết quả cho biết khi nào cần yêu cầu mô hình kiểm tra lại truy vấn.

Hình 4.1 nối bước chuẩn bị mô hình với hai bước xử lý câu hỏi khi suy luận.

![Hình 4.1. Kiến trúc tổng thể của hệ thống Text-to-SQL kết hợp SFT và PHTT](../hinh/hinh-3-1-so-do-chuong-3-slide-1.png)

*Hình 4.1. Kiến trúc tổng thể của hệ thống Text-to-SQL kết hợp SFT và PHTT*

1. Tinh chỉnh có giám sát (SFT). Nhóm giữ cố định trọng số của mô hình gốc và huấn luyện bộ điều hợp LoRA.

2. Sinh truy vấn SQL. Mô hình đã nạp bộ điều hợp nhận câu hỏi và thông tin về cơ sở dữ liệu. Hệ thống tách câu lệnh từ câu trả lời của mô hình rồi chạy thử trên SQLite.

3. Phản hồi thực thi (PHTT). Nếu kết quả cần kiểm tra lại, hệ thống gửi phản hồi cho chính mô hình vừa sinh truy vấn. Khi vòng sửa dừng, hệ thống chọn truy vấn cuối cùng từ các lần thử.

## 4.2. TINH CHỈNH CÓ GIÁM SÁT (SFT)

Một truy vấn sai ý câu hỏi vẫn có thể chạy thành công và trả về dữ liệu. Khi kết quả thực thi không bộc lộ lỗi, vòng sửa có thể không được kích hoạt. Nhóm dùng SFT để cải thiện truy vấn ngay từ lần sinh đầu tiên.

![Hình 4.2. Tinh chỉnh có giám sát bằng LoRA](../hinh/hinh-4-2-sft-lora-slide-2.png)

*Hình 4.2. Tinh chỉnh có giám sát bằng LoRA*

**Bảng 4.1.** Đầu vào và đầu ra của các bước tinh chỉnh có giám sát

| Bước | Đầu vào | Đầu ra |
|:---|:---|:---|
| 4.2.1. Xác định đầu vào và nhãn huấn luyện | Câu hỏi, lược đồ, mô tả cột, kiến thức ngoài (nếu có) và SQL chuẩn | Ba dãy `input_ids`, `attention_mask` và `labels` |
| 4.2.2. Huấn luyện bộ điều hợp LoRA | Mô hình gốc và các mẫu đã mã hóa | Một checkpoint của bộ điều hợp LoRA sau mỗi epoch |

### 4.2.1. Xác định đầu vào và nhãn huấn luyện

Mẫu `bird-train-05001` trong Hình 4.2 có câu hỏi “Nêu tên môn thể thao có id 19.” Nhiều bảng trong cơ sở dữ liệu `olympics` có cột `id`, nên mô hình phải xác định mã 19 thuộc bảng nào và lấy tên môn thể thao từ cột nào.

Mỗi mẫu có danh sách `messages` gồm ba tin nhắn theo thứ tự hội thoại. Trường `role` cho biết vai trò của người gửi. Trường `content` chứa nội dung tin nhắn. Mô hình dùng hai tin nhắn đầu làm đầu vào khi xử lý câu hỏi mới. Khi huấn luyện, tin nhắn thứ ba cung cấp câu trả lời chuẩn.

Trong chỉ dẫn hệ thống (`messages[0]`, `role = system`), trường `content` yêu cầu mô hình viết một truy vấn cho SQLite và đặt câu lệnh trong khối mã SQL. Câu hỏi bằng tiếng Việt, còn tên bảng, tên cột và giá trị vẫn theo cách viết trong cơ sở dữ liệu.

````text
You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. Table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.
````

Tin nhắn người dùng (`messages[1]`, `role = user`) có trường `content` gồm lược đồ, mô tả cột, kiến thức ngoài và câu hỏi.

- Lược đồ cơ sở dữ liệu (`Database schema`) mô tả tên bảng, tên cột, kiểu dữ liệu và quan hệ giữa các bảng bằng các câu lệnh `CREATE TABLE`. Mẫu chứa cả 11 bảng của `olympics` để mô hình tự chọn bảng như khi suy luận. Nếu dựa vào truy vấn chuẩn để chỉ đưa bảng `sport` vào, nhóm sẽ cung cấp trước một phần đáp án.
- Mô tả cột (`Column descriptions`) giúp phân biệt các cột trùng tên. Chẳng hạn, `sport.id` là mã môn thể thao, còn `event.id` là mã nội dung thi đấu.
- Kiến thức ngoài (`External knowledge`) cho biết cụm từ “tên môn thể thao” tương ứng với cột `sport_name`.
- Câu hỏi (`Question`) yêu cầu trả về tên môn thể thao có mã 19.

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

Trường `content` của tin nhắn trả lời chuẩn (`messages[2]`, `role = assistant`) chứa câu SQL trong khối mã theo chỉ dẫn hệ thống. Truy vấn dùng `SELECT sport_name` để lấy tên môn thể thao trong bảng `sport` và `WHERE id = 19` để chọn dòng cần trả về.

````text
```sql
SELECT sport_name FROM sport WHERE id = 19
```
````

Hệ thống mã hóa ba tin nhắn theo mẫu hội thoại (*chat template*) của từng mô hình. Prompt gồm hai tin nhắn đầu và dấu mở lượt trả lời của trợ lý. Sau khi mã hóa, hệ thống tạo ba dãy cùng độ dài.

- `input_ids` lưu mã token của cả hội thoại, kể cả câu trả lời chuẩn.
- `attention_mask` bằng 1 ở vị trí có token hội thoại và bằng 0 ở vị trí đệm dùng để ghép mẫu thành lô.
- `labels` lưu mã token của phần trả lời, từ dấu mở khối mã SQL đến token kết thúc lượt, bao gồm dấu đóng khối mã. Các vị trí còn lại nhận nhãn `-100` để loại khỏi phép tính hàm mất mát (*loss masking*).

Hai vị trí trong Hình 4.3 cùng chứa token xuống dòng, mã `198` của Qwen. Vị trí 1065 thuộc prompt nên nhận nhãn `-100`. Vị trí 1068 thuộc câu trả lời nên giữ nhãn `198`. Cả hai token đều có thể cung cấp ngữ cảnh cho các dự đoán phía sau vì `attention_mask` bằng 1. Chỉ token ở vị trí 1068 được dùng làm nhãn đích.

![Hình 4.3. Mã hóa đầu vào và tạo nhãn huấn luyện cho mẫu bird-train-05001](../hinh/hinh-4-3-input-ids-loss-mask.png)

*Hình 4.3. Mã hóa đầu vào và tạo nhãn huấn luyện cho mẫu `bird-train-05001`. Trong năm token đệm, hình chỉ hiển thị token đầu tiên ở vị trí 1084.*

### 4.2.2. Huấn luyện bộ điều hợp LoRA

Khi học câu `SELECT sport_name FROM sport WHERE id = 19` trong mẫu `bird-train-05001`, mô hình dự đoán từng token của câu trả lời. Hàm mất mát đo sai lệch tại các vị trí có nhãn hợp lệ. Gradient của hàm này được dùng để cập nhật các ma trận LoRA.

Nhóm gắn LoRA vào bốn phép chiếu của khối attention (`q_proj`, `k_proj`, `v_proj`, `o_proj`) và ba phép chiếu của mạng feed-forward (`gate_proj`, `up_proj`, `down_proj`) trong bộ giải mã văn bản. Bộ điều hợp vì thế có thể thay đổi cả cách kết hợp thông tin giữa các token lẫn cách biến đổi biểu diễn của từng token.

Tại mỗi lớp tuyến tính được chọn, đầu ra khi huấn luyện trên đầu vào $x$ là tổng của đầu ra lớp gốc và phần điều chỉnh từ nhánh LoRA ở Hình 4.2.

$$
h = W_0x + \frac{\alpha}{r}BA\,\operatorname{Dropout}(x).
$$

Nhóm giữ cố định $W_0$ và đặt $r=16$, $\alpha=32$, nên hệ số tỉ lệ $\alpha/r=2$. Khi huấn luyện, dropout với xác suất $0{,}05$ chỉ áp dụng ở đầu vào của nhánh LoRA. Khi suy luận, hệ thống tắt dropout và dùng giá trị $\alpha$ đã chọn cho từng mô hình trên tập kiểm định (mục 4.5.1).

Mỗi lượt tính toán (*forward pass*) nhận toàn bộ hội thoại đã mã hóa. Đầu ra tại vị trí $t$ dự đoán token ở vị trí $t+1$ dựa trên prompt và các token chuẩn đã có đến hết vị trí $t$. Cách huấn luyện này gọi là *teacher forcing*.

Ở hàng 1068 của Hình 4.4, mô hình đã đọc đến ký tự xuống dòng ngay trước câu lệnh SQL. Đầu ra ở hàng này dùng để dự đoán `SELECT` tại vị trí 1069. Hai ô màu cam cho biết *causal mask* che `SELECT` và token theo sau khi mô hình đưa ra dự đoán đó.

![Hình 4.4. Cơ chế Causal Mask khi dự đoán token tiếp theo](../hinh/hinh-4-4-causal-mask.png)

*Hình 4.4. Cơ chế Causal Mask khi dự đoán token tiếp theo*

Trong hình, 1 là vị trí có thể tham chiếu và 0 là vị trí bị che. Khi đưa *causal mask* vào phép tính attention, hai giá trị này lần lượt tương ứng với $0$ và $-\infty$ trước softmax. Phần tử của ma trận $M_{\mathrm{mask}}$ tại hàng $t$ đang xét và cột $j$ muốn tham chiếu có dạng

$$
\left(M_{\mathrm{mask}}\right)_{t,j} =
\begin{cases}
0, & j \le t,\\
-\infty, & j > t.
\end{cases}
$$

Phép tính attention tại các vị trí không đệm dùng ma trận truy vấn $Q$, khóa $K$, giá trị $V$ và số chiều $d_k$ của mỗi vector khóa.

$$
\operatorname{Attention}(Q,K,V)
=\operatorname{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}+M_{\mathrm{mask}}\right)V.
$$

Vì $\exp(-\infty)=0$, softmax gán trọng số 0 cho các token phía sau vị trí $t$.

Hệ thống dùng `attention_mask` để bỏ qua phần đệm và dùng `labels` để chọn token tính mất mát (Hình 4.3). Các token trong prompt có `attention_mask` bằng 1 để mô hình đọc được câu hỏi và lược đồ.

Gọi $c_{i,t}$ là giá trị của `labels` tại vị trí $t$ trong mẫu $i$. *Loss mask* nhận giá trị 1 ở các vị trí có nhãn hợp lệ.

$$
m_{i,t} =
\begin{cases}
1, & c_{i,t}\ne -100,\\
0, & c_{i,t}=-100.
\end{cases}
$$

Hệ thống ghép đầu ra tại vị trí $t$ với nhãn đích tại $t+1$ và kiểm tra $m_{i,t+1}$. Token cuối của prompt ở vị trí 1065 có nhãn `-100`. Tuy vậy, đầu ra tại đó dùng để dự đoán dấu mở khối mã ở vị trí 1066. Dự đoán được tính vào hàm mất mát vì $m_{i,1066}=1$.

Với Qwen2.5-Coder-7B-Instruct, mẫu có 1.083 token trước khi thêm đệm. Prompt chiếm 1.065 token đầu. Trong 18 token tiếp theo, 16 token nội dung trả lời và token kết thúc lượt `<|im_end|>` có nhãn hợp lệ, từ vị trí 1066 đến 1082. Token xuống dòng ở vị trí 1083 và năm token đệm ở các vị trí 1084 đến 1088 đều nhận nhãn `-100`.

Gọi $z_{i,t,v}$ là điểm số (*logit*) của token $v$ ở đầu ra tại vị trí $t$ và $\mathcal{V}$ là bộ từ vựng. Khi $m_{i,t+1}=1$, nhãn $c_{i,t+1}$ xác định token chuẩn. Xác suất mà mô hình gán cho token đó quyết định giá trị cross-entropy tại vị trí đích (mục 2.4.2).

$$
p_{i,t+1} =
\frac{\exp(z_{i,t,c_{i,t+1}})}
{\sum_{v\in\mathcal{V}}\exp(z_{i,t,v})},
\qquad
\ell_{i,t+1} = -\ln p_{i,t+1}.
$$

Trong ví dụ ở Hình 4.4, hệ thống tìm xác suất của `SELECT` (mã `4858`) từ đầu ra ở vị trí 1068. Nếu xác suất này bằng $0{,}8$, mất mát ở vị trí đích 1069 là $-\ln(0{,}8)\approx 0{,}2231$. Với xác suất $0{,}2$, mất mát tăng lên $1{,}6094$. Hai xác suất đều là giá trị minh họa.

Để giảm bộ nhớ, nhóm xử lý từng mẫu và tích lũy gradient qua tối đa 16 lô nhỏ (*micro-batch*). Gọi $\mathcal{B}_k$ là lô nhỏ thứ $k$, $T_i$ là tập vị trí đích có nhãn hợp lệ của mẫu $i$ và $S_k$ là tổng mất mát của lô nhỏ. Các vị trí token được đánh số từ 1.

$$
T_i=\{t\geq 2\mid m_{i,t}=1\},
\qquad
S_k=\sum_{i\in\mathcal{B}_k}\sum_{t\in T_i}\ell_{i,t}.
$$

Với một lần cập nhật gồm $J$ lô nhỏ, hệ thống chia tổng mất mát cho tổng số token có nhãn $N$ để tính $\mathcal{L}$.

$$
N=\sum_{k=1}^{J}\sum_{i\in\mathcal{B}_k}|T_i|,
\qquad
\mathcal{L}=\frac{\sum_{k=1}^{J}S_k}{N}.
$$

Mỗi token có nhãn nhận cùng trọng số khi chia cho $N$. Nếu tính trung bình theo từng mẫu rồi mới lấy trung bình giữa các mẫu, các token trong câu trả lời ngắn sẽ có trọng số lớn hơn.

Ở bước cập nhật thứ 26 của Qwen, mẫu `bird-train-05001` đóng góp 17 trong số 841 token có nhãn hợp lệ của lô. Lô gồm 16 mẫu với 34.424 token trước khi thêm đệm. Chia tổng mất mát $88{,}316273$ cho 841 cho ta mất mát trung bình ở bước này.

$$
\mathcal{L}_{26}=\frac{88{,}316273}{841}\approx 0{,}105013.
$$

![Hình 4.5. Tính hàm mất mát và cập nhật LoRA](../hinh/hinh-4-5-loss-lora.png)

*Hình 4.5. Tính hàm mất mát và cập nhật LoRA*

Hình 4.5 nối phép tính mất mát với bước cập nhật LoRA. Gọi $\phi=\{A_l,B_l\}_{l\in\mathcal{S}}$ là tập tham số LoRA tại các lớp $l$ được chọn. Trước khi lan truyền ngược (*backpropagation*), hệ thống đếm tổng số token có nhãn $N$ của tất cả các lô nhỏ. Hệ thống lan truyền ngược từ $S_k/N$ cho từng lô rồi cộng gradient sau $J$ lô.

$$
g=\sum_{k=1}^{J}\nabla_{\phi}\left(\frac{S_k}{N}\right)
=\nabla_{\phi}\mathcal{L}.
$$

Tại lớp $l$, gradient gồm $\partial\mathcal{L}/\partial A_l$ và $\partial\mathcal{L}/\partial B_l$. Nếu chuẩn $\ell_2$ của toàn bộ gradient vượt 1, hệ thống thu nhỏ các thành phần theo cùng tỉ lệ để đưa chuẩn về 1 (*gradient clipping*). Ở bước 26, chuẩn này xấp xỉ $0{,}1701$ nên gradient được giữ nguyên. AdamW cập nhật các ma trận $A_l$ và $B_l$ một lần với trọng số gốc $W_{0,l}$ cố định. Khi suy luận, hệ thống nạp bộ điều hợp đã chọn vào mô hình gốc để sinh SQL (mục 4.3).

## 4.3. SINH TRUY VẤN SQL

Từ câu hỏi và thông tin về cơ sở dữ liệu, hệ thống dựng prompt cho mô hình, tách câu SQL từ câu trả lời rồi chạy thử trên SQLite (Hình 4.6). Kết quả thực thi là đầu vào của bước phản hồi.

![Hình 4.6. Quy trình sinh và chạy thử truy vấn SQL](../hinh/hinh-4-3-sinh-truy-van-sql-slide-3.png)

*Hình 4.6. Quy trình sinh và chạy thử truy vấn SQL*

**Bảng 4.2.** Đầu vào và đầu ra của các bước sinh truy vấn SQL

| Bước | Đầu vào | Đầu ra |
|:---|:---|:---|
| 4.3.1. Xây dựng prompt | Câu hỏi, lược đồ, mô tả cột và kiến thức ngoài nếu có | Hai tin nhắn `system` và `user` |
| 4.3.2. Sinh và trích xuất SQL | Prompt và mô hình đã nạp bộ điều hợp LoRA | Câu trả lời của mô hình và truy vấn SQL trích xuất được |
| 4.3.3. Chạy thử truy vấn | Truy vấn SQL và cơ sở dữ liệu SQLite | Tên cột và các dòng kết quả, hoặc thông tin lỗi |

### 4.3.1. Xây dựng prompt

Để so sánh ảnh hưởng của SFT, nhóm cho mô hình gốc và mô hình đã tinh chỉnh nhận cùng hai tin nhắn `system` và `user` theo cấu trúc ở mục 4.2.1. Mô hình tự sinh tin nhắn `assistant` từ hai tin nhắn này. Truy vấn chuẩn của câu hỏi đang xét chỉ dùng khi chấm điểm.

Tin nhắn `system` yêu cầu giữ cách viết tên bảng, tên cột và giá trị trong cơ sở dữ liệu. Chỉ dẫn yêu cầu mô hình trả về một truy vấn trong khối mã SQL để hệ thống tách câu lệnh trước khi chạy thử.

````text
You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. Table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.
````

Tin nhắn `user` đưa toàn bộ lược đồ để mô hình tự chọn và nối bảng. Mô tả cột giải thích ý nghĩa của từng trường dữ liệu. Kiến thức ngoài làm rõ cách hiểu các cụm từ trong câu hỏi. Với mẫu tiếng Việt thiếu kiến thức ngoài, hệ thống ghi “Không có thông tin.” Báo cáo gọi cấu trúc prompt này là *đầu vào D* (Phụ lục A.1).

Trong Hình 4.6, Gemma tìm tên người dùng từ một bảng. Ví dụ `bird-dev-01429` trên cơ sở dữ liệu `student_club` đòi hỏi nối nhiều bảng, cho thấy Qwen2.5-Coder-7B-Instruct đã tinh chỉnh (Qwen-SFT) sinh và sửa SQL như thế nào. Prompt thực tế có 8 bảng và 48 mô tả cột. Ký hiệu `[…]` đánh dấu phần lược bớt.

```text
Database schema:
[…]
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
    […]
    city        TEXT,
    […]
    state       TEXT,
    […]
);
[…]
CREATE TABLE "member"
(
    […]
    position      TEXT,
    […]
    zip           INTEGER,
    link_to_major TEXT,
    foreign key (link_to_major) references major(major_id),
    foreign key (zip) references zip_code(zip_code)
);

Column descriptions:
[…]
- "major"."department": The name of the department that offers the major
[…]
- "member"."position": The position the member holds in the club
[…]
- "zip_code"."city": The city to which the ZIP pertains
[…]
- "zip_code"."state": The name of the state to which the ZIP pertains
[…]

External knowledge: 'Khoa Điện tử và Công nghệ Phần mềm' là department; các thành viên đã đăng ký tương ứng với position = 'Member'

Question: Liệt kê thành phố và bang của các thành viên đã đăng ký thuộc khoa Khoa Điện tử và Công nghệ Phần mềm.
```

Câu hỏi và kiến thức ngoài được trích nguyên văn từ ViBIRD. Câu hỏi lặp từ “khoa”. Cả hai trường đều dùng tên “Khoa Điện tử và Công nghệ Phần mềm”, có nghĩa khác với “Electrical and Computer Engineering Department” trong bản tiếng Anh. Mô hình chỉ nhận bản tiếng Việt của hai trường này.

Bảng `member` có hai khóa ngoại để tra khoa trong `major` và lấy thành phố, bang từ `zip_code`. Kiến thức ngoài ánh xạ “các thành viên đã đăng ký” sang điều kiện `position = 'Member'`. Với tên khoa, phần này chỉ xác định cột `department`. Mô hình phải suy ra giá trị tiếng Anh lưu trong cột đó.

### 4.3.2. Sinh và trích xuất truy vấn SQL

Hệ thống nạp bộ điều hợp LoRA đã chọn vào mô hình gốc. Khi so sánh các cấu hình, nhóm dùng giải mã tham lam (mục 2.1.3) để loại bỏ việc lấy mẫu ngẫu nhiên. Ở mỗi bước, mô hình sinh token có xác suất cao nhất.

Với prompt ở mục 4.3.1, Qwen-SFT sinh tin nhắn `assistant` dưới đây. Ví dụ ngắt dòng theo các mệnh đề SQL.

````text
```sql
SELECT T1.city, T1.state
FROM zip_code AS T1
INNER JOIN member AS T2 ON T1.zip_code = T2.zip
INNER JOIN major AS T3 ON T2.link_to_major = T3.major_id
WHERE T3.department = 'Electrical and Computer Engineering'
AND T2.position = 'Member'
```
````

Mô hình có thể viết lại truy vấn ở cuối câu trả lời, nên hệ thống lấy câu lệnh trong khối mã hoàn chỉnh cuối cùng. Nếu thiếu khối mã hoàn chỉnh, hệ thống tìm từ khóa `SELECT` hoặc `WITH` đầu tiên. Phần SQL trích xuất dừng trước dấu chấm phẩy đầu tiên nếu có, rồi được chuẩn hóa khoảng trắng. Hệ thống lưu nguyên câu trả lời trong lịch sử hội thoại để dùng khi sửa truy vấn.

### 4.3.3. Chạy thử truy vấn trên SQLite

Mỗi lần chạy thử SQLite diễn ra ở chế độ chỉ đọc để bảo toàn dữ liệu và có giới hạn 30 giây. Nếu không trích xuất được SQL, hệ thống ghi lỗi thiếu truy vấn và chuyển sang bước phản hồi. Mục 5.1.5 nêu giới hạn thời gian khi chấm kết quả trên tập kiểm tra.

Trong mẫu `bird-dev-01429`, Qwen gốc lọc theo tên khoa `'Khoa Điện tử và Công nghệ Phần mềm'`, còn Qwen-SFT dùng `'Electrical and Computer Engineering'`. SQLite thực thi được cả hai truy vấn và trả về hai cột `city`, `state` với 0 dòng dữ liệu.

## 4.4. PHẢN HỒI THỰC THI (PHTT)

Ở mục 4.3.3, kết quả rỗng có thể đúng nếu không có thành viên nào đáp ứng yêu cầu. Một phép nối sai hoặc giá trị lọc không khớp cũng có thể cho kết quả như vậy. Hệ thống kiểm tra từng phần của truy vấn trên cơ sở dữ liệu để tìm nguyên nhân.

Từ ý tưởng Self-Debugging (Chen et al., 2024), nhóm cho mô hình sửa truy vấn dựa trên phản hồi thực thi. Với câu hỏi tiếng Việt, mô hình đôi khi chép nguyên một cụm từ vào điều kiện lọc trong khi cột cần tra cứu lại lưu giá trị tiếng Anh. Nhóm thêm các quy tắc để phát hiện dấu hiệu này trong cả truy vấn đã chạy thành công và có dữ liệu.

Hình 4.7 trình bày bốn bước của vòng sửa. Nếu kết quả có dấu hiệu bất thường và còn lượt sửa, hệ thống dùng quy tắc để tìm nguyên nhân và tra cứu thông tin trước khi yêu cầu mô hình xem lại truy vấn. Khi dừng, hệ thống dùng lịch sử thực thi để chọn câu SQL cuối cùng.

![Hình 4.7. Quy trình phản hồi thực thi và lựa chọn truy vấn cuối cùng](../hinh/hinh-4-4-phan-hoi-thuc-thi-slide-4.png)

*Hình 4.7. Quy trình phản hồi thực thi và lựa chọn truy vấn cuối cùng*

**Bảng 4.3.** Đầu vào và đầu ra của các bước phản hồi thực thi

| Bước | Đầu vào | Đầu ra |
|:---|:---|:---|
| 4.4.1. Phân tích kết quả thực thi | Truy vấn và kết quả chạy thử hoặc thông báo lỗi | Trạng thái thực thi và cảnh báo nếu có |
| 4.4.2. Chẩn đoán và tra cứu thông tin | Truy vấn, trạng thái, cảnh báo và cơ sở dữ liệu | Bằng chứng và gợi ý tìm được |
| 4.4.3. Xây dựng phản hồi và sửa truy vấn | Lịch sử hội thoại, kết quả phân tích, gợi ý và mô hình | Câu trả lời của mô hình và truy vấn được đề xuất lại |
| 4.4.4. Kiểm tra điều kiện dừng và chọn truy vấn | Truy vấn vừa đề xuất, lịch sử thực thi và số lượt sửa đã dùng | Quyết định tiếp tục hoặc truy vấn SQL cuối cùng |

### 4.4.1. Phân tích kết quả thực thi

Khi tính tỷ lệ thực thi thành công (mục 2.5.3), ba trạng thái `empty`, `null` và `ok` đều được tính là chạy thành công. Bảng 4.4 phân biệt chúng để xác định khi nào cần phản hồi trong vòng sửa.

**Bảng 4.4.** Phân loại kết quả thực thi và điều kiện kích hoạt phản hồi

| Trạng thái | Kết quả quan sát được | Gửi phản hồi khi còn lượt sửa |
|:---|:---|:---|
| `error` | Không trích xuất được SQL hoặc SQLite báo lỗi | Có |
| `timeout` | Truy vấn vượt giới hạn thời gian | Có |
| `empty` | Truy vấn trả về 0 dòng | Có |
| `null` | Có ít nhất một dòng nhưng mọi ô đều là `NULL` | Có |
| `ok` | Có ít nhất một giá trị khác `NULL` | Chỉ khi có cảnh báo |

Truy vấn ban đầu của Qwen-SFT ở mục 4.3.3 thuộc nhóm `empty`, nên hệ thống chuyển sang chẩn đoán.

Với truy vấn đếm, điều kiện lọc không khớp vẫn có thể cho một dòng kết quả. Chẳng hạn, cột `position` trong cơ sở dữ liệu `student_club` lưu giá trị `'Member'`. Dùng chuỗi tiếng Việt như dưới đây cho kết quả bằng 0.

```sql
SELECT COUNT(*) FROM member
WHERE position = 'Thành viên'
```

Hệ thống ghi nhận trạng thái `ok` vì `COUNT(*)` trả về một giá trị khác `NULL`. Hai quy tắc sau được kiểm tra lần lượt ở trạng thái này.

- Kiểm tra giá trị 0 (`zero_result`). Hệ thống gắn cờ khi kết quả chỉ có một ô mang giá trị 0. Điều kiện lọc hoặc phép nối có thể đã loại hết các dòng trước khi tính tổng hoặc đếm.
- Kiểm tra chuỗi tiếng Việt (`vi_literal`). Hệ thống tìm chuỗi có ký tự đặc trưng của tiếng Việt trong điều kiện so sánh, rồi dò giá trị khớp trong cột tương ứng. Nếu cột không lưu giá trị đó, hệ thống phát cảnh báo.

Trong ví dụ trên, `zero_result` đã phát cảnh báo nên hệ thống không kiểm tra `vi_literal`. Số 0 vẫn có thể là đáp án đúng. Sau khi xem lại, mô hình có thể giữ truy vấn ban đầu.

Hai quy tắc xuất phát từ phân tích lỗi trên tập kiểm tra trong đợt khảo sát Điều kiện A, khi prompt chưa chứa mô tả cột (mục 5.6.2). Sau đó, nhóm dùng tập kiểm định để đếm số truy vấn đúng và sai bị từng quy tắc gắn cờ rồi quyết định giữ quy tắc nào (mục 5.3.1).

### 4.4.2. Chẩn đoán nguyên nhân và tra cứu thông tin

Bước chẩn đoán dùng thư viện `sqlglot` để phân tích cấu trúc truy vấn. Hệ thống đối chiếu tên bảng và tên cột với lược đồ, đồng thời chạy truy vấn thăm dò ở chế độ chỉ đọc khi cần. Các thao tác dựa trên quy tắc và không gọi thêm mô hình ngôn ngữ.

**a. Gợi ý lược đồ (*schema hints*)**

Khi SQLite báo lỗi tên bảng hoặc tên cột, hệ thống tra tên gần giống trong lược đồ. Với cột trùng tên, gợi ý liệt kê các bảng có cột đó để mô hình xác định bảng cần dùng.

Trong mẫu `bird-dev-00012` (Phụ lục A.3), mô hình viết `Enrollment_K_12` và nhận lỗi `no such column`. Hệ thống dò thấy `Enrollment (K-12)` trong bảng `frpm`. Tên tìm được giúp mô hình khôi phục đúng khoảng trắng và dấu ngoặc.

**b. Gợi ý giá trị (*value hints*)**

CodeS và CHESS tra cứu giá trị trước khi sinh SQL (mục 1.2.2). Ở đây, hệ thống lấy cột cần tra từ điều kiện lọc của truy vấn vừa chạy. Với kết quả rỗng, toàn `NULL` hoặc có cảnh báo, hệ thống có thể gợi ý giá trị thay cho từng giá trị không khớp.

Nếu chuỗi cần tìm không có trong cột, hệ thống thử bỏ khoảng trắng ở hai đầu và so khớp không phân biệt hoa thường. Nếu vẫn chưa có kết quả khớp, hệ thống tìm giá trị chứa chuỗi đã cho. Nếu vẫn không có kết quả, hệ thống lấy mẫu các giá trị trong cột để so độ tương đồng ký tự. Khi không có giá trị đủ gần, phản hồi có thể đưa một số giá trị mẫu để mô hình thấy cách dữ liệu được lưu.

Với `bird-dev-01429`, hệ thống tìm thấy chuỗi `'Electrical and Computer Engineering'` trong tên đầy đủ `'Electrical and Computer Engineering Department'`. Tên này được lấy từ `major.department` để gợi ý cho mô hình.

**c. Chẩn đoán dựa trên quy tắc (*rule-based diagnosis*)**

Trạng thái thực thi quyết định quy tắc chẩn đoán nào được áp dụng. Khi truy vấn quá hạn, hệ thống có thể phát hiện phép nối thiếu điều kiện. Khi kết quả toàn `NULL`, hệ thống có thể kiểm tra liệu hàm tổng hợp có chạy trên tập dữ liệu rỗng hay không.

Với truy vấn trả về 0 dòng, hệ thống kiểm tra các bảng có dữ liệu rồi bỏ các điều kiện `WHERE` để thử phép nối. Nếu kết quả vẫn rỗng, hệ thống kiểm tra từng phép nối. Nếu có dữ liệu, hệ thống thử từng điều kiện lọc và có thể thử thêm tổ hợp điều kiện (Phụ lục A.4).

Với `bird-dev-01429`, nhóm giữ hai phép nối giữa `zip_code`, `member` và `major`, rồi áp dụng riêng từng điều kiện `WHERE`. Bảng 4.5 ghi số dòng SQLite trả về để minh họa ảnh hưởng của mỗi điều kiện. Trong vòng sửa, hệ thống chỉ cần kiểm tra có dòng nào thỏa mãn hay không.

**Bảng 4.5.** Số dòng trả về khi kiểm tra từng điều kiện lọc của mẫu `bird-dev-01429`

| Điều kiện áp dụng sau khi nối ba bảng | Số dòng |
|:---|---:|
| Không áp dụng điều kiện lọc | 32 |
| Chỉ lọc theo `T2.position = 'Member'` | 26 |
| Chỉ lọc theo `T3.department = 'Electrical and Computer Engineering'` | 0 |

Bỏ điều kiện về tư cách thành viên vẫn không tìm được dòng nào khớp với tên khoa mà Qwen-SFT dùng. Hệ thống ghi mã `filter_empty` và đưa vào phản hồi điều kiện không khớp cùng tên khoa tra được trong `major.department`.

### 4.4.3. Xây dựng phản hồi và sửa truy vấn

**a. Cấu trúc thông điệp phản hồi**

Khi còn lượt sửa và truy vấn cần kiểm tra lại, hệ thống ghép kết quả thực thi (mục 4.4.1) với thông tin chẩn đoán (mục 4.4.2) trong một tin nhắn `user`. Bảng 4.6 ghi các trường dùng để soạn phản hồi (*feedback prompt*) cho mẫu `bird-dev-01429`.

**Bảng 4.6.** Thông tin ghi nhận ở lần thử đầu tiên của mẫu `bird-dev-01429`

| Trường | Ý nghĩa | Giá trị trong ví dụ |
|:---|:---|:---|
| `status` | Trạng thái thực thi | `empty` |
| `error` | Thông báo lỗi | Không có |
| `n_rows` | Số dòng trả về | 0 |
| `schema_hints` | Gợi ý về tên bảng, tên cột | Không có |
| `diagnosis` | Mã chẩn đoán | `filter_empty` |
| `evidence` | Bằng chứng thu được khi kiểm tra truy vấn | Không có dòng nào khớp với điều kiện về tên khoa |
| `hints` | Gợi ý giá trị trong cơ sở dữ liệu | `Electrical and Computer Engineering Department` |

Tin nhắn mở đầu bằng kết quả thực thi và kết thúc bằng yêu cầu đối với truy vấn tiếp theo. Ở giữa, hệ thống có thể chèn gợi ý lược đồ (`<schema_hints>`), bằng chứng (`<evidence>`) và gợi ý giá trị (`<hints>`) theo thứ tự dưới đây. Hệ thống bỏ cả tiêu đề lẫn nội dung của phần không có dữ liệu.

```text
About the names in the error, from the database schema:
<schema_hints>

What the database shows:
<evidence>

Literals in your query that do not match the stored values:
<hints>
```

Với `bird-dev-01429`, mục `What the database shows` nêu điều kiện không khớp, còn mục gợi ý giá trị chứa tên khoa tìm được. Mã `filter_empty` nằm trong nhật ký. Prompt phản hồi không chứa mã này, truy vấn chuẩn hay các dòng dữ liệu trả về.

Nếu trạng thái là `ok` và có cảnh báo, hệ thống ghi lý do cảnh báo và gợi ý giá trị vào cùng mục `What the database shows`.

**b. Chỉ dẫn theo trạng thái thực thi**

Bảng 4.7 cho biết phản hồi mở đầu như thế nào ở từng trạng thái. Với `error`, hệ thống điền `<error>` bằng thông báo của SQLite. Nếu không trích xuất được SQL, hệ thống dùng câu `No SQL query found in your reply.`

**Bảng 4.7.** Thông báo gửi cho mô hình theo trạng thái thực thi

| Trạng thái | Nội dung mở đầu |
|:---|:---|
| `error` | I executed your query on the database and it failed:<br>`<error>` |
| `timeout` | I executed your query on the database and it did not finish within 30 seconds. Write a more efficient query. |
| `empty` | I executed your query on the database. It ran but returned 0 rows. |
| `null` | I executed your query on the database. It ran but returned only NULL. |
| `ok` có cảnh báo | I executed your query on the database. It ran, but the result looks wrong. |

Khi gặp `error` hoặc `timeout`, mô hình được yêu cầu sửa câu SQL để truy vấn có thể chạy và trả lời câu hỏi.

````text
Fix the query so that it answers the question. Return only the SQL query inside a ```sql code block.
````

Nếu kết quả rỗng (`empty`), toàn `NULL` (`null`) hoặc có cảnh báo (`ok`), mô hình kiểm tra lại giá trị lọc và phép nối. Chỉ dẫn cho phép giữ câu SQL nếu kết quả ban đầu đã đúng.

````text
Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
````

Hai lời nhắc dùng cùng định dạng đầu ra, nên hệ thống áp dụng một quy tắc trích xuất SQL (mục 4.3.2). Với `ok` không có cảnh báo, hệ thống dừng mà không gửi thêm prompt.

**c. Đầu vào của mô hình tại lượt sửa**

Ở lượt sửa đầu tiên, Qwen-SFT nhận bốn tin nhắn (Bảng 4.8). Câu hỏi và lược đồ cho biết mô hình cần truy vấn gì. Câu trả lời trước đó giúp mô hình xác định điều kiện cần đối chiếu với bằng chứng mới.

**Bảng 4.8.** Đầu vào của Qwen-SFT ở lượt sửa đầu tiên

| Vị trí | Vai trò (`role`) | Nội dung (`content`) |
|:---|:---|:---|
| `messages[0]` | `system` | Chỉ dẫn sinh một truy vấn SQLite và định dạng câu trả lời (mục 4.3.1) |
| `messages[1]` | `user` | Lược đồ, mô tả cột, kiến thức ngoài và câu hỏi tiếng Việt (mục 4.3.1) |
| `messages[2]` | `assistant` | Câu trả lời ban đầu của mô hình, gồm cả dấu mở và đóng khối mã SQL |
| `messages[3]` | `user` | Phản hồi thực thi đối với truy vấn ban đầu |

Hai tin nhắn đầu giữ nguyên từ lần sinh SQL ở mục 4.3. Câu trả lời và phản hồi được nối vào hội thoại của mẫu `bird-dev-01429` như dưới đây. Phần SQL ngắt dòng theo các mệnh đề.

**Câu trả lời ban đầu (`messages[2]`, `assistant`)**

````text
```sql
SELECT T1.city, T1.state
FROM zip_code AS T1
INNER JOIN member AS T2 ON T1.zip_code = T2.zip
INNER JOIN major AS T3 ON T2.link_to_major = T3.major_id
WHERE T3.department = 'Electrical and Computer Engineering'
AND T2.position = 'Member'
```
````

**Phản hồi thực thi (`messages[3]`, `user`)**

````text
I executed your query on the database. It ran but returned 0 rows.

What the database shows:
- The condition T3.department = 'Electrical and Computer Engineering' alone matches no row.

Literals in your query that do not match the stored values:
- major.department has no value 'Electrical and Computer Engineering'. Stored values include: 'Electrical and Computer Engineering Department'.

Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
````

Lần sinh đầu có hai tin nhắn đầu vào. Mỗi lần sửa thêm một câu trả lời của mô hình và một tin nhắn phản hồi, nên lượt sửa thứ nhất có bốn tin nhắn và lượt thứ hai có sáu.

**d. Đầu ra của mô hình sau khi sửa**

Truy vấn Qwen-SFT sinh trong tin nhắn `assistant` sau lượt sửa thứ nhất là

````text
```sql
SELECT T1.city, T1.state
FROM zip_code AS T1
INNER JOIN member AS T2 ON T1.zip_code = T2.zip
INNER JOIN major AS T3 ON T2.link_to_major = T3.major_id
WHERE T3.department = 'Electrical and Computer Engineering Department'
AND T2.position = 'Member'
```
````

Hệ thống tách câu lệnh theo mục 4.3.2. Qwen-SFT thêm `Department` vào tên khoa, giữ nguyên hai phép nối và điều kiện `T2.position = 'Member'`.

Hệ thống xác nhận câu SQL chưa xuất hiện trong lịch sử rồi chạy trên SQLite. Truy vấn trả về hai dòng trong Bảng 4.9.

**Bảng 4.9.** Kết quả thực thi truy vấn sau lượt sửa đầu tiên của mẫu `bird-dev-01429`

| `city` | `state` |
|:---|:---|
| Georgetown | South Carolina |
| Fargo | North Dakota |

### 4.4.4. Điều kiện dừng và lựa chọn truy vấn cuối cùng

Sau mỗi lần chạy thử và mỗi lần nhận truy vấn mới, hệ thống kiểm tra xem có cần dừng vòng sửa hay không. Khi dừng, hệ thống chọn câu SQL cuối cùng dựa trên các lần thử đã lưu.

**a. Điều kiện dừng**

Trong Hình 4.7, $r$ đếm số lượt sửa đã thực hiện và $R$ là số lượt tối đa. Lần sinh ban đầu ứng với $r = 0$. Nếu kết quả cần xem lại theo mục 4.4.1 và $r < R$, hệ thống gửi phản hồi cho mô hình rồi tăng $r$ thêm một đơn vị.

Trên tập kiểm định, từ lượt thứ ba, độ chính xác thực thi chỉ tăng nhẹ trong khi mỗi lượt vẫn cần thêm một lần gọi mô hình (mục 5.3.1). Nhóm chọn $R = 2$, tức tối đa ba lần gọi cho mỗi câu hỏi, gồm một lần sinh ban đầu và hai lượt sửa.

Sau mỗi lượt sửa, hệ thống trích xuất và chuẩn hóa khoảng trắng của SQL (mục 4.3.2) rồi so sánh chuỗi với các truy vấn trong lịch sử. Nếu chuỗi đã xuất hiện, hệ thống dùng lại trạng thái đã lưu và dừng. Với chuỗi mới, hệ thống chạy thử rồi kiểm tra kết quả theo mục 4.4.1.

**Bảng 4.10.** Các điều kiện dừng vòng sửa

| Mã | Điều kiện dừng |
|:---|:---|
| `accepted` | Truy vấn có trạng thái `ok` và không có cảnh báo |
| `unchanged` | Mô hình trả lại truy vấn vừa thử |
| `repeated` | Mô hình quay lại một truy vấn đã thử trước đó, khác truy vấn vừa thử |
| `max_rounds` | Truy vấn vẫn cần kiểm tra lại nhưng đã hết lượt sửa ($r = R$) |

**b. Lựa chọn truy vấn cuối cùng**

Hệ thống chọn đề xuất cuối cùng của mô hình nếu truy vấn chạy thành công. Khi đề xuất này có trạng thái `error` hoặc `timeout`, hệ thống tìm ngược trong lịch sử để lấy lần thực thi thành công gần nhất, kể cả khi lần đó trả về kết quả rỗng hoặc toàn `NULL`. Nếu tất cả lần thử đều thất bại, hệ thống giữ đề xuất cuối cùng. Đây là quy tắc dự phòng (*fallback*).

Với `bird-dev-01429`, lần sửa thứ nhất của Qwen-SFT trả về hai dòng, có trạng thái `ok` và không có cảnh báo. Hệ thống dừng với mã `accepted` và chọn truy vấn ở mục 4.4.3.

Với `bird-dev-01127`, truy vấn ban đầu của Qwen trả về 0 dòng. Hai lượt sửa tiếp theo lần lượt gặp lỗi không tìm thấy cột `T1.nationality` và `T1.agility`. Khi hết lượt sửa (`max_rounds`), hệ thống quay về truy vấn ban đầu vì chỉ truy vấn đó chạy thành công.

Hệ thống chọn truy vấn bằng lịch sử thực thi và không cần gọi thêm mô hình. Sau đó, bộ đánh giá mới đối chiếu kết quả với truy vấn chuẩn.

### 4.4.5. Mã giả của phương pháp phản hồi thực thi

Thuật toán 4.1 nhận mô hình, hội thoại ban đầu, truy vấn cần kiểm tra, cơ sở dữ liệu và giới hạn số lượt sửa. Dòng 3 ở lượt $r=0$ là lần chạy thử ở mục 4.3.3. Từ $r=1$, chỉ các truy vấn mới được chạy thử.

Hệ thống lưu tin nhắn trao đổi với mô hình trong hội thoại $H$. Lịch sử thực thi $T$ lưu các truy vấn theo thứ tự đã thử cùng kết quả và trạng thái. Hệ thống dùng $T$ để phát hiện truy vấn lặp và tìm lần chạy thành công gần nhất khi cần.

**Thuật toán 4.1.** Phản hồi thực thi và lựa chọn truy vấn SQL

```text
Input:  M    Mô hình ngôn ngữ
        H    Hội thoại gồm prompt và câu trả lời ban đầu
        s    Truy vấn SQL ban đầu
        D    Cơ sở dữ liệu SQLite
        R    Số lượt sửa tối đa
Output: Truy vấn SQL cuối cùng

 1  T ← []
 2  for r ← 0 to R do
 3      result ← ExecuteSQL(s, D)
 4      status ← ClassifyResult(result)
 5      warning ← ∅
 6      if status = ok then
 7          warning ← CheckSuspicion(s, result, D)
 8      T.append((s, result, status))

 9      if status = ok and warning = ∅ then
10          break                              // accepted
11      if r = R then
12          break                              // max_rounds

13      g ← DiagnoseAndRetrieve(s, result, warning, D)
14      p ← BuildFeedback(status, result, warning, g)
15      H.append((user, p))
16      y ← Generate(M, H)
17      H.append((assistant, y))
18      s_new ← ExtractSQL(y)

19      if s_new = s then
20          break                              // unchanged
21      if s_new ∈ Queries(T) then
22          s ← s_new
23          break                              // repeated
24      s ← s_new
25  end for

26  if StatusOf(s, T) ∈ {error, timeout} then
27      if HasSuccessfulQuery(T) then
28          return LastSuccessfulQuery(T)
29  return s
```

Nếu không tách được SQL, `ExecuteSQL` ở dòng 3 ghi lỗi thiếu truy vấn và bỏ qua bước chạy trên SQLite. Ở dòng 18, `ExtractSQL` trích xuất và chuẩn hóa `s_new` theo mục 4.3.2. Hệ thống sau đó so sánh truy vấn mới với truy vấn hiện tại `s` và các truy vấn đã thử.

Nếu mô hình quay lại một truy vấn cũ (`repeated`), dòng 22 gán truy vấn đó cho `s`. Khi ấy, `StatusOf(s, T)` lấy trạng thái của đúng đề xuất vừa nhận. Nếu truy vấn ở trạng thái `error` hoặc `timeout`, các dòng 26 đến 28 áp dụng quy tắc dự phòng ở mục 4.4.4.

## 4.5. QUY TRÌNH KẾT HỢP SFT VÀ PHTT

### 4.5.1. Lựa chọn bộ điều hợp và kết hợp hai phương pháp

Nhóm dùng truy vấn chuẩn để huấn luyện bộ điều hợp. Khi suy luận, hệ thống dùng bộ điều hợp đã chọn để sinh SQL và phản hồi từ lần chạy thử để yêu cầu sửa khi cần.

Mỗi mẫu SFT có một lượt trả lời chứa truy vấn SQL chuẩn (mục 4.2.1). Các lượt sửa không thuộc dữ liệu huấn luyện. Sau mỗi epoch, nhóm lưu một checkpoint của bộ điều hợp LoRA.

Với từng mô hình, nhóm chọn checkpoint có độ chính xác thực thi (EX) cao nhất trên tập kiểm định. Nhóm giữ nguyên trọng số của checkpoint đó để so sánh các giá trị $\alpha$ khi suy luận. Cả hai quyết định dựa trên EX của lần sinh đầu, trước PHTT. Checkpoint và $\alpha$ được cố định trước khi đánh giá trên tập kiểm tra.

Khi nạp bộ điều hợp đã chọn, hệ thống sinh SQL theo mục 4.3. Nếu cần sửa, hệ thống thêm phản hồi vào hội thoại và gọi lại chính mô hình đó theo Thuật toán 4.1. Các lượt sửa chỉ thay đổi lịch sử hội thoại. Trọng số gốc và tham số LoRA giữ nguyên. Truy vấn chuẩn của câu hỏi chỉ được dùng khi chấm điểm.

Để đo tác động của SFT và PHTT trên cùng câu hỏi, nhóm ghi truy vấn đầu tiên và cuối cùng từ hai lượt chạy (Bảng 4.11).

**Bảng 4.11.** Bốn cấu hình đánh giá SFT và PHTT

| Cấu hình | Mô hình sinh SQL ban đầu | Mô hình sửa SQL khi cần | Phản hồi thực thi |
|:---|:---|:---|:---:|
| Zero-shot | Mô hình gốc | Không sử dụng | Không |
| PHTT | Mô hình gốc | Mô hình gốc | Có |
| SFT | Mô hình đã tinh chỉnh | Không sử dụng | Không |
| SFT + PHTT | Mô hình đã tinh chỉnh | Mô hình đã tinh chỉnh | Có |

Hai lượt chạy dùng cùng prompt ban đầu. Truy vấn đầu tiên và truy vấn cuối cùng của lượt chạy với mô hình gốc lần lượt là đầu ra của zero-shot và PHTT. Với mô hình đã tinh chỉnh, chúng là đầu ra của SFT và SFT + PHTT. Nếu hệ thống dừng ở lần thử đầu, hai cấu hình lấy từ cùng lượt chạy nhận cùng truy vấn.

Nhóm so sánh SFT với zero-shot để đo tác động của tinh chỉnh lên lần sinh đầu. Hai cặp PHTT với zero-shot và SFT + PHTT với SFT cho biết vòng sửa thay đổi kết quả của từng mô hình như thế nào.

### 4.5.2. Mã giả của quy trình tổng thể

Trong Thuật toán 4.2, các dòng 1 đến 14 chuẩn bị mô hình và chỉ thực hiện một lần cho mỗi mô hình (Hình 4.1). Các dòng 15 đến 20 dùng lại mô hình đã nạp bộ điều hợp mỗi khi hệ thống nhận câu hỏi mới.

**Thuật toán 4.2.** Quy trình kết hợp tinh chỉnh có giám sát và phản hồi thực thi

```text
Input:  M    Mô hình ngôn ngữ gốc
        S    Tập huấn luyện
        V    Tập kiểm định
        E    Số epoch huấn luyện
        q    Câu hỏi tiếng Việt
        D    Cơ sở dữ liệu SQLite
        C    Mô tả cột
        K    Kiến thức ngoài (nếu có)
        R    Số lượt sửa tối đa
Output: Truy vấn SQL cuối cùng

    // 1. Tinh chỉnh có giám sát và lựa chọn bộ điều hợp
 1  FreezeBaseModel(M)
 2  adapter ← InitializeLoRA(M)
 3  checkpoints ← []
 4  for epoch ← 1 to E do
 5      for each batch B in S do
 6          X, Y ← PrepareTrainingBatch(B)
 7          L ← MaskedCrossEntropy(M, adapter, X, Y)
 8          adapter ← UpdateLoRA(adapter, L)
 9      end for
10      checkpoints.append(SaveCheckpoint(adapter))
11  end for
12  adapter* ← SelectCheckpointByEX(M, checkpoints, V)
13  α* ← SelectAlphaByEX(M, adapter*, V)
14  M' ← LoadAdapter(M, adapter*, α*)

    // 2. Sinh truy vấn SQL ban đầu
15  P ← BuildPrompt(q, D, C, K)
16  y ← Generate(M', P)
17  H ← P + [(assistant, y)]
18  s ← ExtractSQL(y)

    // 3. Phản hồi thực thi và lựa chọn truy vấn
19  s_final ← ExecutionFeedback(M', H, s, D, R)
20  return s_final
```

Biến `adapter` là tập các cặp ma trận $A_l$ và $B_l$ tại những lớp được chọn. Dòng 6 gọi `PrepareTrainingBatch` để tạo đầu vào $X$ gồm `input_ids` và `attention_mask`, cùng nhãn $Y$ lấy từ `labels` (mục 4.2.1). Dòng 7 tính mất mát tại các token có nhãn hợp lệ. Dòng 8 cập nhật bộ điều hợp một lần sau khi tích lũy gradient cho cả lô $B$ (mục 4.2.2). Các dòng 12 đến 14 chọn checkpoint và hệ số $\alpha$ trên tập kiểm định rồi nạp bộ điều hợp vào mô hình gốc.

Ở dòng 17, hệ thống thêm câu trả lời $y$ vào danh sách tin nhắn $P$ để tạo hội thoại $H$. Dòng 19 chuyển $H$, truy vấn $s$ đã trích xuất, cơ sở dữ liệu $D$ và giới hạn $R$ cho Thuật toán 4.1. Nếu cần sửa, mô hình $M'$ ở dòng 16 cũng là mô hình nhận phản hồi. Quy trình trả về câu SQL cuối cùng cho câu hỏi $q$.
