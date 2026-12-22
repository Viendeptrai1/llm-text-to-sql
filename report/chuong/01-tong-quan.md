# CHƯƠNG 1: TỔNG QUAN LÝ THUYẾT

## 1.1. GIỚI THIỆU

Đầu vào của hệ thống Text-to-SQL gồm câu hỏi và lược đồ cơ sở dữ liệu. Khi có quy ước lưu trữ riêng, hệ thống cũng nhận phần kiến thức ngoài để giải thích quy ước đó. Đầu ra là truy vấn SQL có kết quả trả lời câu hỏi. Trong mẫu ở Bảng 1.1, hệ thống cần lấy điểm SAT và hình thức học từ hai bảng khác nhau.

**Bảng 1.1.** Một mẫu Text-to-SQL tiếng Việt trong ViBIRD (cơ sở dữ liệu california_schools)

| Thành phần | Nội dung |
|:---|:---|
| Câu hỏi | *Có bao nhiêu trường có điểm trung bình môn Toán lớn hơn 400 trong kỳ SAT và chỉ là trường học trực tuyến?* |
| Kiến thức ngoài | *Chỉ là trường học trực tuyến ám chỉ* `Virtual = 'F'` |
| Lược đồ rút gọn | `satscores(cds, AvgScrMath, ...), schools(CDSCode, School, Virtual, ...)` |
| SQL chuẩn | `SELECT COUNT(DISTINCT T2.School) FROM satscores AS T1 INNER JOIN schools AS T2 ON T1.cds = T2.CDSCode WHERE T2.Virtual = 'F' AND T1.AvgScrMath > 400` |

Cụm “điểm trung bình môn Toán” tương ứng với cột `AvgScrMath` của bảng `satscores`. Hình thức học nằm ở cột `Virtual` của bảng `schools`. Việc xác định các cột này là liên kết lược đồ (*schema linking*). Từ kiến thức ngoài, mô hình còn phải nhận ra quy ước `Virtual = 'F'` dùng cho trường chỉ dạy trực tuyến. Đây là bước khớp giá trị (*value grounding*). Truy vấn nối hai bảng theo mã trường, lọc các trường chỉ dạy trực tuyến có điểm Toán trung bình trên 400 rồi đếm số tên trường khác nhau.

Có thể hỗ trợ mô hình bằng ví dụ trong prompt, bằng kết quả chạy thử hoặc bằng dữ liệu tinh chỉnh. Nhóm chọn phản hồi thực thi để chỉ yêu cầu sửa khi truy vấn có dấu hiệu lỗi. Với các câu vòng sửa bỏ qua, nhóm kiểm tra khả năng cải thiện ở lần sinh đầu bằng SFT trên dữ liệu tiếng Việt. LoRA giảm số tham số phải cập nhật, phù hợp với điều kiện huấn luyện trên một GPU.

Trên ViBIRD, nhóm đo phần đóng góp của từng thành phần phản hồi và theo dõi các câu hỏi được sửa đúng hoặc bị làm sai trước và sau tinh chỉnh. So sánh theo từng câu cho phép xác định hai phương pháp bổ sung cho nhau ở nhóm lỗi nào.

## 1.2. CÁC NGHIÊN CỨU LIÊN QUAN

### 1.2.1. Các bộ dữ liệu Text-to-SQL

Spider (Yu et al., 2018) chia dữ liệu theo cơ sở dữ liệu để kiểm tra khả năng viết SQL trên lược đồ chưa thấy khi huấn luyện. BIRD (Li et al., 2023) có thêm tên cột viết tắt và giá trị lưu trữ chưa chuẩn hóa. Nhiều câu hỏi vì thế đi kèm kiến thức ngoài giải thích cách dữ liệu được lưu.

ViText2SQL (Nguyen et al., 2020) dịch thủ công cả câu hỏi và tên bảng, tên cột của Spider sang tiếng Việt. ViBIRD (hoadm/vibird) dịch câu hỏi và kiến thức ngoài từ BIRD. Lược đồ, giá trị lưu và mô tả cột vẫn dùng bản gốc.

**Bảng 1.2.** So sánh các bộ dữ liệu Text-to-SQL liên quan

| Bộ dữ liệu | Ngôn ngữ câu hỏi | Ngôn ngữ lược đồ | Train / Dev | Số cơ sở dữ liệu | Kiến thức ngoài |
|:---|:---|:---|:---:|:---:|:---:|
| Spider | Anh | Anh | 8.659 / 1.034 | 200 | Không |
| ViText2SQL | Việt | Việt | 6.831 / 954 | 166 | Không |
| BIRD | Anh | Anh | 9.428 / 1.534 | 95 | Có |
| ViBIRD | Việt | Anh | 9.428 / 1.534 | 80 | Có |

*Trong 95 cơ sở dữ liệu của BIRD, 80 cơ sở dữ liệu được công bố thuộc phần train và dev. ViBIRD sử dụng 80 cơ sở dữ liệu này.*

ViBIRD phù hợp với câu hỏi nghiên cứu về liên kết giữa câu hỏi tiếng Việt và lược đồ tiếng Anh. BIRD và ViBIRD dùng chung cơ sở dữ liệu, nên nhóm có thể ghép từng câu tiếng Việt với câu tiếng Anh tương ứng khi đánh giá.

### 1.2.2. Các phương pháp Text-to-SQL

DIN-SQL (Pourreza & Rafiei, 2023) chia việc sinh SQL thành nhiều bước và cho mô hình tự sửa. DAIL-SQL (Gao et al., 2024) khảo sát cách biểu diễn câu hỏi và chọn ví dụ cho prompt. Trên ViBIRD, ViR² của Dinh và Tran (2026) chọn ví dụ qua hai giai đoạn. Đề tài dùng few-shot làm đối chứng để so sánh việc đưa ví dụ trước khi sinh SQL với việc gửi thông tin sau khi chạy thử.

