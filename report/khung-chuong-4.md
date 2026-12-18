# CHƯƠNG 4: PHƯƠNG PHÁP ĐỀ XUẤT

## 4.1. TỔNG QUAN KIẾN TRÚC VÀ MÔ HÌNH ĐỀ XUẤT

Đề tài kết hợp tinh chỉnh có giám sát (SFT) bằng LoRA và phản hồi thực thi (PHTT) nhằm cải thiện độ chính xác của truy vấn SQL sinh từ câu hỏi tiếng Việt. SFT giúp mô hình học cách sinh truy vấn từ các ví dụ có đáp án chuẩn. PHTT giúp mô hình sửa truy vấn dựa trên kết quả chạy thử trong cơ sở dữ liệu.

Hình 4.1 minh họa cấu hình kết hợp hai phương pháp. Khi đánh giá từng phương pháp riêng lẻ, nhóm áp dụng PHTT cho mô hình gốc hoặc sử dụng trực tiếp truy vấn đầu tiên của mô hình đã tinh chỉnh.

![Hình 4.1. Kiến trúc tổng thể của hệ thống Text-to-SQL kết hợp SFT và PHTT](hinh/hinh-3-1-so-do-chuong-3-slide-1.png)

*Hình 4.1. Kiến trúc tổng thể của hệ thống Text-to-SQL kết hợp SFT và PHTT*

**Tinh chỉnh có giám sát.** Mỗi mẫu huấn luyện gồm câu hỏi tiếng Việt, thông tin về cơ sở dữ liệu và truy vấn SQL chuẩn. Trong quá trình huấn luyện, nhóm giữ cố định trọng số của mô hình gốc và chỉ cập nhật các tham số của bộ điều hợp LoRA.

**Sinh truy vấn SQL.** Hệ thống nạp bộ điều hợp LoRA đã chọn vào mô hình gốc. Từ câu hỏi, lược đồ, mô tả cột và kiến thức ngoài nếu có, hệ thống xây dựng prompt để mô hình sinh truy vấn SQL ban đầu.

**Phản hồi thực thi.** Hệ thống chạy thử truy vấn trên SQLite. Nếu phát hiện dấu hiệu bất thường và còn lượt sửa, hệ thống gửi thông báo lỗi hoặc bằng chứng thu được từ cơ sở dữ liệu cho mô hình. Mô hình dựa vào phản hồi và lịch sử hội thoại để điều chỉnh truy vấn.

Trong quá trình suy luận, mô hình không sử dụng truy vấn chuẩn của câu hỏi đang xử lý. Sau khi hệ thống chọn truy vấn cuối cùng, bộ đánh giá mới đối chiếu kết quả thực thi với kết quả chuẩn.

## 4.2. TINH CHỈNH CÓ GIÁM SÁT (SFT) BẰNG LoRA

*[Nêu mục tiêu, lý do chọn LoRA, đầu ra và cách sử dụng dữ liệu đã chuẩn bị ở mục 3.4.]*

![Hình 4.2. Tinh chỉnh có giám sát bằng LoRA](hinh/hinh-4-2-sft-lora.png)

*Hình 4.2. Tinh chỉnh có giám sát bằng LoRA*

### 4.2.1. Tách token và xác định vị trí tính hàm mất mát

*[Phân biệt các token cung cấp ngữ cảnh với các token có nhãn trong phần trả lời.]*

### 4.2.2. Huấn luyện bộ điều hợp LoRA

*[Nêu các trọng số được giữ cố định, các tham số được cập nhật và cách lưu checkpoint.]*

### 4.2.3. Lựa chọn checkpoint và hệ số LoRA

*[Giải thích thứ tự lựa chọn trên tập kiểm định và cách sử dụng bộ điều hợp khi suy luận.]*

## 4.3. SINH TRUY VẤN SQL

*[Xác định đầu vào của mô hình và đầu ra của lần sinh truy vấn đầu tiên.]*

![Hình 4.3. Quy trình sinh và chạy thử truy vấn SQL](hinh/hinh-4-3-sinh-truy-van-sql.png)

*Hình 4.3. Quy trình sinh và chạy thử truy vấn SQL*

### 4.3.1. Xây dựng prompt

*[Trình bày vai trò của lược đồ, mô tả cột, kiến thức ngoài và câu hỏi tiếng Việt.]*

### 4.3.2. Sinh truy vấn bằng mô hình ngôn ngữ lớn

*[Trình bày cách sử dụng mô hình gốc hoặc mô hình đã nạp LoRA và lý do chọn phương pháp giải mã.]*

### 4.3.3. Trích xuất truy vấn SQL

*[Nêu quy tắc tách câu lệnh từ phản hồi và cách xử lý khi không trích xuất được SQL.]*

## 4.4. PHẢN HỒI THỰC THI (PHTT)

*[Nêu mục tiêu của vòng sửa, thông tin được phép sử dụng và đầu ra cuối cùng.]*

![Hình 4.4. Quy trình phản hồi thực thi và lựa chọn truy vấn cuối cùng](hinh/hinh-4-4-phan-hoi-thuc-thi.png)

*Hình 4.4. Quy trình phản hồi thực thi và lựa chọn truy vấn cuối cùng*

### 4.4.1. Thực thi và phân loại kết quả truy vấn

*[Mô tả cách chạy thử trên SQLite và tiêu chí phân biệt các trạng thái thực thi.]*

### 4.4.2. Phát hiện kết quả bất thường

*[Giải thích khi nào một truy vấn chạy thành công vẫn cần được xem xét lại.]*

### 4.4.3. Xây dựng thông tin phản hồi

*[Phân biệt thông báo lỗi, gợi ý lược đồ, gợi ý giá trị và bằng chứng chẩn đoán. Nêu điểm nhóm cải tiến.]*

### 4.4.4. Sửa và lựa chọn truy vấn cuối cùng

*[Mô tả cách cập nhật hội thoại, điều kiện dừng và quy tắc chọn lại truy vấn khi lần sửa gặp lỗi.]*

![Hình 4.5. PHTT: vòng lặp có kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (ô xám: bước gọi mô hình)](hinh/hinh-3-2-vong-lap-phan-hoi.png)

*Hình 4.5. PHTT: vòng lặp có kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (ô xám: bước gọi mô hình)*

### 4.4.5. Ví dụ minh họa

*[Chọn một ví dụ từ Phụ lục A.4, đối chiếu truy vấn ban đầu, phản hồi và truy vấn sau khi sửa.]*

## 4.5. MÃ GIẢ CỦA QUY TRÌNH TỔNG THỂ

*[Kết nối ba khối trong Hình 4.1. Tách bước huấn luyện khỏi suy luận và thể hiện hai lựa chọn độc lập là sử dụng LoRA và kích hoạt PHTT.]*
