# CHƯƠNG 4: XÂY DỰNG ỨNG DỤNG VISQL TỪ MÔ HÌNH ĐÃ HUẤN LUYỆN

Nhóm xây dựng ViSQL, một ứng dụng web cho phép hỏi cơ sở dữ liệu bằng tiếng Việt. Ứng dụng dùng cấu hình SFT + PHTT của Gemma, cấu hình có EX cao nhất ở Chương 3.

## 4.1. THIẾT KẾ ỨNG DỤNG

### 4.1.1. Mục đích và chức năng

Người dùng của ViSQL cần tra cứu dữ liệu nhưng không biết viết SQL. Họ chọn một cơ sở dữ liệu, gõ câu hỏi và nhận câu trả lời bằng tiếng Việt. Vì mô hình vẫn có thể trả lời sai mà không báo lỗi, mỗi câu trả lời đều kèm truy vấn SQL và bảng kết quả để kiểm tra lại.

Ứng dụng có hai chế độ:

- Chế độ người dùng: hỏi dữ liệu, hỏi tiếp dựa trên câu trước, nhập thêm kiến thức ngoài và xem sơ đồ các bảng.
- Chế độ nhà phát triển: xem từng truy vấn mô hình đã viết, kết quả chạy và phản hồi đã gửi cho mô hình.

### 4.1.2. Kiến trúc tổng thể

ViSQL gồm ba phần (Hình 4.1):

- Trình duyệt hiển thị giao diện và lưu các cuộc trò chuyện.
- Máy chủ ViSQL tạo prompt, chạy truy vấn trên SQLite và thực hiện các lượt sửa.
- Máy chủ suy luận chứa mô hình, nhận prompt và trả về văn bản.

Chỉ máy chủ suy luận cần GPU. Máy chủ này không truy cập trực tiếp cơ sở dữ liệu, chỉ nhận những gì có trong prompt. Hai máy chủ trao đổi qua API theo chuẩn của OpenAI, nên có thể đổi sang mô hình khác mà không phải sửa ứng dụng.

![Hình 4.1. Kiến trúc tổng thể của ViSQL](../hinh/hinh-4-visql-kien-truc.png)

*Hình 4.1. Kiến trúc tổng thể của ViSQL*

### 4.1.3. Luồng xử lý từ câu hỏi đến câu trả lời

Xét một cuộc trò chuyện trên cơ sở dữ liệu `superhero`. Người dùng hỏi “Có bao nhiêu siêu anh hùng có mắt màu xanh dương?”, rồi hỏi tiếp “Trong số đó có bao nhiêu người là nữ?”. Câu thứ hai không nói rõ “trong số đó” là ai, nên không thể đưa thẳng cho mô hình viết SQL.

Vì vậy, mỗi tin nhắn đi qua *bộ định tuyến* trước (Hình 4.2). Bộ định tuyến gọi mô hình một lần để chọn một trong hai nhánh:

- Nhánh dữ liệu: viết lại tin nhắn thành một câu hỏi đầy đủ, ở đây là câu hỏi về số siêu anh hùng nữ có mắt màu xanh dương. Sau đó hệ thống sinh truy vấn, chạy thử và sửa bằng PHTT như ở Chương 2. Cuối cùng, mô hình viết câu trả lời tiếng Việt từ bảng kết quả.
- Nhánh trò chuyện: trả lời lời chào, câu hỏi về lược đồ hoặc về truy vấn vừa chạy, không chạy thêm SQL.

![Hình 4.2. Luồng xử lý một tin nhắn trong ViSQL](../hinh/hinh-4-visql-luong-xu-ly.png)

*Hình 4.2. Luồng xử lý một tin nhắn trong ViSQL*

Khi chưa rõ ý người dùng, bộ định tuyến chọn nhánh dữ liệu để số liệu trong câu trả lời lấy từ cơ sở dữ liệu.

## 4.2. TÍCH HỢP MÔ HÌNH ĐÃ HUẤN LUYỆN

