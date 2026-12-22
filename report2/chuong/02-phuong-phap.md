# CHƯƠNG 2: PHƯƠNG PHÁP ĐỀ XUẤT

Cho cơ sở dữ liệu SQLite $D$, mô tả cột $C$, câu hỏi tiếng Việt $q$ và kiến thức ngoài $K$ (nếu có). Yêu cầu tìm truy vấn $s$ sao cho khi chạy trên $D$, kết quả của $s$ trả lời đúng $q$. Truy vấn chuẩn không được cho trước, nên hệ thống chỉ có thể dựa vào kết quả chạy $s$ để đoán $s$ có sai hay không.

Gọi $M$ là mô hình ngôn ngữ gốc. Phương pháp gồm ba bước (Hình 2.1):

- (1) Tinh chỉnh mô hình: huấn luyện $M$ trên các cặp câu hỏi tiếng Việt và truy vấn chuẩn, thu được mô hình $M'$. Bước này chỉ làm một lần.
- (2) Sinh truy vấn SQL: với mỗi câu hỏi $q$, mô hình $M'$ viết truy vấn $s$. Hệ thống chạy thử $s$ trên $D$.
- (3) Phản hồi thực thi: nếu kết quả chạy có dấu hiệu sai, hệ thống tìm nguyên nhân, gửi thông tin cho $M'$ và yêu cầu viết lại. Việc này lặp lại tối đa $R$ lượt.

![Hình 2.1. Kiến trúc tổng thể của hệ thống Text-to-SQL kết hợp SFT và PHTT](../hinh/hinh-2-1-kien-truc-tong-the.png)

*Hình 2.1. Kiến trúc tổng thể của hệ thống Text-to-SQL kết hợp SFT và PHTT*

Chẳng hạn, với câu hỏi về số người giữ chức vụ thành viên ở phần Mở đầu, giả sử ở bước 2 mô hình viết `position = 'Thành viên'` và truy vấn trả về 0. Ở bước 3, hệ thống báo cho mô hình rằng cột `position` không có giá trị `'Thành viên'`, và các giá trị đang có gồm `'Member'`, `'President'`, … Mô hình sửa điều kiện lọc thành `position = 'Member'` và truy vấn trả về 26.

## 2.1. BƯỚC 1: TINH CHỈNH MÔ HÌNH (SFT)

### 2.1.1. Mục tiêu, đầu vào và đầu ra

Ở mục 1.1.2, truy vấn trả về 973 không có dấu hiệu nào nên bước 3 không yêu cầu sửa. Với những câu như vậy, đáp án chỉ đúng khi mô hình viết đúng ngay từ lần đầu. Mục tiêu của bước 1 là tăng số câu đúng ở lần viết này.

- Đầu vào: mô hình gốc $M$, tập huấn luyện $S$ và tập kiểm định $V$. Mỗi mẫu trong $S$ và $V$ gồm câu hỏi $q$, cơ sở dữ liệu $D$, mô tả cột $C$, kiến thức ngoài $K$ (nếu có) và truy vấn chuẩn.
- Đầu ra: mô hình $M'$, gồm $M$ giữ nguyên trọng số và phần tham số học thêm $\theta$, gọi là *bộ điều hợp LoRA*.

Tập $S$ dùng để học $\theta$. Tập $V$ không dùng để học, mà để chọn phiên bản $\theta$ cho EX cao nhất trong các phiên bản được lưu khi huấn luyện. Trong Hình 2.2, truy vấn chuẩn (ô “SQL chuẩn”) không nằm trong prompt mà là phần mô hình phải học cách viết ra.

![Hình 2.2. Tinh chỉnh có giám sát bằng LoRA](../hinh/hinh-4-2-sft-lora-slide-2.png)

*Hình 2.2. Tinh chỉnh có giám sát bằng LoRA*

### 2.1.2. Cách tiếp cận và lý do chọn

ViBIRD có sẵn các cặp câu hỏi tiếng Việt và truy vấn chuẩn, nên có thể dạy mô hình trực tiếp từ các cặp này. Mỗi mẫu huấn luyện chỉ có một câu trả lời là truy vấn chuẩn, không có các lượt sửa của PHTT. Nhờ vậy, SFT và PHTT độc lập với nhau và đo riêng được.

Vấn đề còn lại là bộ nhớ, vì đề tài chỉ dùng một GPU. LoRA giảm số tham số phải học như sau. Xét một lớp tuyến tính có ma trận trọng số $W_0$ cỡ $d \times k$. Giữ cố định $W_0$, chỉ học hai ma trận $B$ cỡ $d \times r$ và $A$ cỡ $r \times k$. Trọng số của lớp khi đó là

