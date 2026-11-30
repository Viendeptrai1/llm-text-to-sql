# PHẦN 1: MỞ ĐẦU

## 1. LÝ DO CHỌN ĐỀ TÀI

Phần lớn dữ liệu vận hành của trường học, bệnh viện hay doanh nghiệp nằm trong cơ sở dữ liệu quan hệ, nhưng đa số người dùng không viết được SQL. Bài toán Text-to-SQL tự động chuyển câu hỏi ngôn ngữ tự nhiên thành câu SQL chạy được trên cơ sở dữ liệu. Các mô hình ngôn ngữ lớn (LLM) đã nâng đáng kể độ chính xác của Text-to-SQL tiếng Anh trên các chuẩn đánh giá gần thực tế như BIRD (Li et al., 2023).

Với người dùng Việt Nam, bài toán có thêm hai khó khăn. Thứ nhất, câu hỏi thường bằng tiếng Việt, còn tên bảng, tên cột và giá trị trong cơ sở dữ liệu thường giữ tiếng Anh hoặc là mã viết tắt, nên mô hình phải hiểu ý tiếng Việt và nối đúng sang định danh tiếng Anh. Thứ hai, để giữ dữ liệu nội bộ và chi phí hợp lý, nhiều đơn vị cần mô hình mở cỡ nhỏ chạy được trên một GPU; các mô hình này ở chế độ zero-shot hay viết nhầm tên bảng, tên cột hoặc lọc theo giá trị không khớp với dữ liệu được lưu.

Text-to-SQL có một thuận lợi mà ít bài toán sinh văn bản có: câu SQL sinh ra có thể chạy thử ngay trên cơ sở dữ liệu mà không cần đáp án. Thông báo lỗi của SQLite, kết quả rỗng và các giá trị thật trong cột là nguồn phản hồi có sẵn. Đề tài khai thác nguồn phản hồi này lúc suy luận, và so sánh với việc tinh chỉnh có giám sát mô hình trên dữ liệu tiếng Việt đã sàng lọc.

## 2. MỤC TIÊU VÀ CÂU HỎI NGHIÊN CỨU

Mục tiêu của đề tài là thiết kế, cài đặt và đánh giá có kiểm định thống kê hai hướng cải thiện LLM mở cỡ nhỏ cho Text-to-SQL tiếng Việt trên ViBIRD: phản hồi thực thi lúc suy luận kèm gợi ý giá trị và gợi ý lược đồ, và tinh chỉnh có giám sát bằng QLoRA. Báo cáo trả lời bốn câu hỏi:

- **RQ1.** Mô hình mở cỡ nhỏ đạt EX bao nhiêu ở chế độ zero-shot trên ViBIRD, câu hỏi tiếng Việt kém câu hỏi tiếng Anh gốc bao nhiêu, và phần chênh lệch nằm ở loại lỗi nào?
- **RQ2.** Phản hồi thực thi sửa được loại lỗi nào và không sửa được loại nào, và phần cải thiện đến từ nội dung phản hồi hay từ việc gọi thêm mô hình (so với tự xem lại và few-shot)?
- **RQ3.** Tinh chỉnh QLoRA trên dữ liệu tiếng Việt đã sàng lọc cải thiện Qwen2.5-Coder-7B bao nhiêu so với chính mô hình gốc trong cùng điều kiện đo, và thay đổi loại lỗi nào?
- **RQ4.** Hai hướng có sửa cùng một loại lỗi không, và khi kết hợp thì mức tăng có cộng dồn không, với chi phí bao nhiêu?

## 3. ĐỐI TƯỢNG VÀ PHẠM VI NGHIÊN CỨU

- **Đối tượng:** 12 LLM mã nguồn mở cỡ tối đa khoảng 10 tỉ tham số, phát hành 2024–2026. Hai mô hình được đánh giá đầy đủ là Qwen2.5-Coder-7B-Instruct và Gemma 4 E4B-it; Qwen2.5-Coder-7B được tinh chỉnh QLoRA. Để gọn, báo cáo gọi hai mô hình này là **Qwen** và **Gemma**, và gọi mô hình Qwen sau tinh chỉnh là **Qwen-SFT**.
- **Dữ liệu:** ViBIRD, gồm tập train (9.428 câu trên 69 cơ sở dữ liệu) và tập dev (1.534 câu trên 11 cơ sở dữ liệu), dùng cơ sở dữ liệu SQLite và mô tả cột gốc của BIRD. Báo cáo gọi các tập theo vai trò: tập train, gọi là tập nguồn ViBIRD-train, được tách theo cơ sở dữ liệu thành **tập kiểm định** (551 câu) để phát triển phương pháp và **tập huấn luyện** (8.270 câu) để huấn luyện; tập dev được dùng làm **tập kiểm tra**, giữ nguyên và chỉ dùng để báo cáo.
- **Phần cứng:** suy luận trên một GPU NVIDIA L4, L40S hoặc T4, huấn luyện trên một GPU NVIDIA A100.
- **Ngoài phạm vi:** mô hình thương mại đóng (như GPT-4), học tăng cường, các hệ quản trị khác SQLite và hội thoại nhiều lượt.

