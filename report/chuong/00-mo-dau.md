# PHẦN 1: MỞ ĐẦU

## 1. LÝ DO CHỌN ĐỀ TÀI

Người dùng muốn truy vấn một cơ sở dữ liệu quan hệ thường phải biết thông tin nằm ở bảng nào và các bảng liên kết với nhau ra sao. Text-to-SQL cho phép họ diễn đạt yêu cầu bằng ngôn ngữ tự nhiên. Hệ thống chuyển yêu cầu đó thành truy vấn SQL.

Các mô hình ngôn ngữ lớn (LLM) đã cải thiện kết quả trên những bộ chuẩn tiếng Anh như BIRD (Li et al., 2023). Với câu hỏi tiếng Việt, mô hình còn phải liên hệ cách diễn đạt của người dùng với tên bảng, tên cột và giá trị lưu bằng tiếng Anh hoặc bằng mã viết tắt. Đề tài tập trung vào mô hình mở cỡ nhỏ có thể chạy trên một GPU, phù hợp với yêu cầu xử lý dữ liệu nội bộ và giới hạn tài nguyên.

Khi truy vấn sai, hệ quản trị đôi khi báo lỗi hoặc trả về kết quả bất thường. Hệ thống có thể gửi thông tin từ lần chạy thử để mô hình sửa câu SQL. Khó hơn là trường hợp truy vấn vẫn chạy và trả về dữ liệu có vẻ hợp lý dù hiểu sai yêu cầu. Đề tài gọi đó là *lỗi im lặng*. Vì vòng sửa có thể bỏ qua các câu này, nhóm cũng thử tinh chỉnh mô hình trên các cặp câu hỏi tiếng Việt và truy vấn chuẩn để cải thiện kết quả ngay ở lần sinh đầu.

## 2. MỤC TIÊU VÀ CÂU HỎI NGHIÊN CỨU

Đề tài dùng ViBIRD, phiên bản tiếng Việt của BIRD, để đánh giá phản hồi thực thi và tinh chỉnh có giám sát trên các mô hình ngôn ngữ mở cỡ nhỏ. Nhóm dùng LoRA để giới hạn số tham số cần cập nhật khi huấn luyện. Nghiên cứu đặt ra bốn câu hỏi.

- **RQ1.** Các mô hình gốc đạt độ chính xác thực thi bao nhiêu trên ViBIRD và kết quả chênh lệch thế nào so với các câu hỏi tiếng Anh tương ứng?
- **RQ2.** Phản hồi thực thi ảnh hưởng thế nào đến độ chính xác của mô hình và giúp sửa được những loại lỗi nào?
- **RQ3.** Sau khi tinh chỉnh bằng LoRA trên dữ liệu tiếng Việt, độ chính xác và tỷ lệ lỗi im lặng của mỗi mô hình thay đổi ra sao?
- **RQ4.** So với từng phương pháp riêng lẻ, việc kết hợp phản hồi thực thi và tinh chỉnh bằng LoRA ảnh hưởng thế nào đến độ chính xác và chi phí tính toán?

## 3. ĐỐI TƯỢNG VÀ PHẠM VI NGHIÊN CỨU

Nhóm khảo sát 12 mô hình ngôn ngữ mở phát hành từ năm 2024 đến năm 2026, có quy mô tối đa khoảng 10 tỉ tham số. Nhóm chọn Qwen2.5-Coder-7B-Instruct (Hui et al., 2024) và Gemma 4 E4B-it (Gemma Team, 2026), gọi tắt là Qwen và Gemma, để tinh chỉnh và đánh giá đầy đủ.

Thực nghiệm chính xét truy vấn một lượt trên các cơ sở dữ liệu SQLite của ViBIRD. Nhóm đối chiếu với câu hỏi tiếng Anh tương ứng trong BIRD. Mô hình thương mại đóng, học tăng cường và hội thoại nhiều lượt nằm ngoài phạm vi thực nghiệm chính.

## 4. PHƯƠNG PHÁP NGHIÊN CỨU

Từ các công trình về Text-to-SQL, phản hồi thực thi và tinh chỉnh mô hình, nhóm xác định phương pháp, cấu hình đối chứng và thước đo. Sau khi xử lý dữ liệu ViBIRD, nhóm dùng tập kiểm định để chọn cấu hình và tập kiểm tra để đánh giá. Trên mỗi mô hình, nhóm so sánh kết quả trước khi can thiệp, khi dùng riêng từng phương pháp và khi kết hợp hai phương pháp.

EX là tỷ lệ câu hỏi mà truy vấn dự đoán cho kết quả khớp với truy vấn chuẩn. Soft F1 đo mức độ khớp từng phần. Nhóm ghép kết quả theo mã câu hỏi để phân tích lỗi và kiểm định chênh lệch EX. Thời gian huấn luyện, số lần gọi mô hình và số token trung bình mỗi câu là các thước đo chi phí.

## 5. CÁC ĐÓNG GÓP CHÍNH

- Khảo sát 12 mô hình trọng số mở trên tập kiểm định ViBIRD và đo chênh lệch EX giữa đầu vào tiếng Việt và tiếng Anh trên Qwen và Gemma.
- Xây dựng vòng phản hồi thực thi giúp mô hình sửa SQL từ thông báo lỗi và gợi ý lấy từ cơ sở dữ liệu, không cần truy vấn chuẩn khi suy luận.
- Đo mức đóng góp và chi phí của PHTT và SFT trên cùng tập câu hỏi. Phân tích theo từng câu cho thấy SFT vừa khắc phục vừa tạo ra lỗi im lặng, trong khi cấu hình kết hợp đạt EX cao nhất ở cả hai mô hình.
- Ghi nhận các truy vấn chuẩn không thực thi được và những dấu hiệu lỗi dịch trong ViBIRD.
- Xây dựng ViSQL để minh họa cách người dùng truy vấn bằng tiếng Việt và theo dõi quá trình mô hình sửa SQL.
