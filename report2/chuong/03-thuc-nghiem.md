# CHƯƠNG 3: THỰC NGHIỆM PHƯƠNG PHÁP ĐỀ XUẤT

Cho hai mô hình Qwen2.5-Coder-7B và Gemma 4 E4B. Mỗi mô hình được đánh giá với bốn cấu hình: zero-shot, PHTT, SFT và SFT + PHTT. Mọi cấu hình đều được chấm bằng EX trên cùng 1.534 câu hỏi của ViBIRD. Mục 3.1 và 3.2 trình bày dữ liệu và thiết lập. Mục 3.3 dùng kết quả để trả lời bốn câu hỏi nghiên cứu.

## 3.1. CHUẨN BỊ TẬP DỮ LIỆU

### 3.1.1. Bộ dữ liệu ViBIRD và làm sạch dữ liệu

ViBIRD được tác giả chia sẵn thành hai phần. Phần train gồm 9.428 câu trên 69 cơ sở dữ liệu, dùng để huấn luyện. Phần dev gồm 1.534 câu trên 11 cơ sở dữ liệu khác, dùng để đánh giá. Mỗi câu hỏi đều có nhãn là một truy vấn chuẩn. Đề tài lấy toàn bộ phần dev làm **tập kiểm tra**, và chia phần train thành **tập huấn luyện** và **tập kiểm định** (mục 3.1.2).

EX so kết quả của mô hình với kết quả của truy vấn chuẩn, nên truy vấn chuẩn phải chạy ra kết quả đúng. Phần train có những câu không thỏa điều kiện này. Xét câu `bird-train-06431` trên cơ sở dữ liệu `retail_world`: “Mô tả của danh mục mà tofu thuộc về là gì?”. Truy vấn chuẩn là:

```sql
SELECT T1.Description
FROM Categories AS T1
INNER JOIN Products AS T2 ON T1.CategoryID = T2.CategoryID
WHERE T2.ProductName = 'tofu'
```

Cột `ProductName` lưu `'Tofu'`, viết hoa chữ T, nên truy vấn này trả về 0 dòng. Nếu mô hình viết đúng `'Tofu'`, kết quả là một dòng `Dried fruit and bean curd` và bị chấm sai.

Nhóm chạy lại 9.428 truy vấn chuẩn của phần train trên SQLite, mỗi truy vấn tối đa 30 giây, và loại 607 câu (6,4%) thuộc bốn trường hợp:

- (1) Báo lỗi (350 câu): truy vấn gọi bảng hoặc cột không tồn tại. Riêng `retail_world` có 330 câu, chẳng hạn 72 câu gọi bảng `Order Details` không có trong tệp dữ liệu.
- (2) Quá thời gian (129 câu): 125 câu vượt 30 giây ở lần chạy đầu, 4 câu vượt 30 giây khi chạy lại.
- (3) Sai giá trị lọc (103 câu): giá trị trong truy vấn khác giá trị được lưu, như `'tofu'` ở trên.
- (4) Đọc bảng rỗng (25 câu): chẳng hạn bảng `Customer` của `works_cycles` có 0 dòng. Truy vấn sai của mô hình cũng dễ trả về rỗng và được chấm đúng.

Phần train còn 8.821 câu (Hình 3.1). Tập kiểm tra giữ đủ 1.534 câu để so sánh được với các nghiên cứu khác. Cả 1.534 truy vấn chuẩn của tập này đều chạy được khi không giới hạn thời gian.

![Hình 3.1. Các bước sàng lọc và phân chia dữ liệu từ phần train của ViBIRD](../hinh/hinh-3-3-sang-loc-du-lieu.png)

*Hình 3.1. Các bước sàng lọc và phân chia dữ liệu từ phần train của ViBIRD*

### 3.1.2. Chia tập huấn luyện, kiểm định và kiểm tra

Tập kiểm tra đã có sẵn 1.534 câu. Phần train được chia thành hai tập: tập huấn luyện để dạy mô hình và tập kiểm định để chọn cấu hình (Bảng 3.1).

Phần train có nhiều câu hỏi trên cùng một cơ sở dữ liệu, chẳng hạn `disney` có 115 câu. Giả sử 100 câu được dùng để huấn luyện và 15 câu để kiểm định. Khi làm 15 câu này, mô hình đã quen các bảng và cột của `disney`. Trong thực tế, người dùng có thể hỏi trên một cơ sở dữ liệu mà mô hình chưa gặp bao giờ. Do đó, nhóm xếp cả 115 câu của `disney` vào tập kiểm định, và làm tương tự với các cơ sở dữ liệu khác: mỗi cơ sở dữ liệu chỉ thuộc một tập.

