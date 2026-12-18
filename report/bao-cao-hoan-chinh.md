# LỜI CẢM ƠN

Nhóm chúng em xin cảm ơn TS. Phan Thị Huyền Trang đã hướng dẫn đề tài *"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"*. Những góp ý của cô về thiết kế thực nghiệm, kiểm định thống kê và cách trình bày đã giúp nhóm hoàn thành báo cáo.

Nhóm cảm ơn các thầy cô Bộ môn Trí tuệ Nhân tạo, Khoa Công nghệ Thông tin, Trường Đại học Công nghệ Kỹ thuật TP. Hồ Chí Minh đã trang bị kiến thức về khoa học máy tính, học sâu và xử lý ngôn ngữ tự nhiên. Nhóm cũng cảm ơn các tác giả của BIRD, ViBIRD và những người đã công bố các mô hình trọng số mở cùng các công cụ mà đề tài sử dụng.

Nhóm xin cảm ơn gia đình và bạn bè đã động viên, hỗ trợ trong quá trình thực hiện tiểu luận.

*TP. Hồ Chí Minh, tháng 11 năm 2026*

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
| CSDL | Database | Cơ sở dữ liệu |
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
| QLoRA | Quantized Low-Rank Adaptation | Tinh chỉnh LoRA trên mô hình lượng tử hóa 4-bit |
| RAM / VRAM | Random Access Memory / Video RAM | Bộ nhớ hệ thống / Bộ nhớ đồ họa GPU |
| RQ1–RQ4 | Research Questions 1 to 4 | Bốn câu hỏi nghiên cứu của đề tài |
| SFT | Supervised Fine-Tuning | Tinh chỉnh có giám sát |
| SQL | Structured Query Language | Ngôn ngữ truy vấn có cấu trúc |
| STaR | Self-Taught Reasoner | Phương pháp tự huấn luyện suy luận có lọc |
| TF-IDF | Term Frequency – Inverse Document Frequency | Trọng số tần suất từ – nghịch đảo tần suất văn bản |
| ViBIRD | Vietnamese BIRD | Phiên bản tiếng Việt của bộ dữ liệu BIRD (hoadm/vibird) |
| vLLM | (tên riêng, không viết tắt) | Thư viện phục vụ suy luận LLM hiệu năng cao (PagedAttention) |
| d<sub>TV</sub> | Total Variation Distance | Khoảng cách biến thiên toàn phần giữa hai phân bố |
| p | p-value | Giá trị p của kiểm định thống kê McNemar hai phía |

---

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

Nhóm khảo sát 12 mô hình ngôn ngữ mở phát hành từ năm 2024 đến năm 2026, có quy mô tối đa khoảng 10 tỉ tham số. Nhóm chọn Qwen2.5-Coder-7B-Instruct (Qwen) và Gemma 4 E4B-it (Gemma) để tinh chỉnh và đánh giá đầy đủ.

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

---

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
| ViText2SQL | Việt | Việt | 6.831 / 954 | 200 | Không |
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

---

# CHƯƠNG 2: CƠ SỞ LÝ THUYẾT

## 2.1. MÔ HÌNH NGÔN NGỮ LỚN

### 2.1.1. Khái niệm mô hình ngôn ngữ lớn

Mô hình ngôn ngữ lớn (Large Language Model, LLM) là mô hình học sâu có nhiều tham số. Khi tiền huấn luyện (*pre-training*) trên lượng lớn văn bản, mô hình học cách các từ xuất hiện và liên hệ với nhau trong ngữ cảnh. Nhiều LLM dựa trên kiến trúc Transformer (Vaswani và cộng sự, 2017), trong đó cơ chế tự chú ý (*self-attention*) kết hợp thông tin từ các vị trí khác nhau trong chuỗi.

Sau tiền huấn luyện, có thể dùng các cặp chỉ dẫn và câu trả lời để mô hình học cách đáp ứng yêu cầu bằng ngôn ngữ tự nhiên. Wei et al. (2022) gọi cách làm này là tinh chỉnh theo chỉ dẫn (*instruction tuning*).

### 2.1.2. Token và cơ chế sinh văn bản

Bộ tách token (*tokenizer*) chia văn bản thành các token rồi ánh xạ mỗi token sang một mã số. Token có thể là một từ, một phần của từ hoặc một ký hiệu. Hai mô hình có thể tách cùng một tên cột thành số token khác nhau.

Transformer chỉ có bộ giải mã (*decoder-only*) sinh từng token và đưa token vừa chọn vào ngữ cảnh cho bước kế tiếp. Gọi $x_t$ là token ở vị trí $t$, $x_{<t}$ là các token trước đó và $\theta$ là tham số của mô hình. Xác suất của chuỗi $T$ token là tích các xác suất dự đoán ở từng bước.

$$
P_\theta(x_1,\ldots,x_T)=\prod_{t=1}^{T}P_\theta(x_t\mid x_{<t}).
$$

Khi sinh SQL, mô hình bắt đầu từ prompt chứa yêu cầu và thông tin về cơ sở dữ liệu. Đến lúc sinh mệnh đề `WHERE`, phần truy vấn đã viết cũng nằm trong ngữ cảnh.

### 2.1.3. Phương pháp giải mã

Ở mỗi bước, mô hình ước lượng xác suất của các token trong bộ từ vựng $V$. Bộ giải mã có thể lấy mẫu dựa trên phân phối này. Giải mã tham lam (*greedy decoding*) chọn token có xác suất cao nhất tại từng bước.

$$
\hat{x}_t=\operatorname*{arg\,max}_{v\in V}P_\theta(v\mid x_{<t}).
$$

Nếu `COUNT` có xác suất cao nhất sau `SELECT`, bộ giải mã tham lam chọn `COUNT` rồi dùng nó làm ngữ cảnh cho bước sau. Một chuỗi gồm các lựa chọn có xác suất cao nhất ở từng bước vẫn có thể biểu diễn sai yêu cầu của người dùng.

## 2.2. KỸ THUẬT PROMPT TRONG TEXT-TO-SQL

### 2.2.1. Các thành phần của prompt

Một prompt Text-to-SQL có các thành phần sau.

- Chỉ dẫn nêu nhiệm vụ và định dạng đầu ra. Câu hỏi cho biết thông tin người dùng muốn truy vấn.
- Lược đồ mô tả bảng, cột, kiểu dữ liệu và quan hệ giữa các bảng. Các câu lệnh `CREATE TABLE` trong ngôn ngữ định nghĩa dữ liệu (DDL) có thể biểu diễn cả khóa chính và khóa ngoại.
- Mô tả cột giúp diễn giải tên, đơn vị hoặc cách mã hóa. Chẳng hạn, mô tả của `A2` có thể cho biết cột này lưu tên quận.
- Kiến thức ngoài giải thích quy ước hoặc công thức riêng của câu hỏi. Trong Bảng 1.1, trường chỉ dạy trực tuyến được biểu diễn bằng `Virtual = 'F'`.

### 2.2.2. Zero-shot và Few-shot Prompting

Ở chế độ zero-shot, prompt gồm câu hỏi cần xử lý và thông tin về cơ sở dữ liệu. Few-shot bổ sung một số câu hỏi mẫu kèm SQL. Một ví dụ đếm số trường có thể giúp mô hình nhận ra khi nào dùng `COUNT(DISTINCT ...)`.

**Bảng 2.1.** So sánh hai cách xây dựng prompt

| Đặc điểm | Zero-shot | Few-shot |
|:---|:---|:---|
| Ví dụ câu hỏi và SQL | Không có | Có |
| Độ dài khi cùng đầu vào gốc | Ngắn hơn | Dài hơn |
| Lựa chọn ví dụ | Không cần | Cần |
| Cập nhật trọng số khi suy luận | Không | Không |

Khi ví dụ lấy từ cơ sở dữ liệu khác, mô hình phải vận dụng cấu trúc truy vấn vào các bảng và cột của lược đồ hiện tại. Mức độ phù hợp của ví dụ ảnh hưởng đến hiệu quả của few-shot.

## 2.3. PHẢN HỒI THỰC THI TRONG TEXT-TO-SQL

Phản hồi thực thi (*execution feedback*) cung cấp cho mô hình thông báo lỗi hoặc dữ liệu từ lần chạy thử, để mô hình xem xét và sửa SQL đã sinh (Chen et al., 2024).

Xét câu hỏi “Trường nào có nhiều học sinh nhất?”. Nếu truy vấn dùng một cột không tồn tại, thông báo lỗi giúp mô hình tra lại tên cột trong lược đồ. Nếu truy vấn xếp hạng theo số giáo viên, cơ sở dữ liệu vẫn có thể trả về tên một trường. Trường hợp truy vấn sai mà hệ thống không phát hiện dấu hiệu để yêu cầu sửa được gọi là *lỗi im lặng*.

## 2.4. TINH CHỈNH CÓ GIÁM SÁT MÔ HÌNH NGÔN NGỮ LỚN

### 2.4.1. Supervised Fine-Tuning (SFT)

Tinh chỉnh có giám sát (*Supervised Fine-Tuning*, SFT) huấn luyện tiếp mô hình trên các cặp đầu vào và đầu ra mẫu. Với InstructGPT, Ouyang và cộng sự (2022) dùng các câu trả lời do con người biên soạn làm đầu ra mẫu.

Với Text-to-SQL, đầu vào gồm câu hỏi và thông tin cơ sở dữ liệu, còn đầu ra mẫu là truy vấn chuẩn. Khi học dự đoán một token SQL, mô hình nhận prompt và các token chuẩn đứng trước nó. Cách huấn luyện này gọi là *teacher forcing*. Lúc suy luận, mô hình phải dựa vào các token do chính nó sinh, nên một lỗi ở đầu truy vấn có thể ảnh hưởng đến các bước sau.

### 2.4.2. Hàm mất mát Cross-Entropy

Cross-entropy đo sai lệch giữa phân phối xác suất của mô hình và phân phối đích. Với mẫu $i$, gọi $x_i$ là prompt, $y_{i,t}$ là token chuẩn tại vị trí $t$ và $y_{i,<t}$ là các token chuẩn đứng trước. Mô hình có tham số $\theta$ dự đoán xác suất cho mỗi token $v \in V$ theo công thức sau.

$$
p_{i,t}(v)=P_\theta(v\mid x_i,y_{i,<t}).
$$

Tại mỗi vị trí, phân phối đích $q_{i,t}$ có giá trị 1 ở token chuẩn và 0 ở các token còn lại. Khi tính cross-entropy, chỉ số hạng của token chuẩn khác 0. Mất mát là âm logarit của xác suất mà mô hình gán cho token đó.

$$
\ell_{i,t}
=-\sum_{v\in V}q_{i,t}(v)\log p_{i,t}(v)
=-\log p_{i,t}(y_{i,t}).
$$

Nếu token chuẩn sau `SELECT` là `COUNT`, mất mát tăng khi xác suất của `COUNT` giảm.

Khi chỉ tính mất mát trên câu trả lời, prompt vẫn cung cấp ngữ cảnh cho mô hình. Gọi $T_i$ là tập vị trí có nhãn trong phần trả lời của mẫu $i$, gồm các token của truy vấn chuẩn và token kết thúc lượt. Với lô $\mathcal{B}$, lấy tổng mất mát chia cho số token có nhãn.

$$
\mathcal{L}(\theta)
=-\frac{1}{\sum_{i\in\mathcal{B}} |T_i|}
\sum_{i\in\mathcal{B}}\sum_{t\in T_i}
\log P_\theta(y_{i,t}\mid x_i,y_{i,<t}).
$$

Mỗi token có nhãn nhận cùng trọng số. Truy vấn dài có nhiều token hơn và đóng góp nhiều số hạng hơn vào tổng. Bộ tối ưu dùng gradient của $\mathcal{L}$ để cập nhật các tham số được phép thay đổi.

### 2.4.3. Tinh chỉnh hiệu quả tham số bằng LoRA

Tinh chỉnh toàn bộ mô hình đòi hỏi bộ nhớ cho gradient và trạng thái bộ tối ưu của tất cả tham số. Các phương pháp PEFT (*Parameter-Efficient Fine-Tuning*) giới hạn số tham số cập nhật để giảm nhu cầu này. LoRA (*Low-Rank Adaptation*) là một phương pháp PEFT do Hu và cộng sự (2022) đề xuất.

Xét lớp tuyến tính có ma trận gốc $W_0 \in \mathbb{R}^{d\times k}$, với $k$ chiều đầu vào và $d$ chiều đầu ra. LoRA giữ cố định $W_0$ và học hai ma trận $A \in \mathbb{R}^{r\times k}$, $B \in \mathbb{R}^{d\times r}$. Trọng số sau điều chỉnh là

$$
W=W_0+\frac{\alpha}{r}BA.
$$

Tích $BA$ có cùng kích thước với $W_0$ và hạng tối đa là $r$. Khi $r$ nhỏ so với $d$ và $k$, số tham số cần huấn luyện giảm từ $dk$ xuống $rk+dr=r(d+k)$. Hệ số $\alpha/r$ điều chỉnh độ lớn của phần bổ sung.

Với đầu vào $x$, nhánh gốc tính $W_0x$. Nhánh LoRA chiếu $x$ lần lượt qua $A$ và $B$ rồi cộng phần điều chỉnh đã nhân hệ số vào đầu ra.

$$
h=W_0x+\frac{\alpha}{r}B(Ax).
$$

Hình 2.1 minh họa trường hợp $k=d$. Ma trận gốc $W_0$ được ký hiệu là $W$ ở khối xanh. Hai khối cam là $A$ và $B$. Khi khởi tạo $B$ bằng 0, phần điều chỉnh ban đầu bằng 0 và đầu ra của lớp bằng $W_0x$.

<p align="center">
  <img src="hinh/hinh-2-1-lora.png" width="360" alt="Hình 2.1. Hai nhánh tính toán của một lớp tuyến tính sử dụng LoRA">
</p>

*Hình 2.1. Hai nhánh tính toán của một lớp tuyến tính sử dụng LoRA*

