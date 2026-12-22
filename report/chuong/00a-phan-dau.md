# LỜI CẢM ƠN

Nhóm chúng em xin cảm ơn TS. Phan Thị Huyền Trang đã hướng dẫn đề tài *"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"*. Những góp ý của cô về thiết kế thực nghiệm, kiểm định thống kê và cách trình bày đã giúp nhóm hoàn thành báo cáo.

Nhóm cảm ơn các thầy cô Bộ môn Trí tuệ Nhân tạo, Khoa Công nghệ Thông tin, Trường Đại học Công nghệ Kỹ thuật TP. Hồ Chí Minh đã trang bị kiến thức về khoa học máy tính, học sâu và xử lý ngôn ngữ tự nhiên. Nhóm cũng cảm ơn các tác giả của BIRD, ViBIRD và những người đã công bố các mô hình trọng số mở cùng các công cụ mà đề tài sử dụng.

Nhóm xin cảm ơn gia đình và bạn bè đã động viên, hỗ trợ trong quá trình thực hiện tiểu luận.

*TP. Hồ Chí Minh, tháng 12 năm 2026*

**Nhóm sinh viên thực hiện**

Phan Quốc Viễn – Nghiêm Quang Huy

# TÓM TẮT

Đề tài đánh giá hai cách cải thiện kết quả Text-to-SQL tiếng Việt trên ViBIRD với các mô hình trọng số mở dưới khoảng 10 tỉ tham số, có thể chạy trên một GPU. Với phản hồi thực thi (PHTT), hệ thống chạy thử SQL và yêu cầu mô hình sửa khi phát hiện dấu hiệu như lỗi thực thi, kết quả rỗng, toàn NULL hoặc kết quả bất thường. Với tinh chỉnh có giám sát (SFT), nhóm dùng LoRA để huấn luyện mô hình trên 8.162 cặp câu hỏi tiếng Việt và truy vấn chuẩn.

Trên 1.534 câu kiểm tra, PHTT nâng độ chính xác thực thi (EX) của Qwen2.5-Coder-7B từ 46,28% lên 52,28% và của Gemma 4 E4B từ 54,24% lên 61,54%. Các câu đúng ban đầu vẫn giữ kết quả đúng trong thực nghiệm này. Cấu hình tự xem lại truy vấn đạt EX thấp hơn PHTT trên cả hai mô hình. Sau SFT, EX đạt 53,46% ở Qwen và 57,56% ở Gemma. Tuy số câu đúng tăng, hai mô hình lần lượt trả lời sai 109 và 75 câu vốn đúng. Khi kết hợp SFT và PHTT, EX đạt 58,02% ở Qwen và 63,89% ở Gemma, cao nhất trong các cấu hình đã thử.

Khoảng 25 đến 26% câu hỏi gặp lỗi im lặng trước và sau tinh chỉnh. Ở những câu này, truy vấn đầu tiên cho kết quả sai mà hệ thống không phát hiện dấu hiệu để yêu cầu sửa. SFT khắc phục một số lỗi im lặng và tạo thêm các lỗi mới cùng loại. Với các quy tắc kích hoạt hiện tại, ngay cả khi sửa đúng mọi truy vấn được yêu cầu sửa, EX cũng chỉ đạt khoảng 73 đến 75%. Trong phép đối chiếu với tiếng Anh gốc, đầu vào tiếng Việt cho EX thấp hơn khoảng 2 đến 7 điểm phần trăm. Nhóm đưa quy trình sinh và sửa SQL vào ứng dụng minh họa ViSQL.

# DANH MỤC KÝ HIỆU VÀ CHỮ VIẾT TẮT

| **Chữ viết tắt / Ký hiệu** | **Tiếng Anh / Diễn giải gốc** | **Ý nghĩa tiếng Việt** |
|:---|:---|:---|
| BF16 | Brain Floating Point 16-bit | Định dạng dấu phẩy động 16-bit |
| BIRD | Big Bench for Large-Scale Database Grounded Text-to-SQL | Bộ chuẩn đánh giá Text-to-SQL quy mô lớn |
| DDL | Data Definition Language | Ngôn ngữ định nghĩa dữ liệu (CREATE TABLE, khóa ngoại) |
| EX | Execution Accuracy | Độ chính xác thực thi (so tập hợp dòng theo chuẩn BIRD) |
| GPU | Graphics Processing Unit | Bộ xử lý đồ họa |
| KV cache | Key–Value Cache | Bộ nhớ đệm khóa–giá trị trong suy luận Transformer |
| LLM | Large Language Model | Mô hình ngôn ngữ lớn |
| LoRA | Low-Rank Adaptation | Thích ứng hạng thấp cho tinh chỉnh hiệu quả tham số |
| MBR-Exec | Minimum Bayes Risk Execution | Chọn ứng viên theo sự đồng thuận kết quả thực thi |
| MLX | Apple Machine Learning Framework | Thư viện suy luận mô hình trên Apple Silicon |
| NLL | Negative Log-Likelihood | Hàm mất mát âm log-hợp lý |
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
