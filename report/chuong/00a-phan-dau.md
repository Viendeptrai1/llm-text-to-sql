# LỜI CẢM ƠN

Để hoàn thành tiểu luận chuyên ngành với đề tài *"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"*, nhóm chúng em xin bày tỏ lòng biết ơn chân thành và sâu sắc đến tất cả quý thầy cô, bạn bè và gia đình đã luôn đồng hành, hỗ trợ trong suốt quá trình thực hiện.

Trước hết, nhóm xin gửi lời cảm ơn trân trọng nhất đến **TS. Phan Thị Huyền Trang** — giảng viên hướng dẫn trực tiếp của đề tài. Cô đã tận tình định hướng nghiên cứu, góp ý sắc bén về phương pháp thực nghiệm, kiểm định thống kê cũng như cấu trúc trình bày khoa học, giúp nhóm hoàn thiện công trình một cách chặt chẽ và trung thực nhất.

Nhóm xin chân thành cảm ơn quý thầy cô **Bộ môn Trí tuệ Nhân tạo**, **Khoa Công nghệ Thông tin** và **Trường Đại học Sư phạm Kỹ thuật TP. Hồ Chí Minh** đã truyền đạt nền tảng kiến thức vững chắc về khoa học máy tính, học sâu và xử lý ngôn ngữ tự nhiên trong suốt quá trình học tập tại trường.

Nhóm cũng xin cảm ơn các tác giả của bộ dữ liệu BIRD, ViBIRD cùng cộng đồng nghiên cứu mã nguồn mở đã công bố dữ liệu, mô hình trọng số mở và các công cụ huấn luyện, suy luận giúp thực nghiệm có thể tái lập minh bạch.

Cuối cùng, nhóm xin gửi lời cảm ơn đến gia đình và bạn bè đã luôn động viên, tạo điều kiện thuận lợi để nhóm hoàn thành tốt tiểu luận chuyên ngành này. Dù đã nỗ lực tối đa trong quá trình nghiên cứu và kiểm chứng, báo cáo khó tránh khỏi những thiếu sót nhất định; nhóm rất mong nhận được những ý kiến đóng góp quý báu từ quý thầy cô trong hội đồng để hoàn thiện hơn trong các nghiên cứu tiếp theo.

*TP. Hồ Chí Minh, tháng 11 năm 2026*

**Nhóm sinh viên thực hiện**

Phan Quốc Viễn – Nghiêm Quang Huy

# TÓM TẮT

Text-to-SQL là bài toán chuyển câu hỏi bằng ngôn ngữ tự nhiên thành câu lệnh SQL để truy vấn cơ sở dữ liệu. Đề tài nghiên cứu bài toán này với câu hỏi tiếng Việt, trên bộ dữ liệu ViBIRD, dùng các mô hình ngôn ngữ lớn mã nguồn mở cỡ nhỏ (dưới khoảng 10 tỉ tham số) chạy được trên một GPU.

Câu SQL sai có hai loại. Loại thứ nhất có dấu hiệu khi chạy: báo lỗi, không trả về dòng nào, trả về NULL, hoặc ra kết quả bất thường. Loại thứ hai chạy bình thường và ra một kết quả trông hợp lý, nhưng không đúng điều người dùng hỏi; báo cáo gọi đây là **lỗi im lặng**. Đề tài đánh giá hai cách cải thiện. Cách thứ nhất là phản hồi thực thi (PHTT): chạy thử câu SQL, nếu thấy dấu hiệu lỗi thì gửi lại cho mô hình thông báo lỗi và các gợi ý lấy từ cơ sở dữ liệu để mô hình sửa. Cách này chỉ sửa được loại thứ nhất. Cách thứ hai là tinh chỉnh mô hình bằng LoRA trên 8.162 câu hỏi tiếng Việt có đáp án, nhằm giúp mô hình hiểu câu hỏi tốt hơn ngay từ đầu, kể cả những câu dễ mắc lỗi im lặng.