Nhóm chọn 7 cơ sở dữ liệu cho tập kiểm định. Tập này chỉ lấy khoảng 500 câu để dành phần lớn dữ liệu cho huấn luyện. Tỷ lệ các loại truy vấn trong tập này cần gần với phần train, để tập kiểm định không quá dễ hoặc quá khó. Nhóm thử 200 cách chọn ngẫu nhiên và lấy cách có tỷ lệ gần nhất (Phụ lục D). Sau khi loại các câu lỗi ở mục 3.1.1, tập kiểm định còn 551 câu (6,2%) và tập huấn luyện còn 8.270 câu (Bảng 3.2).

**Bảng 3.1.** Quy mô và vai trò của các tập dữ liệu

| Tập | Số câu hỏi | Số cơ sở dữ liệu | Vai trò |
|:---|---:|---:|:---|
| Huấn luyện | 8.270 | 62 | Chuẩn bị dữ liệu SFT và chọn ví dụ few-shot |
| Kiểm định | 551 | 7 | Chọn mô hình, cấu hình phản hồi, ví dụ few-shot, checkpoint và hệ số LoRA |
| Kiểm tra | 1.534 | 11 | Đánh giá và phân tích lỗi trên toàn bộ phần dev |

**Bảng 3.2.** Số câu theo loại truy vấn SQL ở ba tập dữ liệu

| Loại truy vấn | Ý nghĩa | Huấn luyện | Kiểm định | Kiểm tra |
|:---|:---|---:|---:|---:|
| `JOIN` | Nối bảng, không sắp xếp, gom nhóm hay lồng truy vấn | 4.602 | 311 | 843 |
| `AGG_ONLY` | Chỉ tính gộp (`COUNT`, `SUM`, `AVG`…) trên một bảng | 790 | 48 | 150 |
| `JOIN_ORDER` | Nối bảng kèm sắp xếp hoặc giới hạn số dòng | 730 | 51 | 160 |
| `GROUP_BY` | Gom nhóm bằng `GROUP BY` | 608 | 45 | 76 |
| `NESTED` | Có truy vấn con lồng nhau | 605 | 35 | 123 |
| `SELECT_WHERE` | Lọc trên một bảng bằng `WHERE` | 595 | 40 | 119 |
| `ORDER_LIMIT` | Sắp xếp hoặc giới hạn số dòng trên một bảng | 229 | 16 | 49 |
| `GROUP_HAVING` | Gom nhóm kèm điều kiện `HAVING` | 79 | 5 | 11 |
| `SET_OP` | Chủ yếu dùng phép hợp, giao hoặc trừ | 27 | 0 | 3 |
| `SIMPLE` | Chọn cột, không có điều kiện | 5 | 0 | 0 |
| **Tổng** |  | **8.270** | **551** | **1.534** |

*Loại truy vấn là nhãn có sẵn trong ViBIRD. Cột ý nghĩa do nhóm tóm tắt từ các truy vấn của từng loại.*

Tập kiểm tra còn có nhãn độ khó: 925 câu dễ, 464 câu trung bình và 145 câu khó.

### 3.1.3. Dữ liệu huấn luyện SFT

Một truy vấn chuẩn chạy được vẫn có thể trả lời sai câu hỏi. Xét câu `bird-train-00244`: “Vui lòng liệt kê họ tên đầy đủ của tất cả khách hàng nam sinh sau năm 1990.”. Truy vấn chuẩn là:

```sql
SELECT first, middle, last FROM client WHERE year > 1990
```

Truy vấn này thiếu điều kiện `sex = 'Male'`, nên trả về 1.080 khách hàng, trong đó có 550 khách hàng nữ. Kết quả đúng chỉ gồm 530 khách hàng nam. Nếu học từ câu này, mô hình sẽ học cách bỏ qua chữ “nam” trong câu hỏi.

Vì vậy, nhóm rà lại 8.270 câu của tập huấn luyện và loại 108 câu (Bảng D.1):

- (1) 66 câu có truy vấn chuẩn không khớp với câu hỏi, như ví dụ trên.
- (2) 18 câu có giá trị lọc không xuất hiện trong câu hỏi hay kiến thức ngoài, nên mô hình không có cách nào biết để viết ra.
- (3) 12 câu có kiến thức ngoài vô nghĩa, chẳng hạn chỉ ghi `FALSE;`, và câu hỏi không đủ thông tin để bù lại.
- (4) 10 câu trùng nhau hoặc mâu thuẫn nhau: cùng đầu vào nhưng khác truy vấn chuẩn.
- (5) 2 câu không xác nhận lại được kết quả khi chạy lại.