CodeS (Li et al., 2024) tiền huấn luyện tiếp trên dữ liệu SQL rồi tinh chỉnh có giám sát. Đề tài vận dụng bước tinh chỉnh có giám sát cho các cặp câu hỏi tiếng Việt và truy vấn chuẩn. CodeS và CHESS (Talaei et al., 2024) tra cứu giá trị trước khi sinh SQL. Trong quy trình của đề tài, hệ thống tìm giá trị gợi ý ở bước sửa, khi truy vấn trả về kết quả rỗng, toàn NULL hoặc có dấu hiệu bất thường.

Kết quả thực thi còn được dùng ở những thời điểm khác. Wang et al. (2018) chạy thử từng phần của truy vấn để loại sớm các phương án có dấu hiệu lỗi. MBR-Exec (Shi et al., 2022) chạy nhiều truy vấn và chọn theo mức đồng thuận của kết quả. SQL-R1 (Ma et al., 2025) và Arctic-Text2SQL-R1 (Yao et al., 2025) dùng kết quả chạy để tính phần thưởng khi huấn luyện bằng học tăng cường.

Self-Debugging (Chen et al., 2024) cho mô hình tự sửa SQL từ thông báo lỗi hoặc dữ liệu trả về. MAC-SQL (Wang et al., 2025) giao việc chạy thử và phát hiện lỗi cho tác tử Refiner. Dựa vào hai công trình này, nhóm xây dựng vòng chạy thử, gửi phản hồi kèm gợi ý lược đồ hoặc giá trị nếu có, rồi thực thi truy vấn đã sửa. Nghiên cứu của Huang et al. (2024) về tự sửa khi thiếu thông tin kiểm chứng là cơ sở cho cấu hình đối chứng tự xem lại truy vấn mà không nhận kết quả thực thi.

**Bảng 1.3.** Các công trình liên quan và phần đề tài kế thừa

| Công trình | Dữ liệu | Ý tưởng chính | Ưu điểm | Hạn chế | Vận dụng trong đề tài |
|:---|:---|:---|:---|:---|:---|
| DIN-SQL (2023) | Spider, BIRD | Sinh SQL theo bước, tự sửa | Không cần huấn luyện | Nhiều lượt gọi | Tham khảo cách thiết kế bước tự sửa |
| DAIL-SQL (2024) | Spider, BIRD | Chọn ví dụ few-shot | Tiết kiệm token | Cần kho ví dụ | Xây dựng đối chứng few-shot |
| CodeS (2024) | Spider, BIRD | Huấn luyện trên SQL, tra giá trị | Mô hình nhỏ đạt EX cao | Tốn chi phí tiền huấn luyện | Tinh chỉnh mô hình mở, tra cứu giá trị |
| MBR-Exec (2022) | MBPP, Spider, NL2Bash | Chọn kết quả phổ biến nhất | Không cần huấn luyện | Phải chạy nhiều truy vấn | Tham khảo cách chọn truy vấn |
| Self-Debugging (2024) | Spider, MBPP, TransCoder | Tự sửa theo kết quả chạy | Không cần huấn luyện | Thiếu gợi ý về giá trị | Xây dựng vòng lặp phản hồi thực thi |
| Huang et al. (2024) | GSM8K, HotpotQA, CommonSenseQA | Khảo sát khả năng tự sửa | Làm rõ vai trò của phản hồi | Chưa xét Text-to-SQL | Đánh giá vai trò của thông tin thực thi |
| MAC-SQL (2025) | Spider, BIRD | Phân công nhiều tác tử | Sửa lỗi thực thi | Nhiều lượt gọi | Phát hiện và sửa lỗi thực thi |
| CHESS (2024) | BIRD | Tra giá trị, rút gọn lược đồ | EX cao trên BIRD | Quy trình phức tạp | Gợi ý giá trị khi sửa SQL |
| SQL-R1 (2025) | Spider, BIRD | Học tăng cường theo kết quả chạy | Mô hình mở đạt EX cao | Suy luận dài | Tham khảo hướng học tăng cường |
| ViText2SQL (2020) | ViText2SQL | Dịch câu hỏi và lược đồ Spider | Hỗ trợ tiếng Việt | Lược đồ đã dịch | So sánh đặc điểm dữ liệu tiếng Việt |
| ViR² (2026) | ViBIRD | Chọn ví dụ qua hai giai đoạn | Cung cấp ViBIRD | Tập trung vào prompt | Chọn ViBIRD làm dữ liệu thực nghiệm |

### 1.2.3. Khoảng trống nghiên cứu

Trong các công trình nhóm khảo sát, ViR² nghiên cứu cách chọn ví dụ trên ViBIRD. Các nghiên cứu về tự sửa SQL chủ yếu dùng dữ liệu tiếng Anh. Với câu hỏi tiếng Việt và lược đồ tiếng Anh, cần kiểm tra xem từng thành phần phản hồi giúp mô hình nhỏ sửa được lỗi nào và kết quả khác ra sao so với khi mô hình tự xem lại truy vấn.

Nhóm cũng kiểm tra mức tăng EX khi áp dụng phản hồi thực thi sau SFT. Một giá trị EX tổng hợp có thể che khuất việc hai cấu hình trả lời sai những câu khác nhau. Vì vậy, phép so sánh xét cả các câu được sửa đúng, các câu đúng bị làm sai và những thay đổi trong nhóm lỗi im lặng.