Trên tập kiểm tra (1.534 câu), PHTT tăng độ chính xác thực thi (EX) của Qwen2.5-Coder-7B từ 46,22% lên 52,22% và của Gemma 4 E4B từ 54,17% lên 61,47%, không làm sai câu nào vốn đúng. Cho mô hình tự xem lại câu SQL mà không chạy thử thì không tăng được như vậy, nên điều quyết định là thông tin lấy từ việc chạy thử. Tuy vậy, ở cả hai mô hình có khoảng 26% câu hỏi bị lỗi im lặng, nên dù sửa hoàn hảo mọi câu có dấu hiệu lỗi, PHTT cũng chỉ đạt tối đa khoảng 73–74%. [CHỜ SFT: EX của hai mô hình sau tinh chỉnh, tỷ lệ lỗi im lặng trước và sau tinh chỉnh, EX khi dùng cả tinh chỉnh lẫn PHTT.]

Ngoài ra, cùng câu hỏi nhưng viết bằng tiếng Anh thì mô hình trả lời đúng hơn 2–7 điểm, cho thấy một phần lỗi đến từ việc hiểu câu hỏi tiếng Việt. Đề tài cũng xây dựng ứng dụng minh họa ViSQL.

# DANH MỤC KÝ HIỆU VÀ CHỮ VIẾT TẮT

| **Chữ viết tắt / Ký hiệu** | **Tiếng Anh / Diễn giải gốc** | **Ý nghĩa tiếng Việt** |
|:---|:---|:---|
| BF16 | Brain Floating Point 16-bit | Định dạng dấu phẩy động 16-bit |
| BIRD | Big Bench for Large-Scale Database Grounded Text-to-SQL | Bộ chuẩn đánh giá Text-to-SQL quy mô lớn |
| CSDL | Database | Cơ sở dữ liệu |
| DDL | Data Definition Language | Ngôn ngữ định nghĩa dữ liệu (CREATE TABLE, khóa ngoại) |
| EX | Execution Accuracy | Độ chính xác thực thi (so tập hợp dòng theo chuẩn BIRD) |
| FP16 | Half-Precision Floating Point 16-bit | Dấu phẩy động độ chính xác bán phần 16-bit |
| GPU | Graphics Processing Unit | Bộ xử lý đồ họa |
| KTC 95% | 95% Confidence Interval | Khoảng tin cậy 95% (theo công thức Wilson) |
| KV cache | Key–Value Cache | Bộ nhớ đệm khóa–giá trị trong suy luận Transformer |
| LLM | Large Language Model | Mô hình ngôn ngữ lớn |
| LoRA | Low-Rank Adaptation | Thích ứng hạng thấp cho tinh chỉnh hiệu quả tham số |
| MBR-Exec | Minimum Bayes Risk Execution | Chọn ứng viên theo sự đồng thuận kết quả thực thi |
| MLX | Apple Machine Learning Framework | Thư viện suy luận mô hình trên Apple Silicon |
| NF4 | 4-bit NormalFloat | Định dạng lượng tử hóa 4-bit trong QLoRA |
| NLL | Negative Log-Likelihood | Hàm mất mát âm log-hợp lý |
| PEFT | Parameter-Efficient Fine-Tuning | Tinh chỉnh hiệu quả tham số |
| PHTT | Execution Feedback | Phản hồi thực thi (phương pháp chính của đề tài) |
| QLoRA | Quantized Low-Rank Adaptation | Tinh chỉnh LoRA trên mô hình lượng tử hóa 4-bit |
| RAM / VRAM | Random Access Memory / Video RAM | Bộ nhớ hệ thống / Bộ nhớ đồ họa GPU |
| RQ1–RQ4 | Research Questions 1 to 4 | Bốn câu hỏi nghiên cứu của đề tài |
| SFT | Supervised Fine-Tuning | Tinh chỉnh có giám sát |
| SQL | Structured Query Language | Ngôn ngữ truy vấn có cấu trúc |
| STaR | Self-Taught Reasoner | Phương pháp tự huấn luyện suy luận có lọc |
| TF-IDF | Term Frequency – Inverse Document Frequency | Trọng số tần suất từ – nghịch đảo tần suất văn bản |
| ViBIRD | Vietnamese BIRD | Phiên bản tiếng Việt của bộ dữ liệu BIRD (hoadm/vibird) |
| vLLM | Virtual Large Language Model | Động cơ phục vụ suy luận LLM hiệu năng cao (PagedAttention) |
| d<sub>TV</sub> | Total Variation Distance | Khoảng cách biến thiên toàn phần giữa hai phân bố |
| p | p-value | Giá trị p của kiểm định thống kê McNemar hai phía |