Còn lại 8.162 câu. Mỗi câu được viết thành một hội thoại có cùng dạng với prompt lúc sử dụng (mục 2.1.3a). Hội thoại dài nhất có 14.590 token, dưới giới hạn 16.384, nên không câu nào bị cắt bớt.

## 3.2. THIẾT LẬP THỰC NGHIỆM

### 3.2.1. Lựa chọn mô hình và môi trường chạy

#### a. Lựa chọn mô hình

Nhóm cho 12 mô hình trả lời 551 câu của tập kiểm định, chưa dùng PHTT hay SFT. Các mô hình có từ 3,8 đến 9,7 tỉ tham số (Phụ lục B). Mục đích của vòng này là lọc ra những mô hình viết SQL tốt nhất. Do phải chạy nhiều mô hình trên một GPU 24 GB, prompt chỉ gồm lược đồ, kiến thức ngoài và câu hỏi, chưa có mô tả cột.

Qwen2.5-Coder-7B đứng đầu với EX 58,80%, nên được chọn làm mô hình thứ nhất (Hình 3.2). Hai mô hình kế tiếp gần như ngang nhau: Gemma 4 E4B đạt 54,08% và Qwen3.5-9B đạt 52,81%, chênh 7 câu ($p=0{,}534$, kiểm định McNemar). Nhóm chọn Gemma 4 E4B, vì Qwen3.5-9B cùng họ với mô hình thứ nhất.

![Hình 3.2. EX zero-shot của 12 mô hình trên tập kiểm định](../hinh/hinh-4-1-chon-mo-hinh-tune.png)

*Hình 3.2. EX zero-shot của 12 mô hình trên tập kiểm định*

#### b. Môi trường chạy

Từ bước tinh chỉnh trở đi, prompt có thêm mô tả cột (Bảng 3.3). Ở tập kiểm tra, 300 câu hỏi (19,6%) liên quan đến cột có tên như `A2`, mà cả lược đồ lẫn kiến thức ngoài đều không cho biết cột đó lưu gì. Prompt lúc này dài hơn, có câu tới hơn 14.000 token, nên nhóm chuyển sang GPU 48 GB.

**Bảng 3.3.** Hai loại prompt trong thực nghiệm

| Nội dung | Không có mô tả cột | Có mô tả cột |
|:---|:---|:---|
| Dùng để | Lọc mô hình, thử few-shot và các thành phần đầu tiên của PHTT | Tinh chỉnh, chọn cấu hình cuối cùng, đánh giá trên tập kiểm tra |
| GPU sinh truy vấn | NVIDIA L4 24 GB | NVIDIA L40S 48 GB |

Các mô hình đều chạy bằng vLLM 0.34.0 (Kwon et al., 2023), trọng số BF16, tối đa 1.024 token cho mỗi câu trả lời. Mô hình luôn chọn token có xác suất cao nhất. GPU dùng để tinh chỉnh ghi ở Bảng 3.4.

### 3.2.2. Lựa chọn siêu tham số của từng bước

Mọi lựa chọn trong mục này đều dựa trên EX của tập kiểm định.

#### a. Bước 1: Tinh chỉnh mô hình

Qwen và Gemma được huấn luyện với cùng một cấu hình (Bảng 3.4). Quá trình này mất 4,92 giờ với Qwen và 8,04 giờ với Gemma.

Sau huấn luyện còn hai lựa chọn: checkpoint nào và hệ số $\alpha$ nào khi sử dụng. Hàm mất mát trên tập kiểm định thấp nhất ở bước 100 với Qwen và bước 300 với Gemma, sau đó tăng nhẹ (Hình 3.3). Tuy nhiên, hàm mất mát chỉ đo sai số của từng token, còn đề tài cần truy vấn cho kết quả đúng. Vì vậy, nhóm so EX của hai checkpoint cuối epoch, chọn một, rồi thử hai giá trị $\alpha$ trên checkpoint đó (Bảng 3.5).

**Bảng 3.4.** Cấu hình huấn luyện LoRA dùng chung cho Qwen và Gemma