### 4.2.1. Đưa mô hình và PHTT vào ứng dụng

Máy chủ suy luận nạp trọng số gốc của Gemma 4 E4B, rồi gắn bộ điều hợp LoRA đã chọn ở mục 3.2.2a. ViSQL gửi prompt tới máy chủ này và nhận lại truy vấn.

Để ứng dụng trả lời giống như trong thực nghiệm, ViSQL dùng lại chính mã nguồn của Chương 3 để tạo prompt, chạy truy vấn và sửa bằng PHTT. Nếu câu hỏi giống nhau thì prompt gửi cho mô hình cũng giống nhau. Mục 4.4.2 kiểm tra điều này trên 30 câu.

Phần làm mới là bộ định tuyến (mục 4.1.3) và bước viết câu trả lời. Ở bước cuối này, mô hình nhận câu hỏi cùng tối đa 30 dòng kết quả, rồi viết lại thành một câu tiếng Việt.

### 4.2.2. Quy trình dự đoán trên một câu hỏi

Xét câu `bird-dev-00542` trên cơ sở dữ liệu `codebase_community`: “Tên hiển thị của người dùng là chủ sở hữu của bài đăng có giá trị cao nhất là gì?”. Theo kiến thức ngoài, bài đăng có giá trị cao nhất là bài có `FavoriteCount` lớn nhất.

**Bảng 4.1.** Các lần sinh SQL cho câu bird-dev-00542

| Lần sinh | Truy vấn SQL | Kết quả khi chạy |
|:---:|:---|:---|
| 1 | `SELECT OwnerDisplayName FROM posts WHERE FavoriteCount = (SELECT MAX(FavoriteCount) FROM posts)` | Một dòng NULL, yêu cầu sửa |
| 2 | `SELECT T1.OwnerDisplayName FROM posts AS T1 INNER JOIN users AS T2 ON T1.OwnerUserId = T2.Id ORDER BY T1.FavoriteCount DESC LIMIT 1` | Một dòng NULL, yêu cầu sửa |
| 3 | `SELECT T2.DisplayName FROM posts AS T1 INNER JOIN users AS T2 ON T1.OwnerUserId = T2.Id ORDER BY T1.FavoriteCount DESC LIMIT 1` | “Fabian Fagerholm”, được chọn làm truy vấn cuối |

Truy vấn đầu tiên lấy tên từ cột `posts.OwnerDisplayName` và nhận về `NULL` (Bảng 4.1). ViSQL báo cho mô hình biết cột này chỉ có giá trị ở 2.509 trên 91.966 dòng. Mô hình nối thêm bảng `users`, nhưng vẫn lấy tên từ cột cũ nên kết quả vẫn là `NULL`. Ở lượt sửa thứ hai, mô hình chuyển sang cột `users.DisplayName` và nhận được `Fabian Fagerholm`.

Từ kết quả đó, ViSQL trả lời: “Tên hiển thị của người dùng sở hữu bài đăng có giá trị cao nhất là Fabian Fagerholm.” Người dùng chờ 9,1 giây từ lúc gửi câu hỏi.

## 4.3. TRIỂN KHAI VÀ THỬ NGHIỆM ỨNG DỤNG

### 4.3.1. Môi trường và công nghệ triển khai

Máy chủ ViSQL viết bằng Python, giao diện viết bằng HTML, CSS và JavaScript. Mô hình chạy bằng vLLM trên một GPU 24 GB. Mỗi truy vấn chỉ được chạy tối đa 5 giây, ngắn hơn mức 30 giây trong thực nghiệm, để người dùng không phải chờ lâu (Bảng 4.2).

**Bảng 4.2.** Các tham số vận hành của ViSQL

