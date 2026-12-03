# PHẦN 1: MỞ ĐẦU

## 1. LÝ DO CHỌN ĐỀ TÀI

Phần lớn dữ liệu vận hành của trường học, bệnh viện hay doanh nghiệp nằm trong cơ sở dữ liệu quan hệ, nhưng đa số người dùng không viết được SQL. Bài toán Text-to-SQL tự động chuyển câu hỏi ngôn ngữ tự nhiên thành câu SQL chạy được trên cơ sở dữ liệu. Các mô hình ngôn ngữ lớn (LLM) đã nâng đáng kể độ chính xác của Text-to-SQL tiếng Anh trên các chuẩn đánh giá gần thực tế như BIRD (Li et al., 2023).

Với người dùng Việt Nam, bài toán khó hơn ở hai điểm. Thứ nhất, câu hỏi viết bằng tiếng Việt, nhưng tên bảng, tên cột và dữ liệu thường bằng tiếng Anh hoặc là mã viết tắt. Thứ hai, để giữ dữ liệu trong nội bộ và tiết kiệm chi phí, nhiều nơi cần dùng mô hình mở cỡ nhỏ chạy trên một GPU, mà các mô hình này còn trả lời sai khá nhiều.

Khi mô hình viết sai câu SQL, có hai trường hợp. Trường hợp thứ nhất, lỗi **có dấu hiệu** khi chạy. Ví dụ mô hình viết sai tên cột thì SQLite báo lỗi; hoặc mô hình lọc theo giá trị 'Nam' trong khi cột lưu 'M' thì câu lệnh không trả về dòng nào. Trường hợp thứ hai là **lỗi im lặng**: câu lệnh chạy bình thường và ra kết quả trông hợp lý, nhưng sai. Ví dụ người dùng hỏi trường có nhiều học sinh nhất, mô hình lại sắp xếp theo số giáo viên; câu lệnh vẫn trả về một tên trường, chỉ là trường sai.

Text-to-SQL có một thuận lợi: câu SQL chạy thử được ngay trên cơ sở dữ liệu. Phản hồi thực thi tận dụng điều này. Hệ thống chạy thử câu SQL, nếu thấy dấu hiệu lỗi thì gửi lại cho mô hình thông báo lỗi cùng vài gợi ý (ví dụ các giá trị thật có trong cột) để mô hình viết lại. Cách này chỉ giúp được trường hợp thứ nhất, và chỉ khi mô hình biết cách sửa. Với lỗi im lặng, hệ thống không có gì để báo; muốn giảm loại lỗi này phải dạy lại chính mô hình, tức tinh chỉnh trên dữ liệu tiếng Việt có đáp án. Đề tài đánh giá cả hai cách và xem mỗi cách sửa được loại lỗi nào.

## 2. MỤC TIÊU VÀ CÂU HỎI NGHIÊN CỨU

Mục tiêu của đề tài là xây dựng và đánh giá hai cách cải thiện mô hình mở cỡ nhỏ cho Text-to-SQL tiếng Việt trên ViBIRD: phản hồi thực thi và tinh chỉnh bằng LoRA. Báo cáo trả lời bốn câu hỏi:

- **RQ1.** Khi chưa cải thiện gì, mô hình trả lời đúng bao nhiêu câu? Câu hỏi tiếng Việt kém câu hỏi tiếng Anh bao nhiêu? Trong các câu sai, bao nhiêu câu có dấu hiệu lỗi và bao nhiêu là lỗi im lặng?
- **RQ2.** Phản hồi thực thi sửa được bao nhiêu câu có dấu hiệu lỗi? Những câu không sửa được là do hệ thống không phát hiện ra, hay do mô hình không biết sửa? Mức tăng có thật sự nhờ việc chạy thử, hay chỉ nhờ cho mô hình làm thêm một lần (so với cho mô hình tự xem lại, và với few-shot)?
- **RQ3.** Tinh chỉnh trên dữ liệu tiếng Việt giúp mỗi mô hình trả lời đúng thêm bao nhiêu câu, và có giảm được lỗi im lặng không?
- **RQ4.** Dùng cả tinh chỉnh lẫn phản hồi thực thi thì hai cách có bù trừ cho nhau không, và tốn thêm bao nhiêu chi phí?

## 3. ĐỐI TƯỢNG VÀ PHẠM VI NGHIÊN CỨU