| Tham số | Giá trị |
|:---|:---|
| Hạng $r$, hệ số $\alpha$, dropout | 16, 32, 0,05 |
| Số tham số được huấn luyện | 40,37 triệu (0,53%) ở Qwen, 34,88 triệu (0,44%) ở Gemma |
| Bộ tối ưu, tốc độ học tối đa | AdamW, $10^{-4}$ |
| Số mẫu mỗi lần cập nhật | 16 |
| Độ dài tối đa | 16.384 token |
| Số epoch | 2, mỗi epoch 511 bước cập nhật |
| GPU | Một NVIDIA A100 80 GB |

*Cấu hình đầy đủ ở Bảng B.2.*

![Hình 3.3. Hàm mất mát trên tập huấn luyện và tập kiểm định theo bước cập nhật](../hinh/hinh-4-5-loss-sft.png)

*Hình 3.3. Hàm mất mát trên tập huấn luyện và tập kiểm định theo bước cập nhật*

**Bảng 3.5.** EX (%) trên tập kiểm định theo checkpoint và hệ số $\alpha$

| Mô hình | Bước 511 | Bước 1.022 | $\alpha=16$ | $\alpha=32$ | Cấu hình được chọn |
|:---|---:|---:|---:|---:|:---|
| Qwen | **64,25** | 64,07 | 64,07 | **64,43** | bước 511, $\alpha=32$ |
| Gemma | 56,62 | **58,98** | **60,44** | 59,17 | bước 1.022, $\alpha=16$ |

*Checkpoint và $\alpha$ được so trong hai lượt chạy riêng. Vì vậy, cùng một cấu hình có thể lệch nhau 1 câu giữa hai lượt.*

Với Gemma, checkpoint bước 1.022 đúng nhiều hơn bước 511 là 13 câu, dù hàm mất mát cao hơn. Các chênh lệch còn lại đều nhỏ: ở Qwen, hai checkpoint chỉ hơn kém 1 câu và hai giá trị $\alpha$ hơn kém 2 câu; ở Gemma, hai giá trị $\alpha$ hơn kém 7 câu ($p=0{,}382$). Trong các trường hợp này, nhóm lấy cấu hình có EX cao hơn.

#### b. Bước 2: Sinh truy vấn SQL

Bước này không có tham số nào cần chọn thêm. Prompt có mô tả cột, không kèm ví dụ few-shot (mục 2.2.2), và cách sinh như ở mục 3.2.1b.

#### c. Bước 3: Phản hồi thực thi

Cách đơn giản nhất là chỉ yêu cầu sửa khi truy vấn báo lỗi hoặc quá thời gian. Khi đó EX đạt 60,44% ở Qwen và 55,54% ở Gemma. Nếu sửa thêm các truy vấn trả về rỗng hoặc toàn `NULL`, kèm gợi ý giá trị, EX tăng lên 60,98% và 57,89% (Hình 3.4).

Nếu yêu cầu xem lại mọi truy vấn, EX giảm còn 59,17% và 57,53%. Mô hình sửa hỏng 14 câu vốn đúng ở Qwen và 11 câu ở Gemma, trong khi số lần gọi tăng gấp đôi. Vì vậy, hệ thống chỉ yêu cầu sửa khi có dấu hiệu sai.

![Hình 3.4. EX trên tập kiểm định theo cấu hình phản hồi (trái) và theo số lượt sửa tối đa (phải)](../hinh/hinh-3-4-cau-hinh-phan-hoi.png)

*Hình 3.4. EX trên tập kiểm định theo cấu hình phản hồi (trái) và theo số lượt sửa tối đa (phải)*

Mỗi câu được sửa tối đa 2 lượt. Khi cho phép 4 lượt, Qwen chỉ đúng thêm 1 câu, còn Gemma không thêm câu nào.

Tiếp theo, nhóm thêm gợi ý lược đồ. Qwen đúng thêm 9 câu và không câu nào bị sửa hỏng ($p=0{,}004$), còn EX của Gemma gần như không đổi. Cấu hình này được gọi là **PHTT cơ bản**.

Các lượt thử trên dùng prompt không có mô tả cột. Nhóm chuyển sang prompt có mô tả cột, chạy lại PHTT cơ bản, rồi thêm hai cảnh báo `zero_result`, `vi_literal`. So với PHTT cơ bản trên cùng prompt này, EX tăng 1,63 điểm phần trăm ở Qwen ($p=0{,}022$) và 2,72 điểm ở Gemma ($p=0{,}0015$). Khi thêm tiếp chẩn đoán, Qwen đúng thêm 3 câu và Gemma bớt 1 câu, chưa đủ để kết luận là có tác dụng. Nhóm vẫn giữ chẩn đoán vì số lần gọi mô hình hầu như không tăng. Các lựa chọn đã thử được liệt kê ở Phụ lục A.5.