| Thành phần | Giá trị |
|:---|:---|
| Mô hình | Gemma 4 E4B, trọng số BF16, kèm bộ điều hợp LoRA |
| Độ dài tối đa của một truy vấn | 512 token |
| Số lượt sửa tối đa | 2 |
| Chạy truy vấn | Chỉ đọc, tối đa 5 giây, hiển thị tối đa 100 dòng |
| Cơ sở dữ liệu | 80 cơ sở dữ liệu của ViBIRD |
| Độ dài câu hỏi và kiến thức ngoài | Mỗi phần tối đa 1.500 ký tự |

### 4.3.2. Giao diện người dùng

Hình 4.3 là cuộc trò chuyện đã nêu ở mục 4.1.3. Với câu hỏi đầu, mô hình lọc màu mắt bằng `'blue'` và nhận về 0. PHTT cho biết dữ liệu lưu `'Blue'`, mô hình sửa lại và trả lời có 234 siêu anh hùng. Với câu hỏi thứ hai, ViSQL hiểu “trong số đó” là 234 người này và trả lời có 77 người là nữ.

![Hình 4.3. Chế độ người dùng: một cuộc trò chuyện nhiều lượt](../hinh/hinh-4-visql-chat.png)

*Hình 4.3. Chế độ người dùng: một cuộc trò chuyện nhiều lượt*

Dòng chữ nghiêng “Đã hiểu là…” cho thấy câu hỏi sau khi được viết lại, để người dùng phát hiện nếu ViSQL hiểu sai. Dưới mỗi câu trả lời là số lượt sửa, thời gian xử lý và nút xem câu SQL. Câu hỏi thứ ba hỏi về chính truy vấn vừa chạy, nên ViSQL trả lời từ lịch sử trò chuyện mà không chạy thêm truy vấn.

Người dùng chưa quen với dữ liệu có thể mở sơ đồ các bảng để biết có thể hỏi những gì (Hình 4.4). Nếu biết trước ý nghĩa của một cột hay một giá trị, họ gõ `/evidence` để nhập thêm kiến thức ngoài.

![Hình 4.4. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ](../hinh/hinh-5-3-luoc-do.png)

*Hình 4.4. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ*

### 4.3.3. Chế độ nhà phát triển

Chế độ này ghi lại mọi truy vấn mô hình đã viết và phản hồi nhận được sau mỗi lần chạy. Hình 4.5 là nhật ký của câu `bird-dev-00542` ở Bảng 4.1.

Người dùng chế độ này cũng có thể tắt mô tả cột hoặc đổi cấu hình PHTT để xem kết quả thay đổi ra sao.

Các ảnh giao diện được chụp khi ViSQL chạy trên GPU RTX PRO 4000. Số liệu ở mục 4.4 đo trên GPU L4, nên thời gian có thể khác.

![Hình 4.5. Nhật ký thực thi: ba lần sinh SQL và chẩn đoán đã gửi cho mô hình](../hinh/hinh-4-visql-nhat-ky.png)

*Hình 4.5. Nhật ký thực thi: ba lần sinh SQL và chẩn đoán đã gửi cho mô hình*

## 4.4. ĐÁNH GIÁ KẾT QUẢ

### 4.4.1. Khả năng hoạt động của ứng dụng

Nhóm hỏi ViSQL 30 câu lấy ngẫu nhiên từ tập kiểm tra, theo đúng tỷ lệ độ khó (18 dễ, 9 trung bình, 3 khó). Một nửa số câu có kết quả trong vòng 5,8 giây, câu lâu nhất mất 26,5 giây. Nếu phải sửa truy vấn, thời gian chờ tăng từ khoảng 5,6 lên 11,5 giây.

Để thử bộ định tuyến, nhóm gửi thêm 20 tin nhắn trong 4 cuộc trò chuyện, trong đó 11 tin hỏi dữ liệu và 9 tin trò chuyện. Bộ định tuyến chọn đúng nhánh cho cả 20 tin, và viết lại đúng ý cả 4 câu hỏi nối tiếp.

### 4.4.2. Kết quả dự đoán trên dữ liệu thử nghiệm