*Nguồn: [Hu và cộng sự (2022), Hình 1](https://arxiv.org/pdf/2106.09685#page=1).*

## 2.5. CÁC THƯỚC ĐO ĐÁNH GIÁ

### 2.5.1. Độ chính xác thực thi (EX)

Nhiều câu SQL có thể trả lời cùng một yêu cầu. Độ chính xác thực thi (Execution Accuracy, EX) so sánh kết quả khi chạy SQL dự đoán và SQL chuẩn trên cùng cơ sở dữ liệu.

Theo cách chấm của BIRD (Li et al., 2023), $EX_i=1$ khi cả hai truy vấn của câu thứ $i$ chạy thành công và trả về cùng tập dòng. Các trường hợp còn lại nhận 0. Phép so sánh bỏ qua dòng trùng và thứ tự dòng, đồng thời giữ thứ tự cột. Với $N$ câu hỏi, EX là trung bình của các điểm $EX_i$.

$$
\mathrm{EX}=\frac{1}{N}\sum_{i=1}^{N}EX_i.
$$

Mẫu số $N$ tính cả các câu thiếu dự đoán hoặc có truy vấn lỗi hay quá hạn. Hai truy vấn khác nghĩa vẫn có thể tình cờ khớp kết quả trên dữ liệu hiện có.

### 2.5.2. Soft F1

Một kết quả có thể đúng tên trường và sai số học sinh. EX chấm trường hợp này bằng 0, còn Soft F1 đo phần trùng khớp.

Theo cách tính của BIRD Mini-Dev, với mỗi kết quả, bộ đánh giá bỏ các dòng trùng sau lần xuất hiện đầu tiên. Sau đó, bộ đánh giá ghép dòng dự đoán với dòng chuẩn theo thứ tự xuất hiện và so sánh các giá trị trong từng cặp, bỏ qua thứ tự cột.

Gọi $TP$, $FP$ và $FN$ là tổng số giá trị khớp, thừa và thiếu sau khi chuẩn hóa. Trong từng cặp dòng, bộ đánh giá chia từng số đếm cho số cột của dòng chuẩn rồi cộng vào tổng. Một dòng dự đoán thừa cộng 1 vào $FP$, một dòng chuẩn bị bỏ sót cộng 1 vào $FN$. Precision $P$ đo mức độ chính xác của các giá trị dự đoán. Recall $R$ đo mức độ bao phủ các giá trị trong đáp án. Soft F1 là trung bình điều hòa của $P$ và $R$.

$$
P=\frac{TP}{TP+FP},\qquad
R=\frac{TP}{TP+FN},\qquad
\mathrm{Soft\ F1}=\frac{2PR}{P+R}.
$$

Giả sử kết quả dự đoán và kết quả chuẩn đều có một dòng gồm tên trường và số học sinh, chỉ khớp tên trường. Khi đó $TP=FP=FN=0{,}5$, và $P$, $R$, Soft F1 đều bằng $0{,}5$.

Hai truy vấn chạy thành công và cùng trả về kết quả rỗng được tính Soft F1 bằng 1. Nếu một truy vấn lỗi hoặc quá hạn, điểm bằng 0. Ở các trường hợp còn lại, phân số có mẫu số bằng 0 được quy ước bằng 0. Soft F1 của toàn tập là trung bình cộng theo câu hỏi.

### 2.5.3. Tỷ lệ truy vấn thực thi thành công

Truy vấn thực thi thành công khi hệ quản trị chạy xong trong thời gian cho phép, trả về kết quả và không báo lỗi. Kết quả rỗng hoặc toàn `NULL` vẫn thỏa điều kiện này. Để biết truy vấn có trả lời đúng câu hỏi hay không, bộ đánh giá đối chiếu với kết quả chuẩn.

Với câu thứ $i$, gọi $S_i$ là biến chỉ báo cho trạng thái thực thi của truy vấn dự đoán cuối cùng.

$$
S_i=
\begin{cases}
1 & \text{nếu truy vấn thực thi thành công},\\
0 & \text{nếu thiếu truy vấn, xảy ra lỗi hoặc quá thời gian}.
\end{cases}
$$

Nếu truy vấn tham chiếu đến cột không tồn tại, hệ quản trị báo lỗi và $S_i=0$. Gọi $N$ là số câu được đánh giá và $N_{\text{thành công}}$ là số câu có truy vấn chạy thành công. Tỷ lệ $S$ được tính theo công thức sau.

$$
S=\frac{1}{N}\sum_{i=1}^{N}S_i
=\frac{N_{\text{thành công}}}{N}.
$$

Bộ đánh giá tính mỗi câu hỏi một lần, kể cả khi mô hình đã sửa nhiều lần hoặc không sinh được SQL. Kết quả biểu diễn theo phần trăm là $S\times 100\%$.

Chẳng hạn, truy vấn xếp hạng các trường theo số giáo viên có thể chạy thành công dù câu hỏi yêu cầu xếp theo số học sinh. Nếu trường trả về khác đáp án, câu đó có $S_i=1$ và $EX_i=0$. Trên cùng tập câu hỏi, $S-\mathrm{EX}$ là tỷ lệ truy vấn chạy được nhưng không khớp kết quả chuẩn.

### 2.5.4. Chi phí tính toán

Chi phí tinh chỉnh được đo qua thời gian huấn luyện và bộ nhớ cần dùng. Ở bước suy luận, số lần gọi mô hình và số token mỗi câu phản ánh lượng xử lý.

Gọi $c_i$ là số lần gọi ở câu $i$, tính cả lần sinh đầu tiên và các lần sửa. Gọi $u_{ij}$ là tổng token đầu vào và đầu ra ở lần gọi thứ $j$. Trên $N$ câu hỏi, số lần gọi trung bình $\bar{c}$ và số token trung bình $\bar{u}$ lần lượt là

$$
\bar{c}=\frac{1}{N}\sum_{i=1}^{N}c_i,\qquad
\bar{u}=\frac{1}{N}\sum_{i=1}^{N}\sum_{j=1}^{c_i}u_{ij}.
$$

Few-shot thêm token vào prompt ban đầu. PHTT có thể cần thêm lượt gọi nếu truy vấn cần sửa. Do các mô hình dùng tokenizer khác nhau, số token phù hợp nhất để so sánh các phương pháp chạy trên cùng một mô hình.

## 2.6. PHƯƠNG PHÁP THỐNG KÊ

### 2.6.1. Khoảng tin cậy Wilson

Khoảng tin cậy Wilson (Wilson, 1927) biểu thị độ bất định khi ước lượng một tỷ lệ. Nếu có $k$ truy vấn đúng trong $n$ câu, tỷ lệ quan sát là $\hat{p}=k/n$. Gọi $z$ là giá trị tới hạn của phân phối chuẩn tắc ở mức tin cậy đã chọn. Hai cận Wilson được tính theo công thức sau.

$$
\frac{\hat{p}+\frac{z^2}{2n}
\ \pm\ z\sqrt{\frac{\hat{p}(1-\hat{p})}{n}+\frac{z^2}{4n^2}}}
{1+\frac{z^2}{n}}.
$$

Dùng dấu trừ cho cận dưới và dấu cộng cho cận trên. Cả hai cận đều nằm trong khoảng từ 0 đến 1. Với cùng tỷ lệ quan sát và mức tin cậy, mẫu nhỏ hơn cho khoảng rộng hơn.

### 2.6.2. Kiểm định McNemar

Khi A và B trả lời cùng một tập câu hỏi, mỗi câu cho một cặp kết quả đúng hoặc sai. Kiểm định McNemar (McNemar, 1947) xét các câu mà hai cấu hình cho kết quả khác nhau.

**Bảng 2.2.** Kết quả theo cặp của hai cấu hình A và B

| Kết quả | B đúng | B sai |
|:---|:---:|:---:|
| A đúng | a | c |
| A sai | b | d |

Từ A sang B, $b$ đếm số câu từ sai thành đúng và $c$ đếm số câu từ đúng thành sai. Các câu thuộc $a$ và $d$ giữ nguyên kết quả. Với $N=a+b+c+d$, chênh lệch $\mathrm{EX}_B-\mathrm{EX}_A$ bằng $(b-c)/N$.

Giả thuyết $H_0$ cho rằng hai chiều thay đổi có cùng xác suất. Với $m=b+c$ cặp bất đồng cố định, số câu từ sai thành đúng có phân phối nhị thức với $m$ phép thử và xác suất $1/2$. Kiểm định chính xác hai phía cộng xác suất từ 0 đến số đếm nhỏ hơn trong hai chiều, nhân đôi rồi giới hạn kết quả ở 1.

$$
p=\min\left(1,\ 2\sum_{j=0}^{\min(b,c)}
\binom{m}{j}\left(\frac{1}{2}\right)^m\right).
$$

Giá trị $p$ nhỏ cho biết mức mất cân bằng giữa $b$ và $c$ khó xảy ra theo $H_0$. Hiệu $(b-c)/N$ cho biết EX thay đổi bao nhiêu và theo chiều nào. Khi $b=c$, hai cấu hình có cùng EX dù có thể sai ở những câu khác nhau.

---

# CHƯƠNG 3: DỮ LIỆU VÀ TIỀN XỬ LÝ DỮ LIỆU

## 3.1. BỘ DỮ LIỆU ViBIRD

ViBIRD dịch câu hỏi và kiến thức ngoài của BIRD (Li et al., 2023) sang tiếng Việt. Các cơ sở dữ liệu SQLite, tên bảng, tên cột, giá trị lưu và mô tả cột dùng bản gốc. Mô hình vì thế phải nối cách diễn đạt tiếng Việt với cách biểu diễn có sẵn trong cơ sở dữ liệu.

Phần train của ViBIRD có 9.428 câu trên 69 cơ sở dữ liệu. Phần dev có 1.534 câu trên 11 cơ sở dữ liệu. Do tập test của BIRD không được công bố, nhóm dùng toàn bộ dev làm tập kiểm tra và tách train thành tập huấn luyện và tập kiểm định (Bảng D.1). Khi lấy truy vấn chuẩn làm dự đoán trên tập kiểm tra và chạy không giới hạn thời gian, bộ đánh giá ghi nhận EX bằng 100%.

## 3.2. LÀM SẠCH DỮ LIỆU

Nhóm chạy lại toàn bộ SQL chuẩn của phần train (9.428 câu) trên cơ sở dữ liệu tương ứng và loại 607 câu (6,4%) có đáp án không dùng được để chấm. Các lý do được chia thành bốn nhóm (Hình 3.2A).

- **SQLite báo lỗi (350 câu).** Truy vấn tham chiếu bảng hoặc cột không tồn tại. Gần như toàn bộ nằm ở `retail_world` (330 câu), nơi SQL chuẩn gọi các bảng như `Order Details` hay `EmployeeTerritories` mà bản SQLite không có.
- **Quá hạn hoặc chạy thiếu ổn định (129 câu).** 125 truy vấn vượt giới hạn 30 giây. 4 truy vấn khác chạy xong ở lần đầu nhưng quá hạn khi chạy lại.
- **Giá trị lọc không khớp (103 câu).** SQL chuẩn lọc theo một giá trị mà cơ sở dữ liệu lưu ở dạng khác, nên trả về rỗng. Chẳng hạn, truy vấn lọc 'Little Mermaid' trong khi cột lưu 'The Little Mermaid', hoặc lọc 'tofu' trong khi dữ liệu ghi 'Tofu'. Lỗi này được phát hiện khi khảo sát phản hồi trên tập kiểm định (Phụ lục A.5).
- **Đọc bảng rỗng (25 câu).** Truy vấn đúng cú pháp nhưng bảng nguồn không có dòng nào, nên mọi dự đoán trả về rỗng đều được tính là đúng.

Sau bước này, phần train còn 8.821 câu. Khi chuẩn bị dữ liệu SFT, nhóm loại thêm 108 câu khỏi tập huấn luyện (Hình 3.2B, mục 3.4). Hình 3.1 theo dõi số câu qua từng bước và Bảng D.2 ghi chi tiết lý do loại.

![Hình 3.1. Các bước sàng lọc và phân chia dữ liệu từ phần train của ViBIRD](hinh/hinh-3-3-sang-loc-du-lieu.png)

*Hình 3.1. Các bước sàng lọc và phân chia dữ liệu từ phần train của ViBIRD*

![Hình 3.2. Số câu bị loại theo lý do ở bước làm sạch phần train (A) và bước chuẩn bị dữ liệu SFT (B)](hinh/ch3-lam-sach-vibird.png)

*Hình 3.2. Số câu bị loại theo lý do ở bước làm sạch phần train (A) và bước chuẩn bị dữ liệu SFT (B)*

## 3.3. PHÂN CHIA VÀ ĐẶC ĐIỂM CÁC TẬP DỮ LIỆU

Nhóm chia theo cơ sở dữ liệu để tập kiểm định có lược đồ chưa xuất hiện trong huấn luyện. Tập kiểm định dự kiến khoảng 500 câu, đủ để so sánh cấu hình trong giới hạn tài nguyên và còn phần lớn dữ liệu cho SFT. Các cơ sở dữ liệu đủ điều kiện đưa vào tập kiểm định có tối đa 120 câu.

Trong 200 cách chia ngẫu nhiên, nhóm chọn cách có phân bố loại SQL trên tập kiểm định gần nhất với phần train đã làm sạch. Gọi $P(c)$ và $Q(c)$ là tỷ lệ truy vấn loại $c$ ở hai tập. Nhóm đo độ chênh giữa hai phân bố bằng khoảng cách biến phân toàn phần.

$$
d_{\mathrm{TV}}(P,Q)=\frac{1}{2}\sum_c |P(c)-Q(c)|.
$$

Hình 3.3 xếp 200 cách chia theo khoảng cách này. Trung vị là 6,92% và cách chia xấu nhất lệch tới 16,88%, tức một lần rút ngẫu nhiên khoảng 7 cơ sở dữ liệu có thể làm tập kiểm định lệch hẳn về một vài loại truy vấn. Cách chia seed 123 có khoảng cách nhỏ nhất, 2,19%, nên được chọn. Tập kiểm định gồm 7 cơ sở dữ liệu: `disney`, `law_episode`, `menu`, `food_inspection`, `college_completion`, `human_resources` và `craftbeer`.

![Hình 3.3. Khoảng cách biến phân toàn phần giữa tập kiểm định và phần còn lại của 200 cách chia theo cơ sở dữ liệu](hinh/ch3-so-sanh-cach-chia.png)

*Hình 3.3. Khoảng cách biến phân toàn phần giữa tập kiểm định và phần còn lại của 200 cách chia theo cơ sở dữ liệu*

Nhóm chọn cách chia trên phần train gốc, rồi mới loại các câu lỗi ở mục 3.2 khỏi từng tập. Tập kiểm định mất 10 câu (9 câu lệch giá trị lọc, 1 câu quá hạn) và còn 551 câu. Hình 3.4 kiểm tra lại phân bố sau khi làm sạch. JOIN chiếm hơn một nửa ở cả hai tập, và không loại truy vấn nào chênh quá 1 điểm phần trăm. Tập kiểm định không có câu SET_OP và SIMPLE, nhưng hai loại này cũng chỉ chiếm dưới 0,4% tập huấn luyện.

![Hình 3.4. Phân bố loại truy vấn SQL của tập huấn luyện và tập kiểm định sau khi làm sạch](hinh/ch3-phan-bo-loai-sql.png)

*Hình 3.4. Phân bố loại truy vấn SQL của tập huấn luyện và tập kiểm định sau khi làm sạch*

**Bảng 3.1.** Quy mô và vai trò của các tập dữ liệu

| Tập | Số câu hỏi | Số cơ sở dữ liệu | Vai trò |
|:---|---:|---:|:---|
| Huấn luyện | 8.270 | 62 | Chuẩn bị dữ liệu SFT và chọn ví dụ few-shot |
| Kiểm định | 551 | 7 | Lựa chọn mô hình, cấu hình phản hồi, cách chọn ví dụ few-shot, checkpoint và hệ số LoRA |
| Kiểm tra | 1.534 | 11 | Đánh giá và phân tích lỗi trên toàn bộ phần dev |

Phân bố loại truy vấn tương đối gần nhau giữa ba tập. Nguồn dịch khác nhau rõ hơn. Mô hình mở dịch toàn bộ câu hỏi của tập kiểm tra, còn 23% câu hỏi của tập kiểm định do người dịch (Hình 3.5).

![Hình 3.5. Nguồn dịch, kiến thức ngoài và loại truy vấn SQL của ba tập dữ liệu](hinh/hinh-3-2-dac-diem-du-lieu.png)

*Hình 3.5. Nguồn dịch, kiến thức ngoài và loại truy vấn SQL của ba tập dữ liệu*

Trong tập huấn luyện, 545 câu thiếu kiến thức ngoài ngay từ bản tiếng Anh. Có mô tả cho 3.052 trong số 3.272 cột ở các cơ sở dữ liệu huấn luyện và 652 trong số 798 cột ở tập kiểm tra. Trên tập kiểm tra, 300 câu (19,6%) liên quan đến ít nhất một cột có tên khó hiểu mà kiến thức ngoài không giải thích. Chẳng hạn, tên A2 tự nó không cho biết cột lưu tên quận.

Tập kiểm tra là tập duy nhất có nhãn độ khó, gồm 925 câu dễ, 464 câu trung bình và 145 câu khó. Kiểm tra bản dịch phát hiện 20 câu có dấu hiệu bất thường, chẳng hạn lẫn chữ Hán hoặc thiếu giá trị lọc. Có thêm 7 truy vấn chuẩn cho kết quả khác nhau khi thay đổi thứ tự quét bảng. Nhóm giữ các câu này trong tập kiểm tra.

## 3.4. XÂY DỰNG DỮ LIỆU HUẤN LUYỆN SFT

Từ 8.270 câu huấn luyện, nhóm giữ 8.162 mẫu cho SFT. Trong 108 mẫu loại thêm, 66 mẫu có dấu hiệu lệch giữa câu hỏi và SQL chuẩn, 18 mẫu có giá trị lọc thiếu căn cứ, 12 mẫu có kiến thức ngoài không hợp lệ, 10 mẫu có đầu vào trùng hoặc xung đột và 2 mẫu không xác nhận được kết quả khi chạy lại (Bảng D.2). Nhóm theo dõi hàm mất mát trên 551 mẫu kiểm định trong quá trình huấn luyện.

Mỗi mẫu là một hội thoại ba tin nhắn. Tin nhắn hệ thống nêu nhiệm vụ. Tin nhắn người dùng chứa thông tin cơ sở dữ liệu và câu hỏi. Tin nhắn của trợ lý chứa SQL chuẩn. Hai mô hình nhận cùng nội dung theo mẫu prompt ở mục 4.3.1 và dùng *chat template* riêng.

---

# CHƯƠNG 4: PHƯƠNG PHÁP ĐỀ XUẤT

## 4.1. KIẾN TRÚC TỔNG THỂ CỦA HỆ THỐNG TEXT-TO-SQL

Để tăng độ chính xác khi sinh SQL từ câu hỏi tiếng Việt, nhóm tinh chỉnh mô hình trên các cặp câu hỏi và truy vấn chuẩn. Khi có câu hỏi mới, hệ thống dùng SQLite để chạy thử câu SQL vừa sinh. Thông báo lỗi hoặc dấu hiệu bất thường trong kết quả cho biết khi nào cần yêu cầu mô hình kiểm tra lại truy vấn.

Hình 4.1 nối bước chuẩn bị mô hình với hai bước xử lý câu hỏi khi suy luận.

![Hình 4.1. Kiến trúc tổng thể của hệ thống Text-to-SQL kết hợp SFT và PHTT](hinh/hinh-3-1-so-do-chuong-3-slide-1.png)

*Hình 4.1. Kiến trúc tổng thể của hệ thống Text-to-SQL kết hợp SFT và PHTT*

1. Tinh chỉnh có giám sát (SFT). Nhóm giữ cố định trọng số của mô hình gốc và huấn luyện bộ điều hợp LoRA.

2. Sinh truy vấn SQL. Mô hình đã nạp bộ điều hợp nhận câu hỏi và thông tin về cơ sở dữ liệu. Hệ thống tách câu lệnh từ câu trả lời của mô hình rồi chạy thử trên SQLite.

3. Phản hồi thực thi (PHTT). Nếu kết quả cần kiểm tra lại, hệ thống gửi phản hồi cho chính mô hình vừa sinh truy vấn. Khi vòng sửa dừng, hệ thống chọn truy vấn cuối cùng từ các lần thử.

## 4.2. TINH CHỈNH CÓ GIÁM SÁT (SFT)

Một truy vấn sai ý câu hỏi vẫn có thể chạy thành công và trả về dữ liệu. Khi kết quả thực thi không bộc lộ lỗi, vòng sửa có thể không được kích hoạt. Nhóm dùng SFT để cải thiện truy vấn ngay từ lần sinh đầu tiên.

![Hình 4.2. Tinh chỉnh có giám sát bằng LoRA](hinh/hinh-4-2-sft-lora-slide-2.png)

*Hình 4.2. Tinh chỉnh có giám sát bằng LoRA*

**Bảng 4.1.** Đầu vào và đầu ra của các bước tinh chỉnh có giám sát

| Bước | Đầu vào | Đầu ra |
|:---|:---|:---|
| 4.2.1. Xác định đầu vào và nhãn huấn luyện | Câu hỏi, lược đồ, mô tả cột, kiến thức ngoài (nếu có) và SQL chuẩn | Ba dãy `input_ids`, `attention_mask` và `labels` |
| 4.2.2. Huấn luyện bộ điều hợp LoRA | Mô hình gốc và các mẫu đã mã hóa | Một checkpoint của bộ điều hợp LoRA sau mỗi epoch |

### 4.2.1. Xác định đầu vào và nhãn huấn luyện

Mẫu `bird-train-05001` trong Hình 4.2 có câu hỏi “Nêu tên môn thể thao có id 19.” Nhiều bảng trong cơ sở dữ liệu `olympics` có cột `id`, nên mô hình phải xác định mã 19 thuộc bảng nào và lấy tên môn thể thao từ cột nào.

Mỗi mẫu có danh sách `messages` gồm ba tin nhắn theo thứ tự hội thoại. Trường `role` cho biết vai trò của người gửi. Trường `content` chứa nội dung tin nhắn. Mô hình dùng hai tin nhắn đầu làm đầu vào khi xử lý câu hỏi mới. Khi huấn luyện, tin nhắn thứ ba cung cấp câu trả lời chuẩn.

Trong chỉ dẫn hệ thống (`messages[0]`, `role = system`), trường `content` yêu cầu mô hình viết một truy vấn cho SQLite và đặt câu lệnh trong khối mã SQL. Câu hỏi bằng tiếng Việt, còn tên bảng, tên cột và giá trị vẫn theo cách viết trong cơ sở dữ liệu.

````text
You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. Table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.
````

Tin nhắn người dùng (`messages[1]`, `role = user`) có trường `content` gồm lược đồ, mô tả cột, kiến thức ngoài và câu hỏi.

- Lược đồ cơ sở dữ liệu (`Database schema`) mô tả tên bảng, tên cột, kiểu dữ liệu và quan hệ giữa các bảng bằng các câu lệnh `CREATE TABLE`. Mẫu chứa cả 11 bảng của `olympics` để mô hình tự chọn bảng như khi suy luận. Nếu dựa vào truy vấn chuẩn để chỉ đưa bảng `sport` vào, nhóm sẽ cung cấp trước một phần đáp án.
- Mô tả cột (`Column descriptions`) giúp phân biệt các cột trùng tên. Chẳng hạn, `sport.id` là mã môn thể thao, còn `event.id` là mã nội dung thi đấu.
- Kiến thức ngoài (`External knowledge`) cho biết cụm từ “tên môn thể thao” tương ứng với cột `sport_name`.
- Câu hỏi (`Question`) yêu cầu trả về tên môn thể thao có mã 19.

````text
Database schema:
CREATE TABLE city
(
    id        INTEGER not null
            primary key,
    city_name TEXT default NULL
);

CREATE TABLE games
(
    id         INTEGER not null
            primary key,
    games_year INTEGER          default NULL,
    games_name TEXT default NULL,
    season     TEXT default NULL
);

CREATE TABLE games_city
(
    games_id INTEGER default NULL,
    city_id  INTEGER default NULL,
    foreign key (city_id) references city(id),
    foreign key (games_id) references games(id)
);

CREATE TABLE medal
(
    id         INTEGER not null
            primary key,
    medal_name TEXT default NULL
);

CREATE TABLE noc_region
(
    id          INTEGER not null
            primary key,
    noc         TEXT   default NULL,
    region_name TEXT default NULL
);

CREATE TABLE person
(
    id        INTEGER not null
        primary key,
    full_name TEXT default NULL,
    gender    TEXT  default NULL,
    height    INTEGER          default NULL,
    weight    INTEGER          default NULL
);

CREATE TABLE games_competitor
(
    id        INTEGER not null
            primary key,
    games_id  INTEGER default NULL,
    person_id INTEGER default NULL,
    age       INTEGER default NULL,
    foreign key (games_id) references games(id),
    foreign key (person_id) references person(id)
);

CREATE TABLE person_region
(
    person_id INTEGER default NULL,
    region_id INTEGER default NULL,
    foreign key (person_id) references person(id),
    foreign key (region_id) references noc_region(id)
);

CREATE TABLE sport
(
    id         INTEGER not null
            primary key,
    sport_name TEXT default NULL
);

CREATE TABLE event
(
    id         INTEGER not null
            primary key,
    sport_id   INTEGER          default NULL,
    event_name TEXT default NULL,
    foreign key (sport_id) references sport(id)
);

CREATE TABLE competitor_event
(
    event_id      INTEGER default NULL,
    competitor_id INTEGER default NULL,
    medal_id      INTEGER default NULL,
    foreign key (competitor_id) references games_competitor(id),
    foreign key (event_id) references event(id),
    foreign key (medal_id) references medal(id)
);

Column descriptions:
- "city"."city_name": the name of the city
- "city"."id": the unique identifier of the city
- "competitor_event"."competitor_id": the id of the competitor Maps to games_competitor(id)
- "competitor_event"."event_id": the id of the event Maps to event(id)
- "competitor_event"."medal_id": the id of the medal Maps to medal(id)
- "event"."event_name": the name of the event
- "event"."id": the unique identifier of the event
- "event"."sport_id": the id of the sport Maps to sport(id)
- "games"."games_name": the name of the game
- "games"."games_year": the year of the game
- "games"."id": the unique identifier of the game
- "games"."season": the season of the game
- "games_city"."city_id": the id of the city that held the game Maps to city(id)
- "games_city"."games_id": the id of the game Maps to games(id)
- "games_competitor"."age": the age of the person when he/she participated in the game
- "games_competitor"."games_id": the id of the game Maps to games(id)
- "games_competitor"."id": the unique identifier of the record
- "games_competitor"."person_id": the id of the person Maps to person(id)
- "medal"."id": the unique identifier of the metal
- "medal"."medal_name": the name of the medal
- "noc_region"."id": the unique identifier of the noc region
- "noc_region"."noc": the NOC code of the region
- "noc_region"."region_name": the name of the region
- "person"."full_name": the full name of the person
- "person"."gender": the gender of the person
- "person"."height": the height of the person
- "person"."id": the unique identifier of the person
- "person"."weight": the weight of the person
- "person_region"."person_id": the id of the person Maps to person(id)
- "person_region"."region_id": the id of the noc region Maps to noc_region(id)
- "sport"."id": the unique identifier of the sport
- "sport"."sport_name": the name of the sport

External knowledge: tên môn thể thao tương ứng với sport_name

Question: Nêu tên môn thể thao có id 19.
````

Trường `content` của tin nhắn trả lời chuẩn (`messages[2]`, `role = assistant`) chứa câu SQL trong khối mã theo chỉ dẫn hệ thống. Truy vấn dùng `SELECT sport_name` để lấy tên môn thể thao trong bảng `sport` và `WHERE id = 19` để chọn dòng cần trả về.

````text
```sql
SELECT sport_name FROM sport WHERE id = 19
```
````

Hệ thống mã hóa ba tin nhắn theo mẫu hội thoại (*chat template*) của từng mô hình. Prompt gồm hai tin nhắn đầu và dấu mở lượt trả lời của trợ lý. Sau khi mã hóa, hệ thống tạo ba dãy cùng độ dài.

- `input_ids` lưu mã token của cả hội thoại, kể cả câu trả lời chuẩn.
- `attention_mask` bằng 1 ở vị trí có token hội thoại và bằng 0 ở vị trí đệm dùng để ghép mẫu thành lô.
- `labels` lưu mã token của phần trả lời, từ dấu mở khối mã SQL đến token kết thúc lượt, bao gồm dấu đóng khối mã. Các vị trí còn lại nhận nhãn `-100` để loại khỏi phép tính hàm mất mát (*loss masking*).

Hai vị trí trong Hình 4.3 cùng chứa token xuống dòng, mã `198` của Qwen. Vị trí 1065 thuộc prompt nên nhận nhãn `-100`. Vị trí 1068 thuộc câu trả lời nên giữ nhãn `198`. Cả hai token đều có thể cung cấp ngữ cảnh cho các dự đoán phía sau vì `attention_mask` bằng 1. Chỉ token ở vị trí 1068 được dùng làm nhãn đích.

![Hình 4.3. Mã hóa đầu vào và tạo nhãn huấn luyện cho mẫu bird-train-05001](hinh/hinh-4-3-input-ids-loss-mask.png)

*Hình 4.3. Mã hóa đầu vào và tạo nhãn huấn luyện cho mẫu `bird-train-05001`. Trong năm token đệm, hình chỉ hiển thị token đầu tiên ở vị trí 1084.*

### 4.2.2. Huấn luyện bộ điều hợp LoRA

Khi học câu `SELECT sport_name FROM sport WHERE id = 19` trong mẫu `bird-train-05001`, mô hình dự đoán từng token của câu trả lời. Hàm mất mát đo sai lệch tại các vị trí có nhãn hợp lệ. Gradient của hàm này được dùng để cập nhật các ma trận LoRA.

Nhóm gắn LoRA vào bốn phép chiếu của khối attention (`q_proj`, `k_proj`, `v_proj`, `o_proj`) và ba phép chiếu của mạng feed-forward (`gate_proj`, `up_proj`, `down_proj`) trong bộ giải mã văn bản. Bộ điều hợp vì thế có thể thay đổi cả cách kết hợp thông tin giữa các token lẫn cách biến đổi biểu diễn của từng token.

Tại mỗi lớp tuyến tính được chọn, đầu ra khi huấn luyện trên đầu vào $x$ là tổng của đầu ra lớp gốc và phần điều chỉnh từ nhánh LoRA ở Hình 4.2.

$$
h = W_0x + \frac{\alpha}{r}BA\,\operatorname{Dropout}(x).
$$

Nhóm giữ cố định $W_0$ và đặt $r=16$, $\alpha=32$, nên hệ số tỉ lệ $\alpha/r=2$. Khi huấn luyện, dropout với xác suất $0{,}05$ chỉ áp dụng ở đầu vào của nhánh LoRA. Khi suy luận, hệ thống tắt dropout và dùng giá trị $\alpha$ đã chọn cho từng mô hình trên tập kiểm định (mục 4.5.1).

Mỗi lượt tính toán (*forward pass*) nhận toàn bộ hội thoại đã mã hóa. Đầu ra tại vị trí $t$ dự đoán token ở vị trí $t+1$ dựa trên prompt và các token chuẩn đã có đến hết vị trí $t$. Cách huấn luyện này gọi là *teacher forcing*.

Ở hàng 1068 của Hình 4.4, mô hình đã đọc đến ký tự xuống dòng ngay trước câu lệnh SQL. Đầu ra ở hàng này dùng để dự đoán `SELECT` tại vị trí 1069. Hai ô màu cam cho biết *causal mask* che `SELECT` và token theo sau khi mô hình đưa ra dự đoán đó.

![Hình 4.4. Cơ chế Causal Mask khi dự đoán token tiếp theo](hinh/hinh-4-4-causal-mask.png)

*Hình 4.4. Cơ chế Causal Mask khi dự đoán token tiếp theo*

Trong hình, 1 là vị trí có thể tham chiếu và 0 là vị trí bị che. Khi đưa *causal mask* vào phép tính attention, hai giá trị này lần lượt tương ứng với $0$ và $-\infty$ trước softmax. Phần tử của ma trận $M_{\mathrm{mask}}$ tại hàng $t$ đang xét và cột $j$ muốn tham chiếu có dạng

$$
\left(M_{\mathrm{mask}}\right)_{t,j} =
\begin{cases}
0, & j \le t,\\
-\infty, & j > t.
\end{cases}
$$

Phép tính attention tại các vị trí không đệm dùng ma trận truy vấn $Q$, khóa $K$, giá trị $V$ và số chiều $d_k$ của mỗi vector khóa.

$$
\operatorname{Attention}(Q,K,V)
=\operatorname{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}+M_{\mathrm{mask}}\right)V.
$$

Vì $\exp(-\infty)=0$, softmax gán trọng số 0 cho các token phía sau vị trí $t$.

Hệ thống dùng `attention_mask` để bỏ qua phần đệm và dùng `labels` để chọn token tính mất mát (Hình 4.3). Các token trong prompt có `attention_mask` bằng 1 để mô hình đọc được câu hỏi và lược đồ.

Gọi $c_{i,t}$ là giá trị của `labels` tại vị trí $t$ trong mẫu $i$. *Loss mask* nhận giá trị 1 ở các vị trí có nhãn hợp lệ.

$$
m_{i,t} =
\begin{cases}
1, & c_{i,t}\ne -100,\\
0, & c_{i,t}=-100.
\end{cases}
$$

Hệ thống ghép đầu ra tại vị trí $t$ với nhãn đích tại $t+1$ và kiểm tra $m_{i,t+1}$. Token cuối của prompt ở vị trí 1065 có nhãn `-100`. Tuy vậy, đầu ra tại đó dùng để dự đoán dấu mở khối mã ở vị trí 1066. Dự đoán được tính vào hàm mất mát vì $m_{i,1066}=1$.

Với Qwen2.5-Coder-7B-Instruct, mẫu có 1.083 token trước khi thêm đệm. Prompt chiếm 1.065 token đầu. Trong 18 token tiếp theo, 16 token nội dung trả lời và token kết thúc lượt `<|im_end|>` có nhãn hợp lệ, từ vị trí 1066 đến 1082. Token xuống dòng ở vị trí 1083 và năm token đệm ở các vị trí 1084 đến 1088 đều nhận nhãn `-100`.

Gọi $z_{i,t,v}$ là điểm số (*logit*) của token $v$ ở đầu ra tại vị trí $t$ và $\mathcal{V}$ là bộ từ vựng. Khi $m_{i,t+1}=1$, nhãn $c_{i,t+1}$ xác định token chuẩn. Xác suất mà mô hình gán cho token đó quyết định giá trị cross-entropy tại vị trí đích (mục 2.4.2).

$$
p_{i,t+1} =
\frac{\exp(z_{i,t,c_{i,t+1}})}
{\sum_{v\in\mathcal{V}}\exp(z_{i,t,v})},
\qquad
\ell_{i,t+1} = -\ln p_{i,t+1}.
$$

Trong ví dụ ở Hình 4.4, hệ thống tìm xác suất của `SELECT` (mã `4858`) từ đầu ra ở vị trí 1068. Nếu xác suất này bằng $0{,}8$, mất mát ở vị trí đích 1069 là $-\ln(0{,}8)\approx 0{,}2231$. Với xác suất $0{,}2$, mất mát tăng lên $1{,}6094$. Hai xác suất đều là giá trị minh họa.