Cấu hình cuối cùng ở Bảng 3.6 được gọi là **PHTT đầy đủ**, viết tắt là PHTT trong các mục sau.

**Bảng 3.6.** Cấu hình PHTT được chọn cho thực nghiệm chính

| Thành phần | Cấu hình lựa chọn |
|:---|:---|
| Điều kiện gửi phản hồi | Lỗi, quá thời gian, kết quả rỗng, toàn `NULL` hoặc có cảnh báo |
| Quy tắc cảnh báo | `zero_result` và `vi_literal` |
| Gợi ý | Giá trị và lược đồ |
| Chẩn đoán nguyên nhân | Có |
| Số lượt sửa tối đa | 2 |

### 3.2.3. Phương pháp so sánh

#### a. Bốn cấu hình của đề tài

Mỗi mô hình được chạy hai lượt trên 1.534 câu của tập kiểm tra: một lượt dùng mô hình gốc, một lượt dùng mô hình đã tinh chỉnh. Cả hai lượt đều bật PHTT. Trong mỗi lượt, truy vấn đầu tiên là kết quả khi không có PHTT, còn truy vấn cuối cùng là kết quả khi có PHTT. Nhờ vậy, hai lượt chạy cho bốn cấu hình:

- Zero-shot và PHTT: truy vấn đầu và truy vấn cuối của mô hình gốc.
- SFT và SFT + PHTT: truy vấn đầu và truy vấn cuối của mô hình đã tinh chỉnh.

PHTT và zero-shot có chung truy vấn đầu tiên, nên chênh lệch EX giữa hai cấu hình chỉ do các lượt sửa tạo ra. SFT và SFT + PHTT cũng vậy.

#### b. Các cách làm khác để đối chứng

Với cách tự xem lại, mô hình đọc lại truy vấn của mình tối đa 2 lượt nhưng không được biết kết quả chạy. So với cách này, PHTT cho thấy kết quả chạy có giúp mô hình sửa đúng hơn không.

Với few-shot, prompt có thêm 3 ví dụ lấy ngẫu nhiên từ tập huấn luyện, mỗi ví dụ gồm câu hỏi, kiến thức ngoài (nếu có) và truy vấn chuẩn. Đây là cách phổ biến để cải thiện mô hình mà không cần huấn luyện. Các cách chọn ví dụ khác được thử ở Phụ lục A.6.

#### c. Phép so sánh cho từng câu hỏi nghiên cứu

Mỗi câu hỏi nghiên cứu ứng với một nhóm phép so sánh trên cùng 1.534 câu (Bảng 3.7). Chẳng hạn, tác dụng của SFT được đo bằng chênh lệch giữa SFT và zero-shot.

**Bảng 3.7.** Phép so sánh dùng để trả lời từng câu hỏi nghiên cứu

| Câu hỏi | Nội dung | Phép so sánh | Kết quả |
|:---|:---|:---|:---|
| RQ1 | EX của mô hình gốc, tiếng Việt so với tiếng Anh | Zero-shot trên câu hỏi tiếng Việt và trên câu gốc tiếng Anh | Mục 3.3.1, 3.3.4 |
| RQ2 | Tác dụng của PHTT | PHTT với zero-shot, tự xem lại, few-shot; thêm lần lượt từng thành phần của PHTT | Mục 3.3.1, 3.3.2, 3.3.3 |
| RQ3 | Tác dụng của SFT | SFT với zero-shot, cả về EX và tỷ lệ lỗi im lặng | Mục 3.3.3, 3.3.4 |
| RQ4 | Tác dụng khi kết hợp | SFT + PHTT với PHTT và với SFT, cả về EX và chi phí | Mục 3.3.1 |

### 3.2.4. Thước đo đánh giá

Gọi $N$ là số câu hỏi của tập kiểm tra, $N = 1.534$.

#### a. Độ chính xác thực thi (EX)

Một câu được tính là đúng nếu truy vấn của mô hình và truy vấn chuẩn trả về cùng tập dòng (Li et al., 2023). Thứ tự dòng và các dòng trùng nhau được bỏ qua, còn thứ tự cột phải giống nhau. Câu báo lỗi hoặc quá thời gian được tính là sai. Với $N_{\text{đúng}}$ là số câu đúng:

$$
\mathrm{EX}=\frac{N_{\text{đúng}}}{N}\times 100\%.
$$

#### b. Soft F1

