# PHẦN 1: MỞ ĐẦU

## 1. LÝ DO CHỌN ĐỀ TÀI

Trường học, bệnh viện và doanh nghiệp thường lưu trữ dữ liệu trong các cơ sở dữ liệu quan hệ. Để viết truy vấn SQL, người dùng cần biết thông tin mình cần nằm ở đâu và các bảng liên hệ với nhau như thế nào. Text-to-SQL cho phép người dùng đặt câu hỏi bằng ngôn ngữ tự nhiên và tự động chuyển câu hỏi đó thành truy vấn SQL.

Các mô hình ngôn ngữ lớn (LLM) đã góp phần cải thiện độ chính xác của Text-to-SQL trên các bộ dữ liệu đánh giá bằng tiếng Anh như BIRD (Li et al., 2023). Khi người dùng đặt câu hỏi bằng tiếng Việt, mô hình còn phải liên hệ cách diễn đạt trong câu hỏi với tên bảng, tên cột và giá trị lưu bằng tiếng Anh hoặc dưới dạng mã viết tắt. Bên cạnh đó, nhu cầu xử lý dữ liệu trong nội bộ và hạn chế chi phí khiến nhiều đơn vị quan tâm đến các mô hình mở cỡ nhỏ có thể chạy trên một GPU.

Một khó khăn khi sử dụng các mô hình này là phát hiện truy vấn sai. Một số lỗi có dấu hiệu khi thực thi, chẳng hạn hệ quản trị cơ sở dữ liệu báo lỗi hoặc truy vấn trả về kết quả bất thường. Trong những trường hợp khác, truy vấn vẫn chạy thành công và cho kết quả có vẻ hợp lý nhưng trả lời sai câu hỏi. Đề tài gọi những trường hợp này là *lỗi im lặng*.

Khi phát hiện dấu hiệu lỗi, hệ thống có thể gửi thông tin từ lần chạy thử cho mô hình để sửa truy vấn. Đó là cơ chế phản hồi thực thi. Với lỗi im lặng, hệ thống thiếu tín hiệu để yêu cầu mô hình sửa. Vì vậy, nhóm khảo sát thêm khả năng giảm loại lỗi này bằng cách tinh chỉnh mô hình trên các cặp câu hỏi tiếng Việt và truy vấn SQL tương ứng.

## 2. MỤC TIÊU VÀ CÂU HỎI NGHIÊN CỨU

Đề tài đánh giá hiệu quả của phản hồi thực thi và tinh chỉnh có giám sát bằng LoRA đối với các mô hình ngôn ngữ mở cỡ nhỏ trong bài toán Text-to-SQL tiếng Việt. LoRA là kỹ thuật tinh chỉnh giúp giảm số tham số cần cập nhật trong quá trình huấn luyện. Nhóm sử dụng ViBIRD, phiên bản tiếng Việt của BIRD, để trả lời bốn câu hỏi nghiên cứu.

- **RQ1.** Các mô hình gốc đạt độ chính xác thực thi bao nhiêu trên ViBIRD và kết quả chênh lệch thế nào so với các câu hỏi tiếng Anh tương ứng?
- **RQ2.** Phản hồi thực thi ảnh hưởng thế nào đến độ chính xác của mô hình và giúp sửa được những loại lỗi nào?
- **RQ3.** Sau khi tinh chỉnh bằng LoRA trên dữ liệu tiếng Việt, độ chính xác và tỷ lệ lỗi im lặng của mỗi mô hình thay đổi ra sao?
- **RQ4.** So với từng phương pháp riêng lẻ, việc kết hợp phản hồi thực thi và tinh chỉnh bằng LoRA ảnh hưởng thế nào đến độ chính xác và chi phí tính toán?

## 3. ĐỐI TƯỢNG VÀ PHẠM VI NGHIÊN CỨU

Nhóm khảo sát 12 mô hình ngôn ngữ mở có quy mô tối đa khoảng 10 tỉ tham số, phát hành từ năm 2024 đến năm 2026. Hai mô hình được chọn để đánh giá đầy đủ và tinh chỉnh là Qwen2.5-Coder-7B-Instruct (Qwen) và Gemma 4 E4B-it (Gemma).

Thực nghiệm tập trung vào truy vấn một lượt trên các cơ sở dữ liệu SQLite của ViBIRD. Nhóm sử dụng bản tiếng Anh gốc của BIRD để so sánh kết quả giữa hai ngôn ngữ. Mô hình thương mại đóng, học tăng cường và hội thoại nhiều lượt nằm ngoài phạm vi thực nghiệm.

## 4. PHƯƠNG PHÁP NGHIÊN CỨU

Đề tài kết hợp nghiên cứu lý thuyết và nghiên cứu thực nghiệm.

**Nghiên cứu lý thuyết.** Nhóm tổng hợp các công trình về Text-to-SQL sử dụng mô hình ngôn ngữ lớn, tập trung vào phản hồi thực thi và tinh chỉnh mô hình. Từ đó, nhóm lựa chọn phương pháp, thiết kế các phép so sánh đối chứng và xác định thước đo đánh giá.

**Nghiên cứu thực nghiệm.** Nhóm xử lý dữ liệu ViBIRD, lựa chọn mô hình và cấu hình trên tập kiểm định, sau đó đánh giá trên tập kiểm tra. Với mỗi mô hình được chọn, nhóm so sánh kết quả của mô hình gốc với kết quả khi áp dụng từng phương pháp riêng lẻ và khi kết hợp cả hai.

Thước đo chính là độ chính xác thực thi (EX), tức tỷ lệ câu hỏi mà truy vấn do mô hình sinh ra cho kết quả khớp với truy vấn chuẩn. Nhóm dùng thêm Soft F1 để đánh giá mức độ trùng khớp giữa hai kết quả, đối chiếu từng câu hỏi để phân tích lỗi và kiểm định thống kê các chênh lệch về EX. Chi phí được đánh giá qua thời gian huấn luyện, số lượt gọi mô hình và số token trung bình mỗi câu.

## 5. CÁC ĐÓNG GÓP CHÍNH

- Cung cấp kết quả so sánh 12 mô hình mở trên tập kiểm định ViBIRD và đo chênh lệch độ chính xác giữa đầu vào tiếng Việt và tiếng Anh trên Qwen và Gemma.
- Xây dựng cơ chế phản hồi thực thi giúp mô hình sửa truy vấn dựa trên thông báo lỗi và gợi ý từ cơ sở dữ liệu. Cơ chế này hoạt động mà không cần truy vấn chuẩn.
- Xác định phạm vi sửa lỗi của từng phương pháp. Phản hồi thực thi hỗ trợ sửa các truy vấn có dấu hiệu lỗi. Tinh chỉnh sửa được một số lỗi im lặng nhưng cũng tạo ra lỗi mới, khiến tỷ lệ lỗi im lặng trên tập kiểm tra gần như không đổi.
- So sánh hiệu quả và chi phí của hai phương pháp khi áp dụng riêng lẻ và khi kết hợp. Trên cả Qwen và Gemma, cấu hình kết hợp đạt EX cao nhất trong các cấu hình được đánh giá.
- Ghi nhận các trường hợp truy vấn chuẩn không thể thực thi và các dấu hiệu lỗi dịch trong ViBIRD.
- Xây dựng ứng dụng ViSQL để minh họa cách truy vấn dữ liệu bằng tiếng Việt và theo dõi quá trình mô hình sửa câu SQL.
