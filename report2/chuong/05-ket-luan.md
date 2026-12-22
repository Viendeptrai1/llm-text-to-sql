# CHƯƠNG 5: KẾT LUẬN

## 5.1. KẾT QUẢ ĐẠT ĐƯỢC

Đề tài thử hai cách giúp mô hình viết đúng truy vấn SQL từ câu hỏi tiếng Việt: phản hồi thực thi (PHTT) và tinh chỉnh có giám sát (SFT). Từ kết quả trên 1.534 câu của tập kiểm tra, bốn câu hỏi nghiên cứu được trả lời như sau.

**RQ1.** Khi chưa áp dụng cách nào, Qwen đạt EX 46,28% và Gemma đạt 54,24%. Hỏi bằng tiếng Anh, EX cao hơn 6,13 điểm phần trăm ở Qwen và 2,54 điểm ở Gemma.

**RQ2.** PHTT nâng EX lên 52,28% ở Qwen và 61,54% ở Gemma, không làm sai câu nào vốn đúng. Cách này sửa được những câu có dấu hiệu sai khi chạy, như báo lỗi, trả về rỗng hoặc toàn `NULL`. Tuy nhiên, nhiều câu có dấu hiệu sai vẫn chưa được sửa đúng.

**RQ3.** SFT nâng EX lên 53,46% ở Qwen và 57,56% ở Gemma, nhưng làm sai 109 và 75 câu vốn đúng. Tỷ lệ lỗi im lặng gần như không đổi, khoảng 25–26,5% số câu.

**RQ4.** Dùng cả hai cách cho EX cao nhất, 58,02% ở Qwen và 63,89% ở Gemma. So với chỉ dùng PHTT, số token mỗi câu còn giảm, vì mô hình đã tinh chỉnh ít phải sửa hơn. So với chỉ dùng SFT, số token tăng khoảng 28% ở Qwen và 25% ở Gemma. Ngoài ra còn một lần huấn luyện, dưới 5 giờ với Qwen và khoảng 8 giờ với Gemma.

Nhóm cũng xây dựng ViSQL, ứng dụng web cho phép hỏi cơ sở dữ liệu bằng tiếng Việt. Trên 30 câu thử nghiệm, ứng dụng đúng 20 câu khi giữ nguyên câu hỏi, bằng với kết quả của thực nghiệm trên cùng các câu đó, và đúng 21 câu khi câu hỏi đi qua bộ định tuyến.

## 5.2. ƯU ĐIỂM VÀ NHƯỢC ĐIỂM

**Ưu điểm**

- PHTT dùng được ngay cho mô hình có sẵn, không cần huấn luyện và không làm hỏng câu đúng.
- Hai mô hình đều là mô hình mở, chạy được trên một GPU, nên dữ liệu không phải gửi ra ngoài.
- Mọi cấu hình được so trên cùng một tập câu hỏi, có kiểm định thống kê.

**Nhược điểm**

- Khoảng một phần tư số câu vẫn sai mà không có dấu hiệu nào. PHTT không nhận ra những câu này, nên dù sửa đúng mọi câu có dấu hiệu, EX cũng chỉ đạt tối đa khoảng 73,5–75%.
- SFT mới được thử với một cấu hình huấn luyện, nên chưa biết có thể giảm số câu bị làm hỏng hay không.
- Kết quả mới có trên một bộ dữ liệu, với câu hỏi do mô hình dịch.

## 5.3. HƯỚNG PHÁT TRIỂN

- Giảm lỗi im lặng: cho mô hình viết nhiều truy vấn cho cùng một câu hỏi rồi so kết quả. Nếu các kết quả khác nhau, đó là dấu hiệu để xem lại câu trả lời.
- Giảm số câu bị SFT làm hỏng: phân tích 109 và 75 câu này, thử cấu hình huấn luyện khác và bổ sung dữ liệu.
- Học tăng cường: dùng kết quả chạy truy vấn làm phần thưởng khi huấn luyện, như SQL-R1 và Arctic-Text2SQL-R1.
- Đánh giá rộng hơn: thử trên câu hỏi do người Việt viết và trên cơ sở dữ liệu khác.
- Mở rộng ViSQL: kết nối PostgreSQL, MySQL và cho người dùng thật dùng thử.