Soft F1 cho điểm cả khi kết quả chỉ đúng một phần. Với mỗi câu, các dòng của hai kết quả được ghép theo thứ tự rồi so từng giá trị. Gọi $TP$ là phần giá trị khớp, $FP$ là phần mô hình trả về thừa, $FN$ là phần còn thiếu so với đáp án. Mỗi dòng có tổng trọng số bằng 1, chia đều cho các cột. Khi đó:

$$
\mathrm{Soft\ F1}=\frac{2\,TP}{2\,TP+FP+FN}.
$$

Chẳng hạn, đáp án là một dòng gồm tên trường và số học sinh, còn mô hình chỉ đúng tên trường. Khi đó $TP=FP=FN=0{,}5$, nên Soft F1 bằng $0{,}5$, trong khi EX tính câu này là sai. Câu báo lỗi được 0 điểm. Nếu cả hai kết quả đều rỗng thì được 1 điểm. Soft F1 của cả tập là trung bình của $N$ câu.

#### c. Tỷ lệ thực thi thành công và tỷ lệ lỗi im lặng

Gọi $N_{\text{chạy}}$ là số câu có truy vấn cuối cùng chạy xong và không báo lỗi. Gọi $N_{\text{im lặng}}$ là số câu có truy vấn đầu tiên sai nhưng không có dấu hiệu để PHTT yêu cầu sửa. Khi đó:

$$
\text{Tỷ lệ thực thi thành công}=\frac{N_{\text{chạy}}}{N}\times 100\%,
$$

$$
\text{Tỷ lệ lỗi im lặng}=\frac{N_{\text{im lặng}}}{N}\times 100\%.
$$

#### d. Cách chấm

Khi chấm trên tập kiểm tra, truy vấn của mô hình được chạy tối đa 300 giây, còn truy vấn chuẩn không bị giới hạn.

Để biết chênh lệch EX giữa hai cấu hình có phải do ngẫu nhiên hay không, nhóm dùng kiểm định McNemar trên cùng 1.534 câu (Phụ lục E). Nếu $p<0{,}05$, chênh lệch được xem là có ý nghĩa thống kê.

## 3.3. KẾT QUẢ THỰC NGHIỆM

### 3.3.1. Kết quả của phương pháp đề xuất

SFT + PHTT cho EX cao nhất ở cả hai mô hình. So với zero-shot, EX tăng từ 46,28% lên 58,02% ở Qwen và từ 54,24% lên 63,89% ở Gemma (Bảng 3.8). EX tăng ở cả ba mức độ khó, nhiều nhất ở mức trung bình (Hình 3.5).

**Bảng 3.8.** Kết quả của các cấu hình trên tập kiểm tra

| Mô hình | Cấu hình | EX (%) | KTC 95% | Soft F1 (%) | Thực thi thành công (%) | Lần gọi/câu | Token/câu |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| Qwen | Zero-shot | 46,28 | 43,80–48,79 | 49,38 | 88,20 | 1,00 | 1.975 |
|  | Few-shot | 46,61 | 44,13–49,11 | 49,57 | 86,31 | 1,00 | 2.336 |
|  | Tự xem lại | 45,37 | 42,89–47,87 | 48,41 | 88,66 | 2,22 | 4.669 |
|  | PHTT | 52,28 | 49,78–54,77 | 56,20 | 98,31 | 1,36 | 2.756 |
|  | SFT | 53,46 | 50,95–55,94 | 56,12 | 94,33 | 1,00 | 1.972 |
|  | **SFT + PHTT** | **58,02** | 55,53–60,46 | **61,28** | **98,63** | 1,25 | 2.528 |
| Gemma | Zero-shot | 54,24 | 51,74–56,72 | 56,88 | 94,59 | 1,00 | 2.137 |
|  | Few-shot | 51,43 | 48,93–53,93 | 54,03 | 94,39 | 1,00 | 2.516 |
|  | Tự xem lại | 55,80 | 53,31–58,27 | 58,38 | 97,26 | 2,25 | 5.049 |
|  | PHTT | 61,54 | 59,08–63,94 | 65,08 | 99,35 | 1,27 | 2.807 |
|  | SFT | 57,56 | 55,07–60,01 | 59,85 | 96,41 | 1,00 | 2.122 |
|  | **SFT + PHTT** | **63,89** | 61,45–66,25 | **66,77** | **99,67** | 1,22 | 2.650 |

*KTC 95% là khoảng tin cậy Wilson của EX. Few-shot dùng 3 ví dụ ngẫu nhiên. Số token tính cả đầu vào và đầu ra, theo tokenizer của từng mô hình.*

![Hình 3.5. EX theo độ khó của câu hỏi ở bốn cấu hình](../hinh/ch5-do-kho.png)