Để giảm bộ nhớ, nhóm xử lý từng mẫu và tích lũy gradient qua tối đa 16 lô nhỏ (*micro-batch*). Gọi $\mathcal{B}_k$ là lô nhỏ thứ $k$, $T_i$ là tập vị trí đích có nhãn hợp lệ của mẫu $i$ và $S_k$ là tổng mất mát của lô nhỏ. Các vị trí token được đánh số từ 1.

$$
T_i=\{t\geq 2\mid m_{i,t}=1\},
\qquad
S_k=\sum_{i\in\mathcal{B}_k}\sum_{t\in T_i}\ell_{i,t}.
$$

Với một lần cập nhật gồm $J$ lô nhỏ, hệ thống chia tổng mất mát cho tổng số token có nhãn $N$ để tính $\mathcal{L}$.

$$
N=\sum_{k=1}^{J}\sum_{i\in\mathcal{B}_k}|T_i|,
\qquad
\mathcal{L}=\frac{\sum_{k=1}^{J}S_k}{N}.
$$

Mỗi token có nhãn nhận cùng trọng số khi chia cho $N$. Nếu tính trung bình theo từng mẫu rồi mới lấy trung bình giữa các mẫu, các token trong câu trả lời ngắn sẽ có trọng số lớn hơn.

Ở bước cập nhật thứ 26 của Qwen, mẫu `bird-train-05001` đóng góp 17 trong số 841 token có nhãn hợp lệ của lô. Lô gồm 16 mẫu với 34.424 token trước khi thêm đệm. Chia tổng mất mát $88{,}316273$ cho 841 cho ta mất mát trung bình ở bước này.

$$
\mathcal{L}_{26}=\frac{88{,}316273}{841}\approx 0{,}105013.
$$

![Hình 4.5. Tính hàm mất mát và cập nhật LoRA](hinh/hinh-4-5-loss-lora.png)

*Hình 4.5. Tính hàm mất mát và cập nhật LoRA*

Hình 4.5 nối phép tính mất mát với bước cập nhật LoRA. Gọi $\phi=\{A_l,B_l\}_{l\in\mathcal{S}}$ là tập tham số LoRA tại các lớp $l$ được chọn. Trước khi lan truyền ngược (*backpropagation*), hệ thống đếm tổng số token có nhãn $N$ của tất cả các lô nhỏ. Hệ thống lan truyền ngược từ $S_k/N$ cho từng lô rồi cộng gradient sau $J$ lô.

$$
g=\sum_{k=1}^{J}\nabla_{\phi}\left(\frac{S_k}{N}\right)
=\nabla_{\phi}\mathcal{L}.
$$

Tại lớp $l$, gradient gồm $\partial\mathcal{L}/\partial A_l$ và $\partial\mathcal{L}/\partial B_l$. Nếu chuẩn $\ell_2$ của toàn bộ gradient vượt 1, hệ thống thu nhỏ các thành phần theo cùng tỉ lệ để đưa chuẩn về 1 (*gradient clipping*). Ở bước 26, chuẩn này xấp xỉ $0{,}1701$ nên gradient được giữ nguyên. AdamW cập nhật các ma trận $A_l$ và $B_l$ một lần với trọng số gốc $W_{0,l}$ cố định. Khi suy luận, hệ thống nạp bộ điều hợp đã chọn vào mô hình gốc để sinh SQL (mục 4.3).

## 4.3. SINH TRUY VẤN SQL

Từ câu hỏi và thông tin về cơ sở dữ liệu, hệ thống dựng prompt cho mô hình, tách câu SQL từ câu trả lời rồi chạy thử trên SQLite (Hình 4.6). Kết quả thực thi là đầu vào của bước phản hồi.

![Hình 4.6. Quy trình sinh và chạy thử truy vấn SQL](hinh/hinh-4-3-sinh-truy-van-sql-slide-3.png)

*Hình 4.6. Quy trình sinh và chạy thử truy vấn SQL*

**Bảng 4.2.** Đầu vào và đầu ra của các bước sinh truy vấn SQL

| Bước | Đầu vào | Đầu ra |
|:---|:---|:---|
| 4.3.1. Xây dựng prompt | Câu hỏi, lược đồ, mô tả cột và kiến thức ngoài nếu có | Hai tin nhắn `system` và `user` |
| 4.3.2. Sinh và trích xuất SQL | Prompt và mô hình đã nạp bộ điều hợp LoRA | Câu trả lời của mô hình và truy vấn SQL trích xuất được |
| 4.3.3. Chạy thử truy vấn | Truy vấn SQL và cơ sở dữ liệu SQLite | Tên cột và các dòng kết quả, hoặc thông tin lỗi |

### 4.3.1. Xây dựng prompt

Để so sánh ảnh hưởng của SFT, nhóm cho mô hình gốc và mô hình đã tinh chỉnh nhận cùng hai tin nhắn `system` và `user` theo cấu trúc ở mục 4.2.1. Mô hình tự sinh tin nhắn `assistant` từ hai tin nhắn này. Truy vấn chuẩn của câu hỏi đang xét chỉ dùng khi chấm điểm.

Tin nhắn `system` yêu cầu giữ cách viết tên bảng, tên cột và giá trị trong cơ sở dữ liệu. Chỉ dẫn yêu cầu mô hình trả về một truy vấn trong khối mã SQL để hệ thống tách câu lệnh trước khi chạy thử.

````text
You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. Table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.
````

Tin nhắn `user` đưa toàn bộ lược đồ để mô hình tự chọn và nối bảng. Mô tả cột giải thích ý nghĩa của từng trường dữ liệu. Kiến thức ngoài làm rõ cách hiểu các cụm từ trong câu hỏi. Với mẫu tiếng Việt thiếu kiến thức ngoài, hệ thống ghi “Không có thông tin.” Báo cáo gọi cấu trúc prompt này là *đầu vào D* (Phụ lục A.1).

Trong Hình 4.6, Gemma tìm tên người dùng từ một bảng. Ví dụ `bird-dev-01429` trên cơ sở dữ liệu `student_club` đòi hỏi nối nhiều bảng, cho thấy Qwen2.5-Coder-7B-Instruct đã tinh chỉnh (Qwen-SFT) sinh và sửa SQL như thế nào. Prompt thực tế có 8 bảng và 48 mô tả cột. Ký hiệu `[…]` đánh dấu phần lược bớt.

```text
Database schema:
[…]
CREATE TABLE major
(
    major_id   TEXT
        constraint major_pk
            primary key,
    major_name TEXT,
    department TEXT,
    college    TEXT
);

CREATE TABLE zip_code
(
    zip_code    INTEGER
        constraint zip_code_pk
            primary key,
    […]
    city        TEXT,
    […]
    state       TEXT,
    […]
);
[…]
CREATE TABLE "member"
(
    […]
    position      TEXT,
    […]
    zip           INTEGER,
    link_to_major TEXT,
    foreign key (link_to_major) references major(major_id),
    foreign key (zip) references zip_code(zip_code)
);

Column descriptions:
[…]
- "major"."department": The name of the department that offers the major
[…]
- "member"."position": The position the member holds in the club
[…]
- "zip_code"."city": The city to which the ZIP pertains
[…]
- "zip_code"."state": The name of the state to which the ZIP pertains
[…]

External knowledge: 'Khoa Điện tử và Công nghệ Phần mềm' là department; các thành viên đã đăng ký tương ứng với position = 'Member'

Question: Liệt kê thành phố và bang của các thành viên đã đăng ký thuộc khoa Khoa Điện tử và Công nghệ Phần mềm.
```

Câu hỏi và kiến thức ngoài được trích nguyên văn từ ViBIRD. Câu hỏi lặp từ “khoa”. Cả hai trường đều dùng tên “Khoa Điện tử và Công nghệ Phần mềm”, có nghĩa khác với “Electrical and Computer Engineering Department” trong bản tiếng Anh. Mô hình chỉ nhận bản tiếng Việt của hai trường này.

Bảng `member` có hai khóa ngoại để tra khoa trong `major` và lấy thành phố, bang từ `zip_code`. Kiến thức ngoài ánh xạ “các thành viên đã đăng ký” sang điều kiện `position = 'Member'`. Với tên khoa, phần này chỉ xác định cột `department`. Mô hình phải suy ra giá trị tiếng Anh lưu trong cột đó.

### 4.3.2. Sinh và trích xuất truy vấn SQL

Hệ thống nạp bộ điều hợp LoRA đã chọn vào mô hình gốc. Khi so sánh các cấu hình, nhóm dùng giải mã tham lam (mục 2.1.3) để loại bỏ việc lấy mẫu ngẫu nhiên. Ở mỗi bước, mô hình sinh token có xác suất cao nhất.

Với prompt ở mục 4.3.1, Qwen-SFT sinh tin nhắn `assistant` dưới đây. Ví dụ ngắt dòng theo các mệnh đề SQL.

````text
```sql
SELECT T1.city, T1.state
FROM zip_code AS T1
INNER JOIN member AS T2 ON T1.zip_code = T2.zip
INNER JOIN major AS T3 ON T2.link_to_major = T3.major_id
WHERE T3.department = 'Electrical and Computer Engineering'
AND T2.position = 'Member'
```
````

Mô hình có thể viết lại truy vấn ở cuối câu trả lời, nên hệ thống lấy câu lệnh trong khối mã hoàn chỉnh cuối cùng. Nếu thiếu khối mã hoàn chỉnh, hệ thống tìm từ khóa `SELECT` hoặc `WITH` đầu tiên. Phần SQL trích xuất dừng trước dấu chấm phẩy đầu tiên nếu có, rồi được chuẩn hóa khoảng trắng. Hệ thống lưu nguyên câu trả lời trong lịch sử hội thoại để dùng khi sửa truy vấn.

### 4.3.3. Chạy thử truy vấn trên SQLite

Mỗi lần chạy thử SQLite diễn ra ở chế độ chỉ đọc để bảo toàn dữ liệu và có giới hạn 30 giây. Nếu không trích xuất được SQL, hệ thống ghi lỗi thiếu truy vấn và chuyển sang bước phản hồi. Mục 5.1.5 nêu giới hạn thời gian khi chấm kết quả trên tập kiểm tra.

Trong mẫu `bird-dev-01429`, Qwen gốc lọc theo tên khoa `'Khoa Điện tử và Công nghệ Phần mềm'`, còn Qwen-SFT dùng `'Electrical and Computer Engineering'`. SQLite thực thi được cả hai truy vấn và trả về hai cột `city`, `state` với 0 dòng dữ liệu.

## 4.4. PHẢN HỒI THỰC THI (PHTT)

Ở mục 4.3.3, kết quả rỗng có thể đúng nếu không có thành viên nào đáp ứng yêu cầu. Một phép nối sai hoặc giá trị lọc không khớp cũng có thể cho kết quả như vậy. Hệ thống kiểm tra từng phần của truy vấn trên cơ sở dữ liệu để tìm nguyên nhân.

Từ ý tưởng Self-Debugging (Chen et al., 2024), nhóm cho mô hình sửa truy vấn dựa trên phản hồi thực thi. Với câu hỏi tiếng Việt, mô hình đôi khi chép nguyên một cụm từ vào điều kiện lọc trong khi cột cần tra cứu lại lưu giá trị tiếng Anh. Nhóm thêm các quy tắc để phát hiện dấu hiệu này trong cả truy vấn đã chạy thành công và có dữ liệu.

Hình 4.7 trình bày bốn bước của vòng sửa. Nếu kết quả có dấu hiệu bất thường và còn lượt sửa, hệ thống dùng quy tắc để tìm nguyên nhân và tra cứu thông tin trước khi yêu cầu mô hình xem lại truy vấn. Khi dừng, hệ thống dùng lịch sử thực thi để chọn câu SQL cuối cùng.

![Hình 4.7. Quy trình phản hồi thực thi và lựa chọn truy vấn cuối cùng](hinh/hinh-4-4-phan-hoi-thuc-thi-slide-4.png)

*Hình 4.7. Quy trình phản hồi thực thi và lựa chọn truy vấn cuối cùng*

**Bảng 4.3.** Đầu vào và đầu ra của các bước phản hồi thực thi

| Bước | Đầu vào | Đầu ra |
|:---|:---|:---|
| 4.4.1. Phân tích kết quả thực thi | Truy vấn và kết quả chạy thử hoặc thông báo lỗi | Trạng thái thực thi và cảnh báo nếu có |
| 4.4.2. Chẩn đoán và tra cứu thông tin | Truy vấn, trạng thái, cảnh báo và cơ sở dữ liệu | Bằng chứng và gợi ý tìm được |
| 4.4.3. Xây dựng phản hồi và sửa truy vấn | Lịch sử hội thoại, kết quả phân tích, gợi ý và mô hình | Câu trả lời của mô hình và truy vấn được đề xuất lại |
| 4.4.4. Kiểm tra điều kiện dừng và chọn truy vấn | Truy vấn vừa đề xuất, lịch sử thực thi và số lượt sửa đã dùng | Quyết định tiếp tục hoặc truy vấn SQL cuối cùng |

### 4.4.1. Phân tích kết quả thực thi

Khi tính tỷ lệ thực thi thành công (mục 2.5.3), ba trạng thái `empty`, `null` và `ok` đều được tính là chạy thành công. Bảng 4.4 phân biệt chúng để xác định khi nào cần phản hồi trong vòng sửa.

**Bảng 4.4.** Phân loại kết quả thực thi và điều kiện kích hoạt phản hồi

| Trạng thái | Kết quả quan sát được | Gửi phản hồi khi còn lượt sửa |
|:---|:---|:---|
| `error` | Không trích xuất được SQL hoặc SQLite báo lỗi | Có |
| `timeout` | Truy vấn vượt giới hạn thời gian | Có |
| `empty` | Truy vấn trả về 0 dòng | Có |
| `null` | Có ít nhất một dòng nhưng mọi ô đều là `NULL` | Có |
| `ok` | Có ít nhất một giá trị khác `NULL` | Chỉ khi có cảnh báo |

Truy vấn ban đầu của Qwen-SFT ở mục 4.3.3 thuộc nhóm `empty`, nên hệ thống chuyển sang chẩn đoán.

Với truy vấn đếm, điều kiện lọc không khớp vẫn có thể cho một dòng kết quả. Chẳng hạn, cột `position` trong cơ sở dữ liệu `student_club` lưu giá trị `'Member'`. Dùng chuỗi tiếng Việt như dưới đây cho kết quả bằng 0.

```sql
SELECT COUNT(*) FROM member
WHERE position = 'Thành viên'
```

Hệ thống ghi nhận trạng thái `ok` vì `COUNT(*)` trả về một giá trị khác `NULL`. Hai quy tắc sau được kiểm tra lần lượt ở trạng thái này.

- Kiểm tra giá trị 0 (`zero_result`). Hệ thống gắn cờ khi kết quả chỉ có một ô mang giá trị 0. Điều kiện lọc hoặc phép nối có thể đã loại hết các dòng trước khi tính tổng hoặc đếm.
- Kiểm tra chuỗi tiếng Việt (`vi_literal`). Hệ thống tìm chuỗi có ký tự đặc trưng của tiếng Việt trong điều kiện so sánh, rồi dò giá trị khớp trong cột tương ứng. Nếu cột không lưu giá trị đó, hệ thống phát cảnh báo.

Trong ví dụ trên, `zero_result` đã phát cảnh báo nên hệ thống không kiểm tra `vi_literal`. Số 0 vẫn có thể là đáp án đúng. Sau khi xem lại, mô hình có thể giữ truy vấn ban đầu.

Hai quy tắc xuất phát từ phân tích lỗi trên tập kiểm tra trong đợt khảo sát Điều kiện A, khi prompt chưa chứa mô tả cột (mục 5.6.2). Sau đó, nhóm dùng tập kiểm định để đếm số truy vấn đúng và sai bị từng quy tắc gắn cờ rồi quyết định giữ quy tắc nào (mục 5.3.1).

### 4.4.2. Chẩn đoán nguyên nhân và tra cứu thông tin

Bước chẩn đoán dùng thư viện `sqlglot` để phân tích cấu trúc truy vấn. Hệ thống đối chiếu tên bảng và tên cột với lược đồ, đồng thời chạy truy vấn thăm dò ở chế độ chỉ đọc khi cần. Các thao tác dựa trên quy tắc và không gọi thêm mô hình ngôn ngữ.

**a. Gợi ý lược đồ (*schema hints*)**

Khi SQLite báo lỗi tên bảng hoặc tên cột, hệ thống tra tên gần giống trong lược đồ. Với cột trùng tên, gợi ý liệt kê các bảng có cột đó để mô hình xác định bảng cần dùng.

Trong mẫu `bird-dev-00012` (Phụ lục A.3), mô hình viết `Enrollment_K_12` và nhận lỗi `no such column`. Hệ thống dò thấy `Enrollment (K-12)` trong bảng `frpm`. Tên tìm được giúp mô hình khôi phục đúng khoảng trắng và dấu ngoặc.

**b. Gợi ý giá trị (*value hints*)**

CodeS và CHESS tra cứu giá trị trước khi sinh SQL (mục 1.2.2). Ở đây, hệ thống lấy cột cần tra từ điều kiện lọc của truy vấn vừa chạy. Với kết quả rỗng, toàn `NULL` hoặc có cảnh báo, hệ thống có thể gợi ý giá trị thay cho từng giá trị không khớp.

Nếu chuỗi cần tìm không có trong cột, hệ thống thử bỏ khoảng trắng ở hai đầu và so khớp không phân biệt hoa thường. Nếu vẫn chưa có kết quả khớp, hệ thống tìm giá trị chứa chuỗi đã cho. Nếu vẫn không có kết quả, hệ thống lấy mẫu các giá trị trong cột để so độ tương đồng ký tự. Khi không có giá trị đủ gần, phản hồi có thể đưa một số giá trị mẫu để mô hình thấy cách dữ liệu được lưu.

Với `bird-dev-01429`, hệ thống tìm thấy chuỗi `'Electrical and Computer Engineering'` trong tên đầy đủ `'Electrical and Computer Engineering Department'`. Tên này được lấy từ `major.department` để gợi ý cho mô hình.

**c. Chẩn đoán dựa trên quy tắc (*rule-based diagnosis*)**

Trạng thái thực thi quyết định quy tắc chẩn đoán nào được áp dụng. Khi truy vấn quá hạn, hệ thống có thể phát hiện phép nối thiếu điều kiện. Khi kết quả toàn `NULL`, hệ thống có thể kiểm tra liệu hàm tổng hợp có chạy trên tập dữ liệu rỗng hay không.

Với truy vấn trả về 0 dòng, hệ thống kiểm tra các bảng có dữ liệu rồi bỏ các điều kiện `WHERE` để thử phép nối. Nếu kết quả vẫn rỗng, hệ thống kiểm tra từng phép nối. Nếu có dữ liệu, hệ thống thử từng điều kiện lọc và có thể thử thêm tổ hợp điều kiện (Phụ lục A.4).

Với `bird-dev-01429`, nhóm giữ hai phép nối giữa `zip_code`, `member` và `major`, rồi áp dụng riêng từng điều kiện `WHERE`. Bảng 4.5 ghi số dòng SQLite trả về để minh họa ảnh hưởng của mỗi điều kiện. Trong vòng sửa, hệ thống chỉ cần kiểm tra có dòng nào thỏa mãn hay không.

**Bảng 4.5.** Số dòng trả về khi kiểm tra từng điều kiện lọc của mẫu `bird-dev-01429`

| Điều kiện áp dụng sau khi nối ba bảng | Số dòng |
|:---|---:|
| Không áp dụng điều kiện lọc | 32 |
| Chỉ lọc theo `T2.position = 'Member'` | 26 |
| Chỉ lọc theo `T3.department = 'Electrical and Computer Engineering'` | 0 |

Bỏ điều kiện về tư cách thành viên vẫn không tìm được dòng nào khớp với tên khoa mà Qwen-SFT dùng. Hệ thống ghi mã `filter_empty` và đưa vào phản hồi điều kiện không khớp cùng tên khoa tra được trong `major.department`.

### 4.4.3. Xây dựng phản hồi và sửa truy vấn

**a. Cấu trúc thông điệp phản hồi**

Khi còn lượt sửa và truy vấn cần kiểm tra lại, hệ thống ghép kết quả thực thi (mục 4.4.1) với thông tin chẩn đoán (mục 4.4.2) trong một tin nhắn `user`. Bảng 4.6 ghi các trường dùng để soạn phản hồi (*feedback prompt*) cho mẫu `bird-dev-01429`.

**Bảng 4.6.** Thông tin ghi nhận ở lần thử đầu tiên của mẫu `bird-dev-01429`

| Trường | Ý nghĩa | Giá trị trong ví dụ |
|:---|:---|:---|
| `status` | Trạng thái thực thi | `empty` |
| `error` | Thông báo lỗi | Không có |
| `n_rows` | Số dòng trả về | 0 |
| `schema_hints` | Gợi ý về tên bảng, tên cột | Không có |
| `diagnosis` | Mã chẩn đoán | `filter_empty` |
| `evidence` | Bằng chứng thu được khi kiểm tra truy vấn | Không có dòng nào khớp với điều kiện về tên khoa |
| `hints` | Gợi ý giá trị trong cơ sở dữ liệu | `Electrical and Computer Engineering Department` |

Tin nhắn mở đầu bằng kết quả thực thi và kết thúc bằng yêu cầu đối với truy vấn tiếp theo. Ở giữa, hệ thống có thể chèn gợi ý lược đồ (`<schema_hints>`), bằng chứng (`<evidence>`) và gợi ý giá trị (`<hints>`) theo thứ tự dưới đây. Hệ thống bỏ cả tiêu đề lẫn nội dung của phần không có dữ liệu.

```text
About the names in the error, from the database schema:
<schema_hints>

What the database shows:
<evidence>

Literals in your query that do not match the stored values:
<hints>
```

Với `bird-dev-01429`, mục `What the database shows` nêu điều kiện không khớp, còn mục gợi ý giá trị chứa tên khoa tìm được. Mã `filter_empty` nằm trong nhật ký. Prompt phản hồi không chứa mã này, truy vấn chuẩn hay các dòng dữ liệu trả về.

Nếu trạng thái là `ok` và có cảnh báo, hệ thống ghi lý do cảnh báo và gợi ý giá trị vào cùng mục `What the database shows`.

**b. Chỉ dẫn theo trạng thái thực thi**

Bảng 4.7 cho biết phản hồi mở đầu như thế nào ở từng trạng thái. Với `error`, hệ thống điền `<error>` bằng thông báo của SQLite. Nếu không trích xuất được SQL, hệ thống dùng câu `No SQL query found in your reply.`

**Bảng 4.7.** Thông báo gửi cho mô hình theo trạng thái thực thi

| Trạng thái | Nội dung mở đầu |
|:---|:---|
| `error` | I executed your query on the database and it failed:<br>`<error>` |
| `timeout` | I executed your query on the database and it did not finish within 30 seconds. Write a more efficient query. |
| `empty` | I executed your query on the database. It ran but returned 0 rows. |
| `null` | I executed your query on the database. It ran but returned only NULL. |
| `ok` có cảnh báo | I executed your query on the database. It ran, but the result looks wrong. |

Khi gặp `error` hoặc `timeout`, mô hình được yêu cầu sửa câu SQL để truy vấn có thể chạy và trả lời câu hỏi.