- **Đối tượng:** 12 LLM mã nguồn mở cỡ tối đa khoảng 10 tỉ tham số, phát hành 2024–2026. Hai mô hình được đánh giá đầy đủ và tinh chỉnh LoRA là Qwen2.5-Coder-7B-Instruct và Gemma 4 E4B-it. Để gọn, báo cáo gọi chúng là **Qwen** và **Gemma**, và gọi bản sau tinh chỉnh là **Qwen-SFT** và **Gemma-SFT**.
- **Dữ liệu:** ViBIRD, gồm tập train (9.428 câu trên 69 cơ sở dữ liệu) và tập dev (1.534 câu trên 11 cơ sở dữ liệu), dùng cơ sở dữ liệu SQLite và mô tả cột gốc của BIRD. Báo cáo gọi các tập theo vai trò: tập train, gọi là tập nguồn ViBIRD-train, được tách theo cơ sở dữ liệu thành **tập kiểm định** (551 câu) để phát triển phương pháp và **tập huấn luyện** (8.270 câu) để huấn luyện; tập dev được dùng làm **tập kiểm tra**, giữ nguyên và chỉ dùng để báo cáo.
- **Phần cứng:** suy luận bằng vLLM trên một GPU NVIDIA L4 hoặc L40S, huấn luyện trên một GPU NVIDIA A100 80 GB.
- **Ngoài phạm vi:** mô hình thương mại đóng (như GPT-4), học tăng cường, các hệ quản trị khác SQLite và hội thoại nhiều lượt.

## 4. PHƯƠNG PHÁP NGHIÊN CỨU

- **Tách phát triển và báo cáo.** Chọn mô hình, thiết kế phản hồi, chọn cấu hình few-shot và chọn checkpoint đều làm trên tập kiểm định. Tập kiểm tra chỉ chạy sau khi đã chốt cấu hình.
- **Đánh giá có kiểm định.** EX được tính theo định nghĩa của BIRD với mẫu số là toàn bộ tập; mỗi tỷ lệ kèm khoảng tin cậy Wilson 95%, mỗi so sánh trên cùng tập câu hỏi dùng kiểm định McNemar chính xác. Soft F1 được báo cáo kèm để biết câu sai lệch xa hay gần đáp án.
- **Phân loại câu sai.** Mỗi câu của tập kiểm tra được xếp vào một trong bốn nhóm: đúng ngay lần đầu; có dấu hiệu lỗi và được sửa đúng; có dấu hiệu lỗi nhưng sửa không được; lỗi im lặng. Nhờ đó biết được mỗi cách cải thiện sửa được những câu nào và không với tới những câu nào.
- **So sánh đối chứng.** Các thành phần của phản hồi được thêm vào lần lượt để đo đóng góp của từng thành phần. Phương án cho mô hình tự xem lại câu SQL mà không chạy thử được dùng để tách tác dụng của việc chạy thử khỏi tác dụng của việc cho mô hình làm thêm một lần. Mô hình sau tinh chỉnh được chạy cùng điều kiện với mô hình gốc (cùng prompt, cùng cách phục vụ) để so sánh công bằng.
- **Kiểm tra dữ liệu.** SQL chuẩn được chạy lại tự động để loại các câu không chấm được, và bản dịch được kiểm tra hình thức tự động trước khi diễn giải kết quả.

## 5. CÁC ĐÓNG GÓP CHÍNH

- Phân loại từng câu sai theo việc nó có dấu hiệu khi chạy hay không. Ở cả hai mô hình, khoảng 26% câu của tập kiểm tra là lỗi im lặng, nên phản hồi thực thi tối đa chỉ đạt khoảng 73–74%. Mô hình giỏi hơn cũng không có ít lỗi im lặng hơn.
- Một vòng lặp phản hồi thực thi chỉ đọc cơ sở dữ liệu và không cần đáp án, gồm thông báo lỗi, gợi ý giá trị, gợi ý lược đồ, kiểm tra kết quả bất thường và chẩn đoán nguyên nhân. Vòng lặp tăng EX của hai mô hình thêm 6,00 và 7,30 điểm (có ý nghĩa thống kê) mà không làm sai câu nào vốn đúng.
- Tinh chỉnh LoRA cả hai mô hình với cùng dữ liệu và cùng cấu hình, so sánh cùng điều kiện với mô hình gốc. [CHỜ SFT: mức tăng EX, thay đổi của lỗi im lặng, kết quả khi kết hợp với PHTT.]
- Bảng so sánh 12 mô hình mở trên ViBIRD, các phát hiện về chất lượng dữ liệu và bản dịch ViBIRD, và ứng dụng minh họa ViSQL chạy cục bộ.

## 6. BỐ CỤC BÁO CÁO

Ngoài phần Mở đầu, báo cáo gồm năm chương, phần Kết luận và bốn phụ lục:

- **Chương 1** tổng quan bài toán Text-to-SQL, các bộ dữ liệu, các hướng dùng LLM và phản hồi thực thi, và khoảng trống nghiên cứu với tiếng Việt.
- **Chương 2** trình bày kiến thức nền: LLM, giải mã, kỹ thuật prompt, LoRA, độ đo EX và Soft F1, và các công cụ thống kê.
- **Chương 3** mô tả hệ thống, hai loại câu sai, vòng lặp phản hồi thực thi, các phương án đối chứng và cách tinh chỉnh LoRA.
- **Chương 4** trình bày dữ liệu, thiết lập thí nghiệm, các bước thiết kế trên tập kiểm định, kết quả trên tập kiểm tra theo bốn nhóm câu, và thảo luận.
- **Chương 5** giới thiệu ứng dụng minh họa ViSQL.
- **Kết luận** trả lời bốn câu hỏi nghiên cứu, nêu hạn chế và hướng phát triển.