Khi giữ nguyên câu hỏi, 30 prompt của ViSQL giống hệt prompt trong thực nghiệm, và cả hai cùng đúng 20 trên 30 câu (Bảng 4.3). Như vậy, đưa mô hình vào ứng dụng không làm giảm độ chính xác trên mẫu này.

**Bảng 4.3.** Kết quả của ViSQL trên 30 câu của tập kiểm tra

| Cách chạy | Số câu đúng |
|:---|:---:|
| Truy vấn đầu tiên, chưa sửa | 19/30 |
| Sau PHTT, giữ nguyên câu hỏi | 20/30 |
| Sau PHTT, câu hỏi đã qua bộ định tuyến | 21/30 |

Khi câu hỏi đi qua bộ định tuyến, hai câu từ sai thành đúng và một câu từ đúng thành sai. Câu bị sai là “Trong số các khách hàng thanh toán bằng euro, có bao nhiêu người có mức tiêu dùng hàng tháng vượt quá 1000?”. Bộ định tuyến viết lại thành “Có bao nhiêu khách hàng có Segment là 'Euro'…”, trong khi loại tiền nằm ở cột `Currency`. Truy vấn cuối cùng lọc `Segment = 'KAM'`, một nhóm khách hàng không liên quan đến đồng euro. ViSQL trả lời 20.833, còn đáp án là 2.730. Người dùng chỉ phát hiện được khi đọc dòng “Đã hiểu là…” hoặc xem câu SQL.

Bốn câu khác trong mẫu thử được trích ở Bảng 4.4.

**Bảng 4.4.** Một số dự đoán của ViSQL với Gemma-SFT

| Câu hỏi | Câu trả lời của ViSQL | Đối chiếu với truy vấn chuẩn |
|:---|:---|:---|
| Kết quả Q1 của Bruno Senna trong chặng đua số 354 là gì? | Trong chặng đua số 354, kết quả Q1 của Bruno Senna là 1:23.796. | Đúng. Truy vấn nối bảng qualifying với drivers |
| Có bao nhiêu ngành học trong "College of Humanities and Social Sciences"? | Có 24 ngành học trong 'College of Humanities and Social Sciences'. | Đúng |
| Hãy cung cấp màu mắt của siêu anh hùng có tên đầy đủ là Karen Beecher-Duncan. | Màu mắt của siêu anh hùng Karen Beecher-Duncan là màu nâu. | Đúng. Dữ liệu lưu bằng tiếng Anh, câu trả lời chuyển sang tiếng Việt |
| Liệt kê uuid của các thẻ thuộc legacy và ngôn ngữ nước ngoài của những thẻ đó. | Có hơn 100 UUID của các thẻ thuộc format legacy và có ngôn ngữ nước ngoài, kèm ba mã tiêu biểu. | Sai. Truy vấn thiếu cột ngôn ngữ |

*Câu trả lời ở dòng thứ tư được rút gọn phần liệt kê mã.*

### 4.4.3. Nhận xét và khả năng ứng dụng

ViSQL phù hợp để tra cứu nhanh khi người dùng có thể kiểm tra lại kết quả. Với báo cáo cần số liệu chính xác, câu SQL phải được người biết SQL xem lại, vì khoảng một phần ba số câu trong mẫu thử vẫn sai và nhiều câu sai không có dấu hiệu (mục 3.3.4).

Truy vấn chỉ được đọc dữ liệu nên không thể sửa hay xóa gì. Máy chủ suy luận có thể đặt trong mạng nội bộ, khi đó dữ liệu không phải gửi ra ngoài.

Ứng dụng còn các hạn chế sau:

- Bộ định tuyến đôi khi viết lại cả câu hỏi đã rõ và làm lệch nghĩa, như ví dụ trên.
- ViSQL chỉ mở được các tệp SQLite có sẵn, chưa kết nối PostgreSQL hay MySQL.
- Mô hình cần máy chủ có GPU.
- Phép thử mới có 30 câu của tập kiểm tra và 20 tin nhắn do nhóm soạn, chưa có người dùng thật.