$$
W = W_0 + \frac{\alpha}{r}BA.
$$

Số tham số cần học giảm từ $dk$ xuống $r(d+k)$. Với $d = k = 1.000$ và $r = 16$, con số này giảm từ 1.000.000 xuống 32.000. Trên thực tế, phần cần học chiếm 0,53% số tham số ở Qwen và 0,44% ở Gemma (Bảng 3.4).

Tỉ số $\alpha/r$ quyết định phần học thêm $BA$ ảnh hưởng mạnh hay yếu đến mô hình. Với $r = 16$, chọn $\alpha = 32$ thì $BA$ được nhân 2, còn chọn $\alpha = 16$ thì được nhân 1. Ban đầu $B = 0$ nên $W = W_0$, tức là việc huấn luyện bắt đầu từ đúng mô hình gốc. Hình 2.3 vẽ trường hợp $k = d$.

<p align="center">
  <img src="../hinh/hinh-2-1-lora.png" width="360" alt="Hình 2.3. Hai nhánh tính toán của một lớp tuyến tính sử dụng LoRA">
</p>

*Hình 2.3. Hai nhánh tính toán của một lớp tuyến tính sử dụng LoRA*

*Nguồn: [Hu et al. (2022), Hình 1](https://arxiv.org/pdf/2106.09685#page=1).*

### 2.1.3. Cách thực hiện

#### a. Xác định đầu vào và nhãn huấn luyện

Xét mẫu `bird-train-05001` trên cơ sở dữ liệu `olympics`. Câu hỏi là “Nêu tên môn thể thao có id 19.”, kiến thức ngoài là “tên môn thể thao tương ứng với sport_name”. Mẫu này được viết thành một hội thoại gồm ba tin nhắn (mẫu đầy đủ ở Phụ lục A.1):

- (1) `system`: yêu cầu viết đúng một truy vấn SQLite, giữ nguyên tên bảng, tên cột và giá trị trong $D$.
- (2) `user`: lược đồ của cả 11 bảng, mô tả cột, kiến thức ngoài và câu hỏi.
- (3) `assistant`: truy vấn chuẩn `SELECT sport_name FROM sport WHERE id = 19`, đặt trong khối mã SQL.

Truy vấn chuẩn chỉ dùng bảng `sport`, nhưng tin nhắn (2) vẫn chứa cả 11 bảng. Lý do là khi trả lời câu hỏi mới, hệ thống không biết trước cần bảng nào, nên lúc huấn luyện mô hình cũng phải tự tìm ra bảng `sport`.

Hội thoại được đổi thành dãy token. Tin nhắn (1) và (2) là phần cho trước, mô hình không cần học cách viết lại. Vì vậy chỉ các token của câu trả lời được tính sai số. Trong Hình 2.4, đó là 17 token từ vị trí 1066 đến 1082, gồm khối mã SQL và token kết thúc lượt.

![Hình 2.4. Mã hóa đầu vào và tạo nhãn huấn luyện cho mẫu bird-train-05001](../hinh/hinh-4-3-input-ids-loss-mask.png)

*Hình 2.4. Mã hóa đầu vào và tạo nhãn huấn luyện cho mẫu `bird-train-05001`*

Ba dãy số trong hình ghi lại thông tin này:

- `input_ids`: mã của từng token trong hội thoại.
- `attention_mask`: bằng 1 ở token thật, bằng 0 ở token đệm thêm vào cuối cho đủ độ dài. Mẫu này có năm token đệm, hình chỉ vẽ token đầu tiên ở vị trí 1084.
- `labels`: bằng mã token ở 17 vị trí trên, bằng `-100` ở các vị trí còn lại. Vị trí có nhãn `-100` không được tính sai số.

#### b. Huấn luyện bộ điều hợp LoRA

Mỗi lớp được gắn LoRA có đầu ra là

$$
h = W_0x + \frac{\alpha}{r}BA\,\operatorname{Dropout}(x),
$$

trong đó $x$ là đầu vào của lớp. Dropout tắt ngẫu nhiên 5% giá trị của $x$ trên nhánh LoRA để giảm học vẹt, và chỉ dùng khi huấn luyện. Đề tài gắn LoRA vào bảy lớp tuyến tính trong mỗi khối của mô hình, đặt $r = 16$ và $\alpha = 32$ (Bảng 3.4). Bộ điều hợp $\theta$ gồm mọi ma trận $A$, $B$ của các lớp này.

Trở lại mẫu ở phần a. Tại mỗi vị trí, mô hình chỉ được xem các token từ đầu đến vị trí đó rồi đoán token kế tiếp. Ở vị trí 1068, mô hình thấy phần mở khối mã và phải đoán token ở vị trí 1069, tức `SELECT` (Hình 2.5). Nếu đoán sai, ở vị trí sau mô hình vẫn được xem token đúng `SELECT`, không phải token mình đã đoán. Cách huấn luyện này gọi là *teacher forcing*.

Gọi $p$ là xác suất mô hình gán cho token đúng. Sai số tại vị trí đó là $-\ln p$. Nếu $p = 0{,}9$ thì sai số khoảng $0{,}11$, còn nếu $p = 0{,}1$ thì sai số khoảng $2{,}30$. Mẫu trên có 17 token được chấm, nên có 17 sai số như vậy.

![Hình 2.5. Cơ chế Causal Mask khi dự đoán token tiếp theo](../hinh/hinh-4-4-causal-mask.png)

*Hình 2.5. Cơ chế Causal Mask khi dự đoán token tiếp theo*

Tham số được cập nhật sau mỗi nhóm $J = 16$ mẫu. Với mẫu thứ $i$ trong nhóm, gọi $I_i$ là tập vị trí có nhãn khác `-100` và $p_{i,t}$ là xác suất mô hình gán cho token đúng ở vị trí $t$. Hàm mất mát là trung bình sai số trên mọi token được chấm của cả nhóm:

$$
\mathcal{L} = -\frac{1}{N}\sum_{i=1}^{J}\sum_{t\in I_i}\ln p_{i,t}, \qquad N = \sum_{i=1}^{J}|I_i|.
$$

Do chia cho tổng số token $N$, mỗi token có trọng số bằng nhau, dù nằm trong truy vấn ngắn hay dài.

Để vừa bộ nhớ GPU, hệ thống tính gradient lần lượt cho từng mẫu rồi cộng lại. Đủ 16 mẫu, gradient được giới hạn độ lớn (chuẩn $\ell_2$ tối đa bằng 1) và bộ tối ưu AdamW cập nhật $A$, $B$. Trọng số gốc $W_0$ không đổi (Hình 2.6).

![Hình 2.6. Tính hàm mất mát và cập nhật LoRA](../hinh/hinh-4-5-loss-lora.png)

*Hình 2.6. Tính hàm mất mát và cập nhật LoRA*

#### c. Lựa chọn checkpoint và hệ số LoRA

Mô hình được huấn luyện qua hai epoch, tức là học hết tập $S$ hai lần. Cuối mỗi epoch, hệ thống lưu lại $\theta$, gọi là một *checkpoint*. Như vậy có hai checkpoint để chọn.

Hàm mất mát không đủ để chọn, vì nó so từng token với truy vấn chuẩn. Chẳng hạn, hai truy vấn sau cho cùng kết quả 26:

- (a) `SELECT COUNT(*) FROM member WHERE position = 'Member'`
- (b) `SELECT COUNT(*) FROM member AS T1 WHERE T1.position = 'Member'`

Nếu truy vấn chuẩn là (a), hàm mất mát vẫn tính sai số cho mô hình có xu hướng viết (b), dù (b) trả lời đúng. Vì vậy đề tài chọn theo EX trên tập kiểm định $V$, tính ở lần viết đầu tiên, chưa có PHTT. Việc chọn gồm hai bước:

- (1) Giữ $\alpha = 32$ như lúc huấn luyện, chọn checkpoint có EX cao hơn. Ký hiệu checkpoint này là $c^*$.
- (2) Với checkpoint $c^*$, thử $\alpha = 16$ và $\alpha = 32$, chọn giá trị có EX cao hơn. Ký hiệu giá trị này là $\alpha^*$. Bước này không cần huấn luyện lại, vì $\alpha$ chỉ thay đổi mức ảnh hưởng của $BA$ (mục 2.1.2).

Nạp $c^*$ với hệ số $\alpha^*$ vào $M$ thì được $M'$. Từ đó $M'$ được giữ cố định khi đánh giá trên tập kiểm tra. Giá trị chọn được cho từng mô hình nằm ở mục 3.2.2a.

## 2.2. BƯỚC 2: SINH TRUY VẤN SQL

### 2.2.1. Mục tiêu, đầu vào và đầu ra

Bước 1 chỉ làm một lần. Từ bước 2, mọi việc được lặp lại cho từng câu hỏi mới. Mục tiêu của bước 2 là có được truy vấn đầu tiên $s$ và biết $s$ chạy ra kết quả gì.

- Đầu vào: câu hỏi $q$, cơ sở dữ liệu $D$, mô tả cột $C$, kiến thức ngoài $K$ (nếu có) và mô hình $M'$.
- Đầu ra: truy vấn $s$, kết quả chạy $s$ trên $D$ (các dòng dữ liệu hoặc thông báo lỗi), và hội thoại $H$ gồm prompt cùng câu trả lời của mô hình.

Bước 3 dùng kết quả chạy để tìm dấu hiệu sai, và viết tiếp vào $H$ khi cần mô hình sửa (Hình 2.7).

![Hình 2.7. Quy trình sinh và chạy thử truy vấn SQL](../hinh/hinh-4-3-sinh-truy-van-sql-slide-3.png)

*Hình 2.7. Quy trình sinh và chạy thử truy vấn SQL*

### 2.2.2. Cách tiếp cận và lý do chọn

Prompt chứa toàn bộ lược đồ. Nếu lọc trước các bảng liên quan thì prompt ngắn hơn. Tuy nhiên, khi lọc nhầm thì mô hình không còn cách nào viết đúng. Chẳng hạn, câu hỏi ở Bảng 1.1 cần hai bảng `satscores` và `schools`. Nếu bước lọc bỏ mất `schools`, mô hình không thấy cột `Virtual` nên không thể lọc trường trực tuyến. Vì vậy đề tài giữ lại mọi bảng.

Prompt cũng kèm mô tả cột. Tên cột như `A2` không cho biết cột lưu gì, nên mô hình cần mô tả để chọn đúng cột.

Đề tài không thêm ví dụ few-shot. Trên tập $V$, với prompt chưa có mô tả cột, thêm ví dụ làm EX của Qwen giảm ở cả ba cách chọn ví dụ. Với Gemma, cách tốt nhất chỉ đúng thêm một câu (Phụ lục A.6).

Mô hình gốc $M$ và mô hình đã tinh chỉnh $M'$ nhận cùng một prompt. Do đó, khi so sánh hai mô hình ở Chương 3, chênh lệch không đến từ prompt.

### 2.2.3. Cách thực hiện

#### a. Xây dựng prompt

Prompt $P$ gồm hai tin nhắn `system` và `user`, giống hai tin nhắn đầu của mẫu huấn luyện ở mục 2.1.3a. Khác biệt duy nhất là không có tin nhắn `assistant`, vì truy vấn là thứ mô hình phải viết. Nếu câu hỏi không có kiến thức ngoài, chỗ đó ghi “Không có thông tin.”. Mẫu đầy đủ nằm ở Phụ lục A.1.

#### b. Sinh và trích xuất truy vấn SQL

Mô hình trả về văn bản $y = M'(P)$. Văn bản này có thể chứa lời giải thích, hoặc nhiều truy vấn nếu mô hình tự sửa giữa chừng. Hệ thống tách ra một truy vấn $s$ như sau:

- (1) Lấy khối mã SQL cuối cùng trong $y$, vì bản sửa thường nằm ở cuối. Nếu không có khối mã nào, lấy từ chữ `SELECT` hoặc `WITH` đầu tiên trở đi.
- (2) Nếu có dấu chấm phẩy, chỉ giữ phần đứng trước dấu chấm phẩy đầu tiên, vì mỗi lần SQLite chỉ chạy một câu lệnh.

Toàn bộ $y$ được lưu vào hội thoại $H = P + [(\text{assistant}, y)]$. Nhờ vậy, nếu phải sửa ở bước 3, mô hình vẫn thấy câu trả lời cũ của mình.

#### c. Chạy thử truy vấn trên SQLite

Truy vấn $s$ do mô hình viết nên có thể sai theo cách gây hại. Hệ thống đặt hai giới hạn khi chạy:

- Chỉ đọc: $s$ không thể sửa hoặc xóa dữ liệu trong $D$.
- Tối đa 30 giây: truy vấn chạy quá thời gian này bị dừng. Ví dụ, bảng `satscores` có 2.269 dòng, bảng `schools` có 17.686 dòng. Nếu mô hình quên điều kiện `cds = CDSCode`, SQLite phải ghép mỗi dòng của bảng này với mọi dòng của bảng kia, tức hơn 40 triệu cặp.

Nếu không tách được truy vấn nào từ $y$, hệ thống ghi nhận là lỗi và chuyển sang bước 3, không chạy SQLite.

## 2.3. BƯỚC 3: PHẢN HỒI THỰC THI (PHTT)

### 2.3.1. Mục tiêu, đầu vào và đầu ra

Sau bước 2, hệ thống có truy vấn $s$ và kết quả chạy của nó. Mục tiêu của bước 3 là phát hiện những truy vấn có dấu hiệu sai và giúp mô hình sửa lại.

- Đầu vào: mô hình $M'$, hội thoại $H$, truy vấn $s$ cùng kết quả chạy, cơ sở dữ liệu $D$ và số lượt sửa tối đa $R$.
- Đầu ra: truy vấn SQL cuối cùng.

Qua các lượt sửa, hệ thống ghi lại mọi truy vấn đã thử và kết quả của chúng vào lịch sử $T$. Truy vấn cuối cùng được chọn dựa trên $T$ (Hình 2.8).

<p align="center">
  <img src="../hinh/hinh-2-8-phan-hoi-thuc-thi.png" width="530" alt="Hình 2.8. Quy trình phản hồi thực thi và lựa chọn truy vấn cuối cùng">
</p>

*Hình 2.8. Quy trình phản hồi thực thi và lựa chọn truy vấn cuối cùng*

### 2.3.2. Cách tiếp cận và lý do chọn

PHTT chỉ yêu cầu sửa khi có dấu hiệu sai. Một cách khác là yêu cầu mô hình xem lại mọi truy vấn. Nhóm đã thử cách này trên tập kiểm định: số lần gọi tăng từ khoảng 1,2 lên hơn 2 lần mỗi câu, trong khi 14 câu vốn đúng của Qwen và 11 câu của Gemma bị sửa thành sai (mục 3.2.2c). Vì vậy, nếu kết quả chạy không có dấu hiệu sai, hệ thống giữ nguyên truy vấn.

Phản hồi có kèm gợi ý lấy từ cơ sở dữ liệu. Self-Debugging (Chen et al., 2024) cũng cho mô hình xem kết quả chạy để tự sửa. Tuy nhiên, chỉ biết `position = 'Thành viên'` trả về 0 thì mô hình vẫn chưa biết phải thay bằng giá trị nào. Hệ thống tra thêm các giá trị có trong cột `position` rồi gửi kèm.

Việc phát hiện lỗi, tìm nguyên nhân, tra gợi ý và soạn phản hồi do chương trình thực hiện theo quy tắc, không gọi mô hình ngôn ngữ. Nhờ vậy, mỗi lượt sửa chỉ tốn một lần gọi mô hình.

### 2.3.3. Cách thực hiện

#### a. Phân tích kết quả thực thi

Kết quả chạy truy vấn được xếp vào một trong năm trạng thái ở Bảng 2.1. Trừ dòng `timeout`, các ví dụ đều lấy trên cơ sở dữ liệu câu lạc bộ sinh viên ở phần Mở đầu.

**Bảng 2.1.** Phân loại kết quả thực thi và điều kiện kích hoạt phản hồi

| Trạng thái | Kết quả chạy | Ví dụ | Yêu cầu sửa |
|:---|:---|:---|:---|
| `error` | SQLite báo lỗi, hoặc không tách được truy vấn | Gọi cột `role` không tồn tại | Có |
| `timeout` | Quá 30 giây | Nối hai bảng lớn mà thiếu điều kiện nối | Có |
| `empty` | 0 dòng | Lấy tên những người có `position = 'Thành viên'` | Có |
| `null` | Có dòng nhưng mọi ô đều là `NULL` | Tính tổng thu với `source = 'Tài trợ'` | Có |
| `ok` | Có ít nhất một giá trị khác `NULL` | Đếm số người trong bảng `member` | Chỉ khi có cảnh báo |

Bốn trạng thái đầu là dấu hiệu sai rõ ràng. Trạng thái `ok` cần xét thêm, vì truy vấn sai vẫn có thể trả về một con số. Hệ thống kiểm tra lần lượt hai quy tắc:

- (1) `zero_result`: kết quả chỉ có một ô và ô đó bằng 0. Đây là trường hợp đếm số người có `position = 'Thành viên'`.
- (2) `vi_literal`: truy vấn so sánh một cột với chuỗi tiếng Việt có dấu, mà cột đó không lưu chuỗi này. Đây là trường hợp `position <> 'Thành viên'` ở mục 1.1.3, trả về 33 thay vì 7. Quy tắc này chỉ được xét khi quy tắc (1) không áp dụng.

Nếu một trong hai quy tắc đúng, truy vấn bị gắn cảnh báo và mô hình được yêu cầu xem lại. Cảnh báo có thể nhầm, chẳng hạn khi đáp án đúng thật sự là 0. Khi đó mô hình được phép giữ nguyên truy vấn.

Hai quy tắc này được rút ra từ việc phân tích lỗi trên tập kiểm tra với prompt không có mô tả cột (Phụ lục C.1), sau đó mới được chọn trên tập kiểm định (mục 3.2.2c).

#### b. Chẩn đoán nguyên nhân và tra cứu thông tin

Muốn sửa được, mô hình cần biết chỗ nào sai và nên thay bằng gì. Hệ thống phân tích cú pháp của $s$ bằng thư viện `sqlglot`, đối chiếu với $D$, rồi tạo ra ba loại thông tin.

Gợi ý lược đồ được dùng khi SQLite báo sai tên bảng hoặc tên cột. Chẳng hạn, mô hình lọc `major_name = 'Physics'` nhưng truy vấn chỉ dùng bảng `member`, nên SQLite báo không có cột `major_name`. Hệ thống tìm thấy cột này ở bảng `major` và nhắc mô hình nối thêm bảng đó. Nếu không bảng nào có cột cần tìm, hệ thống đưa ra các tên gần giống, nếu có. Ở mẫu `bird-dev-00012`, mô hình viết `Enrollment_K_12` và được gợi ý tên đúng là `Enrollment (K-12)` (Phụ lục A.3).

Gợi ý giá trị được dùng khi kết quả rỗng, toàn `NULL`, hoặc có cảnh báo. Hệ thống lấy từng chuỗi trong điều kiện lọc và tìm trong cột tương ứng theo thứ tự sau, dừng ở mức đầu tiên có kết quả:

- (1) Giá trị chỉ khác chữ hoa, chữ thường hoặc khoảng trắng ở hai đầu. Ví dụ, `'member'` được gợi ý thành `'Member'`.
- (2) Giá trị có chứa chuỗi cần tìm.
- (3) Giá trị có nhiều ký tự giống chuỗi cần tìm.
- (4) Nếu vẫn không có, lấy tối đa năm giá trị trong cột làm mẫu. Ví dụ, với `'Thành viên'`, hệ thống gửi `'Member'`, `'Inactive'`, `'President'`, `'Vice President'`, `'Treasurer'`.

Chẩn đoán cho biết phần nào của truy vấn gây ra vấn đề. Giả sử truy vấn tìm người có `position = 'Thành viên'` và `t_shirt_size = 'Large'`, kết quả là 0 dòng. Hệ thống chạy riêng từng điều kiện và thấy chỉ điều kiện `position = 'Thành viên'` là không khớp dòng nào. Với truy vấn quá 30 giây, hệ thống kiểm tra xem có phép nối nào thiếu điều kiện không. Danh sách đầy đủ nằm ở Phụ lục A.4.

#### c. Xây dựng phản hồi và sửa truy vấn

Gọi $n$ là số lượt sửa đã dùng. Nếu $n < R$, hệ thống ghép các thông tin ở phần b thành một tin nhắn và gửi cho mô hình. Với truy vấn đếm số người có `position = 'Thành viên'`, tin nhắn là:

````text
I executed your query on the database. It ran, but the result looks wrong.

What the database shows:
- The result is a single 0. If the question expects a non-zero count or total, a filter or join probably does not match the stored data.
- The condition position = 'Thành viên' alone matches no row.
- member.position has no value 'Thành viên'. Stored values include: 'Member', 'Inactive', 'President', 'Vice President', 'Treasurer'.

Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
````

Tin nhắn nào cũng gồm ba phần theo thứ tự này:

- (1) Truy vấn chạy ra sao: câu mở đầu thay đổi theo trạng thái, như ở Bảng 2.2.
- (2) Cơ sở dữ liệu cho thấy gì: đây là các gợi ý và chẩn đoán ở phần b. Nếu không có thông tin nào thì bỏ qua phần này.
- (3) Cần làm gì: với `error` và `timeout`, truy vấn chắc chắn phải sửa. Với các trạng thái khác, mô hình được phép giữ nguyên truy vấn nếu tin rằng kết quả đã đúng.

Tin nhắn không chứa truy vấn chuẩn hay kết quả của truy vấn chuẩn. Mọi thông tin đều lấy từ truy vấn của mô hình và từ $D$.

**Bảng 2.2.** Thông báo gửi cho mô hình theo trạng thái thực thi

| Trạng thái | Nội dung mở đầu |
|:---|:---|
| `error` | I executed your query on the database and it failed:<br>`<error>` |
| `timeout` | I executed your query on the database and it did not finish within 30 seconds. Write a more efficient query. |
| `empty` | I executed your query on the database. It ran but returned 0 rows. |
| `null` | I executed your query on the database. It ran but returned only NULL. |
| `ok` có cảnh báo | I executed your query on the database. It ran, but the result looks wrong. |

Tin nhắn được nối vào cuối hội thoại $H$, nên mô hình thấy cả câu hỏi, truy vấn cũ và phản hồi. Mô hình viết câu trả lời mới, từ đó hệ thống tách ra truy vấn mới $s'$ như ở mục 2.2.3b.

#### d. Điều kiện dừng và lựa chọn truy vấn cuối cùng

Đề tài đặt $R = 2$ (mục 3.2.2c). Như vậy mỗi câu hỏi gọi mô hình tối đa ba lần: một lần viết và hai lượt sửa. Vòng sửa có thể dừng sớm hơn. Các trường hợp dừng được liệt kê ở Bảng 2.3, trong đó $s$ là truy vấn vừa chạy, $s'$ là truy vấn mô hình viết lại, $T$ là lịch sử các truy vấn đã chạy.

**Bảng 2.3.** Các điều kiện dừng vòng sửa

| Mã | Khi nào dừng | Vì sao dừng |
|:---|:---|:---|
| `accepted` | $s$ có trạng thái `ok` và không có cảnh báo | Không còn dấu hiệu sai |
| `unchanged` | $s'$ giống hệt $s$ | Mô hình giữ ý kiến của mình |
| `repeated` | $s'$ khác $s$ nhưng đã có trong $T$ | Mô hình quay lại truy vấn cũ, sửa tiếp sẽ lặp vòng |
| `max_rounds` | $s$ vẫn có dấu hiệu sai nhưng $n = R$ | Hết lượt sửa |

Khi dừng, hệ thống nộp truy vấn sau cùng của mô hình. Có một ngoại lệ: nếu truy vấn này báo lỗi hoặc quá thời gian, mà trong $T$ có truy vấn chạy được, thì nộp truy vấn chạy được gần nhất.

Mẫu `bird-dev-01127` rơi vào ngoại lệ này. Truy vấn đầu tiên của Qwen trả về 0 dòng. Hai lượt sửa sau đều gọi cột không tồn tại (`T1.nationality`, rồi `T1.agility`) nên báo lỗi. Hết lượt sửa, hệ thống nộp lại truy vấn đầu tiên.

#### e. Minh họa trọn vòng trên mẫu `bird-dev-01429`

Mẫu này thuộc cơ sở dữ liệu câu lạc bộ sinh viên. Câu hỏi là “Liệt kê thành phố và bang của các thành viên đã đăng ký thuộc khoa Khoa Điện tử và Công nghệ Phần mềm.” Kiến thức ngoài cho biết tên khoa nằm ở cột `department`, còn thành viên đã đăng ký có `position = 'Member'`. Trong dữ liệu, khoa này có tên `'Electrical and Computer Engineering Department'`.

Ở lần viết đầu ($n = 0$), Qwen-SFT nối đúng ba bảng nhưng ghi thiếu chữ `Department`:

```sql
SELECT T1.city, T1.state
FROM zip_code AS T1
INNER JOIN member AS T2 ON T1.zip_code = T2.zip
INNER JOIN major AS T3 ON T2.link_to_major = T3.major_id
WHERE T3.department = 'Electrical and Computer Engineering'
AND T2.position = 'Member'
```

Truy vấn trả về 0 dòng, trạng thái `empty`, nên hệ thống yêu cầu sửa.

Để tìm nguyên nhân, hệ thống giữ nguyên các phép nối và thử từng điều kiện lọc. Kết quả ở Bảng 2.4 cho thấy điều kiện về tên khoa làm mất hết dữ liệu.

**Bảng 2.4.** Số dòng trả về khi kiểm tra từng điều kiện lọc của mẫu `bird-dev-01429`

| Điều kiện áp dụng sau khi nối ba bảng | Số dòng |
|:---|---:|
| Không áp dụng điều kiện lọc | 32 |
| Chỉ lọc theo `T2.position = 'Member'` | 26 |
| Chỉ lọc theo `T3.department = 'Electrical and Computer Engineering'` | 0 |

Tiếp theo, hệ thống tra giá trị. Trong cột `department` có một giá trị chứa chuỗi mô hình đã viết. Tin nhắn gửi cho mô hình có dòng:

```text
- major.department has no value 'Electrical and Computer Engineering'. Stored values include: 'Electrical and Computer Engineering Department'.
```

Ở lượt sửa thứ nhất ($n = 1$), mô hình thay đúng tên khoa và giữ nguyên phần còn lại. Truy vấn mới trả về hai dòng, trùng với kết quả của truy vấn chuẩn: Georgetown, South Carolina và Fargo, North Dakota. Trạng thái là `ok`, không có cảnh báo, nên vòng sửa dừng với mã `accepted`.

Với cùng câu hỏi này, Qwen gốc lọc theo nguyên chuỗi `'Khoa Điện tử và Công nghệ Phần mềm'`. Không có giá trị nào gần giống chuỗi này, nên hệ thống chỉ gửi được năm tên khoa làm mẫu, và khoa cần tìm không nằm trong đó. Mô hình chọn nhầm một khoa khác, truy vấn trả về năm dòng và vòng sửa dừng với kết quả sai. Ở mẫu này, nhờ SFT mà truy vấn đầu tiên đủ gần để PHTT tìm ra giá trị đúng.

### 2.3.4. Điểm cải tiến

Vòng sửa cơ bản chạy thử truy vấn, gửi lỗi hoặc kết quả cho mô hình rồi yêu cầu viết lại. So với cách này, đề tài thêm ba điểm:

- Tra giá trị sau khi chạy thử: hệ thống chỉ tra những cột và chuỗi mà mô hình vừa dùng sai, nên phản hồi ngắn và đúng chỗ.
- Kiểm tra cả truy vấn chạy được: hai quy tắc `zero_result` và `vi_literal` phát hiện thêm một số truy vấn sai mà SQLite không báo lỗi.
- Chỉ ra điều kiện gây lỗi: hệ thống thử riêng từng điều kiện lọc và phép nối, thay vì để mô hình tự đoán.

Bảng 3.10 đo riêng phần đóng góp của từng điểm. Hai điểm đầu làm EX tăng ở cả hai mô hình. Điểm thứ ba chỉ tăng rất ít, chưa đủ để kết luận là có tác dụng.

## 2.4. MÃ GIẢ TOÀN BỘ QUY TRÌNH

Thuật toán 2.1 gồm hai phần. Dòng 1–7 là bước 1, chỉ chạy một lần. Dòng 8–10 là bước 2 và bước 3, chạy lại cho mỗi câu hỏi.

**Thuật toán 2.1.** Quy trình kết hợp tinh chỉnh có giám sát và phản hồi thực thi

```text
Đầu vào: mô hình gốc M, tập huấn luyện S, tập kiểm định V, số epoch E,
         câu hỏi tiếng Việt q, cơ sở dữ liệu D, mô tả cột C,
         kiến thức ngoài K (nếu có), số lượt sửa tối đa R
Đầu ra:  truy vấn SQL cuối cùng

    // 1. Tinh chỉnh có giám sát và chọn bộ điều hợp (chạy một lần)
 1  giữ cố định M;  khởi tạo bộ điều hợp LoRA θ
 2  for epoch = 1, 2, …, E:
 3      for mỗi nhóm J mẫu trong S:
 4          tính mất mát cross-entropy trên phần SQL và cập nhật θ
 5      lưu checkpoint của θ
 6  (c*, α*) ← checkpoint và hệ số α có EX cao nhất trên V
 7  M' ← nạp bộ điều hợp c* với hệ số α* vào M

    // 2. Sinh SQL ban đầu và chạy phản hồi thực thi
 8  P ← dựng prompt(q, D, C, K)
 9  y ← M'(P);  H ← P + [(assistant, y)];  s ← tách SQL từ y
10  return vòng lặp phản hồi(M', H, s, D, R)
```

Dòng 10 gọi vòng lặp phản hồi ở Thuật toán 2.2, với `kq` là kết quả chạy, `tt` là trạng thái (Bảng 2.1), `cb` là cảnh báo, `g` là gợi ý và `p` là tin nhắn phản hồi.

**Thuật toán 2.2.** Vòng lặp phản hồi thực thi cho một câu hỏi

```text
Đầu vào: mô hình M, hội thoại ban đầu H, truy vấn ban đầu s,
         cơ sở dữ liệu D, số lượt sửa tối đa R
Đầu ra:  truy vấn SQL cuối cùng

 1  T ← []
 2  for n = 0, 1, …, R:
 3      kq ← chạy chỉ đọc(D, s);  tt ← phân loại(kq)
 4      cb ← cảnh báo(D, s, kq) nếu tt = ok, ngược lại ∅
 5      thêm (s, kq, tt) vào T
 6      if tt = ok và cb = ∅:  dừng (accepted)
 7      if n = R:              dừng (max_rounds)
 8      g ← chẩn đoán và tra gợi ý(D, s, kq, cb)
 9      p ← soạn phản hồi(tt, kq, cb, g)
10      H ← H + [(user, p)];  y ← M(H);  H ← H + [(assistant, y)]
11      s' ← tách SQL từ y
12      if s' = s:  dừng (unchanged)
13      if s' ∈ T:  s ← s';  dừng (repeated)
14      s ← s'
15  if trạng thái của s trong T là error hoặc timeout:
16      if T có truy vấn chạy thành công:
17          return truy vấn chạy thành công gần nhất trong T
18  return s
```

Ở dòng 3, nếu không tách được truy vấn nào thì `tt` là `error`. Ở dòng 13, khi mô hình quay lại một truy vấn cũ, `s` được gán bằng truy vấn đó để dòng 15 kiểm tra đúng trạng thái của nó.