````text
Fix the query so that it answers the question. Return only the SQL query inside a ```sql code block.
````

Nếu kết quả rỗng (`empty`), toàn `NULL` (`null`) hoặc có cảnh báo (`ok`), mô hình kiểm tra lại giá trị lọc và phép nối. Chỉ dẫn cho phép giữ câu SQL nếu kết quả ban đầu đã đúng.

````text
Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
````

Hai lời nhắc dùng cùng định dạng đầu ra, nên hệ thống áp dụng một quy tắc trích xuất SQL (mục 4.3.2). Với `ok` không có cảnh báo, hệ thống dừng mà không gửi thêm prompt.

**c. Đầu vào của mô hình tại lượt sửa**

Ở lượt sửa đầu tiên, Qwen-SFT nhận bốn tin nhắn (Bảng 4.8). Câu hỏi và lược đồ cho biết mô hình cần truy vấn gì. Câu trả lời trước đó giúp mô hình xác định điều kiện cần đối chiếu với bằng chứng mới.

**Bảng 4.8.** Đầu vào của Qwen-SFT ở lượt sửa đầu tiên

| Vị trí | Vai trò (`role`) | Nội dung (`content`) |
|:---|:---|:---|
| `messages[0]` | `system` | Chỉ dẫn sinh một truy vấn SQLite và định dạng câu trả lời (mục 4.3.1) |
| `messages[1]` | `user` | Lược đồ, mô tả cột, kiến thức ngoài và câu hỏi tiếng Việt (mục 4.3.1) |
| `messages[2]` | `assistant` | Câu trả lời ban đầu của mô hình, gồm cả dấu mở và đóng khối mã SQL |
| `messages[3]` | `user` | Phản hồi thực thi đối với truy vấn ban đầu |

Hai tin nhắn đầu giữ nguyên từ lần sinh SQL ở mục 4.3. Câu trả lời và phản hồi được nối vào hội thoại của mẫu `bird-dev-01429` như dưới đây. Phần SQL ngắt dòng theo các mệnh đề.

**Câu trả lời ban đầu (`messages[2]`, `assistant`)**

````text
```sql
SELECT T1.city, T1.state
FROM zip_code AS T1
INNER JOIN member AS T2 ON T1.zip_code = T2.zip
INNER JOIN major AS T3 ON T2.link_to_major = T3.major_id
WHERE T3.department = 'Electrical and Computer Engineering'
AND T2.position = 'Member'
```
````

**Phản hồi thực thi (`messages[3]`, `user`)**

````text
I executed your query on the database. It ran but returned 0 rows.

What the database shows:
- The condition T3.department = 'Electrical and Computer Engineering' alone matches no row.

Literals in your query that do not match the stored values:
- major.department has no value 'Electrical and Computer Engineering'. Stored values include: 'Electrical and Computer Engineering Department'.

Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
````

Lần sinh đầu có hai tin nhắn đầu vào. Mỗi lần sửa thêm một câu trả lời của mô hình và một tin nhắn phản hồi, nên lượt sửa thứ nhất có bốn tin nhắn và lượt thứ hai có sáu.

**d. Đầu ra của mô hình sau khi sửa**

Truy vấn Qwen-SFT sinh trong tin nhắn `assistant` sau lượt sửa thứ nhất là

````text
```sql
SELECT T1.city, T1.state
FROM zip_code AS T1
INNER JOIN member AS T2 ON T1.zip_code = T2.zip
INNER JOIN major AS T3 ON T2.link_to_major = T3.major_id
WHERE T3.department = 'Electrical and Computer Engineering Department'
AND T2.position = 'Member'
```
````

Hệ thống tách câu lệnh theo mục 4.3.2. Qwen-SFT thêm `Department` vào tên khoa, giữ nguyên hai phép nối và điều kiện `T2.position = 'Member'`.

Hệ thống xác nhận câu SQL chưa xuất hiện trong lịch sử rồi chạy trên SQLite. Truy vấn trả về hai dòng trong Bảng 4.9.

**Bảng 4.9.** Kết quả thực thi truy vấn sau lượt sửa đầu tiên của mẫu `bird-dev-01429`

| `city` | `state` |
|:---|:---|
| Georgetown | South Carolina |
| Fargo | North Dakota |

### 4.4.4. Điều kiện dừng và lựa chọn truy vấn cuối cùng

Sau mỗi lần chạy thử và mỗi lần nhận truy vấn mới, hệ thống kiểm tra xem có cần dừng vòng sửa hay không. Khi dừng, hệ thống chọn câu SQL cuối cùng dựa trên các lần thử đã lưu.

**a. Điều kiện dừng**

Trong Hình 4.7, $r$ đếm số lượt sửa đã thực hiện và $R$ là số lượt tối đa. Lần sinh ban đầu ứng với $r = 0$. Nếu kết quả cần xem lại theo mục 4.4.1 và $r < R$, hệ thống gửi phản hồi cho mô hình rồi tăng $r$ thêm một đơn vị.

Trên tập kiểm định, từ lượt thứ ba, độ chính xác thực thi chỉ tăng nhẹ trong khi mỗi lượt vẫn cần thêm một lần gọi mô hình (mục 5.3.1). Nhóm chọn $R = 2$, tức tối đa ba lần gọi cho mỗi câu hỏi, gồm một lần sinh ban đầu và hai lượt sửa.

Sau mỗi lượt sửa, hệ thống trích xuất và chuẩn hóa khoảng trắng của SQL (mục 4.3.2) rồi so sánh chuỗi với các truy vấn trong lịch sử. Nếu chuỗi đã xuất hiện, hệ thống dùng lại trạng thái đã lưu và dừng. Với chuỗi mới, hệ thống chạy thử rồi kiểm tra kết quả theo mục 4.4.1.

**Bảng 4.10.** Các điều kiện dừng vòng sửa

| Mã | Điều kiện dừng |
|:---|:---|
| `accepted` | Truy vấn có trạng thái `ok` và không có cảnh báo |
| `unchanged` | Mô hình trả lại truy vấn vừa thử |
| `repeated` | Mô hình quay lại một truy vấn đã thử trước đó, khác truy vấn vừa thử |
| `max_rounds` | Truy vấn vẫn cần kiểm tra lại nhưng đã hết lượt sửa ($r = R$) |

**b. Lựa chọn truy vấn cuối cùng**

Hệ thống chọn đề xuất cuối cùng của mô hình nếu truy vấn chạy thành công. Khi đề xuất này có trạng thái `error` hoặc `timeout`, hệ thống tìm ngược trong lịch sử để lấy lần thực thi thành công gần nhất, kể cả khi lần đó trả về kết quả rỗng hoặc toàn `NULL`. Nếu tất cả lần thử đều thất bại, hệ thống giữ đề xuất cuối cùng. Đây là quy tắc dự phòng (*fallback*).

Với `bird-dev-01429`, lần sửa thứ nhất của Qwen-SFT trả về hai dòng, có trạng thái `ok` và không có cảnh báo. Hệ thống dừng với mã `accepted` và chọn truy vấn ở mục 4.4.3.

Với `bird-dev-01127`, truy vấn ban đầu của Qwen trả về 0 dòng. Hai lượt sửa tiếp theo lần lượt gặp lỗi không tìm thấy cột `T1.nationality` và `T1.agility`. Khi hết lượt sửa (`max_rounds`), hệ thống quay về truy vấn ban đầu vì chỉ truy vấn đó chạy thành công.

Hệ thống chọn truy vấn bằng lịch sử thực thi và không cần gọi thêm mô hình. Sau đó, bộ đánh giá mới đối chiếu kết quả với truy vấn chuẩn.

### 4.4.5. Mã giả của phương pháp phản hồi thực thi

Thuật toán 4.1 nhận mô hình, hội thoại ban đầu, truy vấn cần kiểm tra, cơ sở dữ liệu và giới hạn số lượt sửa. Dòng 3 ở lượt $r=0$ là lần chạy thử ở mục 4.3.3. Từ $r=1$, chỉ các truy vấn mới được chạy thử.

Hệ thống lưu tin nhắn trao đổi với mô hình trong hội thoại $H$. Lịch sử thực thi $T$ lưu các truy vấn theo thứ tự đã thử cùng kết quả và trạng thái. Hệ thống dùng $T$ để phát hiện truy vấn lặp và tìm lần chạy thành công gần nhất khi cần.

**Thuật toán 4.1.** Phản hồi thực thi và lựa chọn truy vấn SQL

```text
Input:  M    Mô hình ngôn ngữ
        H    Hội thoại gồm prompt và câu trả lời ban đầu
        s    Truy vấn SQL ban đầu
        D    Cơ sở dữ liệu SQLite
        R    Số lượt sửa tối đa
Output: Truy vấn SQL cuối cùng

 1  T ← []
 2  for r ← 0 to R do
 3      result ← ExecuteSQL(s, D)
 4      status ← ClassifyResult(result)
 5      warning ← ∅
 6      if status = ok then
 7          warning ← CheckSuspicion(s, result, D)
 8      T.append((s, result, status))

 9      if status = ok and warning = ∅ then
10          break                              // accepted
11      if r = R then
12          break                              // max_rounds

13      g ← DiagnoseAndRetrieve(s, result, warning, D)
14      p ← BuildFeedback(status, result, warning, g)
15      H.append((user, p))
16      y ← Generate(M, H)
17      H.append((assistant, y))
18      s_new ← ExtractSQL(y)

19      if s_new = s then
20          break                              // unchanged
21      if s_new ∈ Queries(T) then
22          s ← s_new
23          break                              // repeated
24      s ← s_new
25  end for

26  if StatusOf(s, T) ∈ {error, timeout} then
27      if HasSuccessfulQuery(T) then
28          return LastSuccessfulQuery(T)
29  return s
```

Nếu không tách được SQL, `ExecuteSQL` ở dòng 3 ghi lỗi thiếu truy vấn và bỏ qua bước chạy trên SQLite. Ở dòng 18, `ExtractSQL` trích xuất và chuẩn hóa `s_new` theo mục 4.3.2. Hệ thống sau đó so sánh truy vấn mới với truy vấn hiện tại `s` và các truy vấn đã thử.

Nếu mô hình quay lại một truy vấn cũ (`repeated`), dòng 22 gán truy vấn đó cho `s`. Khi ấy, `StatusOf(s, T)` lấy trạng thái của đúng đề xuất vừa nhận. Nếu truy vấn ở trạng thái `error` hoặc `timeout`, các dòng 26 đến 28 áp dụng quy tắc dự phòng ở mục 4.4.4.

## 4.5. QUY TRÌNH KẾT HỢP SFT VÀ PHTT

### 4.5.1. Lựa chọn bộ điều hợp và kết hợp hai phương pháp

Nhóm dùng truy vấn chuẩn để huấn luyện bộ điều hợp. Khi suy luận, hệ thống dùng bộ điều hợp đã chọn để sinh SQL và phản hồi từ lần chạy thử để yêu cầu sửa khi cần.

Mỗi mẫu SFT có một lượt trả lời chứa truy vấn SQL chuẩn (mục 4.2.1). Các lượt sửa không thuộc dữ liệu huấn luyện. Sau mỗi epoch, nhóm lưu một checkpoint của bộ điều hợp LoRA.

Với từng mô hình, nhóm chọn checkpoint có độ chính xác thực thi (EX) cao nhất trên tập kiểm định. Nhóm giữ nguyên trọng số của checkpoint đó để so sánh các giá trị $\alpha$ khi suy luận. Cả hai quyết định dựa trên EX của lần sinh đầu, trước PHTT. Checkpoint và $\alpha$ được cố định trước khi đánh giá trên tập kiểm tra.

Khi nạp bộ điều hợp đã chọn, hệ thống sinh SQL theo mục 4.3. Nếu cần sửa, hệ thống thêm phản hồi vào hội thoại và gọi lại chính mô hình đó theo Thuật toán 4.1. Các lượt sửa chỉ thay đổi lịch sử hội thoại. Trọng số gốc và tham số LoRA giữ nguyên. Truy vấn chuẩn của câu hỏi chỉ được dùng khi chấm điểm.

Để đo tác động của SFT và PHTT trên cùng câu hỏi, nhóm ghi truy vấn đầu tiên và cuối cùng từ hai lượt chạy (Bảng 4.11).

**Bảng 4.11.** Bốn cấu hình đánh giá SFT và PHTT

| Cấu hình | Mô hình sinh SQL ban đầu | Mô hình sửa SQL khi cần | Phản hồi thực thi |
|:---|:---|:---|:---:|
| Zero-shot | Mô hình gốc | Không sử dụng | Không |
| PHTT | Mô hình gốc | Mô hình gốc | Có |
| SFT | Mô hình đã tinh chỉnh | Không sử dụng | Không |
| SFT + PHTT | Mô hình đã tinh chỉnh | Mô hình đã tinh chỉnh | Có |

Hai lượt chạy dùng cùng prompt ban đầu. Truy vấn đầu tiên và truy vấn cuối cùng của lượt chạy với mô hình gốc lần lượt là đầu ra của zero-shot và PHTT. Với mô hình đã tinh chỉnh, chúng là đầu ra của SFT và SFT + PHTT. Nếu hệ thống dừng ở lần thử đầu, hai cấu hình lấy từ cùng lượt chạy nhận cùng truy vấn.

Nhóm so sánh SFT với zero-shot để đo tác động của tinh chỉnh lên lần sinh đầu. Hai cặp PHTT với zero-shot và SFT + PHTT với SFT cho biết vòng sửa thay đổi kết quả của từng mô hình như thế nào.

### 4.5.2. Mã giả của quy trình tổng thể

Trong Thuật toán 4.2, các dòng 1 đến 14 chuẩn bị mô hình và chỉ thực hiện một lần cho mỗi mô hình (Hình 4.1). Các dòng 15 đến 20 dùng lại mô hình đã nạp bộ điều hợp mỗi khi hệ thống nhận câu hỏi mới.

**Thuật toán 4.2.** Quy trình kết hợp tinh chỉnh có giám sát và phản hồi thực thi

```text
Input:  M    Mô hình ngôn ngữ gốc
        S    Tập huấn luyện
        V    Tập kiểm định
        E    Số epoch huấn luyện
        q    Câu hỏi tiếng Việt
        D    Cơ sở dữ liệu SQLite
        C    Mô tả cột
        K    Kiến thức ngoài (nếu có)
        R    Số lượt sửa tối đa
Output: Truy vấn SQL cuối cùng

    // 1. Tinh chỉnh có giám sát và lựa chọn bộ điều hợp
 1  FreezeBaseModel(M)
 2  adapter ← InitializeLoRA(M)
 3  checkpoints ← []
 4  for epoch ← 1 to E do
 5      for each batch B in S do
 6          X, Y ← PrepareTrainingBatch(B)
 7          L ← MaskedCrossEntropy(M, adapter, X, Y)
 8          adapter ← UpdateLoRA(adapter, L)
 9      end for
10      checkpoints.append(SaveCheckpoint(adapter))
11  end for
12  adapter* ← SelectCheckpointByEX(M, checkpoints, V)
13  α* ← SelectAlphaByEX(M, adapter*, V)
14  M' ← LoadAdapter(M, adapter*, α*)

    // 2. Sinh truy vấn SQL ban đầu