*Hình 3.5. EX theo độ khó của câu hỏi ở bốn cấu hình*

Khi chỉ dùng một cách, PHTT tốt hơn SFT ở Gemma ($p=0{,}0001$). Ở Qwen, hai cách chênh nhau 18 câu, chưa đủ để kết luận cách nào tốt hơn ($p=0{,}355$).

SFT + PHTT cũng tốn ít token hơn PHTT, vì mô hình đã tinh chỉnh viết đúng nhiều hơn ở lần đầu nên ít câu phải sửa. So với chỉ dùng SFT, các lượt sửa làm số token mỗi câu tăng khoảng 28% ở Qwen và 25% ở Gemma. Ngoài ra, SFT cần huấn luyện trước 4,92 giờ với Qwen và 8,04 giờ với Gemma.

### 3.3.2. So sánh với các phương pháp khác

Tự xem lại và few-shot đều cho EX thấp hơn PHTT (Bảng 3.8). Khi tự xem lại, Qwen sửa đúng 16 câu nhưng làm sai 29 câu ($p=0{,}072$), còn Gemma sửa đúng 45 câu và làm sai 21 câu ($p=0{,}004$). Như vậy, nhận xét của Huang et al. (2024) rằng tự sửa có thể làm kết quả kém đi không đúng với Gemma, còn ở Qwen thì chưa đủ để kết luận. Few-shot gần như không đổi EX của Qwen và làm EX của Gemma giảm 2,81 điểm phần trăm ($p=0{,}002$).

Bảng 3.9 đặt kết quả của đề tài cạnh các công trình đã công bố trên BIRD, bộ dữ liệu có cùng cơ sở dữ liệu và truy vấn chuẩn với ViBIRD.

**Bảng 3.9.** So sánh với một số công trình trên BIRD dev

| Công trình | Mô hình | Câu hỏi | EX (%) |
|:---|:---|:---:|:---:|
| BIRD (Li et al., 2023) | GPT-4 | Anh | 46,35 |
| DIN-SQL (Pourreza & Rafiei, 2023) | GPT-4 | Anh | 50,72 |
| DAIL-SQL (Gao et al., 2024) | GPT-4 | Anh | 54,76 |
| CodeS (Li et al., 2024) | CodeS-7B | Anh | 57,17 |
| SQL-R1 (Ma et al., 2025) | Qwen2.5-Coder-14B | Anh | 67,10 |
| Arctic-Text2SQL-R1 (Yao et al., 2025) | Mô hình mở 32B | Anh | 70,47 |
| **Đề tài** (SFT + PHTT) | Qwen2.5-Coder-7B | Việt | 58,02 |
| **Đề tài** (SFT + PHTT) | Gemma 4 E4B | Việt | **63,89** |

*Số liệu của các công trình khác lấy từ bài báo gốc. ViR² (Dinh & Tran, 2026) dùng bản dịch tiếng Việt riêng và báo cáo Exact Match nên không có trong bảng.*

Dù nhận câu hỏi tiếng Việt, SFT + PHTT trên Gemma vẫn đạt EX cao hơn các phương pháp dùng GPT-4 với câu hỏi tiếng Anh. Kết quả này thấp hơn SQL-R1 và Arctic-Text2SQL-R1, hai mô hình có 14 và 32 tỉ tham số. Các công trình khác nhau về mô hình, prompt và số lần gọi, nên bảng chỉ để tham khảo.

### 3.3.3. Kết quả ablation

PHTT không làm hỏng câu đúng nào, còn SFT thì có. Ở Qwen, SFT đưa 219 câu từ sai thành đúng và 109 câu từ đúng thành sai (Hình 3.6). Nguyên nhân là SFT thay đổi chính mô hình, nên mọi câu đều được viết lại. PHTT chỉ động tới câu có dấu hiệu sai.

![Hình 3.6. Số câu sửa đúng và làm sai qua từng bước chuyển trên tập kiểm tra](../hinh/ch5-chuyen-doi.png)

*Hình 3.6. Số câu sửa đúng và làm sai qua từng bước chuyển trên tập kiểm tra*

Trong các thành phần của PHTT, báo lỗi và kết quả rỗng làm EX tăng nhiều nhất, tiếp theo là cảnh báo và gợi ý giá trị (Bảng 3.10). Gợi ý lược đồ và chẩn đoán chưa cho thấy tác dụng rõ ($p>0{,}05$).

**Bảng 3.10.** EX và Soft F1 (%) theo thành phần phản hồi trên tập kiểm tra (mô hình gốc)

