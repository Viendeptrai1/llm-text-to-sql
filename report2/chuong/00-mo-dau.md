# MỞ ĐẦU

## 1. LÝ DO CHỌN ĐỀ TÀI

Một câu lạc bộ sinh viên lưu danh sách 33 người trong bảng `member`. Cột `position` ghi chức vụ của từng người bằng tiếng Anh: `'Member'`, `'President'`, `'Secretary'`, … Một người không biết SQL muốn hỏi: “Câu lạc bộ có bao nhiêu người giữ chức vụ thành viên?”

Bài toán Text-to-SQL yêu cầu mô hình ngôn ngữ viết truy vấn SQL trả lời câu hỏi này. Đáp án đúng là 26. Giả sử mô hình viết một trong ba truy vấn sau:

- (a) `SELECT COUNT(*) FROM member WHERE role = 'Member'`
- (b) `SELECT COUNT(*) FROM member WHERE position = 'Thành viên'`
- (c) `SELECT COUNT(*) FROM member`

Truy vấn (a) báo lỗi vì bảng không có cột `role`. Truy vấn (b) trả về 0 vì cột `position` không lưu chuỗi `'Thành viên'`. Truy vấn (c) trả về 33. Cả ba đều sai, nhưng chỉ (a) và (b) có dấu hiệu để nghi ngờ. Con số 33 trông bình thường, nên người hỏi không biết là sai. Đề tài gọi trường hợp (c) là *lỗi im lặng*.

Từ đó có hai câu hỏi. Nếu cho mô hình xem kết quả chạy của (a) và (b), mô hình có sửa được không? Với (c), nếu huấn luyện thêm mô hình trên các cặp câu hỏi tiếng Việt và truy vấn đúng, lỗi có giảm không? Đề tài trả lời hai câu hỏi này trên các mô hình mở có tối đa khoảng 10 tỉ tham số, chạy được trên một GPU.

## 2. MỤC TIÊU VÀ CÂU HỎI NGHIÊN CỨU

Trở lại câu hỏi ở mục 1. Truy vấn đúng là `SELECT COUNT(*) FROM member WHERE position = 'Member'`. Câu hỏi không nhắc đến cột `position`, cũng không cho biết “thành viên” được lưu là `'Member'`. Mô hình phải tự suy ra hai điều này từ câu hỏi và cơ sở dữ liệu. Đề tài gọi khả năng đó là *khả năng suy luận*.

Đề tài đo khả năng suy luận qua kết quả chạy truy vấn. Cho một câu hỏi và truy vấn chuẩn của nó, chạy truy vấn của mô hình và truy vấn chuẩn trên cùng cơ sở dữ liệu. Nếu hai truy vấn trả về cùng tập dòng thì câu đó được tính là đúng. Tỷ lệ câu đúng gọi là *độ chính xác thực thi* (EX).

Dữ liệu là ViBIRD, bản tiếng Việt của bộ BIRD (Li et al., 2023). Câu hỏi được dịch sang tiếng Việt, còn tên bảng, tên cột và giá trị lưu giữ nguyên tiếng Anh. Đề tài thử hai cách nâng EX:

- Phản hồi thực thi (PHTT): chạy thử truy vấn. Nếu truy vấn báo lỗi hoặc có kết quả đáng ngờ như (a) và (b), gửi thông tin đó cho mô hình viết lại.
- Tinh chỉnh có giám sát (SFT): huấn luyện thêm mô hình trên các cặp câu hỏi tiếng Việt và truy vấn chuẩn. Đề tài dùng LoRA, chỉ cập nhật một phần nhỏ tham số, để huấn luyện được trên một GPU.

Cần trả lời bốn câu hỏi:

- **RQ1.** Khi chưa áp dụng cách nào, mô hình đạt EX bao nhiêu trên ViBIRD? Cùng những câu đó nhưng hỏi bằng tiếng Anh thì EX chênh lệch bao nhiêu?
- **RQ2.** PHTT làm EX thay đổi bao nhiêu, và sửa được những loại lỗi nào?
- **RQ3.** SFT làm EX và tỷ lệ lỗi im lặng thay đổi bao nhiêu?
- **RQ4.** Dùng cả hai cách thì EX và chi phí tính toán thay đổi thế nào so với dùng từng cách?

## 3. ĐỐI TƯỢNG VÀ PHẠM VI NGHIÊN CỨU

Đối tượng nghiên cứu là hai phương pháp PHTT và SFT, áp dụng cho mô hình ngôn ngữ mở có tối đa khoảng 10 tỉ tham số. Nhóm chạy thử 12 mô hình phát hành từ năm 2024 đến năm 2026 trên cùng 551 câu hỏi, rồi chọn hai mô hình có EX cao nhất: Qwen2.5-Coder-7B-Instruct (Hui et al., 2024) và Gemma 4 E4B-it (Gemma Team, 2026). Từ đây gọi tắt là Qwen và Gemma.

Mỗi mô hình được đánh giá trên 1.534 câu hỏi của ViBIRD, thuộc 11 cơ sở dữ liệu SQLite không có trong dữ liệu huấn luyện. Mỗi câu hỏi độc lập với các câu còn lại: mô hình nhận một câu hỏi và trả về một truy vấn.

Đề tài không xét mô hình thương mại đóng, học tăng cường, và hội thoại mà câu sau phụ thuộc câu trước. Riêng ứng dụng minh họa ở Chương 4 có hỗ trợ hỏi nối tiếp, nhưng phần này không nằm trong thực nghiệm chính.