## 4. PHƯƠNG PHÁP NGHIÊN CỨU

- **Tách phát triển và báo cáo.** Chọn mô hình, thiết kế phản hồi, chọn cấu hình few-shot và chọn checkpoint đều làm trên tập kiểm định. Tập kiểm tra chỉ chạy sau khi đã chốt cấu hình.
- **Đánh giá có kiểm định.** EX được tính theo định nghĩa của BIRD với mẫu số là toàn bộ tập; mỗi tỷ lệ kèm khoảng tin cậy Wilson 95%, mỗi so sánh trên cùng tập câu hỏi dùng kiểm định McNemar chính xác.
- **Tách nguyên nhân bằng đối chứng.** Thang ablation cộng dần từng thành phần của phản hồi (báo lỗi/rỗng, gợi ý giá trị, gợi ý lược đồ, kết quả đáng ngờ, chẩn đoán nguyên nhân), kèm đối chứng tự xem lại không có thông tin thực thi, để đo riêng đóng góp của từng thành phần và của việc gọi thêm một lượt.
- **Phân tích theo loại lỗi.** Mỗi câu được xếp theo trạng thái của lần thử đầu (lỗi, rỗng, chạy ra dữ liệu nhưng sai), để biết mỗi hướng cải thiện tác động lên nhóm câu nào.
- **Kiểm tra dữ liệu.** SQL chuẩn được chạy lại tự động để loại các câu không chấm được, và bản dịch được kiểm tra hình thức tự động trước khi diễn giải kết quả.

## 5. CÁC ĐÓNG GÓP CHÍNH

- Một vòng lặp phản hồi thực thi tất định, chỉ đọc và không dùng SQL chuẩn, gồm gợi ý giá trị, gợi ý lược đồ, kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân, tăng EX có ý nghĩa thống kê trên cả hai mô hình gốc (+6,00 và +7,30 điểm) mà không làm sai câu nào, và trên mô hình đã tinh chỉnh (56,13% khi kết hợp với QLoRA).
- Thang ablation và đối chứng tự xem lại, few-shot trên ViBIRD, cho thấy phần quyết định là nội dung phản hồi chứ không phải việc gọi thêm mô hình, và khả năng tự sửa khi không có thông tin thực thi khác nhau giữa các mô hình.
- Phân tích câu sai theo trạng thái thực thi và hình dạng kết quả (kèm Soft F1): khoảng 26% câu của tập kiểm tra chạy ra dữ liệu nhưng sai mà không có dấu hiệu nào, đặt trần khoảng 73–74% cho mọi phương pháp kích hoạt theo tín hiệu thực thi.
- Bảng so sánh 12 mô hình mở trên ViBIRD, các phát hiện về chất lượng dữ liệu và bản dịch ViBIRD, và ứng dụng minh họa ViSQL chạy cục bộ.

## 6. BỐ CỤC BÁO CÁO

Ngoài phần Mở đầu, báo cáo gồm năm chương, phần Kết luận và bốn phụ lục:

- **Chương 1** tổng quan bài toán Text-to-SQL, các bộ dữ liệu, các hướng dùng LLM và phản hồi thực thi, và khoảng trống nghiên cứu với tiếng Việt.
- **Chương 2** trình bày kiến thức nền: LLM, giải mã, kỹ thuật prompt, LoRA và QLoRA, độ đo EX và các công cụ thống kê.
- **Chương 3** mô tả hệ thống, vòng lặp phản hồi thực thi, các phương pháp đối chứng và quy trình tinh chỉnh QLoRA.
- **Chương 4** trình bày dữ liệu, thiết lập, các bước thiết kế trên tập kiểm định, kết quả trên tập kiểm tra, phân tích và thảo luận.
- **Chương 5** giới thiệu ứng dụng minh họa ViSQL.
- **Kết luận** trả lời bốn câu hỏi nghiên cứu, nêu hạn chế và hướng phát triển.