| Cấu hình | Qwen: EX | Qwen: Soft F1 | Gemma: EX | Gemma: Soft F1 | Lần gọi/câu |
|:---|:---:|:---:|:---:|:---:|:---:|
| Zero-shot | 46,28 | 49,38 | 54,24 | 56,88 | 1,00 |
| + Báo lỗi/rỗng | 48,70 (34/0) | 52,24 | 57,89 (56/0) | 61,00 | 1,23–1,29 |
| + Gợi ý giá trị | 49,87 (57/0) | 53,73 | 59,32 (79/0) | 62,67 | 1,21–1,30 |
| + Gợi ý lược đồ (PHTT cơ bản) | 50,59 (71/0) | 54,57 | 58,93 (73/0) | 62,32 | 1,21–1,30 |
| + Cảnh báo | 52,15 (89/0) | 56,09 | 61,34 (104/0) | 64,82 | 1,26–1,36 |
| **+ Chẩn đoán (PHTT đầy đủ)** | **52,28 (92/0)** | **56,20** | **61,54 (112/0)** | **65,08** | **1,27–1,36** |
| PHTT cơ bản + 3 ví dụ few-shot | 52,35 (113/86)\* | 56,14 | 56,98 (64/94)\* | 60,34 | 1,23–1,30 |

*Hai số trong ngoặc là số câu chuyển từ sai sang đúng và từ đúng sang sai so với lần sinh đầu của cùng lượt chạy. Mỗi cấu hình là một lượt chạy riêng nên lần sinh đầu có thể lệch nhẹ so với dòng zero-shot. \*So với PHTT cơ bản, ghép theo từng câu. Cột cuối ghi khoảng dao động giữa hai mô hình.*

### 3.3.4. Phân tích lỗi và hạn chế

Với các câu có dấu hiệu sai, PHTT chỉ sửa đúng 22,0% ở Qwen và 36,5% ở Gemma (Bảng C.2). Chẳng hạn, Qwen có 180 câu sai do SQLite báo lỗi, PHTT sửa đúng 43 câu. Phần lớn các câu còn lại hết báo lỗi nhưng vẫn cho kết quả sai.

Khoảng một phần tư số câu là lỗi im lặng, sai mà không có dấu hiệu nào, nên PHTT không xử lý được. SFT cũng hầu như không làm nhóm này giảm: chỉ từ 406 xuống 404 câu ở Qwen và từ 395 xuống 384 câu ở Gemma (Hình 3.7). Ở Qwen, SFT xóa được 156 lỗi im lặng cũ nhưng sinh ra 154 lỗi mới.

![Hình 3.7. Phân bố kết quả trước và sau vòng sửa ở mô hình gốc và mô hình SFT](../hinh/hinh-4-10-nhom-loi.png)

*Hình 3.7. Phân bố kết quả trước và sau vòng sửa ở mô hình gốc và mô hình SFT*

Với cùng 1.534 câu và chưa dùng PHTT hay SFT, hỏi bằng tiếng Việt cho EX thấp hơn hỏi bằng tiếng Anh 6,13 điểm phần trăm ở Qwen ($p<0{,}001$) và 2,54 điểm ở Gemma ($p=0{,}007$) (Hình 3.8). Một lỗi thường gặp là đưa nguyên chữ tiếng Việt vào truy vấn, chẳng hạn lọc `A3 = 'Đông Bohemia'` trong khi dữ liệu lưu `'east Bohemia'`.

![Hình 3.8. EX zero-shot với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra](../hinh/hinh-4-8-viet-anh.png)

*Hình 3.8. EX zero-shot với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra*

Thực nghiệm còn các hạn chế sau:

- Tập kiểm định nhỏ: Qwen tốt hơn Gemma trên tập này nhưng kém hơn trên tập kiểm tra, và một số lựa chọn cấu hình chỉ dựa trên chênh lệch vài câu.
- Câu hỏi của tập kiểm tra do mô hình dịch, nên chưa biết khoảng cách Việt – Anh đến từ ngôn ngữ hay từ chất lượng bản dịch.
- Hai quy tắc cảnh báo được rút ra từ lỗi trên tập kiểm tra, nên cần thử lại trên cơ sở dữ liệu khác.
- Chỉ dẫn trong prompt viết bằng tiếng Anh. Nhóm chưa thử chỉ dẫn tiếng Việt.
- EX chỉ so kết quả trên dữ liệu hiện có, nên truy vấn sai vẫn có thể tình cờ cho kết quả đúng.
