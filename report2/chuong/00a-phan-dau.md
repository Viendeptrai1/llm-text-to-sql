# LỜI CẢM ƠN

Nhóm chúng em xin cảm ơn TS. Phan Thị Huyền Trang đã hướng dẫn đề tài “Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi”. Những góp ý của cô về thiết kế thực nghiệm, kiểm định thống kê và cách trình bày đã giúp nhóm hoàn thành báo cáo.

Nhóm cảm ơn các thầy cô Bộ môn Trí tuệ Nhân tạo, Khoa Công nghệ Thông tin, Trường Đại học Công nghệ Kỹ thuật TP. Hồ Chí Minh đã trang bị kiến thức về khoa học máy tính, học sâu và xử lý ngôn ngữ tự nhiên. Nhóm cũng cảm ơn các tác giả của BIRD, ViBIRD và những người đã công bố các mô hình trọng số mở cùng các công cụ mà đề tài sử dụng.

Nhóm xin cảm ơn gia đình và bạn bè đã động viên, hỗ trợ trong quá trình thực hiện tiểu luận.

*TP. Hồ Chí Minh, tháng 12 năm 2026*

**Nhóm sinh viên thực hiện**

Phan Quốc Viễn – Nghiêm Quang Huy

# TÓM TẮT

Đề tài nghiên cứu cách giúp mô hình ngôn ngữ viết đúng truy vấn SQL từ câu hỏi tiếng Việt, khi tên bảng và tên cột trong cơ sở dữ liệu là tiếng Anh. Nhóm thử hai phương pháp. Phản hồi thực thi chạy thử truy vấn và yêu cầu mô hình sửa nếu có dấu hiệu sai. Tinh chỉnh có giám sát huấn luyện thêm mô hình trên các cặp câu hỏi tiếng Việt và truy vấn đúng.

Hai phương pháp được đánh giá trên 1.534 câu hỏi của bộ dữ liệu ViBIRD. Khi dùng cả hai, tỷ lệ trả lời đúng tăng từ 46,28% lên 58,02% ở Qwen2.5-Coder-7B và từ 54,24% lên 63,89% ở Gemma 4 E4B. Phản hồi thực thi không làm sai câu nào vốn đúng. Tinh chỉnh cũng tăng số câu đúng, nhưng làm sai một số câu mà mô hình gốc trả lời được.

Khoảng một phần tư số câu hỏi vẫn gặp lỗi im lặng: truy vấn chạy bình thường nhưng cho kết quả sai. Cả hai phương pháp chưa làm giảm đáng kể loại lỗi này. Nhóm cũng xây dựng ứng dụng ViSQL để minh họa cách hỏi cơ sở dữ liệu bằng tiếng Việt.

# DANH MỤC KÝ HIỆU VÀ CHỮ VIẾT TẮT

| **Chữ viết tắt / Ký hiệu** | **Tiếng Anh / Diễn giải gốc** | **Ý nghĩa tiếng Việt** |
|:---|:---|:---|
| API | Application Programming Interface | Giao diện lập trình ứng dụng |
| BF16 | Brain Floating Point 16-bit | Định dạng dấu phẩy động 16-bit |
| BIRD | Big Bench for Large-Scale Database Grounded Text-to-SQL | Bộ chuẩn đánh giá Text-to-SQL quy mô lớn |
| CSDL | Database (viết tắt trong các hình) | Cơ sở dữ liệu |
| EX | Execution Accuracy | Độ chính xác thực thi (so tập hợp dòng theo chuẩn BIRD) |
| GPU | Graphics Processing Unit | Bộ xử lý đồ họa |
| KTC | Confidence Interval | Khoảng tin cậy (khoảng tin cậy Wilson 95%) |
| KV cache | Key–Value Cache | Bộ nhớ đệm khóa–giá trị trong suy luận Transformer |
| LLM | Large Language Model | Mô hình ngôn ngữ lớn |
| LoRA | Low-Rank Adaptation | Thích ứng hạng thấp cho tinh chỉnh hiệu quả tham số |
| MBR-Exec | Minimum Bayes Risk Execution | Chọn ứng viên theo sự đồng thuận kết quả thực thi |
| PEFT | Parameter-Efficient Fine-Tuning | Tinh chỉnh hiệu quả tham số |
| PHTT | Execution Feedback | Phản hồi thực thi (phương pháp chính của đề tài) |
| RQ1–RQ4 | Research Questions 1 to 4 | Bốn câu hỏi nghiên cứu của đề tài |
| SFT | Supervised Fine-Tuning | Tinh chỉnh có giám sát |
| SQL | Structured Query Language | Ngôn ngữ truy vấn có cấu trúc |
| TF-IDF | Term Frequency – Inverse Document Frequency | Trọng số tần suất từ – nghịch đảo tần suất văn bản |
| ViBIRD | Vietnamese BIRD | Phiên bản tiếng Việt của bộ dữ liệu BIRD (hoadm/vibird) |
| vLLM | (tên riêng, không viết tắt) | Thư viện phục vụ suy luận LLM hiệu năng cao (PagedAttention) |
| d<sub>TV</sub> | Total Variation Distance | Khoảng cách biến phân toàn phần giữa hai phân bố |
| p | p-value | Giá trị p của kiểm định thống kê McNemar hai phía |