15  P ← BuildPrompt(q, D, C, K)
16  y ← Generate(M', P)
17  H ← P + [(assistant, y)]
18  s ← ExtractSQL(y)

    // 3. Phản hồi thực thi và lựa chọn truy vấn
19  s_final ← ExecutionFeedback(M', H, s, D, R)
20  return s_final
```

Biến `adapter` là tập các cặp ma trận $A_l$ và $B_l$ tại những lớp được chọn. Dòng 6 gọi `PrepareTrainingBatch` để tạo đầu vào $X$ gồm `input_ids` và `attention_mask`, cùng nhãn $Y$ lấy từ `labels` (mục 4.2.1). Dòng 7 tính mất mát tại các token có nhãn hợp lệ. Dòng 8 cập nhật bộ điều hợp một lần sau khi tích lũy gradient cho cả lô $B$ (mục 4.2.2). Các dòng 12 đến 14 chọn checkpoint và hệ số $\alpha$ trên tập kiểm định rồi nạp bộ điều hợp vào mô hình gốc.

Ở dòng 17, hệ thống thêm câu trả lời $y$ vào danh sách tin nhắn $P$ để tạo hội thoại $H$. Dòng 19 chuyển $H$, truy vấn $s$ đã trích xuất, cơ sở dữ liệu $D$ và giới hạn $R$ cho Thuật toán 4.1. Nếu cần sửa, mô hình $M'$ ở dòng 16 cũng là mô hình nhận phản hồi. Quy trình trả về câu SQL cuối cùng cho câu hỏi $q$.

---

# CHƯƠNG 5: THỰC NGHIỆM VÀ ĐÁNH GIÁ

Nhóm khảo sát 12 mô hình rồi chọn hai mô hình để đo mức đóng góp của phản hồi thực thi (PHTT) và tinh chỉnh có giám sát (SFT) trên ViBIRD. Kết quả được phân tích theo cấu hình, loại lỗi và ngôn ngữ của câu hỏi.

## 5.1. THIẾT LẬP THỰC NGHIỆM

### 5.1.1. Mục tiêu và thiết kế thực nghiệm

Bốn cấu hình ở Bảng 4.11 được đánh giá trên cùng tập câu hỏi tiếng Việt. Bảng 5.1 nêu phép so sánh dùng để trả lời từng câu hỏi nghiên cứu.

**Bảng 5.1.** Thiết kế thực nghiệm theo câu hỏi nghiên cứu

| Câu hỏi | Mục tiêu | Phép so sánh |
|:---|:---|:---|
| RQ1 | Đánh giá mô hình gốc và mức chênh lệch giữa hai ngôn ngữ | So sánh kết quả zero-shot trên ViBIRD với kết quả trên các câu hỏi tiếng Anh tương ứng của BIRD |
| RQ2 | Xác định mức cải thiện và các loại lỗi PHTT có thể sửa | So sánh PHTT với zero-shot, tự xem lại truy vấn và các cấu hình bổ sung lần lượt từng thành phần phản hồi |
| RQ3 | Đánh giá ảnh hưởng của SFT đến độ chính xác và tỷ lệ lỗi im lặng | So sánh truy vấn đầu tiên của mô hình gốc và mô hình đã tinh chỉnh trên từng câu hỏi |
| RQ4 | Đánh giá độ chính xác và chi phí khi kết hợp hai phương pháp | So sánh SFT + PHTT với SFT và với PHTT trên mô hình gốc |

### 5.1.2. Dữ liệu thực nghiệm

Ba tập dữ liệu được chia theo cơ sở dữ liệu (mục 3.3). Từ 8.270 câu hỏi huấn luyện, nhóm giữ 8.162 mẫu để tinh chỉnh mô hình (mục 3.4). Nhóm tính lại thứ hạng của 12 mô hình trên 551 câu kiểm định ViBIRD sau khi làm sạch (mục 5.2). Tập kiểm định cũng được dùng để đánh giá các lựa chọn về PHTT, checkpoint và hệ số LoRA.

Tập kiểm tra có 1.534 câu hỏi thuộc 11 cơ sở dữ liệu. Để so sánh theo ngôn ngữ, nhóm ghép câu hỏi tiếng Việt với câu gốc tiếng Anh theo mã mẫu. Mỗi bản dùng kiến thức ngoài bằng ngôn ngữ tương ứng và cùng cơ sở dữ liệu, cùng truy vấn SQL chuẩn.

Hai quy tắc cảnh báo ở mục 4.4.1 xuất phát từ những lỗi quan sát được trên tập kiểm tra trong đợt khảo sát ban đầu. Vì vậy, dù nhóm dùng tập kiểm định để chọn quy tắc, tập kiểm tra đã tham gia vào quá trình hình thành hai quy tắc này.

### 5.1.3. Môi trường và cấu hình thực nghiệm

Mỗi mô hình được tinh chỉnh bằng LoRA trên cùng 8.162 mẫu với một GPU NVIDIA A100 80 GB. Mục 5.4 nêu cấu hình huấn luyện và cách chọn checkpoint.

Cả hai thiết lập suy luận ở Bảng 5.2 đều dùng vLLM 0.34.0 (Kwon et al., 2023) với trọng số BF16. Phiên bản trọng số của từng mô hình được cố định. Chế độ suy nghĩ được tắt ở các mô hình có hỗ trợ.

**Bảng 5.2.** Hai thiết lập suy luận trong thực nghiệm

| Thành phần | Khảo sát ban đầu (Điều kiện A) | Thực nghiệm chính (đầu vào D) |
|:---|:---|:---|
| Mục đích | Sàng lọc mô hình, khảo sát PHTT và few-shot | Chọn cấu hình PHTT, checkpoint và hệ số LoRA, đánh giá các phương pháp trên tập kiểm tra |
| GPU | NVIDIA L4 | NVIDIA L40S |
| Nội dung prompt ban đầu | Lược đồ, kiến thức ngoài (nếu có) và câu hỏi | Bổ sung toàn bộ mô tả cột có sẵn vào prompt |
| Phương pháp giải mã | Tham lam, nhiệt độ bằng 0 | Tham lam, nhiệt độ bằng 0 |
| Số token sinh tối đa mỗi lần gọi | 1.024 | 1.024 |

Ở thực nghiệm chính, prompt ban đầu của từng câu hỏi giống nhau giữa mô hình gốc và mô hình đã tinh chỉnh. Nhóm so sánh các phương pháp trong cùng một thiết lập để tránh gộp ảnh hưởng của phần cứng và thông tin đầu vào.

### 5.1.4. Các phương pháp đối chứng

Mốc zero-shot lấy truy vấn đầu tiên do mô hình gốc sinh ra (Bảng 4.11).

Với *PHTT cơ bản*, hệ thống gửi gợi ý giá trị và gợi ý lược đồ khi truy vấn báo lỗi, quá hạn, trả về kết quả rỗng hoặc toàn `NULL`. *PHTT đầy đủ* thêm cảnh báo kết quả bất thường (mục 4.4.1) và chẩn đoán nguyên nhân (mục 4.4.2). Hệ thống cho phép tối đa hai lượt sửa ở cả hai mức. “PHTT” dùng riêng chỉ cấu hình đầy đủ.

Ở cấu hình *tự xem lại truy vấn* (*self-review*), mô hình rà soát truy vấn ban đầu của mọi câu hỏi và có tối đa hai lượt sửa. Mỗi lượt cung cấp câu hỏi, lược đồ và câu trả lời trước đó. Cấu hình này cho biết mô hình sửa được đến đâu khi tự rà soát, không có kết quả chạy thử.

Ở cấu hình *few-shot* (mục 2.2.2), prompt nhận thêm ví dụ từ tập huấn luyện. Mỗi ví dụ gồm câu hỏi, kiến thức ngoài nếu có và truy vấn SQL chuẩn. Trên tập kiểm định, nhóm thử ba ví dụ ngẫu nhiên, ba ví dụ gần nhất và năm ví dụ gần nhất. Độ gần được tính bằng độ tương đồng cosine giữa các vector TF-IDF (Phụ lục A.6). Trên tập kiểm tra, nhóm dùng ba ví dụ ngẫu nhiên, vừa thử few-shot riêng vừa thử kết hợp với PHTT cơ bản.

### 5.1.5. Thước đo và phương pháp đánh giá

EX là thước đo chính trong các thước đo đã nêu ở mục 2.5. Một câu được tính là lỗi im lặng khi truy vấn đầu tiên sai theo EX và không kích hoạt vòng sửa của PHTT đầy đủ. Tỷ lệ lỗi im lặng lấy số câu thuộc nhóm này chia cho 1.534 câu kiểm tra.

Mỗi truy vấn trong vòng sửa có giới hạn 30 giây (mục 4.3.3). Khi chấm trên tập kiểm định, giới hạn này áp dụng cho cả truy vấn dự đoán và truy vấn chuẩn. Riêng lượt so sánh hai giá trị $\alpha$ của Qwen không đặt giới hạn. Mọi truy vấn chạy mới trong lượt đó đều hoàn tất trong 30 giây (mục 5.4.3). Khi chấm trên tập kiểm tra, truy vấn dự đoán có giới hạn 300 giây và truy vấn chuẩn không bị giới hạn thời gian.

Nhóm chấm lại những câu có truy vấn dự đoán quá hạn hoặc truy vấn chuẩn gặp lỗi ở lần chấm đầu. Lịch sử phản hồi và truy vấn đã chọn được giữ nguyên. Nhờ thời hạn chấm dài hơn, một truy vấn từng quá hạn trong vòng sửa vẫn có thể được tính là thực thi thành công.

Nhóm ghép kết quả theo mã câu hỏi, kể cả khi đối chiếu truy vấn đầu tiên và cuối cùng của một lượt chạy. Chênh lệch EX được tính từ số câu đúng trước khi làm tròn và báo cáo bằng điểm phần trăm. Cách tính khoảng tin cậy Wilson 95% và kiểm định McNemar chính xác hai phía được trình bày ở mục 2.6.

## 5.2. KHẢO SÁT VÀ LỰA CHỌN MÔ HÌNH NGÔN NGỮ

### 5.2.1. Kết quả khảo sát các mô hình

Hình 5.1 ghi kết quả zero-shot của 12 mô hình trong Điều kiện A, tính trên 551 câu kiểm định ViBIRD. Nhóm đã loại 9 câu có giá trị lọc sai trong truy vấn chuẩn (mục 3.2). Thứ hạng của ba mô hình dẫn đầu vẫn giữ nguyên. Phụ lục B ghi cấu hình của từng mô hình.

![Hình 5.1. EX zero-shot của 12 mô hình trên tập kiểm định](hinh/hinh-4-1-chon-mo-hinh-tune.png)

*Hình 5.1. EX zero-shot của 12 mô hình trên tập kiểm định*

Ba mô hình đạt EX trên 50%. Khoảng cách giữa Qwen3.5-9B ở vị trí thứ ba và Qwen3-8B ở vị trí thứ tư là 7,80 điểm phần trăm.

### 5.2.2. Lựa chọn mô hình cho các thực nghiệm tiếp theo

Nhóm chọn Qwen2.5-Coder-7B-Instruct (Qwen) và Gemma 4 E4B-it (Gemma) từ kết quả zero-shot trên hai tập kiểm định ViBIRD và ViSpider. Hai mô hình này cũng dẫn đầu khi tính riêng trên 551 câu ViBIRD ở Hình 5.1.

Trên ViBIRD, EX của Qwen đạt 58,80%. Mô hình này trả lời đúng nhiều hơn Gemma 26 câu và nhiều hơn Qwen3.5-9B 33 câu. Hai chênh lệch đều có ý nghĩa thống kê theo kiểm định McNemar ($p=0{,}021$ và $p=0{,}003$). Gemma đạt EX 54,08%, hơn Qwen3.5-9B 7 câu ($p=0{,}534$), và dẫn đầu về tỷ lệ truy vấn thực thi thành công (96,19%). Gemma thuộc họ mô hình khác, giúp nhóm kiểm tra hiệu quả của SFT và PHTT trên cả hai họ.

## 5.3. THỰC NGHIỆM PHẢN HỒI THỰC THI

### 5.3.1. Lựa chọn cấu hình trên tập kiểm định

Để chọn cấu hình PHTT, nhóm ghi nhận EX, số lần gọi mô hình và số câu đúng bị sửa thành sai trên 551 câu kiểm định. Điều kiện kích hoạt, số lượt sửa và các loại gợi ý được khảo sát trong Điều kiện A. Hai bước cảnh báo và chẩn đoán được đánh giá với đầu vào D. Phụ lục A.5 lưu kết quả chi tiết.

Nửa trái Hình 5.2 đặt EX ở lần sinh đầu cạnh EX của những cấu hình mở rộng dần điều kiện gửi phản hồi. Cặp cột cuối bổ sung gợi ý lược đồ. Nửa phải cho thấy EX ứng với giới hạn từ 0 đến 4 lượt sửa.

![Hình 5.2. EX trên tập kiểm định theo cấu hình phản hồi (trái) và theo số vòng sửa tối đa (phải)](hinh/hinh-4-2-thiet-ke-phan-hoi-tune.png)

*Hình 5.2. EX trên tập kiểm định theo cấu hình phản hồi (trái) và theo số vòng sửa tối đa (phải)*

Trong phép thử điều kiện kích hoạt, hai mô hình đạt EX cao nhất khi chỉ sửa truy vấn báo lỗi, quá hạn, trả về rỗng hoặc toàn `NULL` và có kèm gợi ý giá trị. Mở rộng vòng sửa sang mọi câu làm số lần gọi tăng từ khoảng 1,2 lên hơn 2 mỗi câu. So với điều kiện kích hoạt hẹp, EX giảm. Trong lượt sửa mọi câu, có 14 câu vốn đúng ở Qwen và 11 câu vốn đúng ở Gemma bị sửa thành sai.

Phần lớn mức tăng EX đến từ lượt sửa thứ nhất. Khi nâng giới hạn từ hai lên bốn lượt, Qwen chỉ trả lời đúng thêm một câu và EX của Gemma giữ nguyên. Nhóm chọn giới hạn hai lượt.

Cặp cột cuối Hình 5.2 lấy từ một lượt đối chứng riêng. Với gợi ý về tên bảng và tên cột, Qwen trả lời đúng thêm 9 câu, không làm sai câu nào ($p=0{,}004$). Số truy vấn cuối cùng báo lỗi không tìm thấy cột giảm từ 14 xuống 7. EX của Gemma gần như giữ nguyên. Nhóm gọi cấu hình có cả gợi ý giá trị và gợi ý lược đồ là PHTT cơ bản.

Ở lần sinh đầu trong Điều kiện A, 155/469 câu của Qwen và 187/475 câu của Gemma có truy vấn chạy được nhưng trả về đáp án sai. Quy tắc `zero_result` gắn cờ 22 câu sai và 3 câu đúng ở Qwen, 34 câu sai và 2 câu đúng ở Gemma. Quy tắc `vi_literal` gắn cờ 1 câu sai ở Qwen và 3 câu sai ở Gemma. Nhóm bỏ quy tắc kiểm tra phép chia số nguyên vì quy tắc này không gắn cờ câu nào. Với đầu vào D, thêm hai quy tắc cảnh báo vào PHTT cơ bản làm EX tăng 1,63 điểm phần trăm ở Qwen ($p=0{,}022$) và 2,72 điểm ở Gemma ($p=0{,}0015$).

Khi thêm chẩn đoán vào cấu hình đã có cảnh báo, Qwen đúng thêm 3 câu và Gemma đúng ít hơn 1 câu. Hai chênh lệch đều chưa có ý nghĩa thống kê. Nhóm giữ bước chẩn đoán để cung cấp cho mô hình nguyên nhân lỗi có thể xảy ra, với số lần gọi gần như giữ nguyên. Cấu hình đầy đủ ở Bảng 5.3 được dùng cho cả mô hình gốc và mô hình đã tinh chỉnh.

**Bảng 5.3.** Cấu hình PHTT được chọn cho thực nghiệm chính

| Thành phần | Cấu hình lựa chọn |
|:---|:---|
| Điều kiện gửi phản hồi | Lỗi, quá hạn, kết quả rỗng, toàn `NULL` hoặc có cảnh báo |
| Quy tắc cảnh báo | `zero_result` và `vi_literal` |
| Gợi ý | Giá trị và lược đồ |
| Chẩn đoán nguyên nhân | Có |
| Số lượt sửa tối đa | 2 |

### 5.3.2. Đóng góp của từng thành phần phản hồi

Nhóm kiểm tra mức đóng góp của từng thành phần trên cả 1.534 câu kiểm tra, với đầu vào D và giới hạn hai lượt sửa. Mỗi cấu hình PHTT trong Bảng 5.4 thêm một thành phần vào cấu hình ngay trước đó. Dòng few-shot dùng PHTT cơ bản với ba ví dụ ngẫu nhiên trong prompt ban đầu.

**Bảng 5.4.** EX và Soft F1 (%) theo thành phần phản hồi trên tập kiểm tra (mô hình gốc)

| Cấu hình | Qwen: EX | Qwen: Soft F1 | Gemma: EX | Gemma: Soft F1 | Lần gọi/câu |
|:---|:---:|:---:|:---:|:---:|:---:|
| Zero-shot | 46,28 | 49,38 | 54,24 | 56,88 | 1,00 |
| + Báo lỗi/rỗng | 48,70 (34/0) | 52,24 | 57,89 (56/0) | 61,00 | 1,23–1,29 |
| + Gợi ý giá trị | 49,87 (57/0) | 53,73 | 59,32 (79/0) | 62,67 | 1,21–1,30 |
| + Gợi ý lược đồ (PHTT cơ bản) | 50,59 (71/0) | 54,57 | 58,93 (73/0) | 62,32 | 1,21–1,30 |
| + Cảnh báo | 52,15 (89/0) | 56,09 | 61,34 (104/0) | 64,82 | 1,26–1,36 |
| **+ Chẩn đoán (PHTT đầy đủ)** | **52,28 (92/0)** | **56,20** | **61,54 (112/0)** | **65,08** | **1,27–1,36** |
| PHTT cơ bản + 3 ví dụ few-shot | 52,35 (113/86)\* | 56,14 | 56,98 (64/94)\* | 60,34 | 1,23–1,30 |

*Hai số trong ngoặc là số câu chuyển từ sai sang đúng và từ đúng sang sai so với lần sinh đầu của cùng lượt chạy. Mỗi cấu hình là một lượt chạy riêng, nên lần sinh đầu có thể lệch nhẹ so với dòng zero-shot. \*So với PHTT cơ bản, ghép theo từng câu. Cột cuối ghi khoảng dao động giữa hai mô hình.*

Thông báo lỗi hoặc kết quả rỗng đem lại mức tăng lớn nhất trong các bước, với 34 câu được sửa đúng ở Qwen và 56 câu ở Gemma. Gợi ý giá trị nâng EX thêm 1,17 và 1,43 điểm phần trăm. Sau khi thêm cảnh báo vào PHTT cơ bản, Qwen đúng thêm 24 câu và Gemma thêm 37 câu. Chênh lệch do gợi ý lược đồ và chẩn đoán chưa có ý nghĩa thống kê ($p>0{,}05$). Trong mỗi lượt chạy chỉ dùng PHTT, các câu đúng ban đầu vẫn đúng sau vòng sửa. Soft F1 biến động cùng chiều với EX qua các mức phản hồi.

Khi thêm few-shot vào PHTT cơ bản, EX của Qwen tăng từ 50,59% lên 52,35%. Mức tăng chưa có ý nghĩa thống kê ($p=0{,}065$). Ở Gemma, EX giảm từ 58,93% xuống 56,98% ($p=0{,}021$). So với PHTT cơ bản, việc thêm ví dụ làm đổi kết quả theo cả hai chiều ở mỗi mô hình.

### 5.3.3. Các trường hợp PHTT sửa được

Vòng sửa được kích hoạt ở 419 câu với Qwen và 309 câu với Gemma. Trong đó, Qwen sửa đúng 92/418 câu sai ban đầu (22,0%) và Gemma sửa đúng 112/307 câu sai ban đầu (36,5%).

Mỗi cặp cột trong Hình 5.3 biểu thị tỷ lệ sửa đúng trong một nhóm trạng thái ở lần thử đầu tiên. Nhóm quá hạn có 1 câu ở Qwen và 7 câu ở Gemma nên chỉ được ghi trong Bảng C.3.

![Hình 5.3. Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu](hinh/hinh-4-6-sua-theo-trang-thai.png)

*Hình 5.3. Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu*

Gemma có tỷ lệ sửa đúng cao hơn Qwen ở cả bốn nhóm trong hình. Cả hai mô hình đạt tỷ lệ cao nhất ở nhóm trả về toàn `NULL`, với 15/29 câu ở Gemma và 9/35 câu ở Qwen. Tỷ lệ thấp nhất của Qwen trong bốn nhóm là 24/128 câu ở nhóm kết quả rỗng. Cảnh báo giúp vòng sửa xử lý thêm một nhóm truy vấn đã chạy thành công, trong đó Qwen sửa đúng 16 câu và Gemma sửa đúng 26 câu. Không có câu quá hạn nào được sửa đúng.

## 5.4. THỰC NGHIỆM TINH CHỈNH CÓ GIÁM SÁT

### 5.4.1. Cấu hình huấn luyện

Hiệu quả của SFT được đo trên truy vấn sinh ở lần đầu, trước khi gửi bất kỳ phản hồi thực thi nào. Qwen và Gemma dùng chung cấu hình huấn luyện ở Bảng 5.5. Mục 4.2.2 giải thích cách gắn LoRA, che nhãn và tính hàm mất mát.

**Bảng 5.5.** Cấu hình huấn luyện LoRA dùng chung cho Qwen và Gemma

| Nhóm | Tham số | Giá trị |
|:---|:---|:---|
| Mô hình và LoRA | Trọng số mô hình gốc | BF16, không lượng tử hóa, giữ cố định khi huấn luyện |
|  | Lớp gắn LoRA | `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj` |
|  | Hạng $r$, hệ số $\alpha$, dropout | 16, 32, 0,05 |
|  | Số tham số được huấn luyện | 40,37 triệu (0,53%) ở Qwen, 34,88 triệu (0,44%) ở Gemma |
| Tối ưu | Bộ tối ưu | AdamW với $\beta_1=0{,}9$, $\beta_2=0{,}999$, $\epsilon=10^{-8}$ |
|  | Tốc độ học tối đa | $10^{-4}$ |
|  | Lịch tốc độ học | Tăng tuyến tính trong 31 bước đầu (3% số bước), sau đó giảm về 0 theo hàm cosine |
|  | Weight decay | 0,01 |
|  | Cắt gradient | Chuẩn $\ell_2$ tối đa bằng 1 |
| Dữ liệu và lô | Số mẫu huấn luyện | 8.162, xáo trộn lại ở mỗi epoch |
|  | Kích thước lô | 1 mẫu mỗi lô nhỏ, tích lũy gradient qua 16 lô nhỏ cho mỗi lần cập nhật |
|  | Độ dài chuỗi tối đa | 16.384 token, không cắt bớt và không ghép nhiều mẫu vào một chuỗi |
|  | Token tính hàm mất mát | Chỉ các token của câu trả lời SQL và token kết thúc lượt |
| Lịch huấn luyện | Số epoch | 2 |
|  | Số bước cập nhật | 511 bước mỗi epoch, tổng cộng 1.022 bước |
|  | Đánh giá hàm mất mát | Trên 551 câu của tập kiểm định, trước khi huấn luyện, sau mỗi 100 bước và ở cuối mỗi epoch (13 lần) |
|  | Lưu checkpoint | Sau mỗi 50 bước để chạy tiếp khi bị gián đoạn, chỉ giữ 2 bản gần nhất. Checkpoint cuối mỗi epoch (bước 511 và 1.022) được giữ lại để đánh giá |
| Môi trường | Độ chính xác số và bộ nhớ | BF16, gradient checkpointing |
|  | Phần cứng | Một GPU NVIDIA A100 80 GB |
|  | Thư viện | PyTorch 2.9.1. Qwen dùng Transformers 4.57.6 và PEFT 0.17.1, Gemma dùng Transformers 5.24.1 và PEFT 0.22.0 |
|  | Hạt giống ngẫu nhiên | 42 |

*Mỗi epoch có 8.162 = 510 × 16 + 2 mẫu, nên lần cập nhật cuối của mỗi epoch chỉ gồm 2 mẫu. Gemma cần Transformers 5 nên dùng phiên bản thư viện khác với Qwen.*

Sau khi huấn luyện, nhóm chọn checkpoint cuối epoch có EX cao hơn trên tập kiểm định rồi thử $\alpha=16$ và $\alpha=32$ khi suy luận (mục 4.5.1).

### 5.4.2. Quá trình huấn luyện

Qwen cần 4,92 giờ huấn luyện và dùng tối đa 24,35 GiB bộ nhớ GPU. Gemma cần 8,04 giờ và dùng tối đa 24,55 GiB. Trong mỗi epoch, Qwen xử lý khoảng 18,8 triệu token đầu vào, với 466.795 token được tính vào hàm mất mát. Gemma dùng bộ tách token khác nên hai con số tương ứng là khoảng 20,6 triệu và 521.121 token.

Hình 5.4 theo dõi NLL trung bình trên mỗi token đáp án qua các bước cập nhật. Nửa trái vẽ giá trị ở từng bước bằng đường mảnh và trung bình trượt của tối đa 25 bước gần nhất bằng đường đậm. Nửa phải chỉ ghi những lần đánh giá trên tập kiểm định. Đường nét đứt đánh dấu cuối epoch thứ nhất.

![Hình 5.4. Hàm mất mát trên tập huấn luyện và tập kiểm định theo bước cập nhật](hinh/hinh-4-5-loss-sft.png)

*Hình 5.4. Hàm mất mát trên tập huấn luyện và tập kiểm định theo bước cập nhật*

Hàm mất mát trên tập huấn luyện giảm ở cả hai mô hình. Trên tập kiểm định, Gemma bắt đầu ở khoảng 0,7, so với khoảng 0,2 của Qwen, rồi giảm mạnh trong 100 bước đầu. Giá trị kiểm định thấp nhất nằm ở bước 100 với Qwen và bước 300 với Gemma. Sang epoch thứ hai, hàm mất mát trên tập kiểm định tăng nhẹ. Nhóm dùng EX để chọn checkpoint vì EX đo kết quả thực thi của cả truy vấn, còn hàm mất mát đo dự đoán từng token của câu trả lời chuẩn.

### 5.4.3. Lựa chọn checkpoint và hệ số LoRA

**a. Lựa chọn checkpoint**

Nhóm dùng chính truy vấn đầu tiên do mỗi checkpoint sinh ra với $\alpha=32$ để tính EX trên 551 câu kiểm định.

**Bảng 5.6.** EX (%) của hai checkpoint cuối epoch trên tập kiểm định

| Mô hình | Bước 511 | Bước 1.022 | Checkpoint được chọn |
|:---|---:|---:|---:|
| Qwen | **64,25** | 64,07 | 511 |
| Gemma | 56,62 | **58,98** | 1.022 |

Ở bước 511, Qwen trả lời đúng 354 câu, nhiều hơn bước 1.022 một câu. Gemma có thêm 13 câu đúng sau epoch thứ hai, từ 312 lên 325 (2,36 điểm phần trăm). Ở Gemma, checkpoint cuối epoch thứ hai có EX cao hơn và hàm mất mát kiểm định lớn hơn.

**b. Lựa chọn hệ số LoRA khi suy luận**

Với checkpoint đã chọn, nhóm giữ nguyên các ma trận LoRA trong lúc so sánh hai giá trị $\alpha$ (Bảng 5.7).

**Bảng 5.7.** EX (%) trên tập kiểm định theo hệ số LoRA khi suy luận

| Mô hình | Checkpoint | $\alpha=16$ | $\alpha=32$ | $\alpha$ được chọn |
|:---|---:|---:|---:|---:|
| Qwen | 511 | 64,07 | **64,43** | 32 |
| Gemma | 1.022 | **60,44** | 59,17 | 16 |

*Bảng 5.6 và Bảng 5.7 sử dụng hai lượt chạy độc lập. Với $\alpha=32$, số câu đúng của Qwen ở hai lượt lần lượt là 354 và 355, còn của Gemma là 325 và 326. Nhóm chỉ so sánh hai giá trị $\alpha$ trong cùng lượt chạy.*

Qwen đạt 355 câu đúng với $\alpha=32$, hơn 2 câu so với $\alpha=16$ ($p=0{,}860$). Gemma đạt 333 câu đúng với $\alpha=16$, hơn 7 câu so với $\alpha=32$ ($p=0{,}382$). Chưa có chênh lệch nào đạt ý nghĩa thống kê. Nhóm chọn hệ số có EX cao hơn quan sát được ở từng mô hình.

Qwen dùng checkpoint 511 với $\alpha=32$ và Gemma dùng checkpoint 1.022 với $\alpha=16$. Các lựa chọn này áp dụng cho cả SFT riêng và SFT + PHTT trong mục 5.5.

## 5.5. SO SÁNH CÁC CẤU HÌNH TRÊN TẬP KIỂM TRA

### 5.5.1. Kết quả chính

Các kết quả ở Bảng 5.8 dùng cùng 1.534 câu kiểm tra và đầu vào D. Nhóm đánh giá bốn cấu hình zero-shot, PHTT, SFT và SFT + PHTT, cùng hai đối chứng few-shot và tự xem lại (mục 5.1.4). Hai lượt có PHTT dùng chung cấu hình phản hồi ở Bảng 5.3.

**Bảng 5.8.** Kết quả của các cấu hình trên tập kiểm tra

| Mô hình | Cấu hình | EX (%) | KTC 95% của EX | Soft F1 (%) | Thực thi thành công (%) | Lần gọi/câu | Token/câu |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| Qwen | Zero-shot | 46,28 | 43,80–48,79 | 49,38 | 88,20 | 1,00 | 1.975 |
|  | Few-shot | 46,61 | 44,13–49,11 | 49,57 | 86,31 | 1,00 | 2.336 |
|  | Tự xem lại | 45,37 | 42,89–47,87 | 48,41 | 88,66 | 2,22 | 4.669 |
|  | PHTT | 52,28 | 49,78–54,77 | 56,20 | 98,31 | 1,36 | 2.756 |
|  | SFT | 53,46 | 50,95–55,94 | 56,12 | 94,33 | 1,00 | 1.972 |
|  | **SFT + PHTT** | **58,02** | 55,53–60,46 | **61,28** | **98,63** | 1,25 | 2.528 |
| Gemma | Zero-shot | 54,24 | 51,74–56,72 | 56,88 | 94,59 | 1,00 | 2.137 |
|  | Few-shot | 51,43 | 48,93–53,93 | 54,03 | 94,39 | 1,00 | 2.516 |
|  | Tự xem lại | 55,80 | 53,31–58,27 | 58,38 | 97,26 | 2,25 | 5.049 |
|  | PHTT | 61,54 | 59,08–63,94 | 65,08 | 99,35 | 1,27 | 2.807 |
|  | SFT | 57,56 | 55,07–60,01 | 59,85 | 96,41 | 1,00 | 2.122 |
|  | **SFT + PHTT** | **63,89** | 61,45–66,25 | **66,77** | **99,67** | 1,22 | 2.650 |

*KTC 95% là khoảng tin cậy Wilson. Few-shot dùng 3 ví dụ ngẫu nhiên. Số token gồm cả đầu vào và đầu ra của mọi lần gọi, tính theo tokenizer của từng mô hình. Lượt few-shot của Qwen chưa lưu Soft F1 nên nhóm chấm lại các truy vấn đã lưu theo cùng giới hạn thời gian. EX và tỷ lệ thực thi thành công không thay đổi.*

SFT + PHTT cho EX cao nhất ở cả hai mô hình, với 890 câu đúng ở Qwen và 980 câu đúng ở Gemma. Trong các lượt chỉ dùng một phương pháp, SFT cho EX cao hơn PHTT ở Qwen (53,46% so với 52,28%). Gemma đạt kết quả theo thứ tự ngược lại (57,56% so với 61,54%). So với zero-shot, EX khi kết hợp tăng 11,73 điểm phần trăm ở Qwen và 9,65 điểm ở Gemma. Cả hai mức tăng đều nhỏ hơn tổng của hai mức tăng riêng lẻ (13,17 và 10,62 điểm).

Thứ tự theo Soft F1 trùng với thứ tự theo EX, ngoại trừ hai cấu hình SFT và PHTT ở Qwen. SFT xếp trên về EX và xếp dưới về Soft F1 (56,12% so với 56,20%).

PHTT đưa tỷ lệ thực thi thành công lên trên 98% ở cả hai mô hình. SFT cũng giảm số truy vấn không thực thi thành công, từ 181 xuống 87 ở Qwen và từ 83 xuống 55 ở Gemma. Số truy vấn chạy được nhưng trả về đáp án sai giảm ít hơn, từ 643 xuống 627 ở Qwen và từ 619 xuống 596 ở Gemma.

EX của cả hai đối chứng đều thấp hơn PHTT. Tự xem lại cần khoảng 2,2 lần gọi mỗi câu. Trong lượt này Qwen đổi 16 câu từ sai sang đúng và 29 câu từ đúng sang sai, nên EX thấp hơn zero-shot. Ở Gemma, hai số tương ứng là 45 và 21. Tự xem lại khác PHTT ở cả điều kiện kích hoạt lẫn thông tin gửi cho mô hình. Phụ lục C.1 ghi một phép đối chứng ở Điều kiện A, trong đó nhóm giữ nguyên điều kiện kích hoạt và chỉ thay nội dung phản hồi.

Few-shot cho EX gần zero-shot trên Qwen (46,61% so với 46,28%). Trên Gemma, EX giảm từ 54,24% xuống 51,43% ($p=0{,}002$).

### 5.5.2. Sửa đúng và làm sai

Mỗi hàng của Hình 5.5 ghép kết quả của hai cấu hình trên cùng 1.534 câu. Thanh bên phải đếm câu chuyển từ sai sang đúng, thanh đỏ bên trái đếm chiều ngược lại. Lấy hiệu hai số đếm, chia cho 1.534 rồi nhân 100 cho ra chênh lệch EX tính bằng điểm phần trăm.

![Hình 5.5. Số câu sửa đúng và làm sai qua từng bước chuyển trên tập kiểm tra](hinh/ch5-chuyen-doi.png)

*Hình 5.5. Số câu sửa đúng và làm sai qua từng bước chuyển trên tập kiểm tra*

Sau PHTT, không có câu nào vốn đúng chuyển thành sai trong các lượt chạy được xét. Ở mô hình gốc, vòng sửa giữ đúng kết quả của cả 1 câu vốn đúng được kích hoạt ở Qwen và 2 câu tương ứng ở Gemma. PHTT sửa đúng 92 câu với Qwen gốc và 112 câu với Gemma gốc. Trên mô hình đã tinh chỉnh, PHTT sửa đúng 70/310 câu sai được kích hoạt ở Qwen (22,6%) và 97/267 câu ở Gemma (36,3%). Hai tỷ lệ gần với mức quan sát được ở mô hình gốc (mục 5.3.3).

Khi chỉ thêm SFT vào zero-shot, Qwen có 219 câu đổi sang đúng và 109 câu đổi sang sai. Gemma có 126 câu đổi sang đúng và 75 câu đổi sang sai. Trong số câu mà SFT sửa đúng, truy vấn của mô hình gốc đã trả về dữ liệu ở 128 câu với Qwen và 74 câu với Gemma. SFT thay đổi kết quả cả ở nhóm truy vấn chạy được nhưng đáp án sai, đồng thời có thể tạo ra lỗi mới thuộc nhóm này (mục 5.6.1). Khi thêm SFT vào cấu hình PHTT, 118 câu vốn đúng của Qwen và 70 câu vốn đúng của Gemma chuyển sang sai.

So với SFT riêng, cấu hình kết hợp giảm số câu vốn đúng ở zero-shot bị làm sai từ 109 xuống 98 ở Qwen và từ 75 xuống 52 ở Gemma. Như vậy, PHTT khôi phục được 11 câu đúng ban đầu ở Qwen và 23 câu ở Gemma mà SFT đã làm sai. Các bước chuyển trong hình đều có ý nghĩa thống kê theo kiểm định McNemar ($p\le 0{,}0082$).

### 5.5.3. Kết quả theo độ khó

Hình 5.6 dùng ba mức độ khó của BIRD. Trong mỗi nhóm, các thanh lần lượt là zero-shot, PHTT, SFT và SFT + PHTT. Màu xám chỉ zero-shot, xanh dương chỉ Qwen và xanh lá chỉ Gemma. Thanh gạch chéo chỉ SFT, còn màu đậm chỉ cấu hình kết hợp.

![Hình 5.6. EX theo độ khó của câu hỏi ở bốn cấu hình](hinh/ch5-do-kho.png)

*Hình 5.6. EX theo độ khó của câu hỏi ở bốn cấu hình*

SFT + PHTT dẫn đầu ở cả ba nhóm độ khó của Gemma và ở hai nhóm dễ, trung bình của Qwen. Ở nhóm khó của Qwen, cấu hình kết hợp đạt 40,69%, thấp hơn PHTT riêng 2 câu (42,07%). So với zero-shot, SFT giúp Qwen đúng thêm 61 câu dễ, 45 câu trung bình và 4 câu khó. Riêng ở nhóm khó, PHTT giúp Qwen đúng thêm 12 câu. Với Gemma, PHTT có EX cao hơn SFT ở cả ba nhóm.

So với zero-shot, cấu hình kết hợp tăng EX nhiều nhất ở nhóm trung bình, thêm 15,52 điểm phần trăm ở Qwen và 11,42 điểm ở Gemma. Nhóm khó có 145 câu, nên chỉ một câu đúng thêm cũng đổi EX khoảng 0,69 điểm phần trăm.

Mức tăng sau SFT cũng thay đổi theo cơ sở dữ liệu. Với `thrombosis_prediction`, EX tăng 22,09 điểm phần trăm ở Qwen và 6,75 điểm ở Gemma. Qwen giảm 0,63 điểm trên `student_club`. Gemma giảm 4,72 điểm trên `financial`.

### 5.5.4. Chi phí suy luận

Hình 5.7 đặt sáu cấu hình trên hai trục. Trục dọc biểu thị EX, trục ngang biểu thị số token trung bình mỗi câu. Few-shot và tự xem lại được đánh dấu bằng các điểm rỗng.

![Hình 5.7. EX và số token trung bình mỗi câu của các cấu hình](hinh/ch5-chi-phi.png)

*Hình 5.7. EX và số token trung bình mỗi câu của các cấu hình*

SFT + PHTT có EX cao hơn PHTT riêng và dùng ít hơn 228 token mỗi câu ở Qwen, 157 token ở Gemma. Sau SFT, số câu kích hoạt vòng sửa giảm từ 419 xuống 311 ở Qwen và từ 309 xuống 268 ở Gemma. Khi dùng SFT riêng, cả hai mô hình vẫn chỉ cần một lần gọi mỗi câu như zero-shot. Số token lần lượt giảm từ 1.975 xuống 1.972 ở Qwen và từ 2.137 xuống 2.122 ở Gemma.

So với zero-shot, PHTT tăng số token khoảng 40% ở Qwen và 31% ở Gemma, với khoảng 27% và 20% câu hỏi kích hoạt vòng sửa. Tự xem lại dùng nhiều token nhất, ở mức 4.669 và 5.049 token mỗi câu. Thêm ví dụ vào prompt của few-shot tốn thêm khoảng 360–380 token mỗi câu, với thay đổi EX khác nhau giữa hai mô hình.

Xét số token khi suy luận, SFT riêng cần ít nhất. Cấu hình kết hợp đạt EX cao nhất. Để so sánh chi phí đầy đủ, cần tính cả lượt huấn luyện ban đầu cho hai cấu hình có SFT (mục 5.4.2).

## 5.6. PHÂN TÍCH VÀ THẢO LUẬN

### 5.6.1. Lỗi im lặng và các truy vấn còn sai

Mỗi thanh trong Hình 5.8 phân 1.534 câu thành bốn nhóm theo kết quả của vòng sửa. Hai nhóm câu đúng là đúng ngay ở lần sinh đầu và đúng sau khi sửa. Hai nhóm câu sai là câu đã sửa nhưng vẫn sai và câu sai không kích hoạt vòng sửa (lỗi im lặng). Qwen-SFT và Gemma-SFT chỉ các mô hình sau tinh chỉnh.

![Hình 5.8. Phân bố kết quả trước và sau vòng sửa ở mô hình gốc và mô hình SFT](hinh/hinh-4-10-nhom-loi.png)

*Hình 5.8. Phân bố kết quả trước và sau vòng sửa ở mô hình gốc và mô hình SFT*

Sau SFT, tỷ lệ câu đúng ngay ở lần đầu tăng. Tỷ lệ câu đã sửa nhưng vẫn sai giảm từ 21,2% xuống 15,7% ở Qwen và từ 12,7% xuống 11,1% ở Gemma. Tỷ lệ lỗi im lặng vẫn quanh 25–26% ở cả bốn cấu hình trong hình.

Số lỗi im lặng giảm từ 406 xuống 404 ở Qwen và từ 395 xuống 384 ở Gemma. Theo kiểm định McNemar, hai thay đổi đều chưa có ý nghĩa thống kê ($p=0{,}955$ và $p=0{,}455$). Hình C.1 cho thấy số lỗi mới gần bù hết số lỗi được loại bỏ. Ở Qwen, 156 câu rời nhóm lỗi im lặng và 154 câu gia nhập nhóm này, trong đó có 71 câu vốn đúng ở lần đầu. Ở Gemma, 95 câu rời nhóm và 84 câu gia nhập, trong đó có 44 câu vốn đúng ở lần đầu.

Ngay cả khi sửa đúng mọi câu mà hệ thống yêu cầu sửa, PHTT vẫn để lại các lỗi im lặng. Với điều kiện kích hoạt hiện tại, EX vì thế có mức trần bằng 100% trừ tỷ lệ lỗi im lặng. Mức trần của Qwen là 73,53% với mô hình gốc và 73,66% sau SFT. Hai mức tương ứng của Gemma là 74,25% và 74,97%. Để vượt mức trần này, hệ thống cần phát hiện thêm câu sai trong nhóm truy vấn chạy được và trả về kết quả trông hợp lý.

Sau PHTT trên mô hình gốc, Qwen còn sai 732 câu và Gemma còn sai 590 câu (Bảng C.4). Gần một nửa trong số đó có số dòng và số cột khớp với đáp án, cụ thể là 351 câu ở Qwen và 282 câu ở Gemma. Chỉ dựa vào kích thước kết quả sẽ khó phát hiện các câu chọn nhầm cột, thực thể hoặc điều kiện lọc.

Trong nhóm câu sai, Soft F1 trung bình là 8,6% ở Qwen và 10,2% ở Gemma. Khoảng ba phần tư số câu sai có Soft F1 bằng 0. Trong 123 câu có truy vấn chuẩn chứa truy vấn con lồng nhau, Qwen còn sai 78 câu (63,4%) và Gemma còn sai 68 câu (55,3%).

### 5.6.2. So sánh câu hỏi tiếng Việt và tiếng Anh

Nhóm ghép 1.534 câu hỏi tiếng Việt với các câu gốc tiếng Anh. Mỗi bản dùng câu hỏi và kiến thức ngoài bằng ngôn ngữ tương ứng, trên cùng cơ sở dữ liệu, lược đồ và truy vấn chuẩn. Phép so sánh ở Hình 5.9 dùng PHTT cơ bản cho cả hai bản vì đây là cấu hình đã chạy trên câu hỏi tiếng Anh. Mỗi cặp cột ứng với một cấu hình và một ngôn ngữ.

![Hình 5.9. EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (PHTT cơ bản)](hinh/hinh-4-8-viet-anh.png)

*Hình 5.9. EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (PHTT cơ bản)*

EX trên bản tiếng Anh cao hơn ở cả hai mô hình. Ở lần sinh đầu, chênh lệch là 6,45 điểm phần trăm với Qwen và 2,61 điểm với Gemma. Sau PHTT cơ bản, EX tăng ở cả hai bản. Khoảng cách nới lên 7,17 điểm ở Qwen và thu lại còn 2,28 điểm ở Gemma. Cả bốn chênh lệch giữa hai ngôn ngữ đều có ý nghĩa thống kê ($p<0{,}014$). EX của bản tiếng Việt ở đây lấy từ lượt chạy PHTT cơ bản, nên có sai khác nhỏ so với lượt chạy ở Bảng 5.8.

Ở các lượt chạy trong Điều kiện A, prompt chưa chứa mô tả cột. Trên lần sinh đầu, bản tiếng Việt có ít hơn bản tiếng Anh 78 câu đúng ở Qwen và 49 câu ở Gemma. Phần lớn chênh lệch nằm ở nhóm truy vấn có dấu hiệu lỗi. Số câu sai vì truy vấn báo lỗi, quá hạn, trả về rỗng hoặc toàn `NULL` tăng tương ứng 66 câu và 34 câu ở bản tiếng Việt.

Một lỗi quan sát được là mô hình đưa chuỗi tiếng Việt vào truy vấn SQL. Chẳng hạn, mô hình trả về nhãn `'Có'` và `'Không'`, còn truy vấn chuẩn trả về `'YES'` và `'NO'`. Ở một câu khác, mô hình dùng điều kiện `A3 = 'Đông Bohemia'` cho giá trị được lưu là `'east Bohemia'`.

Các truy vấn như vậy thường vẫn chạy được. Trong Điều kiện A, Qwen sinh 29 truy vấn chứa chuỗi tiếng Việt và Gemma sinh 26 truy vấn. PHTT cơ bản chỉ kích hoạt ở 8 và 10 trường hợp tương ứng. Một truy vấn đếm còn có thể trả về một dòng chứa giá trị 0 khi điều kiện lọc không khớp. Các quan sát này dẫn đến quy tắc cảnh báo `zero_result` và `vi_literal` (mục 4.4.1).

### 5.6.3. So sánh với các công trình liên quan

Bản ViBIRD dùng để kiểm tra chia sẻ cơ sở dữ liệu và truy vấn chuẩn với BIRD dev. Bảng 5.9 đặt kết quả của đề tài cạnh số liệu đã công bố trên BIRD dev để tham khảo. Dinh và Tran (2026) nghiên cứu ViBIRD với trọng tâm là cách chọn ví dụ few-shot.

**Bảng 5.9.** So sánh với một số công trình trên BIRD dev

| Công trình | Mô hình | Câu hỏi | EX (%) |
|:---|:---|:---:|:---:|
| BIRD (Li et al., 2023) | GPT-4 | Anh | 46,35 |
| DIN-SQL (Pourreza & Rafiei, 2023) | GPT-4 | Anh | 50,72 |
| DAIL-SQL (Gao et al., 2024) | GPT-4 | Anh | 54,76 |
| CodeS (Li et al., 2024) | CodeS-7B | Anh | 57,00 |
| SQL-R1 (Ma et al., 2025) | Qwen2.5-Coder-14B | Anh | 67,10 |
| Arctic-Text2SQL-R1 (Yao et al., 2025) | Mô hình mở 32B | Anh | 70,47 |
| **Ours** (PHTT cơ bản) | Qwen2.5-Coder-7B | Anh | 57,76 |
| **Ours** (PHTT cơ bản) | Gemma 4 E4B | Anh | 61,21 |
| **Ours** (SFT + PHTT) | Qwen2.5-Coder-7B | Việt | 58,02 |
| **Ours** (SFT + PHTT) | Gemma 4 E4B | Việt | **63,89** |

*Kết quả của các công trình khác là số liệu đã công bố, dùng câu hỏi tiếng Anh. Với câu hỏi tiếng Anh, đề tài chỉ chạy PHTT cơ bản (mục 5.6.2).*

Trên bản tiếng Anh, PHTT cơ bản đạt EX 57,76% ở Qwen và 61,21% ở Gemma. Hai mức này cao hơn số liệu của các phương pháp dùng GPT-4 và CodeS trong bảng, đồng thời thấp hơn số liệu của hai mô hình 14B và 32B huấn luyện bằng học tăng cường. Trên bản tiếng Việt, SFT + PHTT đạt 58,02% ở Qwen và 63,89% ở Gemma.

Các số liệu giữa các công trình dùng để tham khảo vì mô hình nền, cách đưa lược đồ vào prompt và số lần gọi mô hình khác nhau. Nhóm dựa vào các phép so sánh cùng điều kiện ở mục 5.5 để đánh giá mức đóng góp của SFT và PHTT.

### 5.6.4. Hạn chế của thực nghiệm

Kết quả đầy đủ chỉ có cho Qwen và Gemma trong số 12 mô hình khảo sát. Trên tập kiểm định, Qwen dẫn trước ở chế độ zero-shot trong Điều kiện A (58,80% so với 54,08%). Với đầu vào D, EX của lần sinh đầu ở Qwen vẫn cao hơn Gemma (57,53–58,26% so với 52,99–53,36%, Bảng A.5). Sang tập kiểm tra, Gemma trả lời đúng nhiều hơn Qwen 122 câu (54,24% so với 46,28%). Gemma dẫn ở 9/11 cơ sở dữ liệu với zero-shot và cả 11 cơ sở dữ liệu với PHTT.

Thứ hạng đổi chiều giữa hai tập ngay cả khi cùng dùng đầu vào D và cùng phần cứng. Tập kiểm định có 7 cơ sở dữ liệu, tập kiểm tra có 11, và hai tập không dùng chung cơ sở dữ liệu nào. Kết quả xếp hạng trên 551 câu kiểm định ViBIRD vì vậy cần được kiểm chứng trên các cơ sở dữ liệu mới.

Toàn bộ câu hỏi kiểm tra do mô hình mở dịch. Trong tập kiểm định, 23% câu hỏi do người dịch (mục 3.3). Sai sót trong bản dịch câu hỏi hoặc kiến thức ngoài có thể làm giảm EX của bản tiếng Việt. Phép so sánh ở mục 5.6.2 chưa tách được ảnh hưởng của chất lượng bản dịch khỏi chênh lệch quan sát giữa hai bản.

Phân tích lỗi trên tập kiểm tra ở Điều kiện A đã gợi ý hai quy tắc cảnh báo (mục 5.6.2). Nhóm chọn cấu hình trên tập kiểm định. Cần đo lại hiệu quả của các quy tắc này trên các cơ sở dữ liệu mới.

EX đánh giá kết quả thực thi trên dữ liệu hiện có (mục 2.5.1). Hai truy vấn khác nghĩa có thể tình cờ trả về cùng một kết quả, nên EX có thể cao hơn tỷ lệ truy vấn đúng về nghĩa.

Hai lượt chạy độc lập có thể sinh truy vấn đầu tiên khác nhau. Một số lựa chọn checkpoint và hệ số LoRA chỉ hơn nhau vài câu đúng trên tập kiểm định. Các giá trị $p$ được báo cáo cho từng phép so sánh và chưa hiệu chỉnh cho nhiều phép kiểm định.

Số lần gọi và số token ước lượng lượng xử lý của mô hình. Độ trễ phản hồi và chi phí triển khai còn phụ thuộc vào thời gian chạy SQL và các yếu tố khác. Do mỗi mô hình có bộ tách token riêng, số token thích hợp nhất để so sánh các cấu hình của cùng một mô hình.

---

# CHƯƠNG 6: ỨNG DỤNG MINH HỌA VISQL

ViSQL là ứng dụng web cục bộ để thử hệ thống Text-to-SQL với câu hỏi tiếng Việt. Người dùng đặt câu hỏi trong khung chat. Chế độ nhà phát triển trên cùng máy chủ cho phép theo dõi từng bước sửa truy vấn bằng phản hồi thực thi.

## 6.1. KIẾN TRÚC VÀ CƠ CHẾ AN TOÀN

Máy chủ Python chạy tại địa chỉ nội bộ 127.0.0.1 và phục vụ hai trang viết bằng HTML, CSS và JavaScript thuần. ViSQL dùng lại prompt đầu vào D, các cấu hình zero-shot và PHTT, cùng hàm thực thi SQL của hệ thống thực nghiệm (mục 4.3.3). Nhờ dùng chung các thành phần này, nhóm có thể đối chiếu truy vấn của ViSQL với truy vấn trong Chương 5.

ViSQL có thể dùng mô hình nhỏ chạy qua MLX trên máy Mac hoặc gọi endpoint tương thích với API OpenAI. Chẳng hạn, một endpoint vLLM có thể phục vụ Qwen2.5-Coder-7B hoặc mô hình đã tinh chỉnh. Máy chủ giữ API key trong bộ nhớ và không trả khóa về trình duyệt. Hệ thống chỉ chấp nhận câu SQL bắt đầu bằng SELECT hoặc WITH, rồi thực thi ở chế độ chỉ đọc theo các giới hạn trong Bảng 6.1.

**Bảng 6.1.** Các tham số vận hành mặc định của ViSQL

| Thành phần | Giá trị |
|:---|:---|
| Mô hình | MLX trên máy (Qwen2.5-Coder-3B, Qwen3.5-0.8B) hoặc endpoint tương thích OpenAI |
| Giải mã | Tham lam (temperature = 0), tối đa 512 token |
| Phản hồi thực thi | Chế độ người dùng: PHTT bản cuối kèm mô tả cột. Chế độ nhà phát triển: chọn một trong bảy cấu hình của thang phản hồi (mục 5.3.2 và 5.5.1) |
| Thực thi SQL | Chỉ SELECT/WITH, chỉ đọc, tối đa 5 giây và 100 dòng |
| Cơ sở dữ liệu | 80 cơ sở dữ liệu SQLite của ViBIRD (69 của phần train, 11 của tập kiểm tra) |
| Câu hỏi và kiến thức ngoài | Mỗi phần tối đa 1.500 ký tự, xử lý lần lượt từng câu |

## 6.2. CHẾ ĐỘ NGƯỜI DÙNG

![Hình 6.1. Chế độ người dùng: một cuộc trò chuyện nhiều lượt](hinh/hinh-5-1-che-do-nguoi-dung.png)

*Hình 6.1. Chế độ người dùng: một cuộc trò chuyện nhiều lượt*

Người dùng chọn một cơ sở dữ liệu khi mở cuộc trò chuyện mới (Hình 6.1). Các cuộc trò chuyện đã lưu trên trình duyệt xuất hiện ở cột bên trái. Khi mở lại một cuộc trò chuyện, ViSQL dùng cơ sở dữ liệu gắn với cuộc trò chuyện đó.

Mỗi tin nhắn đi qua bộ định tuyến trước khi đến bước sinh SQL. Bộ định tuyến gọi mô hình một lần với lược đồ rút gọn và khoảng tám lượt hội thoại gần nhất để xác định cách xử lý.

- Nếu cần truy vấn dữ liệu, bộ định tuyến viết lại tin nhắn thành một câu hỏi có thể hiểu độc lập. Chẳng hạn, sau câu “Có bao nhiêu đoàn tàu chạy theo hướng đông?”, tin nhắn “Còn hướng tây thì sao?” trở thành “Có bao nhiêu đoàn tàu chạy theo hướng tây?”. Người dùng có thể kiểm tra câu viết lại ở dòng “Đã hiểu là…”. ViSQL sinh SQL bằng PHTT đầy đủ với toàn bộ mô tả cột có sẵn. Mô hình dùng các dòng kết quả để viết câu trả lời tiếng Việt. Giao diện hiện cả bảng kết quả, số lần sửa và câu SQL để người dùng đối chiếu.
- Với lời chào, câu hỏi về lược đồ hoặc yêu cầu giải thích truy vấn vừa chạy, mô hình dựa vào lược đồ và lịch sử hội thoại, gồm cả câu SQL và một số dòng kết quả đã trả về. Prompt yêu cầu mô hình chỉ nêu số liệu có trong các kết quả đó. Người dùng có thể chọn “Truy vấn dữ liệu cho câu này” nếu bộ định tuyến xử lý tin nhắn như một lượt trò chuyện.

Khi chưa xác định được ý định, bộ định tuyến chọn truy vấn dữ liệu để giảm nguy cơ trả lời bằng số liệu thiếu căn cứ. Người dùng cũng có thể chọn trực tiếp bằng lệnh /sql hoặc /chat. ViSQL gọi thêm mô hình để định tuyến và viết câu trả lời. Số lượt gọi báo cáo ở Chương 5 chỉ tính phần sinh và sửa SQL. Nếu sau vòng sửa, truy vấn vẫn có dấu hiệu đáng ngờ như phép đếm trả về 0 hoặc điều kiện lọc chứa chuỗi tiếng Việt, ViSQL hiện cảnh báo theo các quy tắc ở mục 4.4.1.

![Hình 6.2. Ô chat: gõ “/” ở giữa câu để mở danh sách lệnh](hinh/hinh-5-2-o-chat.png)

*Hình 6.2. Ô chat: gõ “/” ở giữa câu để mở danh sách lệnh*

Gõ “/” ở bất kỳ vị trí nào trong ô chat để mở danh sách lệnh (Hình 6.2). Lệnh /sql yêu cầu chạy truy vấn, /chat yêu cầu trả lời theo ngữ cảnh hội thoại, /evidence thêm kiến thức ngoài và /new mở cuộc trò chuyện mới.

Nút “+” mở các lựa chọn thêm kiến thức ngoài, xem lược đồ hoặc kết nối endpoint bằng URL, tên mô hình và API key. Nút chọn mô hình ở bên phải ô chat cho phép chuyển giữa mô hình chạy trên máy và endpoint đã kết nối.

![Hình 6.3. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ](hinh/hinh-5-3-luoc-do.png)

*Hình 6.3. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ*

Nút “Lược đồ” mở sơ đồ ở Hình 6.3. Mỗi bảng hiển thị tên cột, kiểu dữ liệu, khóa chính và khóa ngoại. Đường nối chỉ rõ hai cột tham gia quan hệ khóa ngoại. Người dùng có thể kéo, sắp xếp lại hoặc phóng to sơ đồ. Khi di chuột lên một bảng, các đường nối của bảng đó được tô đậm.

## 6.3. CHẾ ĐỘ NHÀ PHÁT TRIỂN

Trong chế độ nhà phát triển, người dùng chọn một trong bảy cấu hình, từ zero-shot đến PHTT đầy đủ, gồm cả phương án tự xem lại. Mô tả cột có thể bật hoặc tắt riêng. Tab “So sánh SQL” đặt truy vấn đầu tiên cạnh truy vấn được chọn sau vòng sửa. Tab “Nhật ký thực thi” lưu từng truy vấn đã thử, phản hồi của SQLite, gợi ý về giá trị và lược đồ, chẩn đoán cùng thông điệp gửi cho mô hình. Các dòng dữ liệu trả về nằm trong tab “Kết quả”.

![Hình 6.4. Chế độ nhà phát triển: lần thử đầu và câu SQL sau vòng sửa](hinh/hinh-5-4-che-do-nha-phat-trien.png)

*Hình 6.4. Chế độ nhà phát triển: lần thử đầu và câu SQL sau vòng sửa*

![Hình 6.5. Nhật ký thực thi: gợi ý giá trị và chẩn đoán đã gửi cho mô hình](hinh/hinh-5-5-nhat-ky-thuc-thi.png)

*Hình 6.5. Nhật ký thực thi: gợi ý giá trị và chẩn đoán đã gửi cho mô hình*

Hai hình ghi lại lượt chạy DeepSeek V4 Flash qua API với câu hỏi “Liệt kê mã các đoàn tàu chạy theo hướng đông.” trên cơ sở dữ liệu Đoàn tàu. Ở lần thử đầu (Hình 6.4), điều kiện direction = 'đông' cho kết quả rỗng. Nhật ký ở Hình 6.5 cho thấy cột trains.direction chỉ lưu 'east' và 'west'. Bước chẩn đoán xác nhận điều kiện lọc đang dùng không khớp dòng nào. Ở lần thử thứ hai, mô hình đổi điều kiện thành direction = 'east' và truy vấn trả về 10 đoàn tàu. Đây là một trường hợp PHTT sửa được nhờ có dấu hiệu khi chạy truy vấn (mục 5.3.3).

## 6.4. ĐÁNH GIÁ ỨNG DỤNG

Nhóm kết nối ViSQL với Gemma 4 E4B dùng bộ điều hợp SFT tại checkpoint 1022, α = 16, cùng PHTT đầy đủ. Đây là cấu hình có EX cao nhất trong Chương 5. Mô hình chạy bằng vLLM ở bf16 trên một GPU L4. Chương trình đánh giá gọi trực tiếp các hàm mà chế độ người dùng sử dụng để định tuyến, sinh và sửa SQL với mô tả cột, rồi viết câu trả lời.

Nhóm lấy ngẫu nhiên 30 câu trên tập kiểm tra theo từng mức độ khó. Mẫu có 18 câu dễ, 9 câu trung bình và 3 câu khó, gần với tỷ lệ của toàn tập. Khi giữ nguyên câu hỏi đầu vào, cả 30 prompt sinh SQL của ViSQL đều trùng từng byte với prompt của lượt SFT + PHTT trong Chương 5.

**Bảng 6.2.** Kết quả của ViSQL trên 30 câu của tập kiểm tra

| Chỉ số | Kết quả |
|:---|:---|
| EX ở lần sinh đầu | 19/30 (63,3%) |
| EX sau PHTT, câu hỏi giữ nguyên | 20/30 (66,7%), lượt thực nghiệm trên cùng 30 câu cũng 20/30 |
| EX của toàn luồng (câu hỏi đã qua bộ định tuyến) | 21/30 (70,0%) |
| Câu kích hoạt vòng sửa | 5/30, sửa đúng 1 câu, không làm sai câu nào |
| Số lần gọi mô hình để sinh SQL | Trung bình 1,30, tối đa 3 |
| Thời gian từ lúc hỏi tới lúc có câu trả lời | Trung vị 5,8 giây, tối đa 26,5 giây |
| Thời gian theo trường hợp | Không kích hoạt: trung vị 5,6 giây. Có kích hoạt: trung vị 11,5 giây |

*Thời gian bao gồm định tuyến (trung vị 1,5 giây), sinh và sửa SQL, cùng bước viết câu trả lời. Mẫu 30 câu dùng để kiểm tra ViSQL sau khi tích hợp.*

Với câu hỏi giữ nguyên, ViSQL đạt 20/30 câu đúng như lượt thực nghiệm. Có 27/30 truy vấn cuối trùng hoàn toàn. Trong số các truy vấn thay đổi, một câu chuyển từ sai sang đúng và một câu chuyển theo chiều ngược lại. Hai lượt chạy khác phiên vLLM và loại GPU (L4 ở ViSQL, L40S ở lượt thực nghiệm). Kết quả này chưa cho biết từng yếu tố ảnh hưởng ra sao.

Bộ định tuyến đưa đúng cả 30 câu vào luồng truy vấn dữ liệu. Nó viết lại 21 câu dù các câu gốc đã đủ ý. Phần lớn thay đổi chỉ ở cách diễn đạt. Sau bước viết lại, hai câu từ sai thành đúng và một câu từ đúng thành sai. Ở câu bị sai, bộ định tuyến đổi “khách hàng thanh toán bằng euro” thành “khách hàng có Segment là 'Euro'”, trong khi tiền tệ nằm ở cột Currency. Dòng “Đã hiểu là…” giúp người dùng phát hiện thay đổi này.

Để kiểm tra hội thoại nhiều lượt, nhóm soạn 4 cuộc trò chuyện trên 4 cơ sở dữ liệu thuộc tập kiểm tra. Trong 20 tin nhắn có nhãn, 9 tin thuộc nhóm trò chuyện và 11 tin cần truy vấn dữ liệu. Nhóm trò chuyện gồm cả lời chào, câu cảm ơn và yêu cầu giải thích lược đồ, truy vấn hoặc kết quả. Trong 11 câu hỏi dữ liệu có 4 câu hỏi tiếp, chẳng hạn “Còn quận Fresno thì sao?” và “Trong số đó có bao nhiêu người là nữ?”. Bộ định tuyến phân loại đúng 20/20 tin nhắn và viết lại đúng ý cả 4 câu hỏi tiếp. Ví dụ, ViSQL diễn giải câu hỏi tiếp thành “Trong số 234 siêu anh hùng có mắt màu xanh dương, có bao nhiêu người là nữ?”. Thời gian phản hồi trung vị của các tin nhắn là 3,5 giây.

Ở bước viết câu trả lời, ViSQL bỏ sót mã quận dù truy vấn của câu “Quận nào có nhiều tài khoản nhất?” đã trả về mã này. Với một trong 30 câu hỏi dữ liệu, bước viết không trả về nội dung và giao diện chỉ hiện bảng kết quả. Câu SQL và dữ liệu truy vấn vẫn có sẵn để người dùng kiểm tra.

## 6.5. GIỚI HẠN CỦA ỨNG DỤNG

- Các mô hình chạy trên máy có từ 0,8 đến 3 tỉ tham số. Kết quả ở mục 6.4 được đo với mô hình SFT phục vụ qua endpoint trên GPU.
- ViSQL truy vấn các tệp SQLite có sẵn. Ứng dụng chưa hỗ trợ tải cơ sở dữ liệu mới hoặc kết nối PostgreSQL và MySQL.
- Bộ định tuyến có thể làm đổi nghĩa khi viết lại một câu hỏi đã đủ ý. Dòng “Đã hiểu là…”, nút yêu cầu truy vấn lại và các lệnh /sql, /chat cho phép người dùng kiểm tra và chọn luồng xử lý. Đánh giá hiện gồm 30 câu hỏi dữ liệu và 20 tin nhắn hội thoại do nhóm soạn.
- Khi triển khai, ViSQL không có truy vấn chuẩn để đối chiếu. Một truy vấn chạy thành công vẫn có thể trả về dữ liệu sai với yêu cầu (mục 5.6.1). Người dùng có thể kiểm tra câu SQL cùng bảng kết quả.

---

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. KẾT QUẢ ĐẠT ĐƯỢC

Đề tài đánh giá phản hồi thực thi (PHTT) và tinh chỉnh có giám sát bằng LoRA (SFT) cho Text-to-SQL tiếng Việt trên ViBIRD. Nhóm dùng tập kiểm định để chọn mô hình, cấu hình phản hồi, checkpoint và hệ số LoRA. Đợt khảo sát ban đầu trên tập kiểm tra cũng ghi nhận hai dấu hiệu bất thường, sau đó được dùng để thiết kế quy tắc kích hoạt vòng sửa (mục 5.6.2). Trong đợt đánh giá chính, các cấu hình được so sánh trên cùng câu hỏi của tập kiểm tra.

- **RQ1.** Trong 12 mô hình khảo sát trên tập kiểm định, EX zero-shot dao động từ 22,87% đến 58,80%. Qwen dẫn đầu ở tập này, còn Gemma đạt EX cao hơn trên tập kiểm tra. Với các cặp câu hỏi tương ứng ở lần sinh đầu của cấu hình PHTT cơ bản, EX tiếng Việt thấp hơn tiếng Anh 6,45 điểm phần trăm ở Qwen và 2,61 điểm ở Gemma (p ≤ 0,013). Lỗi im lặng chiếm khoảng 26% số câu trên tập kiểm tra.
- **RQ2.** PHTT nâng EX của Qwen từ 46,28% lên 52,28% và của Gemma từ 54,24% lên 61,54% (p < 10<sup>−27</sup>). Vòng sửa giữ đúng mọi câu vốn đúng trong các lượt này, với trung bình 1,27 đến 1,36 lần gọi mỗi câu. Thông báo lỗi hoặc kết quả rỗng và cảnh báo kết quả bất thường là các thành phần đóng góp nhiều nhất (mục 5.3.2). Trong số câu sai có kích hoạt vòng sửa, PHTT sửa đúng 22,0% ở Qwen và 36,5% ở Gemma. Các đối chứng tự xem lại và few-shot đều có EX thấp hơn PHTT trên hai mô hình (mục 5.5.1).
- **RQ3.** SFT trên 8.162 mẫu nâng EX lên 53,46% ở Qwen (+7,17 điểm phần trăm) và 57,56% ở Gemma (+3,32 điểm). Qwen trả lời đúng 219 câu vốn sai và làm sai 109 câu vốn đúng. Ở Gemma, hai số tương ứng là 126 và 75 (Hình 5.5). SFT khắc phục 112 lỗi im lặng cũ ở Qwen và 68 ở Gemma, đồng thời phát sinh lỗi im lặng mới. Tỷ lệ lỗi im lặng vì vậy chỉ chuyển từ 26,47% xuống 26,34% ở Qwen và từ 25,75% xuống 25,03% ở Gemma.
- **RQ4.** Sau SFT, PHTT tăng thêm 4,56 điểm phần trăm ở Qwen và 6,32 điểm ở Gemma. Trong các lượt này, vòng sửa giữ đúng mọi câu vốn đúng sau SFT. Hai cấu hình kết hợp đạt EX cao nhất trong nhóm cấu hình đã thử, tương ứng 58,02% và 63,89%. SFT làm giảm số câu cần kích hoạt vòng sửa, nên cấu hình kết hợp dùng ít token suy luận hơn PHTT trên mô hình gốc. Mỗi lượt tinh chỉnh tốn khoảng từ 4,9 đến 8,0 giờ trên một GPU A100.

ViSQL dùng lại prompt, vòng sửa SQL và hàm thực thi chỉ đọc để minh họa truy vấn tiếng Việt. Khi giữ nguyên đầu vào của 30 câu trong tập kiểm tra, ViSQL với Gemma-SFT đạt cùng EX với lượt thực nghiệm. Qua đầy đủ các bước xử lý của ứng dụng, thời gian phản hồi trung vị là 5,8 giây. Bộ định tuyến cũng phân loại đúng 20/20 tin nhắn trong các đoạn hội thoại thử (mục 6.4).

## 2. ƯU ĐIỂM VÀ HẠN CHẾ

**Ưu điểm.**

- Kết quả theo từng câu cho phép đối chiếu khi phương pháp sửa được một truy vấn sai hoặc làm mất một đáp án đúng. Nhật ký lưu các lượt gọi mô hình và thực thi SQL để tính lại số liệu. Chương 5 dùng khoảng tin cậy 95% cho EX và kiểm định McNemar cho các phép so sánh theo cặp.
- PHTT có thể áp dụng cho cả mô hình gốc lẫn mô hình đã tinh chỉnh. Hệ thống soạn phản hồi từ thông tin thực thi mà không cần huấn luyện hoặc gọi thêm mô hình riêng ở bước soạn phản hồi.
- Hai mô hình mở dưới 10 tỉ tham số chạy trên một GPU. Nhóm theo dõi cả EX, lượt gọi và token để mô tả chi phí đi kèm với mức cải thiện.
- Phân tích theo loại lỗi xác định được những câu SFT sửa đúng và những câu trở thành sai sau tinh chỉnh. So sánh này cũng cho thấy phạm vi của PHTT khi hệ thống chỉ có thể kích hoạt vòng sửa dựa trên dấu hiệu quan sát được.

**Hạn chế.**

- Các lỗi im lặng không kích hoạt vòng sửa, cả ở mô hình gốc và sau SFT. Sau khi kết hợp hai phương pháp, nhóm này vẫn chiếm khoảng một phần tư tập kiểm tra (mục 5.6.1).
- Phần lớn các câu đúng bị làm sai sau SFT trở thành lỗi im lặng. Tại cơ sở dữ liệu financial, EX của Gemma giảm 4,72 điểm phần trăm. Nhóm chưa phân tích nguyên nhân ở mức từng truy vấn.
- Nhóm thử cùng một thiết lập SFT trực tiếp cho hai mô hình (r = 16, 2 epoch), chỉ chọn checkpoint và hệ số α. Dữ liệu sinh có lọc và các siêu tham số khác chưa được khảo sát. Mức tăng EX của Gemma-SFT trên tập kiểm tra là 3,32 điểm phần trăm, so với 7,26 điểm trên tập kiểm định.
- Tập kiểm định gồm 7 cơ sở dữ liệu. Cấu hình phản hồi được chọn vẫn cải thiện EX trên tập kiểm tra. Thứ hạng mô hình quan sát trên tập kiểm định thay đổi khi sang tập kiểm tra. Gemma vượt Qwen ở 9/11 cơ sở dữ liệu trong chế độ zero-shot và cả 11/11 sau PHTT.
- EX có thể tính sai những câu trả lời chấp nhận được nếu kết quả biểu diễn khác truy vấn chuẩn. Chẳng hạn, kết quả 'Có'/'Không' có thể bị chấm sai khi truy vấn chuẩn trả về 'YES'/'NO'. Nhóm chưa kiểm tra thủ công để ước lượng tỷ lệ này.
- BIRD chưa công bố tập test, nên các kết quả cuối được đo trên tập kiểm tra của đề tài. Tập này được giữ nguyên, gồm 7 câu có đáp án không hoàn toàn tất định. Câu hỏi và kiến thức ngoài đều do mô hình mở dịch. Đề tài chỉ xét mô hình mở ≤ 10B đã tắt chế độ suy nghĩ. Giữa các phiên vLLM, EX quan sát được có thể lệch từ 0,3 đến 0,4 điểm phần trăm.

## 3. HƯỚNG PHÁT TRIỂN

- Phân tích từng câu vốn đúng nhưng trở thành sai sau SFT. Từ các trường hợp đó, thử thay đổi hạng LoRA, số epoch và bổ sung dữ liệu huấn luyện qua lấy mẫu có lọc theo kết quả thực thi (rejection sampling).
- Thử sinh nhiều truy vấn ứng viên rồi dùng kết quả thực thi để chọn hoặc yêu cầu sửa. Đánh giá riêng hiệu quả trên các câu có kết quả trông hợp lý nhưng sai với yêu cầu.
- Đánh giá một mô hình sửa riêng, chẳng hạn dùng Gemma để sửa SQL của mô hình khác. Trong các câu sai kích hoạt PHTT, tỷ lệ sửa đúng hiện nằm trong khoảng 22% đến 37%. Thêm chẩn đoán nguyên nhân chưa cho thấy mức cải thiện EX có ý nghĩa ở thiết lập đã thử.
- Chọn mô hình trên tập kiểm định có nhiều cơ sở dữ liệu hơn. Rà soát thủ công một mẫu câu sai để ước lượng tỷ lệ câu trả lời chấp nhận được mà EX chấm sai.
- Thử học tăng cường với phần thưởng từ kết quả thực thi theo hướng SQL-R1 và Arctic-Text2SQL-R1. So sánh suy luận có giới hạn token với quy trình sinh SQL rồi sửa bằng phản hồi.
- Mở rộng ViSQL để kết nối PostgreSQL và MySQL. Đánh giá hội thoại nhiều lượt ở quy mô lớn hơn với mô hình SFT kèm PHTT.

---

# DANH MỤC TÀI LIỆU THAM KHẢO

[1] Chen, X., Lin, M., Schärli, N., & Zhou, D. (2024). Teaching large language models to self-debug. *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*, 8746–8825. arXiv:2304.05128.

[2] Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). QLoRA: Efficient finetuning of quantized LLMs. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 10088–10115. arXiv:2305.14314.

[3] Dinh, M. H., & Tran, T. K. (2026). ViR²: Beam-guided semantic and syntactic example selection for prompting Vietnamese Text-to-SQL. *Vietnam Journal of Science, Technology and Engineering* (Online First). DOI: 10.31276/VJSTE.2025.0089. (Kèm bộ dữ liệu ViBIRD công bố tại https://huggingface.co/datasets/hoadm/vibird).

[4] Gao, D., Wang, H., Li, Y., Sun, X., Qian, Y., Ding, B., & Zhou, J. (2024). Text-to-SQL empowered by large language models: A benchmark evaluation. *Proceedings of the VLDB Endowment (PVLDB)*, 17(5), 1132–1145. DOI: 10.14778/3641204.3641221.

[5] Gemma Team. (2026). Gemma 4 Technical Report. *Google DeepMind*, arXiv:2607.02770.

[6] Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2022). LoRA: Low-rank adaptation of large language models. *Proceedings of the Tenth International Conference on Learning Representations (ICLR 2022)*. arXiv:2106.09685.

[7] Huang, J., Chen, X., Mishra, S., Zheng, H. S., Yu, A. W., Song, X., & Zhou, D. (2024). Large language models cannot self-correct reasoning yet. *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*. arXiv:2310.01798.

[8] Hui, B., Yang, J., Cui, Z., Yang, J., Liu, D., Zhang, L., Liu, T., Zhang, J., Yu, B., Lu, K., Dang, K., Fan, Y., Zhang, Y., Yang, A., Men, R., Huang, F., Zheng, B., Miao, Y., Quan, S., Feng, Y., Ren, X., Ren, X., Zhou, J., & Lin, J. (2024). Qwen2.5-Coder Technical Report. *Qwen Team, Alibaba*, arXiv:2409.12186.

[9] Kwon, W., Li, Z., Zhuang, S., Sheng, Y., Zheng, L., Yu, C. H., Gonzalez, J., Zhang, H., & Stoica, I. (2023). Efficient memory management for large language model serving with PagedAttention. *Proceedings of the 29th Symposium on Operating Systems Principles (SOSP '23)*, 611–626. DOI: 10.1145/3600006.3613165.

[10] Li, H., Zhang, J., Liu, H., Fan, J., Zhang, X., Zhu, J., Wei, R., Pan, H., Li, C., & Chen, H. (2024). CodeS: Towards building open-source language models for Text-to-SQL. *Proceedings of the ACM on Management of Data (SIGMOD 2024)*, 2(3), Article 127. arXiv:2402.16347.

[11] Li, J., Hui, B., Qu, G., Yang, J., Li, B., Li, B., Wang, B., Qin, B., Geng, R., Huo, N., Zhou, X., Ma, C., Li, G., Chang, K. C. C., Huang, F., Cheng, R., & Li, Y. (2023). Can LLM already serve as a database interface? A big bench for large-scale database grounded Text-to-SQLs. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 42330–42357. arXiv:2305.03111.

[12] Ma, P., Zhuang, X., Xu, C., Jiang, X., Chen, R., & Guo, J. (2025). SQL-R1: Training natural language to SQL reasoning model by reinforcement learning. *Advances in Neural Information Processing Systems (NeurIPS 2025)*. arXiv:2504.08600.

[13] McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or percentages. *Psychometrika*, 12(2), 153–157. DOI: 10.1007/BF02295996.

[14] Nguyen, A. T., Dao, M. H., & Nguyen, D. Q. (2020). A pilot study of Text-to-SQL semantic parsing for Vietnamese. *Findings of the Association for Computational Linguistics: EMNLP 2020*, 4079–4085. DOI: 10.18653/v1/2020.findings-emnlp.364.

[15] Ouyang, L., Wu, J., Jiang, X., Almeida, D., Wainwright, C. L., Mishkin, P., Zhang, C., Agarwal, S., Slama, K., Ray, A., Schulman, J., Hilton, J., Kelton, F., Miller, L., Simens, M., Askell, A., Welinder, P., Christiano, P., Leike, J., & Lowe, R. (2022). Training language models to follow instructions with human feedback. arXiv:2203.02155.

[16] Pourreza, M., & Rafiei, D. (2023). DIN-SQL: Decomposed in-context learning of Text-to-SQL with self-correction. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 36339–36348. arXiv:2304.11015.

[17] Shi, F., Fried, D., Ghazvininejad, M., Zettlemoyer, L., & Wang, S. I. (2022). Natural language to code translation with execution. *Proceedings of the 2022 Conference on Empirical Methods in Natural Language Processing (EMNLP 2022)*, 3533–3546. DOI: 10.18653/v1/2022.emnlp-main.231.

[18] Talaei, S., Pourreza, M., Chang, Y.-C., Mirhoseini, A., & Saberi, A. (2024). CHESS: Contextual harnessing for efficient SQL synthesis. arXiv:2405.16755.

[19] Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017). Attention is all you need. arXiv:1706.03762.

[20] Wang, B., Ren, C., Yang, J., Liang, X., Bai, J., Chai, L., Yan, Z., Zhang, Q.-W., Yin, D., Sun, X., & Li, Z. (2025). MAC-SQL: A multi-agent collaborative framework for Text-to-SQL. *Proceedings of the 31st International Conference on Computational Linguistics (COLING 2025)*, 540–557. arXiv:2312.11242.

[21] Wang, C., Tatwawadi, K., Brockschmidt, M., Huang, P.-S., Mao, Y., Polozov, O., & Singh, R. (2018). Robust Text-to-SQL generation with execution-guided decoding. arXiv:1807.03100.

[22] Wei, J., Bosma, M., Zhao, V. Y., Guu, K., Yu, A. W., Lester, B., Du, N., Dai, A. M., & Le, Q. V. (2022). Finetuned language models are zero-shot learners. *International Conference on Learning Representations (ICLR 2022)*. arXiv:2109.01652.

[23] Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*, 22(158), 209–212. DOI: 10.1080/01621459.1927.10502953.

[24] Yao, Z., Sun, G., Borchmann, Ł., Shen, Z., Deng, M., Zhai, B., Zhang, H., Li, A., & He, Y. (2025). Arctic-Text2SQL-R1: Simple rewards, strong reasoning in Text-to-SQL. *Snowflake AI Research*, arXiv:2505.20315.

[25] Yu, T., Zhang, R., Yang, K., Yasunaga, M., Wang, D., Li, Z., Ma, J., Li, I., Yao, Q., Roman, S., Zhang, Z., & Radev, D. (2018). Spider: A large-scale human-labeled dataset for complex and cross-domain semantic parsing and Text-to-SQL task. *Proceedings of the 2018 Conference on Empirical Methods in Natural Language Processing (EMNLP 2018)*, 3911–3921. DOI: 10.18653/v1/D18-1425.

[26] Zelikman, E., Wu, Y., Mu, J., & Goodman, N. (2022). STaR: Bootstrapping reasoning with reasoning. *Advances in Neural Information Processing Systems (NeurIPS 2022)*, 35, 15476–15488. arXiv:2203.14465.

[27] Zhong, R., Yu, T., & Klein, D. (2020). Semantic evaluation for Text-to-SQL with distilled test suites. *Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP 2020)*, 396–411. DOI: 10.18653/v1/2020.emnlp-main.29.

---

# PHỤ LỤC

## PHỤ LỤC A. PROMPT VÀ VÍ DỤ VẾT PHẢN HỒI

### A.1. Prompt sinh truy vấn

Mục 4.3.1 trình bày tin nhắn hệ thống và một ví dụ rút gọn của prompt đầu vào D. Các mẫu dưới đây tập trung vào tin nhắn người dùng.

Với zero-shot, nhóm dùng đầu vào D để tạo dữ liệu SFT và thu kết quả chính trên tập kiểm tra ở Chương 5.

```text
Database schema:
<câu lệnh CREATE TABLE của các bảng, kèm khóa ngoại>

Column descriptions:
<mô tả tiếng Anh của từng cột>

External knowledge: <kiến thức ngoài, hoặc "Không có thông tin." / "Not provided." nếu trống>

Question: <câu hỏi tiếng Việt>
```

Với few-shot, nhóm đặt ba ví dụ lấy từ tập huấn luyện giữa lược đồ và câu hỏi hiện tại. Mỗi ví dụ gồm câu hỏi và SQL chuẩn, kèm kiến thức ngoài nếu có. Các ví dụ không kèm lược đồ. Lược đồ của cơ sở dữ liệu đang truy vấn nằm ở đầu prompt để các câu hỏi trên cùng cơ sở dữ liệu dùng chung tiền tố trong bộ nhớ đệm của vLLM.

```text
Database schema:
<lược đồ của cơ sở dữ liệu hiện tại, kèm mô tả cột ở đầu vào D>

Examples of questions and their SQL queries, on other databases:

Question: <câu hỏi mẫu 1>
External knowledge: <kiến thức ngoài mẫu 1, nếu có>
SQL: <SQL chuẩn mẫu 1>

[… tổng cộng 3 ví dụ …]

Now write the query for the database above.

External knowledge: <kiến thức ngoài của câu hỏi hiện tại>

Question: <câu hỏi hiện tại>
```

Điều kiện A dùng tin nhắn hệ thống và tin nhắn người dùng như ở đầu vào D, với các điều chỉnh sau.

- Tin nhắn hệ thống thêm cụm “The question may be in Vietnamese;” trước phần nói về tên bảng, tên cột và giá trị lưu trong cơ sở dữ liệu.
- Tin nhắn người dùng bỏ khối `Column descriptions`.
- Nếu mẫu thiếu kiến thức ngoài, hệ thống bỏ cả dòng `External knowledge`.

### A.2. Lời nhắc của cấu hình tự xem lại

Ở cấu hình tự xem lại, mô hình nhận cùng một lời nhắc cho mọi câu. Lời nhắc này không chứa kết quả chạy thử.

````text
Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.
````

Với PHTT, hệ thống dùng trạng thái thực thi để soạn phần mở đầu theo Bảng 4.7 rồi thêm các khối gợi ý và bằng chứng theo mục 4.4.3. Quy tắc soạn thông điệp chỉ dùng thông tin đã có và không cần gọi mô hình hay đọc truy vấn chuẩn.

### A.3. Hai vết phản hồi trên tập kiểm tra

Hai ví dụ lấy từ lượt chạy Qwen2.5-Coder-7B với PHTT cơ bản trên tập kiểm tra ở Điều kiện A. Mỗi ví dụ ghi lại truy vấn đầu tiên, phản hồi hệ thống gửi và truy vấn sau sửa.

**Ví dụ 1. Gợi ý giá trị** (`bird-dev-00011`, cơ sở dữ liệu `california_schools`)

Mô hình nhận câu hỏi “Đối với trường có điểm trung bình cao nhất trong bài kiểm tra SAT ở môn Reading, số lượng FRPM cho học sinh từ 5 đến 17 tuổi là bao nhiêu?”

Ở lần thử đầu, truy vấn trả về 0 dòng vì cột `rtype` không lưu chuỗi `'Reading'`.

```text
SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
WHERE T2.rtype = 'Reading' ORDER BY T2.AvgScrRead DESC LIMIT 1
```

Phản hồi nêu rằng chuỗi lọc không có trong cột và liệt kê các giá trị được lưu.

````text
I executed your query on the database. It ran but returned 0 rows.

Literals in your query that do not match the stored values:
- satscores.rtype has no value 'Reading'. Stored values include: 'D', 'S'.

Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
````

Ở lần thử thứ hai, mô hình dùng giá trị `'S'`. Truy vấn trả về 1 dòng và khớp với truy vấn chuẩn.

```text
SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
WHERE T2.rtype = 'S' ORDER BY T2.AvgScrRead DESC LIMIT 1
```

**Ví dụ 2. Gợi ý lược đồ** (`bird-dev-00012`, cơ sở dữ liệu `california_schools`)

Mô hình nhận câu hỏi “Vui lòng liệt kê các mã trường có tổng số học sinh vượt quá 500.” Phần kiến thức ngoài định nghĩa tổng số học sinh là `Enrollment (K-12)` + `Enrollment (Ages 5-17)`.

Truy vấn đầu tiên báo lỗi vì mô hình thay khoảng trắng và dấu ngoặc trong tên cột bằng dấu gạch dưới.

```text
SELECT CDSCode FROM frpm
WHERE Enrollment_K_12 + Enrollment_Ages_5_17 > 500
```

Phản hồi chỉ ra tên cột không tồn tại và đưa ra các tên gần giống trong lược đồ.

````text
I executed your query on the database and it failed:
OperationalError: no such column: Enrollment_K_12

About the names in the error, from the database schema:
- No table has a column named Enrollment_K_12. Similar names: Enrollment (K-12) (frpm); enroll12 (satscores).

Fix the query so that it answers the question. Return only the SQL query inside a ```sql code block.
````

Ở lần thử thứ hai, mô hình dùng tên cột trong lược đồ. Truy vấn chạy được và cho cùng kết quả với truy vấn chuẩn.

```text
SELECT CDSCode FROM frpm
WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500
```

### A.4. Quy tắc tra cứu và chẩn đoán lỗi

Để gợi ý giá trị, hệ thống xét tối đa 5 hằng chuỗi trong các phép so sánh với cột (`=`, `!=`, `LIKE` không có ký tự đại diện và phần tử đầu của `IN`). Quy tắc cũng áp dụng khi truy vấn tham chiếu cột qua bí danh bảng. Mỗi truy vấn thăm dò chạy tối đa 5 giây. Nếu chưa tìm được giá trị đủ gần theo thứ tự ở mục 4.4.2, hệ thống gửi tối đa 5 giá trị mẫu của cột.

**Bảng A.1.** Thông tin gợi ý lược đồ theo từng loại lỗi SQLite

| Lỗi SQLite | Thông tin bổ sung |
|:---|:---|
| no such column: T.x (bảng của T không có x) | Các bảng thực sự có x và các cột của bảng T |
| no such column: x (bảng khác có x) | Các bảng chứa x, nhắc nối bảng và ghi rõ tiền tố |
| no such column: x (không bảng nào có x) | Tối đa 3 tên cột gần giống nhất kèm tên bảng |
| no such table: t | Các tên bảng gần giống nhất |
| ambiguous column name: x | Các bảng trong truy vấn cùng có x, nhắc ghi rõ tiền tố |

**Bảng A.2.** Các mã chẩn đoán và bằng chứng gửi cho mô hình

| Trạng thái | Mã | Bằng chứng gửi cho mô hình |
|:---|:---|:---|
| error | unknown_function | Hàm không có trong SQLite (YEAR, CONCAT, DATEDIFF, ...) và dạng tương đương |
|  | unquoted_name | Tên cột có khoảng trắng hoặc ký hiệu chưa đặt trong dấu nháy ngược |
|  | dialect_syntax | Cú pháp của hệ quản trị khác (TOP, ILIKE, ::, INTERVAL, EXTRACT) |
|  | aggregate_misuse | Hàm gộp đặt trong WHERE, gợi ý HAVING hoặc truy vấn con |
| timeout | cross_join | Bảng được nối mà không có điều kiện nối |
|  | correlated_subquery | Truy vấn con chạy lại cho từng dòng (đọc từ EXPLAIN QUERY PLAN) |
| empty | filter_empty | Điều kiện lọc tự nó không khớp dòng nào, kèm khoảng giá trị hoặc định dạng của cột |
|  | filters_conflict | Từng điều kiện đều khớp, nhưng không dòng nào thỏa tất cả |
|  | join_empty | Phép nối làm mất hết dòng, kèm khóa ngoại đúng giữa hai bảng |
|  | having_empty, empty_table | HAVING loại hết nhóm, hoặc bảng không có dữ liệu |
| null | aggregate_empty | Hàm gộp chạy trên 0 dòng, kèm điều kiện gây rỗng |
|  | divide_by_zero | Mẫu số bằng 0 (SQLite trả NULL thay vì báo lỗi) |
|  | null_column | Cột được chọn để trống ở các dòng khớp |

Với lỗi tên bảng hoặc tên cột, hệ thống đã có gợi ý lược đồ và chỉ lưu thêm mã chẩn đoán. Phản hồi nêu trạng thái thực thi trước, tiếp đến là gợi ý lược đồ, bằng chứng chẩn đoán, gợi ý giá trị và yêu cầu sửa. Nếu một phần thiếu thông tin, hệ thống bỏ qua phần đó.

### A.5. Khảo sát cấu hình phản hồi trên tập kiểm định

Nhóm thử các cấu hình PHTT trên 551 câu của tập kiểm định. Mục 5.3.1 giải thích lý do chọn từng thành phần.

**Bảng A.3.** Các lựa chọn đã thử khi thiết kế PHTT

| Thành phần | Các lựa chọn đã thử | Lựa chọn cuối cùng |
|:---|:---|:---|
| Khi nào gửi phản hồi | Chỉ khi truy vấn lỗi hoặc quá hạn, thêm cả khi kết quả rỗng hoặc toàn NULL, hoặc với mọi truy vấn | Khi truy vấn lỗi, quá hạn, rỗng hoặc toàn NULL |
| Gợi ý giá trị | Có hoặc không | Có |
| Gợi ý lược đồ | Có hoặc không | Có |
| Cảnh báo kết quả bất thường | Không dùng, kết quả chỉ là số 0, chuỗi tiếng Việt không có trong cột, phép chia số nguyên | Kết quả chỉ là số 0 và chuỗi tiếng Việt không có trong cột |
| Chẩn đoán nguyên nhân | Có hoặc không | Có |
| Số dòng kết quả gửi kèm phản hồi | Từ 0 đến 5 dòng | 0 dòng |
| Số lượt sửa tối đa | Từ 0 đến 4 lượt | 2 lượt |

Khi hai cấu hình chỉ khác thời điểm dừng và gửi cùng thông điệp trước thời điểm đó, nhóm dùng nhật ký của cấu hình cho phép tiếp tục để tính kết quả cho cấu hình dừng sớm hơn. Chẳng hạn, ở câu có kết quả rỗng ngay lần đầu, cấu hình chỉ sửa khi lỗi sẽ dừng, còn cấu hình sửa cả kết quả rỗng sẽ gọi mô hình tiếp. Lượt chạy rộng nhất ở Điều kiện A yêu cầu xem lại mọi truy vấn, gửi tối đa 5 dòng kết quả và cho phép 4 lượt sửa. Nhóm kiểm tra cách truy lại kết quả bằng kiểm thử đơn vị. Nếu thay đổi nội dung phản hồi, nhóm chạy riêng cấu hình mới.

Ở biểu đồ bên trái Hình 5.2, yêu cầu xem lại mọi truy vấn làm số lần gọi tăng gấp đôi mà EX không tăng. Bảng A.4 ghi kết quả của từng cấu hình trong phép so sánh này.

**Bảng A.4.** EX theo thời điểm gửi phản hồi và gợi ý giá trị (tập kiểm định, Điều kiện A)

| Khi nào gửi phản hồi | Gợi ý giá trị | Qwen EX (%) | Gemma EX (%) | Lần gọi mỗi câu |
|:---|:---:|:---:|:---:|:---:|
| Không sửa (lần sinh đầu) | — | 58,44 | 53,90 | 1,00 |
| Khi lỗi hoặc quá hạn | — | 60,44 | 55,54 | 1,04–1,10 |
| Thêm khi rỗng hoặc toàn NULL | Không | 60,62 | 56,99 | 1,19–1,21 |
| Thêm khi rỗng hoặc toàn NULL | Có | **60,98** | **57,89** | 1,19–1,20 |
| Mọi truy vấn | Có | 59,17 | 57,53 | 2,22–2,42 |

*Cột cuối ghi khoảng giữa hai mô hình. Dòng không dùng gợi ý giá trị thuộc một lượt chạy riêng, có lần sinh đầu đạt 58,62% ở Qwen và 54,08% ở Gemma.*

Nhóm đánh giá gợi ý lược đồ trong một lượt chạy đối chứng riêng, tương ứng với cột cuối ở biểu đồ bên trái Hình 5.2. Khi thêm gợi ý, EX của Qwen tăng từ 60,80% lên 62,43% ($p=0{,}004$). Với Gemma, EX lần lượt là 57,89% và 57,71% ($p=1{,}000$).

Với đầu vào D, nhóm so sánh PHTT cơ bản với ba biến thể có cảnh báo, có chẩn đoán hoặc có cả hai (Bảng A.5). Mục 5.3.1 ghi số truy vấn được gắn cờ theo từng quy tắc.

**Bảng A.5.** EX theo cảnh báo và chẩn đoán (tập kiểm định, đầu vào D)

| Cấu hình | Qwen EX (%) | Gemma EX (%) | Lần gọi mỗi câu |
|:---|:---:|:---:|:---:|
| PHTT cơ bản | 61,89 | 57,53 | 1,19–1,20 |
| Thêm chẩn đoán | 61,71 | 57,35 | 1,19 |
| Thêm cảnh báo | 63,52 | **60,25** | 1,24–1,28 |
| Thêm cả hai (PHTT đầy đủ) | **64,07** | 60,07 | 1,25–1,29 |

*Mỗi cấu hình là một lượt chạy riêng. Lần sinh đầu của các lượt đạt 57,53–58,26% ở Qwen và 52,99–53,36% ở Gemma.*

Khi đối chiếu các câu vẫn sai sau khi sửa, nhóm phát hiện 9 truy vấn chuẩn dùng giá trị lọc không khớp với dữ liệu. Các câu này được loại theo tiêu chí ở mục 3.2.

### A.6. Khảo sát few-shot trên tập kiểm định

**Bảng A.6.** EX theo cách chọn ví dụ few-shot (tập kiểm định, Điều kiện A)

| Cách chọn ví dụ | Qwen EX (%) | Gemma EX (%) |
|:---|:---:|:---:|
| Không dùng ví dụ (zero-shot) | **58,80** | 54,08 |
| 3 ví dụ ngẫu nhiên | 57,71 | 51,91 |
| 3 ví dụ gần nhất theo TF-IDF | 54,08 | 53,18 |
| 5 ví dụ gần nhất theo TF-IDF | 54,45 | **54,26** |

Ở Qwen, EX giảm ở cả ba cách chọn ví dụ trong Bảng A.6. Ở Gemma, cách chọn năm ví dụ gần nhất theo TF-IDF chỉ thêm một câu đúng so với zero-shot ($p=1{,}000$).

Đợt khảo sát ban đầu dùng EX trung bình của Qwen và Gemma trên hai tập kiểm định ViBIRD và ViSpider làm tiêu chí chọn ví dụ. Ba ví dụ ngẫu nhiên cho EX trung bình 66,12%. Hai cấu hình dùng ba và năm ví dụ gần nhất lần lượt đạt 65,62% và 65,48%. Nhóm dùng ba ví dụ ngẫu nhiên cho tập kiểm tra.

## PHỤ LỤC B. CẤU HÌNH 12 MÔ HÌNH ỨNG VIÊN

Nhóm cố định phiên bản trọng số của 12 mô hình và chạy bằng vLLM 0.34.0 (BF16) trên một GPU NVIDIA L4 24 GB. Các lượt chạy dùng giải mã tham lam, tối đa 1.024 token. Nhóm tắt chế độ suy nghĩ ở những mô hình có hỗ trợ. Bảng B.1 ghi phiên bản trọng số và cấu hình cần thiết để chạy từng mô hình trên L4.

**Bảng B.1.** Phiên bản và cấu hình phục vụ của 12 mô hình ứng viên

| Mô hình | Hugging Face ID | Tham số (tỉ) | Revision | Ngữ cảnh (token) | Điều chỉnh khi phục vụ |
|:---|:---|:---:|:---|:---:|:---|
| Qwen2.5-Coder-7B-Instruct | Qwen/Qwen2.5-Coder-7B-Instruct | 7,6 | c03e6d3582 | 16.384 | Không |
| Gemma 4 E4B-it | google/gemma-4-E4B-it | 8,0 | 4ecc2ba63b | 8.192 | Chỉ nạp phần ngôn ngữ, cố định 3 GiB bộ nhớ KV cache |
| Qwen3.5-9B | Qwen/Qwen3.5-9B | 9,7 | c202236235 | 16.384 | Chỉ nạp phần ngôn ngữ, tối đa 64 chuỗi đồng thời |
| Qwen3-8B | Qwen/Qwen3-8B | 8,2 | b968826d9c | 16.384 | Không |
| Seed-Coder-8B-Instruct | ByteDance-Seed/Seed-Coder-8B-Instruct | 8,2 | 1c5af72afa | 16.384 | Không |
| Gemma 2 9B-it | google/gemma-2-9b-it | 9,2 | 11c9b309ab | 3.072 | Ghép tin nhắn hệ thống vào tin nhắn người dùng, dùng 97% bộ nhớ GPU |
| Ministral 3 8B Instruct | mistralai/Ministral-3-8B-Instruct-2512-BF16 | 8,9 | f6fae97957 | 16.384 | Chỉ nạp phần ngôn ngữ |
| Granite 4.2 8B | ibm-granite/granite-4.2-8b | 8,8 | a704214412 | 16.384 | Dùng 95% bộ nhớ GPU |
| Nemotron Nano 9B v2 | nvidia/NVIDIA-Nemotron-Nano-9B-v2 | 8,9 | 6533e8de2c | 16.384 | Tắt suy nghĩ bằng thẻ `/no_think` ở cuối tin nhắn hệ thống, cho phép mã kiến trúc tùy biến |
| EXAONE 3.5 7.8B | LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct | 7,8 | 553ea250b9 | 16.384 | Cho phép mã kiến trúc tùy biến |
| Olmo 3 7B Instruct | allenai/Olmo-3-7B-Instruct | 7,3 | 6e5971d9eb | 16.384 | Không |
| Phi-4-mini-instruct | microsoft/Phi-4-mini-instruct | 3,8 | cfbefacb99 | 16.384 | Không |

*Revision là 10 ký tự đầu của mã phiên bản trên Hugging Face. Olmo 3 7B được dùng thay Llama 3.1 8B vì kho trọng số của Llama bị giới hạn truy cập.*

## PHỤ LỤC C. KẾT QUẢ CHI TIẾT TRÊN TẬP KIỂM TRA

Các lượt chạy ở Điều kiện A dùng prompt chưa có mô tả cột. Các lượt chạy theo đầu vào D ở mục C.2 bổ sung số liệu cho các mục 5.3.3 và 5.6.1. Hai nhóm kết quả được chấm theo cùng giới hạn thời gian ở mục 5.1.5.

### C.1. Kết quả ở Điều kiện A

Các số liệu ở mục C.1 chỉ được so sánh trong Điều kiện A để giữ nhất quán về prompt.

Cả hai mô hình có EX cao hơn khi câu hỏi và kiến thức ngoài dùng tiếng Anh gốc. Với zero-shot, chênh lệch giữa hai ngôn ngữ là 5,22 điểm phần trăm ở Qwen và 3,13 điểm ở Gemma. Với PHTT cơ bản, chênh lệch lần lượt là 5,74 và 2,87 điểm.

**Bảng C.1.** EX (%) với câu hỏi tiếng Việt và tiếng Anh (tập kiểm tra, Điều kiện A)

| Cấu hình | Qwen: tiếng Việt | Qwen: tiếng Anh | Gemma: tiếng Việt | Gemma: tiếng Anh |
|:---|:---:|:---:|:---:|:---:|
| Zero-shot | 47,59 | 52,80 | 51,43 | 54,56 |
| PHTT cơ bản | 51,63 | 57,37 | 56,65 | 59,52 |

Năm mức ở Bảng C.2 dùng câu hỏi tiếng Việt. L2 và L4 cùng điều kiện kích hoạt vòng sửa. L2 chỉ gửi lời nhắc tự xem lại, còn L4 dùng PHTT cơ bản. Khi thêm thông tin chạy thử ở L4, EX tăng 3,13 điểm phần trăm ở Qwen và 3,32 điểm ở Gemma so với L2. Chỉ ở L1, tức tự xem lại mọi câu, mô hình mới làm sai một số câu vốn đúng, gồm 34 câu ở Qwen và 24 câu ở Gemma.

**Bảng C.2.** EX (%) theo mức thông tin phản hồi (tập kiểm tra, Điều kiện A)

| Mức | Thông tin gửi cho mô hình | Qwen | Gemma |
|:---:|:---|:---:|:---:|
| L0 | Không có lượt sửa (zero-shot) | 47,59 | 51,43 |
| L1 | Lời nhắc tự xem lại cho mọi câu | 46,61 | 53,52 |
| L2 | Lời nhắc tự xem lại cho câu lỗi, rỗng hoặc toàn NULL | 48,50 | 53,32 |
| L3 | Chỉ báo câu có vấn đề, không nêu chi tiết | 49,15 | 54,69 |
| L4 | PHTT cơ bản | 51,63 | 56,65 |

### C.2. Chi tiết của phản hồi thực thi và lỗi im lặng

Bảng C.3 trình bày số câu sửa đúng và tổng số câu sai kích hoạt PHTT ở từng trạng thái. Hình 5.3 dùng các số liệu này để tính tỷ lệ sửa đúng.

**Bảng C.3.** Số câu sửa đúng trên số câu sai kích hoạt PHTT theo trạng thái ban đầu (tập kiểm tra, đầu vào D)

| Trạng thái ban đầu | Qwen | Gemma |
|:---|---:|---:|
| SQLite báo lỗi | 43/180 | 29/82 |
| Quá hạn | 0/1 | 0/7 |
| Kết quả rỗng | 24/128 | 42/126 |
| Kết quả toàn `NULL` | 9/35 | 15/29 |
| Có dữ liệu nhưng bị cảnh báo | 16/74 | 26/63 |
| **Tổng** | **92/418 (22,0%)** | **112/307 (36,5%)** |

*Trạng thái được ghi nhận trong vòng sửa với giới hạn 30 giây. Khi chấm điểm với giới hạn 300 giây, 6 trong 7 truy vấn ban đầu quá hạn của Gemma chạy xong.*

Hình C.1 theo dõi từng câu hỏi khi cả mô hình gốc lẫn mô hình sau SFT đều dùng PHTT. Hàng ghi nhóm kết quả ở mô hình gốc, cột ghi nhóm sau SFT. Ô nằm trên đường chéo là những câu không đổi nhóm. Màu đậm hơn tương ứng với nhiều câu hơn.

![Hình C.1. Số câu chuyển giữa các nhóm kết quả sau SFT trên tập kiểm tra](hinh/phu-luc-c-chuyen-nhom-sft.png)

*Hình C.1. Số câu chuyển giữa các nhóm kết quả sau SFT trên tập kiểm tra*

Trong các nhóm đổi trạng thái, nhóm đông nhất là lỗi im lặng ở mô hình gốc chuyển sang đúng ngay sau SFT, với 112 câu của Qwen và 68 câu của Gemma. Ở chiều ngược lại, 71 câu Qwen và 44 câu Gemma vốn đúng ngay trở thành lỗi im lặng. Các thay đổi theo hai chiều khiến tỷ lệ lỗi im lặng gần như giữ nguyên (mục 5.6.1).

Bảng C.4 phân loại các câu còn sai sau khi dùng PHTT trên mô hình gốc. Trong các lượt chạy này, mọi truy vấn sai không kích hoạt vòng sửa đều chạy được và trả về dữ liệu. Vì vậy, hai dòng đầu của cột “không kích hoạt” có giá trị 0.

**Bảng C.4.** Câu còn sai sau PHTT theo kết quả thực thi (tập kiểm tra, mô hình gốc)

| Kết quả so với đáp án | Qwen: không kích hoạt | Qwen: kích hoạt, sửa trượt | Gemma: không kích hoạt | Gemma: kích hoạt, sửa trượt |
|:---|:---:|:---:|:---:|:---:|
| Không chạy được | 0 | 26 | 0 | 10 |
| Rỗng | 0 | 75 | 0 | 39 |
| Sai số cột | 87 | 26 | 73 | 22 |
| Đúng số cột, sai số dòng | 120 | 47 | 126 | 38 |
| Cùng kích thước, sai giá trị | 199 | 152 | 196 | 86 |
| **Tổng** | **406** | **326** | **395** | **195** |

## PHỤ LỤC D. TÊN CÁC TẬP DỮ LIỆU VÀ CÁC CÂU BỊ LOẠI

Nhóm chia phần train của ViBIRD thành tập huấn luyện và tập kiểm định. Toàn bộ phần dev của ViBIRD được dùng làm tập kiểm tra của đề tài.

**Bảng D.1.** Tên các tập dữ liệu

| Tên trong báo cáo | Lấy từ ViBIRD | Số câu | Số cơ sở dữ liệu |
|:---|:---|:---:|:---:|
| Tập huấn luyện | train | 8.270 | 62 |
| Tập kiểm định | train | 551 | 7 |
| Tập kiểm tra | dev | 1.534 | 11 |

Nhóm loại 607 câu khỏi phần train trước khi chia tập. Khi chuẩn bị dữ liệu cho SFT, nhóm loại thêm 108 câu khỏi tập huấn luyện và giữ lại 8.162 mẫu. Tập kiểm tra giữ nguyên số câu. Bảng D.2 ghi lý do loại ở từng bước.

**Bảng D.2.** Các câu bị loại khỏi phần train của ViBIRD

| Bước | Lý do | Số câu |
|:---|:---|:---:|
| Làm sạch dữ liệu (mục 3.2) | Truy vấn chuẩn báo lỗi khi chạy | 350 |
|  | Truy vấn chuẩn chạy quá 30 giây hoặc thời gian chạy không ổn định | 129 |
|  | Giá trị lọc không khớp với dữ liệu | 103 |
|  | Truy vấn chuẩn đọc bảng rỗng | 25 |
|  | Tổng | 607 |
| Đóng gói SFT (mục 3.4) | Câu hỏi và truy vấn chuẩn không khớp | 66 |
|  | Giá trị lọc thiếu căn cứ trong câu hỏi hoặc kiến thức ngoài | 18 |
|  | Kiến thức ngoài không hợp lệ | 12 |
|  | Trùng hoặc xung đột đầu vào | 10 |
|  | Không xác nhận lại được kết quả khi chạy lại | 2 |
|  | Tổng | 108 |
