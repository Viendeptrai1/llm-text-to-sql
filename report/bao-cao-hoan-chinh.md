# LỜI CẢM ƠN

Để hoàn thành tiểu luận chuyên ngành với đề tài *"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"*, nhóm chúng em xin bày tỏ lòng biết ơn chân thành và sâu sắc đến tất cả quý thầy cô, bạn bè và gia đình đã luôn đồng hành, hỗ trợ trong suốt quá trình thực hiện.

Trước hết, nhóm xin gửi lời cảm ơn trân trọng nhất đến **TS. Phan Thị Huyền Trang**, giảng viên hướng dẫn trực tiếp của đề tài. Cô đã tận tình định hướng nghiên cứu, góp ý cho nhóm về phương pháp thực nghiệm, kiểm định thống kê và cách trình bày báo cáo.

Nhóm xin chân thành cảm ơn quý thầy cô **Bộ môn Trí tuệ Nhân tạo**, **Khoa Công nghệ Thông tin** và **Trường Đại học Công nghệ Kỹ thuật TP. Hồ Chí Minh** đã truyền đạt nền tảng kiến thức vững chắc về khoa học máy tính, học sâu và xử lý ngôn ngữ tự nhiên trong suốt quá trình học tập tại trường.

Nhóm cũng xin cảm ơn các tác giả của bộ dữ liệu BIRD, ViBIRD cùng cộng đồng nghiên cứu mã nguồn mở đã công bố dữ liệu, mô hình trọng số mở và các công cụ huấn luyện và suy luận mà đề tài sử dụng.

Cuối cùng, nhóm xin gửi lời cảm ơn đến gia đình và bạn bè đã luôn động viên, tạo điều kiện thuận lợi để nhóm hoàn thành tốt tiểu luận chuyên ngành này. Dù đã nỗ lực tối đa trong quá trình nghiên cứu và kiểm chứng, báo cáo khó tránh khỏi những thiếu sót nhất định. Nhóm rất mong nhận được những ý kiến đóng góp quý báu từ quý thầy cô trong hội đồng để hoàn thiện hơn trong các nghiên cứu tiếp theo.

*TP. Hồ Chí Minh, tháng 11 năm 2026*

**Nhóm sinh viên thực hiện**

Phan Quốc Viễn – Nghiêm Quang Huy

# TÓM TẮT

Text-to-SQL là bài toán chuyển câu hỏi bằng ngôn ngữ tự nhiên thành câu lệnh SQL để truy vấn cơ sở dữ liệu. Đề tài nghiên cứu bài toán này với câu hỏi tiếng Việt, trên bộ dữ liệu ViBIRD, dùng các mô hình ngôn ngữ lớn mã nguồn mở cỡ nhỏ (dưới khoảng 10 tỉ tham số) chạy được trên một GPU.

Câu SQL sai có hai loại. Loại thứ nhất có dấu hiệu khi chạy: báo lỗi, không trả về dòng nào, trả về NULL, hoặc ra kết quả bất thường. Loại thứ hai chạy bình thường và ra một kết quả trông hợp lý, nhưng không đúng điều người dùng hỏi. Báo cáo gọi đây là **lỗi im lặng**. Đề tài đánh giá hai cách cải thiện. Cách thứ nhất là phản hồi thực thi (PHTT): chạy thử câu SQL, nếu thấy dấu hiệu lỗi thì gửi lại cho mô hình thông báo lỗi và các gợi ý lấy từ cơ sở dữ liệu để mô hình sửa. Cách này chỉ sửa được loại thứ nhất. Cách thứ hai là tinh chỉnh mô hình bằng LoRA trên 8.162 câu hỏi tiếng Việt có đáp án, nhằm giúp mô hình hiểu câu hỏi tốt hơn ngay từ đầu, kể cả những câu dễ mắc lỗi im lặng.

Trên tập kiểm tra (1.534 câu), PHTT tăng độ chính xác thực thi (EX) của Qwen2.5-Coder-7B từ 46,28% lên 52,28% và của Gemma 4 E4B từ 54,24% lên 61,54%, không làm sai câu nào vốn đúng. Cho mô hình tự xem lại câu SQL mà không chạy thử thì không tăng được như vậy, nên điều quyết định là thông tin lấy từ việc chạy thử. Tinh chỉnh đưa EX lên 53,46% (Qwen) và 57,56% (Gemma), nhưng không chọn lọc như PHTT. Mô hình sau tinh chỉnh trả lời đúng thêm nhiều câu, đồng thời làm sai 109 câu (Qwen) và 75 câu (Gemma) vốn đúng. Dùng cả hai cách cho kết quả cao nhất: 58,02% và 63,89%.

Ở cả hai mô hình, trước và sau tinh chỉnh, khoảng 25–26% câu hỏi là lỗi im lặng. Tinh chỉnh sửa được một phần lỗi im lặng cũ nhưng cũng sinh ra lỗi im lặng mới, nên tỷ lệ này gần như không đổi. Vì vậy, dù sửa hoàn hảo mọi câu có dấu hiệu lỗi, EX cũng chỉ đạt tối đa khoảng 73–75%.

Cùng câu hỏi nhưng viết bằng tiếng Anh thì mô hình trả lời đúng hơn 2–7 điểm, chủ yếu vì câu hỏi tiếng Việt khó nối với tên cột và giá trị tiếng Anh. Đề tài cũng xây dựng ứng dụng minh họa ViSQL.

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

Trường học, bệnh viện và doanh nghiệp thường lưu trữ dữ liệu trong các cơ sở dữ liệu quan hệ. Để viết truy vấn SQL, người dùng cần biết thông tin mình cần nằm ở đâu và các bảng liên hệ với nhau như thế nào. Text-to-SQL cho phép người dùng đặt câu hỏi bằng ngôn ngữ tự nhiên và tự động chuyển câu hỏi đó thành truy vấn SQL.

Các mô hình ngôn ngữ lớn (LLM) đã góp phần cải thiện độ chính xác của Text-to-SQL trên các bộ dữ liệu đánh giá bằng tiếng Anh như BIRD (Li et al., 2023). Khi người dùng đặt câu hỏi bằng tiếng Việt, mô hình còn phải liên hệ cách diễn đạt trong câu hỏi với tên bảng, tên cột và giá trị lưu bằng tiếng Anh hoặc dưới dạng mã viết tắt. Bên cạnh đó, nhu cầu xử lý dữ liệu trong nội bộ và hạn chế chi phí khiến nhiều đơn vị quan tâm đến các mô hình mở cỡ nhỏ có thể chạy trên một GPU.

Một khó khăn khi sử dụng các mô hình này là phát hiện truy vấn sai. Một số lỗi có dấu hiệu khi thực thi, chẳng hạn hệ quản trị cơ sở dữ liệu báo lỗi hoặc truy vấn trả về kết quả bất thường. Trong những trường hợp khác, truy vấn vẫn chạy thành công và cho kết quả có vẻ hợp lý nhưng trả lời sai câu hỏi. Đề tài gọi những trường hợp này là *lỗi im lặng*.

Khi phát hiện dấu hiệu lỗi, hệ thống có thể gửi thông tin từ lần chạy thử cho mô hình để sửa truy vấn. Đó là cơ chế phản hồi thực thi. Với lỗi im lặng, hệ thống thiếu tín hiệu để yêu cầu mô hình sửa. Vì vậy, nhóm khảo sát thêm khả năng giảm loại lỗi này bằng cách tinh chỉnh mô hình trên các cặp câu hỏi tiếng Việt và truy vấn SQL tương ứng.

## 2. MỤC TIÊU VÀ CÂU HỎI NGHIÊN CỨU

Đề tài đánh giá hiệu quả của phản hồi thực thi và tinh chỉnh có giám sát bằng LoRA đối với các mô hình ngôn ngữ mở cỡ nhỏ trong bài toán Text-to-SQL tiếng Việt. LoRA là kỹ thuật tinh chỉnh giúp giảm số tham số cần cập nhật trong quá trình huấn luyện. Nhóm sử dụng ViBIRD, phiên bản tiếng Việt của BIRD, để trả lời bốn câu hỏi nghiên cứu.

- **RQ1.** Các mô hình gốc đạt độ chính xác thực thi bao nhiêu trên ViBIRD và kết quả chênh lệch thế nào so với các câu hỏi tiếng Anh tương ứng?
- **RQ2.** Phản hồi thực thi ảnh hưởng thế nào đến độ chính xác của mô hình và giúp sửa được những loại lỗi nào?
- **RQ3.** Sau khi tinh chỉnh bằng LoRA trên dữ liệu tiếng Việt, độ chính xác và tỷ lệ lỗi im lặng của mỗi mô hình thay đổi ra sao?
- **RQ4.** So với từng phương pháp riêng lẻ, việc kết hợp phản hồi thực thi và tinh chỉnh bằng LoRA ảnh hưởng thế nào đến độ chính xác và chi phí tính toán?

## 3. ĐỐI TƯỢNG VÀ PHẠM VI NGHIÊN CỨU

Nhóm khảo sát 12 mô hình ngôn ngữ mở có quy mô tối đa khoảng 10 tỉ tham số, phát hành từ năm 2024 đến năm 2026. Hai mô hình được chọn để đánh giá đầy đủ và tinh chỉnh là Qwen2.5-Coder-7B-Instruct (Qwen) và Gemma 4 E4B-it (Gemma).

Thực nghiệm tập trung vào truy vấn một lượt trên các cơ sở dữ liệu SQLite của ViBIRD. Nhóm sử dụng bản tiếng Anh gốc của BIRD để so sánh kết quả giữa hai ngôn ngữ. Mô hình thương mại đóng, học tăng cường và hội thoại nhiều lượt nằm ngoài phạm vi thực nghiệm.

## 4. PHƯƠNG PHÁP NGHIÊN CỨU

Đề tài kết hợp nghiên cứu lý thuyết và nghiên cứu thực nghiệm.

**Nghiên cứu lý thuyết.** Nhóm tổng hợp các công trình về Text-to-SQL sử dụng mô hình ngôn ngữ lớn, tập trung vào phản hồi thực thi và tinh chỉnh mô hình. Từ đó, nhóm lựa chọn phương pháp, thiết kế các phép so sánh đối chứng và xác định thước đo đánh giá.

**Nghiên cứu thực nghiệm.** Nhóm xử lý dữ liệu ViBIRD, lựa chọn mô hình và cấu hình trên tập kiểm định, sau đó đánh giá trên tập kiểm tra. Với mỗi mô hình được chọn, nhóm so sánh kết quả của mô hình gốc với kết quả khi áp dụng từng phương pháp riêng lẻ và khi kết hợp cả hai.

Thước đo chính là độ chính xác thực thi (EX), tức tỷ lệ câu hỏi mà truy vấn do mô hình sinh ra cho kết quả khớp với truy vấn chuẩn. Nhóm dùng thêm Soft F1 để đánh giá mức độ trùng khớp giữa hai kết quả, đối chiếu từng câu hỏi để phân tích lỗi và kiểm định thống kê các chênh lệch về EX. Chi phí được đánh giá qua thời gian huấn luyện, số lượt gọi mô hình và số token trung bình mỗi câu.

## 5. CÁC ĐÓNG GÓP CHÍNH

- Cung cấp kết quả so sánh 12 mô hình mở trên tập kiểm định ViBIRD và đo chênh lệch độ chính xác giữa đầu vào tiếng Việt và tiếng Anh trên Qwen và Gemma.
- Xây dựng cơ chế phản hồi thực thi giúp mô hình sửa truy vấn dựa trên thông báo lỗi và gợi ý từ cơ sở dữ liệu. Cơ chế này hoạt động mà không cần truy vấn chuẩn.
- Xác định phạm vi sửa lỗi của từng phương pháp. Phản hồi thực thi hỗ trợ sửa các truy vấn có dấu hiệu lỗi. Tinh chỉnh sửa được một số lỗi im lặng nhưng cũng tạo ra lỗi mới, khiến tỷ lệ lỗi im lặng trên tập kiểm tra gần như không đổi.
- So sánh hiệu quả và chi phí của hai phương pháp khi áp dụng riêng lẻ và khi kết hợp. Trên cả Qwen và Gemma, cấu hình kết hợp đạt EX cao nhất trong các cấu hình được đánh giá.
- Ghi nhận các trường hợp truy vấn chuẩn không thể thực thi và các dấu hiệu lỗi dịch trong ViBIRD.
- Xây dựng ứng dụng ViSQL để minh họa cách truy vấn dữ liệu bằng tiếng Việt và theo dõi quá trình mô hình sửa câu SQL.

---

# CHƯƠNG 1: TỔNG QUAN LÝ THUYẾT

## 1.1. GIỚI THIỆU

Trong bài toán Text-to-SQL, hệ thống nhận câu hỏi của người dùng cùng với lược đồ cơ sở dữ liệu, tức thông tin về các bảng, các cột và quan hệ giữa chúng. Một số câu hỏi còn đi kèm kiến thức ngoài để giải thích quy ước lưu trữ dữ liệu. Hệ thống cần sinh một truy vấn SQL sao cho kết quả thực thi trả lời đúng câu hỏi.

Trong ví dụ ở Bảng 1.1, thông tin về điểm thi và hình thức học của trường nằm ở hai bảng khác nhau.

**Bảng 1.1.** Một mẫu Text-to-SQL tiếng Việt trong ViBIRD (cơ sở dữ liệu california_schools)

| Thành phần | Nội dung |
|:---|:---|
| Câu hỏi | *Có bao nhiêu trường có điểm trung bình môn Toán lớn hơn 400 trong kỳ SAT và chỉ là trường học trực tuyến?* |
| Kiến thức ngoài | *Chỉ là trường học trực tuyến ám chỉ* `Virtual = 'F'` |
| Lược đồ rút gọn | `satscores(cds, AvgScrMath, ...), schools(CDSCode, School, Virtual, ...)` |
| SQL chuẩn | `SELECT COUNT(DISTINCT T2.School) FROM satscores AS T1 INNER JOIN schools AS T2 ON T1.cds = T2.CDSCode WHERE T2.Virtual = 'F' AND T1.AvgScrMath > 400` |

Để đếm số trường thỏa mãn yêu cầu, hệ thống cần giải quyết ba vấn đề.

- **Liên kết lược đồ (schema linking).** Hệ thống cần xác định “điểm trung bình môn Toán” tương ứng với cột `AvgScrMath` trong bảng `satscores`, còn hình thức học được lưu ở cột `Virtual` trong bảng `schools`.
- **Khớp giá trị (value grounding).** Theo quy ước trong phần kiến thức ngoài, điều kiện trường chỉ dạy trực tuyến được biểu diễn bằng `Virtual = 'F'`.
- **Xây dựng cấu trúc truy vấn.** Truy vấn nối hai bảng theo mã trường, lọc các trường chỉ dạy trực tuyến có điểm Toán trung bình trên 400 rồi đếm số tên trường khác nhau.

Để cải thiện khả năng sinh SQL của mô hình ngôn ngữ lớn, có thể bổ sung ví dụ vào lời nhắc, sử dụng kết quả chạy thử để sửa truy vấn hoặc tinh chỉnh mô hình trên các cặp câu hỏi và SQL chuẩn.

Nhóm lựa chọn phản hồi thực thi vì hệ thống có thể chạy thử truy vấn ngay trên cơ sở dữ liệu và chỉ yêu cầu mô hình sửa khi phát hiện dấu hiệu lỗi. Với lỗi im lặng, kết quả chạy thử không cung cấp tín hiệu để kích hoạt vòng sửa. Vì vậy, nhóm khảo sát thêm khả năng giảm loại lỗi này bằng cách tinh chỉnh mô hình trên dữ liệu tiếng Việt. Kỹ thuật LoRA giúp giảm số tham số cần cập nhật, phù hợp với điều kiện huấn luyện trên một GPU.

Điểm khác biệt của đề tài trong phạm vi các công trình đã khảo sát nằm ở cách đánh giá hai phương pháp trên ViBIRD. Trên cùng một tập câu hỏi tiếng Việt, nhóm đo đóng góp của từng thành phần phản hồi và đối chiếu các truy vấn mà mô hình sửa được trước và sau khi tinh chỉnh. Qua đó, nhóm xác định hai phương pháp có thể bổ sung cho nhau ở những loại lỗi nào.

## 1.2. CÁC NGHIÊN CỨU LIÊN QUAN

### 1.2.1. Các bộ dữ liệu Text-to-SQL

**Spider** (Yu et al., 2018) chia dữ liệu theo cơ sở dữ liệu để đánh giá khả năng sinh SQL trên những lược đồ chưa xuất hiện trong tập huấn luyện. **BIRD** (Li et al., 2023) đặt ra thêm khó khăn khi tên cột viết tắt hoặc giá trị lưu trữ chưa được chuẩn hóa. Nhiều câu hỏi trong BIRD đi kèm kiến thức ngoài để giải thích các quy ước này.

Hai bộ dữ liệu tiếng Việt trong Bảng 1.2 khác nhau ở cách xử lý lược đồ. Với **ViText2SQL** (Nguyen et al., 2020), nhóm tác giả dịch thủ công cả câu hỏi và tên bảng, tên cột của Spider sang tiếng Việt. Với **ViBIRD** (hoadm/vibird), nhóm tác giả dịch câu hỏi và kiến thức ngoài của BIRD sang tiếng Việt, đồng thời giữ nguyên lược đồ, giá trị và mô tả cột.

**Bảng 1.2.** So sánh các bộ dữ liệu Text-to-SQL liên quan

| Bộ dữ liệu | Ngôn ngữ câu hỏi | Ngôn ngữ lược đồ | Train / Dev | Số cơ sở dữ liệu | Kiến thức ngoài |
|:---|:---|:---|:---:|:---:|:---:|
| Spider | Anh | Anh | 8.659 / 1.034 | 200 | Không |
| ViText2SQL | Việt | Việt | 6.831 / 954 | 200 | Không |
| BIRD | Anh | Anh | 9.428 / 1.534 | 95 | Có |
| ViBIRD | Việt | Anh | 9.428 / 1.534 | 80 | Có |

*Trong 95 cơ sở dữ liệu của BIRD, 80 cơ sở dữ liệu được công bố thuộc phần train và dev. ViBIRD sử dụng 80 cơ sở dữ liệu này.*

Đề tài chọn ViBIRD để khảo sát khả năng liên kết câu hỏi tiếng Việt với lược đồ tiếng Anh. Việc dùng chung cơ sở dữ liệu với BIRD còn cho phép nhóm so sánh kết quả trên từng cặp đầu vào tiếng Việt và tiếng Anh tương ứng.

### 1.2.2. Các phương pháp Text-to-SQL

DIN-SQL (Pourreza & Rafiei, 2023) chia quá trình sinh SQL thành nhiều bước, trong đó có bước tự sửa. DAIL-SQL (Gao et al., 2024) khảo sát cách biểu diễn câu hỏi và lựa chọn ví dụ đưa vào lời nhắc (few-shot). Với tiếng Việt, Dinh và Tran (2026) đề xuất ViR², phương pháp chọn ví dụ qua hai giai đoạn trên ViBIRD. Nhóm sử dụng ViBIRD làm dữ liệu thực nghiệm và xây dựng cấu hình few-shot để so sánh hiệu quả của việc cung cấp ví dụ trước khi sinh SQL với việc cung cấp phản hồi sau khi chạy thử.

CodeS (Li et al., 2024) tiếp tục tiền huấn luyện mô hình mở trên dữ liệu SQL rồi tinh chỉnh có giám sát. Đề tài vận dụng bước tinh chỉnh có giám sát để mô hình học từ các cặp câu hỏi tiếng Việt và truy vấn SQL chuẩn. CodeS và CHESS (Talaei et al., 2024) còn tra cứu giá trị trong cơ sở dữ liệu để bổ sung vào lời nhắc trước khi sinh SQL. Nhóm điều chỉnh thời điểm tra cứu, chỉ tìm giá trị gợi ý khi truy vấn trả về kết quả rỗng, toàn NULL hoặc có dấu hiệu bất thường.

Các phương pháp khai thác kết quả thực thi khác nhau ở thời điểm và cách sử dụng thông tin. Wang et al. (2018) chạy thử từng phần của truy vấn trong quá trình sinh SQL để loại sớm các phương án có dấu hiệu lỗi. MBR-Exec (Shi et al., 2022) thực thi nhiều truy vấn rồi chọn theo mức độ đồng thuận giữa các kết quả. Trong huấn luyện, SQL-R1 (Ma et al., 2025) và Arctic-Text2SQL-R1 (Yao et al., 2025) dùng kết quả thực thi để tính phần thưởng cho học tăng cường.

Self-Debugging (Chen et al., 2024) sử dụng thông báo lỗi hoặc kết quả chạy để mô hình tự sửa câu SQL. Trong MAC-SQL (Wang et al., 2025), tác tử Refiner chạy thử truy vấn và yêu cầu sửa khi gặp lỗi. Từ hai công trình này, nhóm xây dựng vòng lặp phản hồi thực thi. Khi phát hiện dấu hiệu lỗi, hệ thống gửi cho mô hình thông tin từ lần chạy thử kèm gợi ý về lược đồ hoặc giá trị dữ liệu nếu có, sau đó chạy lại truy vấn đã sửa.

Huang et al. (2024) khảo sát khả năng tự sửa của mô hình khi thiếu tín hiệu kiểm chứng từ bên ngoài. Dựa trên nghiên cứu này, nhóm xây dựng cấu hình đối chứng cho phép mô hình tự xem lại truy vấn mà không nhận kết quả chạy thử. Nhóm so sánh độ chính xác của hai cấu hình để đánh giá mức đóng góp của thông tin thực thi khi mô hình có thêm lượt sửa truy vấn.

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

Trong các công trình đã khảo sát, ViR² tập trung vào cách chọn ví dụ cho câu hỏi tiếng Việt trên ViBIRD, còn các nghiên cứu về tự sửa truy vấn chủ yếu sử dụng dữ liệu tiếng Anh. Với câu hỏi tiếng Việt và lược đồ tiếng Anh, vẫn chưa rõ từng loại thông tin phản hồi giúp mô hình mở cỡ nhỏ sửa được những lỗi nào và hiệu quả ra sao so với khi mô hình tự xem lại truy vấn.

Một vấn đề khác là liệu phản hồi thực thi còn giúp ích sau khi mô hình đã được tinh chỉnh trên dữ liệu tiếng Việt hay không. Hai cấu hình có thể đạt độ chính xác tương đương nhưng trả lời sai những câu hỏi khác nhau. Vì vậy, cần xem xét cả những lỗi được khắc phục và những lỗi mới phát sinh, đặc biệt là các lỗi im lặng.

---

# CHƯƠNG 2: CƠ SỞ LÝ THUYẾT

## 2.1. MÔ HÌNH NGÔN NGỮ LỚN

### 2.1.1. Khái niệm mô hình ngôn ngữ lớn

Mô hình ngôn ngữ lớn (Large Language Model, LLM) là mô hình học sâu có nhiều tham số, được huấn luyện trên một lượng lớn văn bản. Trong quá trình tiền huấn luyện (*pre-training*), mô hình học các quy luật ngôn ngữ và mối quan hệ giữa các từ trong ngữ cảnh.

Nhiều mô hình ngôn ngữ lớn hiện nay dựa trên kiến trúc Transformer do Vaswani và cộng sự (2017) đề xuất. Cơ chế tự chú ý (*self-attention*) cho phép mô hình kết hợp thông tin từ các vị trí khác nhau trong chuỗi khi biểu diễn từng đơn vị văn bản.

Tinh chỉnh theo chỉ dẫn (*instruction tuning*) giúp mô hình học cách thực hiện các yêu cầu diễn đạt bằng ngôn ngữ tự nhiên. Trong quá trình này, mô hình được huấn luyện tiếp trên các ví dụ gồm chỉ dẫn và câu trả lời tương ứng (Wei et al., 2022).

### 2.1.2. Token và cơ chế sinh văn bản

Trước khi xử lý văn bản, bộ tách token (tokenizer) chia văn bản thành các đơn vị gọi là *token* và ánh xạ mỗi đơn vị sang một mã số. Một token có thể biểu diễn một từ, một phần của từ hoặc một ký hiệu. Cùng một tên cột có thể được tách thành số token khác nhau tùy theo bộ tách của từng mô hình.

Trong kiến trúc Transformer chỉ gồm bộ giải mã (*decoder-only*), mô hình sinh văn bản lần lượt từng token. Sau mỗi bước, token vừa chọn được thêm vào ngữ cảnh để dự đoán token tiếp theo. Gọi $x_t$ là token tại vị trí $t$, $x_{<t}$ là chuỗi token đứng trước vị trí đó và $\theta$ là các tham số của mô hình. Xác suất của chuỗi gồm $T$ token được phân tích thành tích các xác suất có điều kiện

$$
P_\theta(x_1,\ldots,x_T)=\prod_{t=1}^{T}P_\theta(x_t\mid x_{<t}).
$$

Trong Text-to-SQL, ngữ cảnh ban đầu là lời nhắc (prompt) chứa yêu cầu của người dùng và thông tin cần thiết để viết truy vấn. Khi mô hình sinh đến mệnh đề `WHERE`, ngữ cảnh còn bao gồm cả phần SQL đã sinh trước đó.

### 2.1.3. Phương pháp giải mã

Ở mỗi bước sinh, mô hình ước lượng phân phối xác suất của token tiếp theo trên bộ từ vựng $V$. Phương pháp giải mã quy định cách chọn token tiếp theo từ phân phối này. Với phương pháp lấy mẫu, xác suất của mỗi token ảnh hưởng đến khả năng token đó được chọn. Với giải mã tham lam (greedy decoding), mô hình chọn token có xác suất cao nhất ở từng bước

$$
\hat{x}_t=\operatorname*{arg\,max}_{v\in V}P_\theta(v\mid x_{<t}).
$$

Ví dụ, nếu `COUNT` có xác suất cao nhất sau `SELECT`, bộ giải mã tham lam sẽ chọn `COUNT` rồi tiếp tục sinh truy vấn dựa trên lựa chọn đó. Lựa chọn có xác suất cao nhất ở từng bước vẫn có thể dẫn đến một truy vấn sai nghĩa.

## 2.2. KỸ THUẬT PROMPT TRONG TEXT-TO-SQL

### 2.2.1. Các thành phần của prompt

Prompt cung cấp thông tin để mô hình diễn giải yêu cầu của người dùng và xác định cách biểu diễn yêu cầu đó bằng SQL. Mỗi thành phần của prompt có một vai trò riêng.

- **Chỉ dẫn và câu hỏi** xác định nhiệm vụ, thông tin cần truy vấn và định dạng đầu ra.
- **Lược đồ cơ sở dữ liệu** cho biết tên bảng, tên cột, kiểu dữ liệu và quan hệ giữa các bảng. Các câu lệnh `CREATE TABLE` trong ngôn ngữ định nghĩa dữ liệu (DDL) có thể biểu diễn cả khóa chính và khóa ngoại.
- **Mô tả cột** giải thích ý nghĩa, đơn vị hoặc cách mã hóa của từng trường dữ liệu. Ví dụ, tên cột `A2` khó diễn giải nếu thiếu mô tả cho biết cột này lưu tên quận.
- **Kiến thức ngoài** giải thích quy ước hoặc công thức liên quan đến một câu hỏi cụ thể. Trong Bảng 1.1, điều kiện trường chỉ dạy trực tuyến tương ứng với `Virtual = 'F'`.

### 2.2.2. Zero-shot và Few-shot Prompting

Với zero-shot, mô hình nhận yêu cầu cần giải quyết cùng thông tin về cơ sở dữ liệu. Với few-shot, prompt còn chứa một số câu hỏi mẫu kèm truy vấn SQL tương ứng. Chẳng hạn, một ví dụ về cách đếm số trường có thể minh họa cách sử dụng `COUNT(DISTINCT ...)`.

**Bảng 2.1.** So sánh hai cách xây dựng prompt

| Đặc điểm | Zero-shot | Few-shot |
|:---|:---|:---|
| Ví dụ câu hỏi và SQL | Không có | Có |
| Độ dài khi cùng đầu vào gốc | Ngắn hơn | Dài hơn |
| Lựa chọn ví dụ | Không cần | Cần |
| Cập nhật trọng số khi suy luận | Không | Không |

Hiệu quả của few-shot phụ thuộc vào mức độ phù hợp của ví dụ với câu hỏi cần giải quyết. Khi ví dụ thuộc một cơ sở dữ liệu khác, mô hình cần vận dụng cấu trúc truy vấn của ví dụ với tên bảng và tên cột của lược đồ đang xét.

## 2.3. PHẢN HỒI THỰC THI TRONG TEXT-TO-SQL

Phản hồi thực thi (*execution feedback*) là thông tin thu được khi chạy thử một truy vấn SQL trên cơ sở dữ liệu. Dựa vào thông báo lỗi hoặc kết quả trả về, mô hình có thể xem xét và sửa truy vấn đã sinh (Chen et al., 2024).

Chẳng hạn, với câu hỏi “Trường nào có nhiều học sinh nhất?”, nếu mô hình dùng tên cột không tồn tại, hệ quản trị cơ sở dữ liệu sẽ báo lỗi. Dựa vào thông báo này, mô hình có thể đối chiếu với lược đồ cơ sở dữ liệu để sửa tên cột.

Nếu mô hình xếp hạng các trường theo số giáo viên thay vì số học sinh, truy vấn vẫn có thể trả về tên một trường. Đây là một ví dụ về *lỗi im lặng*, tức là truy vấn cho kết quả sai nhưng hệ thống không phát hiện dấu hiệu nào để yêu cầu sửa.

## 2.4. TINH CHỈNH CÓ GIÁM SÁT MÔ HÌNH NGÔN NGỮ LỚN

### 2.4.1. Supervised Fine-Tuning (SFT)

Tinh chỉnh có giám sát (*Supervised Fine-Tuning*, SFT) là quá trình huấn luyện tiếp một mô hình trên các cặp đầu vào và đầu ra mẫu. Trong nghiên cứu về InstructGPT, Ouyang và cộng sự (2022) sử dụng SFT để huấn luyện mô hình sinh câu trả lời theo các ví dụ do con người biên soạn.

Trong Text-to-SQL, mỗi mẫu huấn luyện gồm một prompt chứa câu hỏi và thông tin về cơ sở dữ liệu, kèm theo truy vấn SQL chuẩn. Khi dự đoán từng token của truy vấn, mô hình nhận prompt và các token đứng trước trong đáp án chuẩn. Cách huấn luyện này gọi là *teacher forcing*.

Khi suy luận, mô hình dựa vào các token do chính nó sinh ra. Một lựa chọn sai ở đầu truy vấn vì thế có thể ảnh hưởng đến những bước tiếp theo.

### 2.4.2. Hàm mất mát Cross-Entropy

Ở mỗi bước dự đoán, mô hình gán một xác suất cho từng token trong bộ từ vựng $V$. Hàm mất mát cross-entropy đo mức độ sai lệch giữa phân phối xác suất dự đoán và phân phối đích tại bước đó.

Gọi $x_i$ là prompt của mẫu thứ $i$, $y_{i,t}$ là token chuẩn tại vị trí $t$ và $y_{i,<t}$ là các token chuẩn đứng trước vị trí này. Với mỗi token $v \in V$, xác suất dự đoán của mô hình có tham số $\theta$ là

$$
p_{i,t}(v)=P_\theta(v\mid x_i,y_{i,<t}).
$$

Trong truy vấn chuẩn, mỗi vị trí có một token đích. Phân phối đích $q_{i,t}$ nhận giá trị 1 tại token đó và 0 tại các token còn lại. Vì vậy, trong tổng tính cross-entropy, các số hạng ứng với token khác đều bằng 0. Mất mát tại vị trí $t$ do đó bằng giá trị âm của logarit xác suất gán cho token đích.

$$
\ell_{i,t}
=-\sum_{v\in V}q_{i,t}(v)\log p_{i,t}(v)
=-\log p_{i,t}(y_{i,t}).
$$

Mô hình gán xác suất càng thấp cho token chuẩn thì mất mát tại vị trí đó càng lớn. Chẳng hạn, nếu token cần dự đoán sau `SELECT` là `COUNT`, giá trị mất mát tại bước này phụ thuộc vào xác suất mà mô hình gán cho `COUNT`.

Khi chỉ tính mất mát trên phần trả lời, các token của prompt cung cấp ngữ cảnh cho dự đoán. Gọi $T_i$ là tập vị trí có nhãn trong phần trả lời của mẫu $i$, gồm các token của truy vấn chuẩn và token kết thúc lượt. Với một lô mẫu $\mathcal{B}$, hàm mất mát trung bình trên các token có nhãn là

$$
\mathcal{L}(\theta)
=-\frac{1}{\sum_{i\in\mathcal{B}} |T_i|}
\sum_{i\in\mathcal{B}}\sum_{t\in T_i}
\log P_\theta(y_{i,t}\mid x_i,y_{i,<t}).
$$

Mẫu số là tổng số token có nhãn trong cả lô. Cách lấy trung bình này cho mỗi token cùng một trọng số, nên truy vấn dài đóng góp nhiều số hạng hơn truy vấn ngắn. Bộ tối ưu sử dụng gradient của $\mathcal{L}$ để cập nhật các tham số được phép thay đổi.

### 2.4.3. Tinh chỉnh hiệu quả tham số bằng LoRA

Khi tinh chỉnh toàn bộ mô hình, việc lưu gradient và trạng thái của bộ tối ưu cho tất cả các tham số có thể chiếm nhiều bộ nhớ. Các phương pháp tinh chỉnh hiệu quả tham số (*Parameter-Efficient Fine-Tuning*, PEFT) giảm nhu cầu bộ nhớ bằng cách giới hạn số tham số cần cập nhật. LoRA (*Low-Rank Adaptation*) do Hu và cộng sự (2022) đề xuất là một trong những phương pháp này.

Xét một lớp tuyến tính có ma trận trọng số gốc $W_0 \in \mathbb{R}^{d\times k}$, với $k$ là số chiều đầu vào và $d$ là số chiều đầu ra. LoRA giữ cố định $W_0$ và học phần điều chỉnh thông qua hai ma trận $A \in \mathbb{R}^{r\times k}$ và $B \in \mathbb{R}^{d\times r}$. Ma trận trọng số sau khi điều chỉnh có dạng

$$
W=W_0+\frac{\alpha}{r}BA.
$$

Tích $BA$ có cùng kích thước với $W_0$ và có hạng tối đa là $r$. Khi $r$ nhỏ hơn nhiều so với $d$ và $k$, số tham số cần huấn luyện giảm từ $dk$ xuống $rk+dr=r(d+k)$. Hệ số $\alpha/r$ quy định mức đóng góp của phần điều chỉnh vào đầu ra.

Với đầu vào $x$, nhánh gốc tính $W_0x$, còn nhánh LoRA lần lượt biến đổi $x$ qua $A$ và $B$. Đầu ra của lớp là

$$
h=W_0x+\frac{\alpha}{r}B(Ax).
$$

Hình 2.1 minh họa trường hợp $k=d$. Khối màu xanh biểu diễn trọng số gốc $W_0$ (ký hiệu $W$ trong hình). Hai khối màu cam biểu diễn các ma trận $A$ và $B$. Khi khởi tạo $B$ bằng ma trận không, đầu ra ban đầu của lớp vẫn là $W_0x$.

<p align="center">
  <img src="hinh/hinh-2-1-lora.png" width="360" alt="Hình 2.1. Hai nhánh tính toán của một lớp tuyến tính sử dụng LoRA">
</p>

*Hình 2.1. Hai nhánh tính toán của một lớp tuyến tính sử dụng LoRA*

*Nguồn: [Hu và cộng sự (2022), Hình 1](https://arxiv.org/pdf/2106.09685#page=1).*

## 2.5. CÁC THƯỚC ĐO ĐÁNH GIÁ

### 2.5.1. Độ chính xác thực thi (EX)

Nhiều truy vấn SQL có thể biểu diễn cùng một yêu cầu bằng các cách viết khác nhau. Độ chính xác thực thi (Execution Accuracy, EX) đánh giá sự trùng khớp giữa kết quả của truy vấn dự đoán và truy vấn chuẩn khi chạy trên cùng cơ sở dữ liệu.

Theo cách chấm của BIRD (Li et al., 2023), $EX_i$ bằng 1 nếu cả hai truy vấn của câu hỏi thứ $i$ chạy thành công và trả về cùng tập dòng. Các trường hợp còn lại nhận điểm 0. Phép so sánh bỏ qua thứ tự dòng và các dòng trùng lặp nhưng giữ thứ tự cột.

Với $N$ câu hỏi, độ chính xác thực thi là tỷ lệ câu hỏi có kết quả dự đoán trùng với kết quả chuẩn.

$$
\mathrm{EX}=\frac{1}{N}\sum_{i=1}^{N}EX_i.
$$

Mẫu số bao gồm cả những câu hỏi thiếu dự đoán hoặc có truy vấn gặp lỗi hay quá thời gian cho phép. Vì phép so sánh dựa trên dữ liệu hiện có, hai truy vấn khác nghĩa vẫn có thể tình cờ trả về cùng kết quả.

### 2.5.2. Soft F1

Một truy vấn trả về đúng tên trường nhưng sai số học sinh vẫn nhận điểm EX bằng 0. Soft F1 cho phép đánh giá phần kết quả trùng khớp với đáp án.

Theo cách tính của BIRD Mini-Dev, các dòng trùng lặp trong mỗi kết quả được loại bỏ, chỉ giữ lại lần xuất hiện đầu tiên. Các dòng dự đoán và dòng chuẩn được ghép theo thứ tự xuất hiện. Trong từng cặp dòng, các giá trị được đối chiếu mà không xét thứ tự cột.

Gọi $TP$, $FP$ và $FN$ lần lượt là tổng số giá trị khớp, thừa và thiếu sau khi chuẩn hóa. Với mỗi cặp dòng, từng số đếm được chia cho số cột của dòng chuẩn trước khi cộng vào tổng tương ứng. Mỗi dòng dự đoán thừa làm tăng $FP$ thêm 1, còn mỗi dòng chuẩn bị bỏ sót làm tăng $FN$ thêm 1.

Độ chính xác (*precision*, $P$) phản ánh mức độ đúng của các giá trị dự đoán. Độ bao phủ (*recall*, $R$) phản ánh mức độ đầy đủ của kết quả so với đáp án. Soft F1 là trung bình điều hòa của hai đại lượng này.

$$
P=\frac{TP}{TP+FP},\qquad
R=\frac{TP}{TP+FN},\qquad
\mathrm{Soft\ F1}=\frac{2PR}{P+R}.
$$

Trong ví dụ trên, giả sử mỗi kết quả chỉ có một dòng gồm tên trường và số học sinh. Vì chỉ tên trường trùng khớp nên mỗi dòng có một giá trị khớp trong hai giá trị. Khi đó $TP=FP=FN=0{,}5$, nên $P$, $R$ và Soft F1 đều bằng $0{,}5$.

Nếu hai truy vấn chạy thành công và cùng trả về kết quả rỗng, Soft F1 bằng 1. Nếu một truy vấn gặp lỗi hoặc quá hạn, điểm bằng 0. Trong các trường hợp còn lại, phân số có mẫu số bằng 0 được quy ước bằng 0. Điểm Soft F1 trên toàn tập là trung bình cộng điểm của từng câu hỏi.

### 2.5.3. Tỷ lệ truy vấn thực thi thành công

Một truy vấn được xem là thực thi thành công khi hệ quản trị cơ sở dữ liệu hoàn tất việc chạy câu lệnh và trả về kết quả trong thời gian cho phép mà không phát sinh lỗi. Tiêu chí này chỉ xét khả năng thực thi của truy vấn. Việc kết quả có trả lời đúng câu hỏi hay không được đánh giá bằng cách đối chiếu với kết quả chuẩn.

Với câu hỏi thứ $i$, gọi $S_i$ là biến chỉ báo trạng thái thực thi của truy vấn dự đoán cuối cùng.

$$
S_i=
\begin{cases}
1 & \text{nếu truy vấn thực thi thành công},\\
0 & \text{nếu thiếu truy vấn, xảy ra lỗi hoặc quá thời gian}.
\end{cases}
$$

Chẳng hạn, nếu truy vấn tham chiếu đến một cột không tồn tại, hệ quản trị báo lỗi và $S_i=0$. Nếu truy vấn chạy xong nhưng không có dòng nào thỏa mãn điều kiện lọc, $S_i$ vẫn bằng 1. Quy tắc này cũng áp dụng khi kết quả chỉ chứa giá trị `NULL`.

Gọi $N$ là tổng số câu hỏi được đánh giá và $N_{\text{thành công}}$ là số câu hỏi có truy vấn thực thi thành công. Tỷ lệ thực thi thành công $S$ được tính bằng

$$
S=\frac{1}{N}\sum_{i=1}^{N}S_i
=\frac{N_{\text{thành công}}}{N}.
$$

Mỗi câu hỏi được tính một lần, kể cả khi mô hình đã sửa truy vấn nhiều lần hoặc không sinh được câu lệnh SQL. Khi biểu diễn theo phần trăm, tỷ lệ này bằng $S\times 100\%$.

Ví dụ, nếu người dùng hỏi trường có nhiều học sinh nhất nhưng truy vấn lại xếp hạng theo số giáo viên, truy vấn vẫn có thể chạy thành công. Nếu tên trường trả về khác đáp án chuẩn thì $S_i=1$ và $EX_i=0$. Trên cùng tập câu hỏi, hiệu $S-\mathrm{EX}$ cho biết tỷ lệ câu hỏi có truy vấn chạy thành công nhưng không đạt tiêu chí EX.

### 2.5.4. Chi phí tính toán

Thời gian huấn luyện và dung lượng bộ nhớ cần thiết phản ánh chi phí tinh chỉnh mô hình. Khi suy luận, có thể ước lượng khối lượng xử lý qua số lần gọi mô hình và số token trên mỗi câu hỏi.

Gọi $c_i$ là số lần gọi mô hình để xử lý câu hỏi thứ $i$, tính cả lần sinh truy vấn đầu tiên và các lần sửa. Gọi $u_{ij}$ là tổng số token đầu vào và đầu ra của lần gọi thứ $j$ cho câu hỏi đó. Trên $N$ câu hỏi, số lần gọi trung bình $\bar{c}$ và số token trung bình $\bar{u}$ được tính như sau.

$$
\bar{c}=\frac{1}{N}\sum_{i=1}^{N}c_i,\qquad
\bar{u}=\frac{1}{N}\sum_{i=1}^{N}\sum_{j=1}^{c_i}u_{ij}.
$$

Few-shot làm tăng số token đầu vào ngay từ lần gọi đầu tiên. Phản hồi thực thi có thể làm tăng số lần gọi khi truy vấn cần sửa. Vì các bộ tách token có thể chia cùng một văn bản theo những cách khác nhau, số token phù hợp nhất để so sánh các phương pháp trên cùng một mô hình.

## 2.6. PHƯƠNG PHÁP THỐNG KÊ

### 2.6.1. Khoảng tin cậy Wilson

Khoảng tin cậy Wilson (Wilson, 1927) biểu thị độ bất định khi ước lượng một tỷ lệ từ mẫu. Chẳng hạn, nếu có $k$ truy vấn đúng trong $n$ câu hỏi thì tỷ lệ quan sát được là $\hat{p}=k/n$.

Gọi $z$ là giá trị tới hạn của phân phối chuẩn tắc ứng với mức tin cậy đã chọn. Cận dưới và cận trên của khoảng Wilson được tính bằng

$$
\frac{\hat{p}+\frac{z^2}{2n}
\ \pm\ z\sqrt{\frac{\hat{p}(1-\hat{p})}{n}+\frac{z^2}{4n^2}}}
{1+\frac{z^2}{n}}.
$$

Dấu trừ cho cận dưới, dấu cộng cho cận trên. Cả hai cận đều nằm trong khoảng từ 0 đến 1. Với cùng tỷ lệ quan sát và mức tin cậy, số câu hỏi càng ít thì khoảng tin cậy càng rộng.

### 2.6.2. Kiểm định McNemar

Khi hai cấu hình A và B cùng trả lời một tập câu hỏi, mỗi câu hỏi cung cấp một cặp kết quả đúng hoặc sai. Kiểm định McNemar (McNemar, 1947) sử dụng các cặp có kết quả khác nhau để đánh giá chênh lệch giữa hai tỷ lệ trả lời đúng.

**Bảng 2.2.** Kết quả theo cặp của hai cấu hình A và B

| Kết quả | B đúng | B sai |
|:---|:---:|:---:|
| A đúng | a | c |
| A sai | b | d |

Nếu A là cấu hình ban đầu, $b$ là số câu chuyển từ sai sang đúng và $c$ là số câu chuyển từ đúng sang sai khi chuyển sang B. Hai nhóm còn lại có cùng kết quả ở cả hai cấu hình. Với $N=a+b+c+d$, chênh lệch $\mathrm{EX}_B-\mathrm{EX}_A$ bằng $(b-c)/N$.

Giả thuyết $H_0$ phát biểu rằng xác suất chuyển từ sai sang đúng bằng xác suất chuyển từ đúng sang sai. Khi cố định tổng số cặp bất đồng $m=b+c$, dưới giả thuyết $H_0$, số cặp chuyển từ sai sang đúng tuân theo phân phối nhị thức với $m$ phép thử và xác suất thành công $1/2$.

Kiểm định McNemar chính xác hai phía tính giá trị $p$ bằng cách cộng xác suất ở phía có ít cặp hơn rồi nhân đôi, với giới hạn trên là 1.

$$
p=\min\left(1,\ 2\sum_{j=0}^{\min(b,c)}
\binom{m}{j}\left(\frac{1}{2}\right)^m\right).
$$

Giá trị $p$ càng nhỏ thì mức chênh lệch quan sát được giữa $b$ và $c$ càng khó giải thích theo giả thuyết $H_0$. Độ lớn và chiều thay đổi của EX được thể hiện qua $(b-c)/N$. Hai cấu hình có thể đạt cùng EX khi $b=c$ dù trả lời đúng những câu hỏi khác nhau.

---

# CHƯƠNG 3: PHƯƠNG PHÁP NGHIÊN CỨU

## 3.1. TỔNG QUAN PHƯƠNG PHÁP

Với mỗi câu hỏi tiếng Việt, hệ thống sử dụng mô hình ngôn ngữ lớn để sinh truy vấn SQL dựa trên câu hỏi, lược đồ cơ sở dữ liệu và thông tin bổ sung. Đề tài khảo sát hai cách cải thiện độ chính xác của truy vấn. Trong giai đoạn huấn luyện, nhóm tinh chỉnh có giám sát (SFT) bằng LoRA để mô hình học từ các cặp câu hỏi và truy vấn chuẩn. Trong giai đoạn suy luận, hệ thống sử dụng phản hồi thực thi (PHTT) để mô hình sửa truy vấn khi phát hiện dấu hiệu bất thường.

Hình 3.1 minh họa cấu hình kết hợp SFT và PHTT. Hệ thống ghép chỉ dẫn, toàn bộ lược đồ cơ sở dữ liệu, các mô tả cột có sẵn, kiến thức ngoài và câu hỏi thành một prompt. Mô hình đã nạp bộ điều hợp LoRA sử dụng prompt này để sinh truy vấn SQL đầu tiên.

![Hình 3.1. Kiến trúc hệ thống với hai hướng cải thiện](hinh/hinh-3-1-kien-truc-he-thong.png)

*Hình 3.1. Kiến trúc hệ thống với hai hướng cải thiện*

Hệ thống chạy thử truy vấn trên SQLite. Khi phát hiện dấu hiệu cần sửa và còn lượt sửa, hệ thống gửi phản hồi cho chính mô hình đã sinh truy vấn. Các tham số của mô hình và bộ điều hợp LoRA được giữ cố định trong suốt quá trình này. Khi vòng phản hồi kết thúc, hệ thống chọn truy vấn cuối cùng theo quy tắc ở mục 3.4.3. Truy vấn chuẩn của câu hỏi đang xử lý chỉ được dùng ở bước đánh giá.

**Bảng 3.1.** Các giai đoạn của quy trình nghiên cứu

| Giai đoạn | Đầu vào | Đầu ra |
|:---|:---|:---|
| Chuẩn bị dữ liệu | ViBIRD và các cơ sở dữ liệu SQLite | Tập huấn luyện, tập kiểm định và tập kiểm tra |
| Tinh chỉnh mô hình | Mô hình gốc và các mẫu huấn luyện SFT | Bộ điều hợp LoRA |
| Sinh truy vấn | Câu hỏi, thông tin về cơ sở dữ liệu và kiến thức ngoài | Truy vấn SQL ban đầu |
| Phản hồi thực thi | Truy vấn dự đoán và kết quả chạy thử | Truy vấn được giữ lại hoặc sửa đổi |
| Đánh giá | Truy vấn cuối cùng, truy vấn chuẩn và nhật ký xử lý | Các thước đo, nhóm lỗi và chi phí tính toán |

## 3.2. DỮ LIỆU VÀ TIỀN XỬ LÝ DỮ LIỆU

### 3.2.1. Bộ dữ liệu ViBIRD

ViBIRD là phiên bản tiếng Việt của BIRD (Li et al., 2023). Câu hỏi và kiến thức ngoài được dịch sang tiếng Việt. Các cơ sở dữ liệu SQLite cùng tên bảng, tên cột, giá trị và mô tả cột được giữ như trong BIRD. Do đó, mô hình cần liên hệ các khái niệm trong câu hỏi tiếng Việt với cách biểu diễn tương ứng trong cơ sở dữ liệu.

ViBIRD công bố hai phần dữ liệu. Phần train gồm 9.428 câu hỏi trên 69 cơ sở dữ liệu. Phần dev gồm 1.534 câu hỏi trên 11 cơ sở dữ liệu. Do tập kiểm tra của BIRD không được công bố, nhóm sử dụng toàn bộ phần dev làm tập kiểm tra và chia phần train thành tập huấn luyện và tập kiểm định. Bảng D.1 đối chiếu tên các tập trong báo cáo với tên trong mã nguồn.

### 3.2.2. Làm sạch dữ liệu

Nhóm chạy lại các truy vấn chuẩn của phần train trên cơ sở dữ liệu tương ứng để xác định những mẫu có kết quả tham chiếu thiếu tin cậy. Trong số 607 mẫu bị loại, 350 truy vấn báo lỗi SQLite, 129 truy vấn quá hạn hoặc có thời gian thực thi không ổn định, 103 truy vấn dùng giá trị lọc không khớp với dữ liệu và 25 truy vấn đọc bảng rỗng. Riêng cơ sở dữ liệu retail_world có 330 truy vấn tham chiếu đến bảng hoặc cột không tồn tại.

Nhóm phát hiện vấn đề về giá trị lọc trong quá trình khảo sát phản hồi thực thi trên tập kiểm định (mục 4.2.2). Chẳng hạn, truy vấn chuẩn dùng giá trị 'Little Mermaid' trong khi dữ liệu lưu 'The Little Mermaid'. Bảng D.2 trình bày tiêu chí loại mẫu của từng nhóm. Sau bước làm sạch, phần train còn 8.821 câu hỏi.

Hình 3.2 cho thấy số mẫu còn lại sau mỗi bước, kể cả bước sàng lọc riêng cho SFT ở mục 3.2.4.

![Hình 3.2. Các bước sàng lọc và phân chia dữ liệu từ phần train của ViBIRD](hinh/hinh-3-3-sang-loc-du-lieu.png)

*Hình 3.2. Các bước sàng lọc và phân chia dữ liệu từ phần train của ViBIRD*

### 3.2.3. Phân chia và đặc điểm các tập dữ liệu

Nhóm chia dữ liệu theo cơ sở dữ liệu để các câu hỏi trong tập kiểm định thuộc những lược đồ chưa xuất hiện trong tập huấn luyện. Quy mô dự kiến của tập kiểm định là khoảng 500 câu, đủ để so sánh nhiều cấu hình trong phạm vi tài nguyên hiện có và dành phần lớn dữ liệu cho SFT.

Nhóm chỉ xét các cơ sở dữ liệu có tối đa 120 câu khi lập tập kiểm định. Trong 200 cách chia ngẫu nhiên, nhóm chọn cách chia có phân bố loại truy vấn SQL trên tập kiểm định gần nhất với phân bố của phần train sau khi làm sạch. Gọi $P(c)$ và $Q(c)$ là tỷ lệ truy vấn thuộc loại $c$ trong hai tập tương ứng. Khoảng cách biến phân toàn phần giữa hai phân bố là

$$
d_{\mathrm{TV}}(P,Q)=\frac{1}{2}\sum_c |P(c)-Q(c)|.
$$

Với cách chia được chọn (seed 123), khoảng cách này bằng 2,19%. Chênh lệch tỷ lệ của từng loại truy vấn không vượt quá 1,2 điểm phần trăm.

**Bảng 3.2.** Quy mô và vai trò của các tập dữ liệu

| Tập | Số câu hỏi | Số cơ sở dữ liệu | Vai trò |
|:---|---:|---:|:---|
| Huấn luyện | 8.270 | 62 | Chuẩn bị dữ liệu SFT và chọn ví dụ few-shot |
| Kiểm định | 551 | 7 | Lựa chọn mô hình, cấu hình phản hồi, cách chọn ví dụ few-shot, checkpoint và hệ số LoRA |
| Kiểm tra | 1.534 | 11 | Đánh giá và phân tích lỗi trên toàn bộ phần dev |

Ba tập có phân bố loại truy vấn tương đối gần nhau nhưng khác nhau về nguồn dịch (Hình 3.3). Mô hình mở dịch toàn bộ câu hỏi trong tập kiểm tra, trong khi 23% câu hỏi trong tập kiểm định do người dịch.

![Hình 3.3. Nguồn dịch, kiến thức ngoài và loại truy vấn SQL của ba tập dữ liệu](hinh/hinh-3-2-dac-diem-du-lieu.png)

*Hình 3.3. Nguồn dịch, kiến thức ngoài và loại truy vấn SQL của ba tập dữ liệu*

Trong tập huấn luyện, 545 câu hỏi thiếu kiến thức ngoài ngay từ bản tiếng Anh. Mô tả cột có sẵn cho 3.052 trong số 3.272 cột của các cơ sở dữ liệu huấn luyện và 652 trong số 798 cột của tập kiểm tra. Trên tập kiểm tra, 300 câu hỏi (19,6%) liên quan đến ít nhất một cột có tên khó diễn giải mà kiến thức ngoài không giải thích, chẳng hạn cột A2 lưu tên quận.

Chỉ tập kiểm tra có nhãn độ khó, gồm 925 câu dễ, 464 câu trung bình và 145 câu khó. Các quy tắc kiểm tra bản dịch phát hiện 20 câu có dấu hiệu bất thường như lẫn chữ Hán hoặc thiếu giá trị lọc. Ngoài ra, 7 truy vấn chuẩn trả về kết quả khác khi thay đổi thứ tự quét bảng. Nhóm giữ cả các trường hợp này trong tập kiểm tra.

### 3.2.4. Xây dựng dữ liệu huấn luyện SFT

Từ 8.270 câu hỏi của tập huấn luyện, nhóm loại thêm 108 mẫu trước khi tinh chỉnh. Trong đó, 66 mẫu có dấu hiệu không khớp giữa câu hỏi và truy vấn chuẩn, 18 mẫu có giá trị lọc thiếu căn cứ, 12 mẫu có kiến thức ngoài không hợp lệ, 10 mẫu trùng hoặc xung đột đầu vào và 2 mẫu không xác nhận được kết quả khi chạy lại (Bảng D.3). Tập dữ liệu SFT còn 8.162 mẫu. Nhóm sử dụng 551 mẫu kiểm định để theo dõi hàm mất mát trong quá trình huấn luyện.

Mỗi mẫu gồm ba tin nhắn. Tin nhắn hệ thống nêu nhiệm vụ, tin nhắn người dùng cung cấp thông tin về cơ sở dữ liệu và câu hỏi, còn tin nhắn của trợ lý chứa truy vấn SQL chuẩn. Nội dung đầu vào tuân theo mẫu prompt ở mục 3.3.1. Hai mô hình dùng cùng nội dung hội thoại, mỗi mô hình áp dụng mẫu định dạng riêng (*chat template*).

## 3.3. PHƯƠNG PHÁP SINH TRUY VẤN SQL

### 3.3.1. Xây dựng prompt

Ở cấu hình cơ sở (*zero-shot*), mô hình nhận yêu cầu sinh một truy vấn SQLite mà không có ví dụ mẫu. Nhóm dùng chung chỉ dẫn hệ thống bằng tiếng Anh cho các mô hình để quy định cách sử dụng tên bảng, tên cột, giá trị và định dạng đầu ra.

> You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. Table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.

Tin nhắn người dùng bắt đầu bằng lược đồ dưới dạng các câu lệnh CREATE TABLE lấy từ SQLite, bao gồm khóa chính, khóa ngoại và tên cột. Tiếp theo là mô tả cột, kiến thức ngoài và câu hỏi tiếng Việt. Khi thiếu kiến thức ngoài, prompt ghi “Không có thông tin.”

Ở giai đoạn sàng lọc ban đầu (Điều kiện A), prompt chưa có mô tả cột. Với đầu vào D, nhóm bổ sung toàn bộ mô tả có sẵn trong các tệp CSV của BIRD, gồm tên đầy đủ, ý nghĩa, định dạng và cách mã hóa giá trị. Việc đưa mô tả vào prompt không phụ thuộc vào các cột xuất hiện trong truy vấn chuẩn. Đầu vào D được dùng cho SFT và làm cơ sở xây dựng prompt trong các so sánh chính. Phụ lục A.1 và A.2 trình bày hai mẫu prompt.

### 3.3.2. Sinh và trích xuất truy vấn SQL

Mô hình sinh câu trả lời bằng phương pháp giải mã tham lam (mục 2.1.3). Với zero-shot, hệ thống gọi mô hình một lần cho mỗi câu hỏi. Nếu câu trả lời có nhiều khối mã, hệ thống lấy khối cuối cùng. Nếu không có khối mã, hệ thống tìm đoạn bắt đầu bằng WITH hoặc SELECT. Trong cả hai trường hợp, hệ thống chỉ giữ câu lệnh đầu tiên. Nếu không trích xuất được SQL, hệ thống ghi nhận dự đoán rỗng. Câu hỏi đó vẫn được tính khi đánh giá.

### 3.3.3. Thực thi truy vấn SQL

Hệ thống mở cơ sở dữ liệu SQLite ở chế độ chỉ đọc. Vòng phản hồi và bước đánh giá dùng chung hàm thực thi. Giới hạn thời gian phụ thuộc vào mục đích chạy truy vấn. Trong vòng phản hồi, mỗi lần chạy thử có giới hạn 30 giây.

Khi đánh giá trên tập kiểm định, giới hạn thực thi là 30 giây cho cả truy vấn dự đoán và truy vấn chuẩn. Khi chấm lại trên tập kiểm tra, hệ thống đọc toàn bộ kết quả, cho phép truy vấn dự đoán chạy tối đa 300 giây và để truy vấn chuẩn chạy đến khi hoàn tất. Cách xử lý này tránh việc một truy vấn chuẩn chạy lâu làm mất kết quả tham chiếu cho mọi mô hình. Mục 4.1 trình bày ảnh hưởng của việc thay đổi giới hạn thời gian đến kết quả đánh giá.

## 3.4. PHẢN HỒI THỰC THI TRONG TEXT-TO-SQL

PHTT sử dụng kết quả chạy thử để quyết định khi nào cần yêu cầu mô hình xem xét lại truy vấn (Chen et al., 2024). Khác với cách tra cứu giá trị trước khi sinh SQL của CodeS và CHESS (mục 1.2.2), hệ thống chỉ tìm thông tin bổ sung sau khi truy vấn đã bộc lộ dấu hiệu cần kiểm tra. Các quy tắc phân tích truy vấn và tra cứu cơ sở dữ liệu tạo thông điệp phản hồi mà không cần gọi thêm mô hình ngôn ngữ.

### 3.4.1. Phân loại kết quả thực thi

Hệ thống phân loại mỗi lần thử theo năm trạng thái trong Bảng 3.3. Ba trạng thái empty, null và ok đều tương ứng với truy vấn thực thi thành công theo định nghĩa ở mục 2.5.3. Trong vòng sửa, hệ thống phân biệt ba trạng thái này để xác định thông tin cần gửi cho mô hình.

**Bảng 3.3.** Phân loại kết quả của một lần thử

| Trạng thái | Điều kiện |
|:---|:---|
| error | SQLite báo lỗi (sai cú pháp, sai tên bảng hoặc cột, ...) hoặc không tách được SQL |
| timeout | Truy vấn vượt giới hạn thời gian |
| empty | Chạy thành công nhưng trả về 0 dòng |
| null | Chạy thành công, có ít nhất một dòng và mọi ô đều là NULL |
| ok | Chạy thành công và có ít nhất một giá trị khác NULL |

Cấu hình PHTT đầy đủ yêu cầu mô hình xem xét lại các trường hợp lỗi, quá hạn, kết quả rỗng hoặc toàn NULL. Với trạng thái ok, hệ thống kiểm tra thêm hai dấu hiệu. Dấu hiệu thứ nhất là kết quả chỉ gồm một giá trị bằng 0. Dấu hiệu thứ hai là điều kiện lọc sử dụng một chuỗi tiếng Việt không có trong cột tương ứng. Cả hai đều có thể xuất hiện khi mô hình dùng sai giá trị lọc.

Một truy vấn đúng vẫn có thể trả về 0 dòng hoặc giá trị 0. Vì vậy, khi nhận phản hồi về kết quả bất thường, mô hình có thể giữ nguyên truy vấn nếu xét thấy kết quả phù hợp với câu hỏi.

### 3.4.2. Xây dựng thông tin phản hồi

Thông điệp phản hồi mô tả kết quả vừa quan sát được, cung cấp thông tin liên quan đến truy vấn và yêu cầu mô hình kiểm tra lại câu SQL. Tùy theo trạng thái ở Bảng 3.3, hệ thống bổ sung những thông tin sau.

- **Gợi ý lược đồ.** Khi SQLite báo sai tên bảng, sai tên cột hoặc tên cột không rõ thuộc bảng nào, hệ thống tìm các tên gần giống và xác định bảng chứa cột cần tra cứu.
- **Chẩn đoán nguyên nhân.** Hệ thống phân tích cây cú pháp SQL bằng thư viện sqlglot và dùng các truy vấn thăm dò chỉ đọc. Chẳng hạn, khi kết quả rỗng, hệ thống kiểm tra từng điều kiện lọc và phép nối để xác định bước làm mất các dòng dữ liệu.
- **Gợi ý giá trị.** Với kết quả rỗng hoặc toàn NULL, hệ thống đối chiếu các hằng chuỗi trong điều kiện lọc với dữ liệu thực tế. Nếu giá trị không khớp, phản hồi có thể kèm các giá trị gần giống hoặc ví dụ về cách mã hóa trong cột.

Với kết quả thuộc trạng thái ok nhưng có dấu hiệu đáng ngờ, hệ thống gửi bằng chứng từ bước kiểm tra dấu hiệu đó. Phụ lục A.5 trình bày quy tắc tra cứu và các mã chẩn đoán.

**Bảng 3.4.** Thành phần và điều kiện kích hoạt của cấu hình PHTT đầy đủ

| Thành phần | Cách áp dụng |
|:---|:---|
| Phản hồi cơ bản | Báo lỗi, quá hạn, kết quả rỗng hoặc toàn NULL |
| Gợi ý lược đồ | Tra cứu khi SQLite báo lỗi về tên bảng hoặc cột |
| Gợi ý giá trị | Đối chiếu giá trị lọc khi kết quả rỗng hoặc toàn NULL |
| Kiểm tra kết quả đáng ngờ | Kiểm tra giá trị 0 và chuỗi tiếng Việt không có trong cột |
| Chẩn đoán nguyên nhân | Bổ sung bằng chứng khi xác định được nguyên nhân |
| Dòng dữ liệu trả về | Không gửi kèm các dòng kết quả của truy vấn |
| Giới hạn sửa | Tối đa hai lượt sau lần sinh đầu tiên |

### 3.4.3. Quy trình sửa truy vấn SQL

Hệ thống chạy thử truy vấn trên SQLite ở chế độ chỉ đọc. Nếu không trích xuất được SQL từ câu trả lời của mô hình, hệ thống ghi nhận lỗi và bỏ qua bước chạy thử.

Khi phát hiện một trong các dấu hiệu ở mục 3.4.1 và còn lượt sửa, hệ thống gửi phản hồi cho mô hình. Chỉ truy vấn chưa từng xuất hiện trong các lần thử trước mới được chạy lại. Nếu không có dấu hiệu cần sửa, đã hết lượt sửa hoặc mô hình trả lại truy vấn đã thử, hệ thống dừng vòng lặp và chọn truy vấn cuối cùng theo Thuật toán 3.1.

![Hình 3.4. PHTT: vòng lặp có kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (ô xám: bước gọi mô hình)](hinh/hinh-3-2-vong-lap-phan-hoi.png)

*Hình 3.4. PHTT: vòng lặp có kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (ô xám: bước gọi mô hình)*

**Thuật toán 3.1.** Sửa truy vấn dựa trên phản hồi thực thi

```text
Đầu vào: mô hình M, hội thoại H gồm prompt và câu trả lời ban đầu,
         truy vấn ban đầu s, cơ sở dữ liệu D, giới hạn sửa R
Đầu ra: truy vấn SQL cuối cùng

 1  T ← danh sách rỗng
 2  for r = 0, ..., R:
 3      kq ← thực thi s trên D và phân loại kết quả
 4      thêm (s, kq) vào T
 5      nếu không có dấu hiệu cần sửa hoặc r = R: dừng
 6      p ← tạo phản hồi từ s, kq và thông tin tra cứu trên D
 7      thêm p vào H, gọi M với H và lưu câu trả lời vào H
 8      s ← trích xuất SQL từ câu trả lời mới
 9      nếu s đã xuất hiện trong T: dừng
10  nếu s gặp lỗi hoặc quá hạn trong T:
11      nếu T có truy vấn thực thi thành công:
12          trả về truy vấn thực thi thành công gần nhất trong T
13  trả về s
```

Nếu mô hình lặp lại truy vấn vừa sinh hoặc quay lại một truy vấn trước đó, hệ thống dùng trạng thái đã lưu của truy vấn đó để chọn kết quả cuối cùng. Quy tắc ở các dòng 10 đến 12 giúp giữ lại một truy vấn đã chạy thành công nếu lần sửa sau gặp lỗi. Việc đánh giá truy vấn có trả lời đúng câu hỏi hay không diễn ra ở bước chấm điểm.

### 3.4.4. Ví dụ minh họa

Trong câu hỏi bird-dev-00012 của cơ sở dữ liệu california_schools, người dùng yêu cầu liệt kê mã các trường có tổng số học sinh vượt quá 500. Ví dụ được trích từ nhật ký của Qwen ở Điều kiện A (Phụ lục A.4). Truy vấn ban đầu dùng dấu gạch dưới để thay cho khoảng trắng và dấu ngoặc trong tên cột.

```sql
SELECT CDSCode FROM frpm
WHERE Enrollment_K_12 + Enrollment_Ages_5_17 > 500
```

SQLite báo lỗi vì không tìm thấy cột `Enrollment_K_12`. Hệ thống đối chiếu với lược đồ và gợi ý tên cột `Enrollment (K-12)` trong bảng `frpm`. Sau khi nhận phản hồi, mô hình sửa tên cả hai cột và đặt chúng trong dấu nháy ngược.

```sql
SELECT CDSCode FROM frpm
WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500
```

Truy vấn sau khi sửa thực thi thành công và trả về cùng tập dòng với truy vấn chuẩn. Thông tin dùng để sửa tên cột được lấy từ lược đồ. Truy vấn chuẩn chỉ dùng để xác nhận kết quả sau khi sửa.

## 3.5. TINH CHỈNH CÓ GIÁM SÁT BẰNG LoRA

### 3.5.1. Quy trình tinh chỉnh mô hình

Một truy vấn có thể cho kết quả sai mà không kích hoạt vòng phản hồi. Để khảo sát khả năng giảm những lỗi này ngay từ lần sinh đầu tiên, nhóm tinh chỉnh hai mô hình Qwen2.5-Coder-7B-Instruct và Gemma 4 E4B-it trên dữ liệu đã chuẩn bị ở mục 3.2.4. Cả hai đều là phiên bản đã được tinh chỉnh theo chỉ dẫn. Nhóm gọi hai mô hình sau khi huấn luyện thêm cho tác vụ Text-to-SQL tiếng Việt là Qwen-SFT và Gemma-SFT.

Mỗi mẫu cung cấp đầu vào D và truy vấn SQL chuẩn tương ứng. Nhóm không đưa lịch sử sửa truy vấn hoặc câu trả lời do mô hình tự sinh vào dữ liệu SFT. Cách xây dựng mẫu này cho phép đánh giá khả năng sinh truy vấn ban đầu của mô hình đã tinh chỉnh trước khi áp dụng phản hồi thực thi.

Nhóm gắn các ma trận LoRA vào những lớp tuyến tính được chọn và giữ cố định trọng số gốc (mục 2.4.3). Khi huấn luyện, mô hình dự đoán từng token của đáp án dựa trên prompt và phần truy vấn chuẩn đứng trước. Hàm mất mát chỉ tính trên các token SQL và token kết thúc lượt. Gradient của hàm mất mát được dùng để cập nhật các ma trận LoRA.

### 3.5.2. Cấu hình LoRA và phương pháp huấn luyện

Nhóm sử dụng PyTorch và PEFT để huấn luyện hai mô hình với các siêu tham số chung trong Bảng 3.5. Đối với Gemma, phạm vi tinh chỉnh chỉ gồm bộ giải mã văn bản. Trong mỗi lần tích lũy gradient, nhóm chia tổng mất mát cho tổng số token có nhãn của tất cả các mẫu trong lần tích lũy đó (mục 2.4.2).

QLoRA (Dettmers et al., 2023) giảm bộ nhớ cần thiết bằng cách lượng tử hóa trọng số gốc xuống 4 bit. Trong thực nghiệm này, GPU A100 80 GB đủ bộ nhớ để tinh chỉnh bằng LoRA với trọng số gốc ở định dạng bf16. Nhóm giữ cùng định dạng trọng số khi huấn luyện và khi nạp bộ điều hợp vào vLLM để suy luận.

**Bảng 3.5.** Cấu hình huấn luyện LoRA cho hai mô hình

| Thành phần | Cấu hình |
|:---|:---|
| Trọng số gốc | bf16, không lượng tử hóa |
| Adapter LoRA | r = 16, α = 32, dropout 0,05, gắn vào 7 phép chiếu tuyến tính của khối attention và MLP |
| Phạm vi ở Gemma | Chỉ các lớp của bộ giải mã văn bản (258 module, 34,9 triệu tham số), không gắn vào phần xử lý ảnh và âm thanh |
| Phạm vi ở Qwen | Toàn bộ 28 lớp (40,4 triệu tham số) |
| Token kết thúc | Token kết thúc lượt của từng mẫu hội thoại (Qwen: <\|im_end\|>, Gemma: <turn\|>) |
| Bộ tối ưu | AdamW, tốc độ học đỉnh 10<sup>−4</sup>, khởi động 3%, giảm theo cosine, weight decay 0,01, cắt chuẩn gradient tại 1,0 |
| Lô và số bước | Lô hiệu dụng 16 (1 × tích lũy 16), 2 epoch = 1.022 bước cập nhật |
| Hàm mất mát | NLL trên SQL và token kết thúc, chia cho tổng token có nhãn trong cửa sổ tích lũy |
| Phần cứng | 1 × NVIDIA A100 80 GB, lưu checkpoint mỗi 50 bước và cuối mỗi epoch |

Trước khi huấn luyện, nhóm kiểm tra nội dung prompt của từng mẫu với prompt dựng từ dữ liệu gốc và kiểm tra các vị trí có nhãn trên cả tập SFT lẫn tập kiểm định. Mẫu dài nhất có 13.435 token đối với Qwen và 14.590 token đối với Gemma. Độ dài ngữ cảnh 16.384 token cho phép giữ toàn bộ lược đồ và mô tả cột. Nhóm kiểm tra khả năng xử lý mẫu dài nhất trên GPU trước khi huấn luyện toàn bộ dữ liệu.

### 3.5.3. Lựa chọn checkpoint và hệ số LoRA

Nhóm theo dõi hàm mất mát trên tập kiểm định và dùng EX để chọn checkpoint. Khi tính mất mát, mô hình nhận các token chuẩn đứng trước vị trí cần dự đoán. Khi sinh truy vấn, mô hình dựa vào các token do chính nó sinh ra. Vì vậy, checkpoint có mất mát thấp nhất chưa chắc tạo ra nhiều truy vấn đúng nhất.

Quá trình lựa chọn gồm hai bước. Trước hết, nhóm so sánh EX của hai checkpoint cuối epoch thứ nhất và thứ hai với hệ số α = 32. Sau khi chọn checkpoint có EX cao hơn, nhóm giữ nguyên checkpoint đó và so sánh α = 32 với α = 16 trên cùng máy chủ. Với cùng hạng LoRA, việc giảm α từ 32 xuống 16 làm giảm một nửa hệ số nhân của nhánh LoRA. Nhóm cố định checkpoint và hệ số được chọn trước khi đánh giá mô hình SFT trên tập kiểm tra (mục 4.2.4).

## 3.6. KẾT HỢP TINH CHỈNH VÀ PHẢN HỒI THỰC THI

Nhóm nạp bộ điều hợp LoRA đã chọn vào mô hình gốc rồi dùng mô hình đã tinh chỉnh cho cả lần sinh đầu tiên và các lượt sửa. Trong quá trình suy luận, các tham số được giữ cố định. Điều kiện kích hoạt, nội dung phản hồi và quy tắc chọn truy vấn cuối cùng tuân theo mục 3.4.

**Bảng 3.6.** Bốn cấu hình chính trên mỗi mô hình

| Cấu hình | Tinh chỉnh trên dữ liệu tiếng Việt | Phản hồi thực thi |
|:---|:---:|:---:|
| Zero-shot | Không | Không |
| PHTT | Không | Có |
| SFT | Có | Không |
| SFT + PHTT | Có | Có |

Với mỗi mô hình, nhóm thực hiện một lượt đánh giá có phản hồi trên mô hình gốc và một lượt trên mô hình đã tinh chỉnh. Ở mỗi lượt, hệ thống lưu cả truy vấn đầu tiên lẫn truy vấn cuối cùng. Lần sinh đầu tiên của PHTT cung cấp kết quả zero-shot, còn lần sinh đầu tiên của SFT + PHTT cung cấp kết quả SFT. Nhờ đó, mỗi so sánh trước và sau phản hồi đều xuất phát từ cùng một truy vấn ban đầu.

## 3.7. CÁC PHƯƠNG PHÁP ĐỐI CHỨNG

### 3.7.1. Self-review

Khi áp dụng PHTT, mô hình có thêm cơ hội sửa truy vấn và nhận thông tin từ cơ sở dữ liệu. Để khảo sát khả năng tự sửa khi thiếu thông tin thực thi (Huang et al., 2024), nhóm yêu cầu mô hình tự xem lại truy vấn (*self-review*) với lời nhắc sau.

> Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.

Hệ thống yêu cầu mô hình xem lại mọi câu hỏi, tối đa hai lượt sửa. Trạng thái thực thi được lưu để phân tích nhưng không ảnh hưởng đến lời nhắc hoặc việc chọn truy vấn cuối cùng. Trong khi đó, PHTT chỉ yêu cầu sửa khi phát hiện dấu hiệu bất thường và có thể chọn lại một truy vấn đã thực thi thành công. Vì vậy, chênh lệch giữa hai phương pháp phản ánh cả nội dung phản hồi, điều kiện gọi lại và quy tắc chọn truy vấn. Phụ lục C trình bày thêm các đối chứng có cùng điều kiện kích hoạt ở Điều kiện A.

### 3.7.2. Few-shot prompting

Nhóm khảo sát việc cung cấp ví dụ trước khi sinh truy vấn theo hướng tiếp cận của Gao và cộng sự (2024). Các ví dụ thuộc tập huấn luyện và đến từ các cơ sở dữ liệu khác với câu hỏi đang đánh giá. Mỗi ví dụ gồm câu hỏi, kiến thức ngoài và truy vấn SQL chuẩn. Nhóm lược bỏ lược đồ của các ví dụ để giới hạn độ dài prompt.

Trên tập kiểm định, nhóm so sánh cách chọn ngẫu nhiên ba ví dụ với cách chọn ba hoặc năm câu hỏi gần nhất theo độ tương đồng TF-IDF. Cấu hình ba ví dụ ngẫu nhiên được dùng để đánh giá trên tập kiểm tra (mục 4.2.2). Khối ví dụ đặt sau lược đồ của câu hỏi đang xét để tận dụng bộ nhớ đệm tiền tố của vLLM. Khi kết hợp few-shot với PHTT, nhóm chỉ thêm ví dụ vào prompt ban đầu.

### 3.7.3. Phân tích đóng góp của từng thành phần

Nhóm lần lượt bổ sung từng thành phần của PHTT vào cấu hình trước đó. Với cách phân tích này (*ablation study*), chênh lệch EX giữa hai cấu hình liên tiếp cho biết mức thay đổi khi thêm một thành phần vào các thành phần đã có. Kết quả phụ thuộc vào thứ tự bổ sung và có thể thay đổi khi các thành phần được kết hợp theo cách khác.

**Bảng 3.7.** Các cấu hình phản hồi và đối chứng tự xem lại

| Cấu hình | Điều kiện gọi lại | Thông tin cung cấp ở lượt sửa |
|:---|:---|:---|
| Zero-shot | Không gọi lại | Không có |
| + Báo lỗi/rỗng | Lỗi, quá hạn, rỗng hoặc toàn NULL | Thông báo về trạng thái thực thi |
| + Gợi ý giá trị | Như trên | Thêm giá trị trong cột khi kết quả rỗng hoặc toàn NULL |
| + Gợi ý lược đồ | Như trên | Thêm thông tin về tên bảng và cột khi có lỗi liên quan |
| + Kết quả đáng ngờ | Bổ sung hai dấu hiệu ở mục 3.4.1 | Thêm bằng chứng về dấu hiệu đã phát hiện |
| PHTT đầy đủ | Như trên | Thêm chẩn đoán nguyên nhân nếu có |
| Tự xem lại | Mọi câu hỏi | Chỉ yêu cầu rà soát truy vấn |

Các cấu hình có bước sửa trong Bảng 3.7 đều cho phép tối đa hai lượt sửa. Trong giai đoạn khảo sát trên tập kiểm định, nhóm còn thay đổi số lượt sửa và điều kiện kích hoạt. Phụ lục A.6 mô tả cách sử dụng nhật ký để đánh giá các giới hạn khác nhau.

## 3.8. PHƯƠNG PHÁP ĐÁNH GIÁ

### 3.8.1. Thiết kế so sánh

Nhóm đánh giá 12 mô hình mở ở chế độ zero-shot trên tập kiểm định, sau đó chọn hai mô hình để khảo sát PHTT và SFT. Với từng mô hình, các cấu hình trong một phép so sánh được đánh giá trên cùng tập câu hỏi và trong cùng điều kiện suy luận. Bảng 4.1 trình bày các thiết lập tương ứng với Điều kiện A và đầu vào D.

**Bảng 3.8.** Phép so sánh và tiêu chí đánh giá theo câu hỏi nghiên cứu

| Câu hỏi | Phép so sánh | Tiêu chí phân tích |
|:---:|:---|:---|
| RQ1 | Các mô hình gốc và các cặp câu hỏi tiếng Việt, tiếng Anh | EX, tỷ lệ thực thi thành công và chênh lệch EX theo ngôn ngữ |
| RQ2 | PHTT với zero-shot, các cấu hình thành phần và đối chứng | EX, Soft F1, số câu sửa đúng và số câu bị sửa sai |
| RQ3 | SFT với mô hình gốc ở lần sinh đầu tiên | EX, Soft F1 và sự thay đổi của từng nhóm lỗi |
| RQ4 | SFT + PHTT với từng phương pháp riêng lẻ | EX, thời gian huấn luyện, số lượt gọi và số token |

Để so sánh theo ngôn ngữ, nhóm ghép mỗi câu hỏi tiếng Việt với câu hỏi gốc trong BIRD. Cả câu hỏi và kiến thức ngoài cùng thay đổi ngôn ngữ, còn cơ sở dữ liệu và truy vấn chuẩn được giữ nguyên. Với hai mô hình gốc, nhóm so sánh lần sinh đầu tiên và kết quả sau PHTT cơ bản. Cấu hình cơ bản gồm phản hồi lỗi, quá hạn, rỗng hoặc toàn NULL cùng gợi ý giá trị và lược đồ.

Trong giai đoạn khảo sát, nhóm đã đánh giá Điều kiện A trên tập kiểm tra trước khi sử dụng đầu vào D (Phụ lục C). Phân tích lỗi ở giai đoạn này gợi ý hai dấu hiệu cần kiểm tra thêm ở mục 3.4.1 (xem mục 4.4.4). Nhóm đánh giá các dấu hiệu và chọn cấu hình phản hồi trên tập kiểm định. Do một số ý tưởng thiết kế xuất phát từ việc phân tích tập kiểm tra, cần tính đến giới hạn này khi diễn giải khả năng khái quát của PHTT.

### 3.8.2. Đánh giá và phân tích lỗi

Với từng câu hỏi, nhóm lưu truy vấn ban đầu, các lần sửa, trạng thái thực thi và truy vấn cuối cùng. Các thước đo ở mục 2.5 được tính trên toàn bộ tập câu hỏi, kể cả những câu không trích xuất được SQL. Nhóm sử dụng khoảng tin cậy Wilson 95% cho EX và kiểm định McNemar chính xác hai phía để so sánh các kết quả đúng, sai theo cặp ở mức ý nghĩa 0,05 (mục 2.6).

Khi phân tích lần sinh đầu tiên, nhóm đối chiếu kết quả chấm EX với quyết định kích hoạt của PHTT đầy đủ. Mỗi câu hỏi thuộc một trong ba nhóm.

- **Đúng ngay lần đầu.** Kết quả truy vấn khớp với kết quả chuẩn, kể cả khi hệ thống yêu cầu kiểm tra lại.
- **Sai có dấu hiệu.** Truy vấn không đạt EX và thỏa mãn ít nhất một điều kiện kích hoạt phản hồi.
- **Lỗi im lặng.** Truy vấn không đạt EX nhưng không có dấu hiệu kích hoạt phản hồi.

Tỷ lệ lỗi im lặng bằng số câu thuộc nhóm thứ ba chia cho tổng số câu hỏi. Với điều kiện kích hoạt cố định, nếu mọi câu sai có dấu hiệu đều được sửa đúng và các câu đúng vẫn được giữ đúng, EX tối đa bằng 1 trừ tỷ lệ lỗi im lặng. Tỷ lệ sửa đúng trong nhóm sai có dấu hiệu được tính bằng số câu sửa đúng chia cho số câu sai đã kích hoạt phản hồi. Để đánh giá PHTT, nhóm so sánh dự đoán ban đầu và dự đoán cuối cùng của cùng một lượt chạy. Câu chuyển từ sai sang đúng được tính là sửa đúng, còn câu chuyển từ đúng sang sai được tính là sửa sai. Để đánh giá SFT, nhóm đối chiếu lần sinh đầu tiên của mô hình gốc với lần sinh đầu tiên của mô hình đã tinh chỉnh trên từng câu hỏi. Cách đối chiếu này phân biệt những lỗi đã được khắc phục với những lỗi mới phát sinh.

### 3.8.3. Đánh giá chi phí tính toán

Nhóm ghi nhận thời gian huấn luyện và bộ nhớ GPU sử dụng ở mức cao nhất cho từng mô hình. Khi suy luận, hệ thống lưu số token đầu vào và đầu ra của từng lần gọi mô hình. Các lượt sửa vẫn được tính vào chi phí kể cả khi mô hình trả lại truy vấn đã thử. Nhóm tính số lượt gọi và tổng số token trung bình trên mỗi câu hỏi theo mục 2.5.4, sau đó so sánh các cấu hình của cùng một mô hình.

---

# CHƯƠNG 4: THỰC NGHIỆM VÀ ĐÁNH GIÁ

Trên tập kiểm tra, PHTT tăng EX của cả hai mô hình mà không làm sai câu nào. SFT tăng nhiều hơn ở Qwen nhưng làm sai cả những câu vốn đúng. Dùng cả hai cho kết quả cao nhất: 58,02% ở Qwen và 63,89% ở Gemma.

## 4.1. THIẾT LẬP THỰC NGHIỆM

Thực nghiệm dùng hai thiết lập (Bảng 4.1). Điều kiện A, với prompt chưa có mô tả cột, được dùng để sàng lọc trên tập kiểm định và khảo sát ban đầu trên tập kiểm tra (Phụ lục C). Mọi kết quả còn lại, kể cả của mô hình SFT, dùng đầu vào D (mục 3.3.1) trên cùng một hạ tầng vLLM. Báo cáo chỉ so sánh trong cùng một thiết lập.

**Bảng 4.1.** Các thiết lập đo

| Thành phần | Điều kiện A (sàng lọc) | Đầu vào D (kết quả chính) |
|:---|:---|:---|
| Dùng cho | Chọn mô hình, thiết kế phản hồi ban đầu, few-shot trên tập kiểm định | Chọn thành phần cuối của PHTT, checkpoint và α trên tập kiểm định. Mọi kết quả của mô hình gốc và mô hình SFT trên tập kiểm tra |
| Phục vụ mô hình | vLLM 0.34.0, bf16, NVIDIA L4 | vLLM 0.34.0, bf16, NVIDIA L40S. Adapter LoRA nạp cạnh mô hình gốc |
| Mô tả cột trong prompt | Không | Có, toàn bộ |
| Giới hạn chạy SQL | 30 giây | 30 giây trong vòng sửa. Khi chấm trên tập kiểm tra, SQL của mô hình được 300 giây, SQL chuẩn không giới hạn |

Nhóm sử dụng vLLM (Kwon et al., 2023) để phục vụ các yêu cầu suy luận trên một GPU. PagedAttention quản lý bộ nhớ đệm khóa và giá trị theo trang. Cơ chế lưu đệm tiền tố (prefix caching) cho phép tái sử dụng phần tính toán chung khi nhiều câu hỏi có cùng phần đầu của prompt. Trên tập kiểm tra, việc bổ sung mô tả cột làm độ dài trung bình của prompt tăng từ khoảng 960 lên 1.920 token.

Mọi lượt chạy dùng giải mã tham lam, tối đa 1.024 token sinh, tắt chế độ suy nghĩ và ghim phiên bản trọng số. Không prompt nào bị cắt. vLLM gom batch động nên hai lần chạy độc lập có thể lệch 0,3–0,4 điểm EX, vì vậy số câu sửa đúng và làm sai luôn được tính so với lần thử đầu của chính lượt chạy đó.

Kết quả trên tập kiểm định được chấm như lúc chạy, với giới hạn 30 giây cho cả hai câu SQL. Kết quả trên tập kiểm tra được chấm lại theo mục 3.3.3. Việc này chỉ đổi kết quả của hai câu: bird-dev-00702 (SQL chuẩn chạy 456 giây, EX tăng 0,07 điểm ở những lượt trả lời đúng câu này) và một câu ở lượt few-shot của Gemma, có SQL của mô hình từng bị tính quá hạn nay chạy xong trong 13 giây.

## 4.2. CÁC LỰA CHỌN TRÊN TẬP KIỂM ĐỊNH

### 4.2.1. Chọn mô hình

Nhóm đánh giá zero-shot 12 mô hình mở cỡ tối đa khoảng 10 tỉ tham số, phát hành 2024–2026, trên 551 câu của tập kiểm định ở Điều kiện A (Bảng 4.2, Hình 4.1). Llama 3.1 8B được thay bằng Olmo 3 7B vì kho trọng số bị giới hạn truy cập. Cấu hình phục vụ từng mô hình nằm ở Phụ lục B.

**Bảng 4.2.** EX zero-shot của 12 mô hình ứng viên trên tập kiểm định

| # | Mô hình | Hãng | Năm | Tham số | EX (%) | SQL chạy được (%) |
|:---:|:---|:---|:---|:---:|---:|---:|
| **1** | **Qwen2.5-Coder-7B-Instruct** | **Alibaba** | **2024** | **7,6B** | **58,80** | **92,2** |
| **2** | **Gemma 4 E4B-it** | **Google** | **2026** | **8,0B (4,5B hiệu dụng)** | **54,08** | **96,2** |
| 3 | Qwen3.5-9B | Alibaba | 2026 | 9,7B | 52,81 | 93,3 |
| 4 | Qwen3-8B | Alibaba | 2025 | 8,2B | 45,01 | 89,7 |
| 5 | Seed-Coder-8B-Instruct | ByteDance | 2025 | 8,2B | 41,20 | 90,6 |
| 6 | Gemma 2 9B-it | Google | 2024 | 9,2B | 39,56 | 77,7 |
| 7 | Ministral 3 8B Instruct | Mistral AI | 2025 | 8,9B | 38,11 | 83,8 |
| 8 | Granite 4.2 8B | IBM | 2026 | 8,8B | 37,39 | 89,7 |
| 8 | Nemotron Nano 9B v2 | NVIDIA | 2025 | 8,9B | 37,39 | 80,0 |
| 10 | EXAONE 3.5 7.8B | LG AI Research | 2024 | 7,8B | 31,22 | 77,0 |
| 11 | Olmo 3 7B Instruct | AI2 | 2025 | 7,3B | 24,14 | 67,0 |
| 12 | Phi-4-mini-instruct | Microsoft | 2025 | 3,8B | 22,87 | 70,2 |

*Ghi chú: lúc chạy, tập kiểm định có 560 câu. EX được tính lại trên 551 câu sau khi loại 9 câu SQL chuẩn lọc sai dạng giá trị (thứ hạng ba mô hình đầu không đổi).*

![Hình 4.1. EX zero-shot của 12 mô hình trên tập kiểm định](hinh/hinh-4-1-chon-mo-hinh-tune.png)

*Hình 4.1. EX zero-shot của 12 mô hình trên tập kiểm định*

Ba mô hình đầu bỏ xa phần còn lại khoảng 8 điểm. Theo kiểm định McNemar, Qwen2.5-Coder-7B hơn Gemma 4 E4B (72 câu chỉ Qwen đúng so với 46 câu chỉ Gemma đúng, p = 0,021) và hơn Qwen3.5-9B (p = 0,003), còn Gemma và Qwen3.5-9B không khác biệt có ý nghĩa (p = 0,53). Qwen3-8B ra sau Qwen2.5-Coder-7B nhưng thấp hơn 13,8 điểm. Nhóm chọn Qwen2.5-Coder-7B làm mô hình chính và Gemma 4 E4B làm mô hình thứ hai, khác hãng và khác thế hệ, để kiểm tra phản hồi thực thi có hiệu quả trên nhiều họ mô hình hay không.

### 4.2.2. Điều kiện kích hoạt, gợi ý và số vòng (Điều kiện A)

Từ nhật ký của cấu hình rộng nhất, nhóm tính lại kết quả cho các điều kiện kích hoạt hẹp hơn và số lượt sửa ít hơn khi phần hội thoại trước lúc dừng giống nhau (Bảng 4.3, Hình 4.2 và Phụ lục A.6).

**Bảng 4.3.** EX (%) trên tập kiểm định theo điều kiện kích hoạt và gợi ý giá trị (tối đa 2 vòng)

| Cấu hình | Qwen2.5-Coder-7B | Gemma 4 E4B | Lần gọi / câu |
|:---|:---:|:---:|:---:|
| Lần thử đầu (không phản hồi) | 58,44 | 53,90 | 1,00 |
| Kích hoạt khi lỗi (error) | 60,44 (11/0) | 55,54 (9/0) | 1,05–1,10 |
| Thêm rỗng/NULL (empty), không gợi ý | 60,62 (11/0) | 56,99 (16/0) | 1,18–1,21 |
| **empty + gợi ý giá trị** | **60,98 (15/1)** | **57,89 (22/0)** | **1,19–1,20** |
| Mọi câu (always) + gợi ý giá trị | 59,17 (18/14) | 57,53 (31/11) | 2,15–2,43 |

*Trong ngoặc: số câu sửa đúng / số câu làm sai so với lần thử đầu của cùng lượt chạy.*

![Hình 4.2. EX trên tập kiểm định theo cấu hình phản hồi (trái) và theo số vòng sửa tối đa (phải)](hinh/hinh-4-2-thiet-ke-phan-hoi-tune.png)

*Hình 4.2. EX trên tập kiểm định theo cấu hình phản hồi (trái) và theo số vòng sửa tối đa (phải)*

- Kích hoạt khi lỗi tăng 1,6–2,0 điểm và không làm sai câu nào.
- Mở rộng sang kết quả rỗng hoặc toàn NULL kèm gợi ý giá trị cho EX cao nhất ở cả hai mô hình (p < 0,001 so với lần thử đầu), với khoảng 1,2 lần gọi mỗi câu.
- Phản hồi cả câu đã chạy ra dữ liệu (always) tốn hơn gấp đôi lượt gọi và làm sai 11–14 câu vốn đúng, nên kém mức empty.

Về số vòng, vòng sửa thứ nhất mang lại phần lớn mức tăng (+2,18 điểm ở Qwen, +3,27 điểm ở Gemma), vòng thứ hai thêm 0,36–0,72 điểm, còn vòng thứ ba và thứ tư thêm không quá 0,18 điểm. Cấu hình chốt dùng tối đa 2 vòng.

Sau bước này, lỗi còn nhiều nhất ở Qwen là sai tên cột (28 câu). Nhóm bổ sung gợi ý lược đồ và chạy song song hai phiên bản trong cùng một phiên máy. Trên Qwen, gợi ý lược đồ nâng EX từ 60,80% lên 62,43% (9 câu sửa thêm, không câu nào bị làm sai, p = 0,004). Trên Gemma, vốn ít viết sai tên cột, kết quả gần như không đổi (57,89% và 57,71%, p = 1,00). Mốc 60,80% của Qwen thấp hơn 60,98% ở Bảng 4.3 vì đây là lượt chạy lại trong phiên mới (mục 4.1). Cấu hình chốt ở giai đoạn này, gọi là **PHTT cơ bản**, gồm kích hoạt empty, gợi ý giá trị, gợi ý lược đồ và tối đa 2 vòng (cột cuối của Hình 4.2).

Bước này cũng làm lộ ra lỗi trong dữ liệu. Trên tập kiểm định cũ (560 câu), có 18 trường hợp gợi ý giá trị bị tính là làm sai. Xem lại thì 17 trường hợp thuộc 9 câu có SQL chuẩn bị sai: SQL chuẩn lọc theo một giá trị viết khác với dữ liệu nên trả về rỗng. Mô hình nhờ gợi ý đã viết đúng giá trị và ra dữ liệu thật, nhưng vì đáp án chuẩn là rỗng nên EX tính câu đó là sai. Phát hiện này dẫn tới bước kiểm tra SQL chuẩn ở mục 3.2.2.

Cũng trên tập kiểm định, nhóm thử ba cấu hình few-shot. Không cấu hình nào vượt zero-shot, và chọn ví dụ gần nhất theo TF-IDF còn làm Qwen giảm 4,35–4,72 điểm (p < 0,05). Cấu hình ba ví dụ ngẫu nhiên (random-k3) được giữ làm đại diện few-shot khi chạy trên tập kiểm tra.

### 4.2.3. Kết quả đáng ngờ và chẩn đoán nguyên nhân (đầu vào D)

PHTT cơ bản không động tới câu chạy ra dữ liệu, mà đây là nhóm sai lớn nhất. Trước khi gọi mô hình, nhóm đo trên các lần thử đầu đã có của tập kiểm định xem mỗi dấu hiệu đáng ngờ gắn cờ bao nhiêu câu sai và bao nhiêu câu đúng (Bảng 4.4). Phép đo này chỉ chạy lại SQL trên cơ sở dữ liệu, không cần mô hình.

**Bảng 4.4.** Số câu bị gắn cờ theo từng dấu hiệu đáng ngờ trên tập kiểm định (lần thử đầu, Điều kiện A)

| Dấu hiệu | Qwen: câu sai / câu đúng | Gemma: câu sai / câu đúng |
|:---|:---:|:---:|
| Kết quả chỉ là một số 0 | 22 / 3 | 34 / 2 |
| Lọc theo hằng chuỗi tiếng Việt không có trong cột | 1 / 0 | 3 / 0 |
| Phép chia số nguyên làm tròn kết quả | 0 / 0 | 0 / 0 |

*Tính trên 469 (Qwen) và 475 (Gemma) lần thử đầu có trạng thái ok.*

Hai dấu hiệu đầu gắn cờ câu sai nhiều gấp 7–17 lần câu đúng nên được giữ, còn dấu hiệu thứ ba không gắn cờ câu nào nên bị bỏ. Sau đó nhóm chạy bốn cấu hình trên tập kiểm định với đầu vào D, trên cùng hạ tầng sẽ dùng cho tập kiểm tra (Bảng 4.5).

**Bảng 4.5.** Hai thành phần cuối của PHTT trên tập kiểm định (đầu vào D)

| Cấu hình | Qwen: EX (%) | Gemma: EX (%) | Lần gọi / câu |
|:---|:---:|:---:|:---:|
| PHTT cơ bản | 61,89 | 57,53 | 1,19–1,20 |
| + Chẩn đoán | 61,71 (+2/−3) | 57,35 (+2/−3) | 1,19 |
| + Kết quả đáng ngờ | 63,52 (+11/−2) | 60,25 (+18/−3) | 1,24–1,28 |
| **+ Kết quả đáng ngờ + Chẩn đoán (PHTT)** | **64,07 (+12/−0)** | **60,07 (+19/−5)** | **1,25–1,29** |

*Trong ngoặc: số câu đúng thêm / sai thêm so với PHTT cơ bản. Lần thử đầu của các lượt: 57,53–58,26% (Qwen), 52,99–53,36% (Gemma).*

Kiểm tra kết quả đáng ngờ mang lại toàn bộ mức tăng: +1,63 điểm ở Qwen (p = 0,022) và +2,72 điểm ở Gemma (p = 0,001). Chẩn đoán nguyên nhân không làm EX thay đổi có ý nghĩa (p ≥ 0,38), nhưng vẫn được giữ vì gần như không tốn thêm (khoảng 15 token mỗi thông điệp, dưới 1% tổng token) và mã nguyên nhân là căn cứ cho phân tích lỗi ở mục 4.4.1. Cấu hình cuối này được gọi là **PHTT**.

### 4.2.4. Huấn luyện và chọn checkpoint SFT

Hai mô hình được huấn luyện với cùng công thức (mục 3.5.2), mỗi mô hình 2 epoch (1.022 bước cập nhật) trên một GPU A100 80 GB: Qwen mất 4,92 giờ, Gemma mất 8,04 giờ, bộ nhớ cấp phát đỉnh khoảng 24,4–24,6 GiB. Loss trên tập kiểm định chạm đáy sớm (bước 100 ở Qwen, bước 300 ở Gemma) rồi tăng nhẹ (Hình 4.3), nhưng EX trên tập kiểm định không đi theo loss. Ở Gemma, checkpoint cuối có loss cao hơn mà EX cao hơn 2,36 điểm (Bảng 4.6). Vì vậy checkpoint và hệ số α được chọn theo EX (mục 3.5.3) và cố định trước khi chạy trên tập kiểm tra.

![Hình 4.3. Loss trên dữ liệu SFT và tập kiểm định theo bước cập nhật](hinh/hinh-4-5-loss-sft.png)

*Hình 4.3. Loss trên dữ liệu SFT và tập kiểm định theo bước cập nhật*

**Bảng 4.6.** EX (%) trên tập kiểm định khi chọn checkpoint và hệ số α

| Mô hình | Gốc (zero-shot) | Bước 511 | Bước 1.022 | Cấu hình chọn |
|:---|:---:|:---:|:---:|:---|
| Qwen2.5-Coder-7B | 58,26 | 64,25 | 64,07 | Bước 511, α = 32 (64,43) |
| Gemma 4 E4B | 53,18 | 56,62 | 58,98 | Bước 1.022, α = 16 (60,44) |

*Cột gốc là lần thử đầu của lượt PHTT trên tập kiểm định. Hai cột checkpoint dùng α = 32, cột cuối là EX của cấu hình chọn trong lượt so sánh α (mục 3.5.3).*

## 4.3. KẾT QUẢ TRÊN TẬP KIỂM TRA

Mọi kết quả trong mục này được đo trên đủ 1.534 câu của tập kiểm tra, không thiếu dự đoán nào, với đầu vào D và cách chấm ở mục 3.3.3.

### 4.3.1. Bảng kết quả chính

Mỗi mô hình chỉ cần hai lượt chạy: lần thử đầu của lượt PHTT là câu trả lời zero-shot, lần thử đầu của lượt SFT + PHTT là câu trả lời của mô hình SFT (mục 3.6). Bảng 4.7 và Hình 4.4 cho EX của bốn cấu hình, Bảng 4.8 so từng cặp cấu hình trên cùng câu hỏi.

**Bảng 4.7.** EX và Soft F1 (%) của bốn cấu hình trên tập kiểm tra

| Cấu hình | Qwen: EX | Qwen: Soft F1 | Gemma: EX | Gemma: Soft F1 | Lần gọi / câu |
|:---|:---:|:---:|:---:|:---:|:---:|
| Zero-shot | 46,28 | 49,38 | 54,24 | 56,88 | 1,00 |
| PHTT | 52,28 | 56,20 | 61,54 | 65,08 | 1,27–1,36 |
| SFT | 53,46 | 56,12 | 57,56 | 59,85 | 1,00 |
| **SFT + PHTT** | **58,02** | **61,28** | **63,89** | **66,77** | **1,22–1,25** |

*Khoảng tin cậy Wilson 95% của EX: zero-shot [43,80; 48,79] và [51,74; 56,72], SFT + PHTT [55,53; 60,46] và [61,45; 66,25] (Qwen và Gemma).*

![Hình 4.4. EX trên tập kiểm tra của bốn cấu hình](hinh/hinh-4-3a-so-sanh-bon-cau-hinh.png)

*Hình 4.4. EX trên tập kiểm tra của bốn cấu hình*

**Bảng 4.8.** So sánh từng cặp cấu hình trên cùng câu hỏi của tập kiểm tra

| So sánh | Qwen: chênh EX | Qwen: sửa đúng / làm sai | Gemma: chênh EX | Gemma: sửa đúng / làm sai |
|:---|:---:|:---:|:---:|:---:|
| PHTT so với zero-shot | +6,00 | 92 / 0 | +7,30 | 112 / 0 |
| SFT so với zero-shot | +7,18 | 219 / 109 | +3,32 | 126 / 75 |
| SFT + PHTT so với SFT | +4,56 | 70 / 0 | +6,32 | 97 / 0 |
| SFT + PHTT so với PHTT | +5,74 | 206 / 118 | +2,35 | 106 / 70 |

*Sửa đúng là số câu cấu hình thứ nhất đúng còn cấu hình thứ hai sai, làm sai là ngược lại. Mọi chênh lệch có ý nghĩa theo kiểm định McNemar chính xác (p ≤ 0,008).*

PHTT không làm sai câu nào, trên cả mô hình gốc lẫn mô hình SFT. Trên mô hình gốc, PHTT tăng 6,00 điểm ở Qwen và 7,30 điểm ở Gemma, trên mô hình SFT tăng thêm 4,56 và 6,32 điểm. Vòng sửa chỉ chạm vào câu có dấu hiệu lỗi, mà gần như mọi câu như vậy đều đã sai từ đầu (mục 4.4.1).

SFT tăng 7,18 điểm ở Qwen và 3,32 điểm ở Gemma nhưng không chọn lọc: Qwen-SFT trả lời đúng thêm 219 câu và làm sai 109 câu vốn đúng, Gemma-SFT đúng thêm 126 câu và làm sai 75 câu.

SFT + PHTT cao nhất ở cả hai mô hình: 58,02% ở Qwen và 63,89% ở Gemma, hơn PHTT trên mô hình gốc 5,74 và 2,35 điểm. Trên mô hình SFT, PHTT tăng ít hơn trên mô hình gốc vì có ít câu mang dấu hiệu lỗi hơn (mục 4.3.3). Với Qwen, SFT một mình đã vượt PHTT (53,46% so với 52,28%), còn với Gemma thì ngược lại (57,56% so với 61,54%): Qwen gốc sai tên cột nhiều nên được SFT giúp nhiều, còn Gemma vốn tự sửa tốt nên được PHTT giúp nhiều (mục 4.4.1).

Soft F1 luôn cao hơn EX khoảng 2–4 điểm, nghĩa là câu sai thường sai hẳn (mục 4.4.1). Riêng ở Qwen, SFT có EX cao hơn PHTT nhưng Soft F1 thấp hơn một chút (56,12 so với 56,20), vì câu PHTT sửa được hầu hết trước đó bị lỗi hoặc trả về rỗng, có Soft F1 bằng 0, nên mỗi câu sửa đúng kéo Soft F1 từ 0 lên 1.

### 4.3.2. Đóng góp của từng thành phần phản hồi

Bảng 4.9 và Hình 4.5 cho kết quả của thang cấu hình ở mục 3.7.3 trên hai mô hình gốc.

**Bảng 4.9.** EX và Soft F1 (%) của thang phản hồi trên tập kiểm tra (mô hình gốc)

| Cấu hình | Qwen: EX | Qwen: Soft F1 | Gemma: EX | Gemma: Soft F1 | Lần gọi / câu |
|:---|:---:|:---:|:---:|:---:|:---:|
| Zero-shot | 46,28 | 49,38 | 54,24 | 56,88 | 1,00 |
| + Báo lỗi/rỗng | 48,70 (34/0) | 52,24 | 57,89 (56/0) | 61,00 | 1,23–1,29 |
| + Gợi ý giá trị | 49,87 (57/0) | 53,73 | 59,32 (79/0) | 62,67 | 1,21–1,30 |
| + Gợi ý lược đồ | 50,59 (71/0) | 54,57 | 58,93 (73/0) | 62,32 | 1,21–1,30 |
| + Kết quả đáng ngờ | 52,15 (89/0) | 56,09 | 61,34 (104/0) | 64,82 | 1,26–1,36 |
| **PHTT (+ Chẩn đoán)** | **52,28 (92/0)** | **56,20** | **61,54 (112/0)** | **65,08** | **1,27–1,36** |
| Tự xem lại | 45,37 (16/29) | 48,41 | 55,80 (45/21) | 58,38 | 2,22–2,25 |

*Trong ngoặc: số câu sửa đúng / làm sai so với lần thử đầu của chính lượt chạy. Zero-shot là lần thử đầu của lượt PHTT.*

![Hình 4.5. EX trên tập kiểm tra theo thang cấu hình phản hồi (mô hình gốc)](hinh/hinh-4-3-bang-cuoi-dev.png)

*Hình 4.5. EX trên tập kiểm tra theo thang cấu hình phản hồi (mô hình gốc)*

Tỷ lệ SQL chạy được tăng từ 88,20% lên 98,31% ở Qwen và từ 94,59% lên 99,35% ở Gemma. Mức tăng theo từng bậc:

- **Báo lỗi/rỗng** mang lại mức tăng lớn nhất: +2,42 điểm ở Qwen và +3,65 điểm ở Gemma.
- **Gợi ý giá trị** thêm 1,17 và 1,43 điểm.
- **Gợi ý lược đồ** thêm 0,72 điểm ở Qwen nhưng bớt 0,39 điểm ở Gemma, cả hai đều không có ý nghĩa thống kê (p = 0,06 và 0,11). Gemma ít khi viết sai tên cột nên ít được kích hoạt hơn.
- **Kết quả đáng ngờ** thêm 1,56 điểm ở Qwen và 2,41 điểm ở Gemma, mức tăng lớn thứ hai của thang, trên nhóm câu chạy ra dữ liệu mà các bậc trước không chạm tới.
- **Chẩn đoán nguyên nhân** thêm 0,13 và 0,20 điểm, không có ý nghĩa thống kê, khớp với kết quả trên tập kiểm định (mục 4.2.3).
- **Tự xem lại** tốn gần gấp đôi lượt gọi nhưng làm Qwen giảm 0,91 điểm và chỉ giúp Gemma 1,56 điểm, kém xa mọi cấu hình có thông tin thực thi. Phần quyết định là nội dung phản hồi, không phải việc được gọi thêm một lượt.

Mức tăng trên tập kiểm tra tương đương mức đã thấy trên tập kiểm định (+5,81 điểm ở Qwen và +6,90 điểm ở Gemma). Gemma vượt Qwen ở cả zero-shot và PHTT (p < 10<sup>−10</sup>), ngược với thứ hạng trên tập kiểm định (mục 4.5.1).

### 4.3.3. Tinh chỉnh LoRA và kết hợp với phản hồi thực thi

Trên tập kiểm tra, SFT tăng EX 7,18 điểm ở Qwen (46,28% → 53,46%) và 3,32 điểm ở Gemma (54,24% → 57,56%). Số câu SQL lỗi hoặc quá hạn ở lần thử đầu giảm từ 181 xuống 87 ở Qwen (riêng lỗi sai tên cột từ 157 xuống 84) và từ 89 xuống 57 ở Gemma. Phần lớn câu SFT làm đúng thêm lại không phải câu lỗi: trong 219 câu Qwen-SFT đúng thêm, 128 câu ở mô hình gốc đã chạy ra dữ liệu (ở Gemma là 74/126 câu), tức SFT sửa cả lỗi về nghĩa. Chuỗi tiếng Việt lọt vào câu SQL gần như biến mất (18 → 1 câu ở Qwen, 19 → 4 câu ở Gemma).

SFT tăng EX ở cả ba nhóm độ khó của hai mô hình (Bảng 4.10), nhưng không đều giữa các cơ sở dữ liệu. Ở Qwen, thrombosis_prediction tăng 22,09 điểm, debit_card_specializing 14,06 điểm, còn student_club giảm 0,63 điểm. Ở Gemma, thrombosis_prediction tăng 6,75 điểm còn financial giảm 4,72 điểm.

**Bảng 4.10.** Mức tăng EX (điểm) của SFT so với mô hình gốc theo độ khó trên tập kiểm tra

| Mô hình | Dễ (925 câu) | Trung bình (464 câu) | Khó (145 câu) |
|:---|:---:|:---:|:---:|
| Qwen | +6,60 | +9,70 | +2,76 |
| Gemma | +2,70 | +3,88 | +5,52 |

Mức tăng của Gemma trên tập kiểm tra (+3,32 điểm) thấp hơn nhiều so với trên tập kiểm định (+7,26 điểm), còn ở Qwen hai mức gần nhau (+7,18 và +6,17 điểm). Trên tập kiểm định, α = 16 của Gemma chỉ hơn α = 32 có 1,27 điểm (7 câu). Cách biệt nhỏ như vậy có thể một phần do ngẫu nhiên, nên không chắc giữ được trên tập kiểm tra.

Áp dụng PHTT lên mô hình SFT, số câu kích hoạt vòng sửa giảm từ 419 xuống 311 ở Qwen và từ 309 xuống 268 ở Gemma, vì mô hình SFT ít viết câu lỗi hơn. PHTT sửa đúng 70 câu ở Qwen-SFT và 97 câu ở Gemma-SFT, không làm sai câu nào, với 1,25 và 1,22 lần gọi mỗi câu. Tỷ lệ sửa đúng trong nhóm được kích hoạt là 22,6% và 36,3%, gần như bằng trên mô hình gốc (22,0% và 36,5%). SFT chỉ làm giảm số câu cần sửa, còn khả năng dùng phản hồi của mô hình giữ nguyên.

### 4.3.4. So sánh với few-shot

![Hình 4.6. EX trên tập kiểm tra của few-shot (3 ví dụ ngẫu nhiên) và PHTT cơ bản](hinh/hinh-4-4-fewshot-dev.png)

*Hình 4.6. EX trên tập kiểm tra của few-shot (3 ví dụ ngẫu nhiên) và PHTT cơ bản*

Few-shot không giúp Qwen (46,61% so với 46,28% của zero-shot, p = 0,79) và làm Gemma giảm 2,81 điểm (51,43% so với 54,24%, p = 0,002, Hình 4.6), trong khi tốn thêm 360–380 token mỗi câu. Kết quả này lặp lại kết luận ở Điều kiện A (Phụ lục C), vì ví dụ thuộc cơ sở dữ liệu khác không giúp mô hình bám lược đồ mục tiêu. Ghép few-shot với PHTT cơ bản cho Qwen 52,35%, cao hơn PHTT cơ bản 1,76 điểm nhưng chưa có ý nghĩa thống kê (p = 0,065) và ngang PHTT (52,28%). Ở Gemma, cấu hình ghép đạt 56,98%, thấp hơn PHTT cơ bản 1,95 điểm (p = 0,021). Few-shot vì vậy không đáng thêm vào phản hồi thực thi.

### 4.3.5. Chi phí suy luận

**Bảng 4.11.** Chi phí suy luận trung bình mỗi câu trên tập kiểm tra

| Mô hình | Cấu hình | EX (%) | Lần gọi / câu | Token / câu (vào + ra) |
|:---|:---|:---:|:---:|:---:|
| Qwen2.5-Coder-7B | Zero-shot | 46,28 | 1,00 | 1.975 |
|  | Few-shot | 46,61 | 1,00 | 2.336 |
|  | PHTT | 52,28 | 1,36 | 2.756 |
|  | Tự xem lại | 45,37 | 2,22 | 4.669 |
|  | SFT | 53,46 | 1,00 | 1.972 |
|  | SFT + PHTT | 58,02 | 1,25 | 2.528 |
| Gemma 4 E4B | Zero-shot | 54,24 | 1,00 | 2.137 |
|  | Few-shot | 51,43 | 1,00 | 2.516 |
|  | PHTT | 61,54 | 1,27 | 2.807 |
|  | Tự xem lại | 55,80 | 2,25 | 5.049 |
|  | SFT | 57,56 | 1,00 | 2.122 |
|  | SFT + PHTT | 63,89 | 1,22 | 2.650 |

*Token đếm theo tokenizer của từng mô hình, cộng mọi lần gọi.*

![Hình 4.7. EX theo số token mỗi câu: zero-shot, PHTT và tự xem lại (mô hình gốc)](hinh/hinh-4-9-chi-phi.png)

*Hình 4.7. EX theo số token mỗi câu: zero-shot, PHTT và tự xem lại (mô hình gốc)*

So với zero-shot, PHTT tăng tổng token 40% ở Qwen và 31% ở Gemma (Bảng 4.11, Hình 4.7), vì trung bình mỗi câu chỉ cần thêm 0,27–0,36 lượt gọi. Few-shot thêm token vào mọi câu (18%) mà không tăng EX. Tự xem lại tốn 2,4 lần token mà chỉ đổi EX −0,91 và +1,56 điểm. SFT không tốn thêm token lúc suy luận, vì adapter LoRA được vLLM nạp cạnh mô hình gốc và câu trả lời còn ngắn hơn một chút. SFT + PHTT tốn ít token hơn PHTT trên mô hình gốc (2.528 so với 2.756 ở Qwen, 2.650 so với 2.807 ở Gemma) vì ít câu cần sửa hơn. Đổi lại, SFT có chi phí huấn luyện một lần: 4,92 giờ (Qwen) và 8,04 giờ (Gemma) trên một GPU A100 80 GB.

## 4.4. PHÂN TÍCH LỖI

Trừ khi ghi khác, “lần thử đầu” là câu SQL đầu tiên trong chính lượt chạy PHTT, tức câu trả lời zero-shot.

### 4.4.1. Phản hồi thực thi sửa được gì và còn sai ở đâu

Bảng 4.12 chia 1.534 câu của tập kiểm tra theo trạng thái lần thử đầu, còn Hình 4.8 cho tỷ lệ PHTT sửa đúng trong từng nhóm.

**Bảng 4.12.** Trạng thái lần thử đầu và số câu PHTT sửa đúng trên tập kiểm tra (mô hình gốc)

| Mô hình | Đúng ngay | Lỗi hoặc quá hạn | Rỗng hoặc toàn NULL | Đáng ngờ | Chạy ra dữ liệu, không dấu hiệu | PHTT sửa đúng | EX sau PHTT (%) | Trần (%) |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Qwen2.5-Coder-7B | 710 | 181 | 163 | 74 | 406 | 92 (22,0%) | 52,28 | 73,53 |
| Gemma 4 E4B | 832 | 89 | 155 | 63 | 395 | 112 (36,5%) | 61,54 | 74,25 |

*Các nhóm sau cột “Đúng ngay” chỉ gồm câu sai ở lần thử đầu. Trong ngoặc: tỷ lệ sửa đúng trong nhóm được kích hoạt (lỗi, quá hạn, rỗng, toàn NULL, đáng ngờ). Trần: EX tối đa nếu mọi câu được kích hoạt đều được sửa đúng. Không phương pháp nào chỉ sửa khi có dấu hiệu lúc chạy vượt được mức này.*

![Hình 4.8. Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu](hinh/hinh-4-6-sua-theo-trang-thai.png)

*Hình 4.8. Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu*

**Lỗi im lặng đặt trần cho PHTT.** Khoảng 26% câu của tập kiểm tra (406 câu ở Qwen, 395 câu ở Gemma) gặp lỗi im lặng: SQL chạy được, ra dữ liệu, nhưng sai, và không có dấu hiệu nào để vòng sửa phát hiện. PHTT không chạm được tới những câu này, nên kể cả khi mọi câu được kích hoạt đều sửa đúng, EX cũng chỉ lên tối đa 73,53% (Qwen) và 74,25% (Gemma). Nhờ kiểm tra kết quả đáng ngờ, mức tối đa này cao hơn khoảng 4–5 điểm so với khi chỉ kích hoạt lúc SQL lỗi hoặc trả về rỗng.

**PHTT an toàn nhưng còn xa trần.** PHTT không làm sai câu nào vì gần như mọi câu được kích hoạt đều đã sai từ đầu (418/419 câu ở Qwen, 307/309 ở Gemma) và quy tắc chọn câu nộp lùi về lần chạy được gần nhất. Số câu nộp cuối còn lỗi giảm từ 181 xuống 26 ở Qwen và từ 89 xuống 10 ở Gemma. Nhưng mô hình chỉ sửa đúng 22,0% (Qwen) và 36,5% (Gemma) số câu được kích hoạt, nên còn cách trần 21,25 và 12,71 điểm. Không câu quá hạn nào được sửa. Thêm vòng sửa không giúp (vòng thứ ba và thứ tư thêm tối đa 0,18 điểm, mục 4.2.2). Trên tập kiểm định, khoảng hai phần ba số câu sửa trượt kết thúc bằng một câu chạy ra dữ liệu nhưng vẫn sai, nghĩa là mô hình đã hết lỗi mà thông điệp báo, nhưng câu mới vẫn hiểu sai câu hỏi. Như vậy hệ thống đã tìm ra câu cần sửa, chỗ yếu là mô hình sửa chưa đúng. Điều này cũng giải thích vì sao thêm chẩn đoán nguyên nhân, tức thông điệp chi tiết hơn, gần như không đổi EX.

**Gemma dùng phản hồi tốt hơn Qwen**, ở mọi trạng thái (Hình 4.8) và cả khi không có thông tin thực thi. Ở cấu hình tự xem lại, Qwen đổi SQL ở 289 câu: 29/79 câu đúng bị đổi thành sai, chỉ 8 câu chạy ra dữ liệu nhưng sai được sửa đúng. Gemma đổi SQL ở 326 câu: 21/100 câu đúng bị đổi thành sai, 23 câu chạy ra dữ liệu nhưng sai được sửa đúng. Nhận định của Huang et al. (2024) rằng mô hình khó tự sửa khi không có tín hiệu bên ngoài đúng với Qwen nhưng không hoàn toàn đúng với Gemma, nên khả năng tự sửa là thuộc tính của từng mô hình.

Gần một nửa số câu còn sai sau PHTT (48% ở cả hai mô hình) trả về đúng số dòng và số cột như đáp án nhưng sai giá trị: mô hình chọn nhầm thực thể, nhầm cột hoặc nhầm điều kiện (Bảng 4.13). Sai số cột chiếm 15–16% và một phần chỉ là sai hình thức, vì mô hình trả thừa hoặc thiếu cột mà EX của BIRD chấm chặt số và thứ tự cột.

**Bảng 4.13.** Câu còn sai sau PHTT theo hình dạng kết quả trả về (tập kiểm tra, mô hình gốc)

| Kết quả so với đáp án | Qwen: không kích hoạt | Qwen: kích hoạt, sửa trượt | Gemma: không kích hoạt | Gemma: kích hoạt, sửa trượt |
|:---|:---:|:---:|:---:|:---:|
| Không chạy được | 0 | 26 | 0 | 10 |
| Rỗng | 0 | 75 | 0 | 39 |
| Sai số cột | 87 | 26 | 73 | 22 |
| Đúng số cột, sai số dòng | 120 | 47 | 126 | 38 |
| Cùng kích thước, sai giá trị | 199 | 152 | 196 | 86 |
| **Tổng** | **406** | **326** | **395** | **195** |

Câu sai thường sai hẳn: Soft F1 trung bình của các câu sai chỉ là 8,6 ở Qwen và 10,2 ở Gemma, 79% câu sai của Qwen có Soft F1 bằng 0 và chỉ khoảng 10% có Soft F1 từ 0,5 trở lên. Trong nhóm đã kích hoạt mà sửa trượt, ba mã chẩn đoán chiếm phần lớn: sai tên cột (122 câu ở Qwen, 41 ở Gemma), điều kiện lọc không khớp (94 và 74) và kết quả là một số 0 (57 và 37). Qwen yếu rõ ở khâu ghép tên cột với lược đồ.

Theo loại câu SQL chuẩn, tỷ lệ sai cao nhất ở câu có truy vấn con lồng nhau (63,4% ở Qwen, 55,3% ở Gemma), câu GROUP BY (61,8% và 44,7%) và câu nối bảng có sắp xếp (60,0% và 45,0%), thấp nhất ở câu chỉ gộp (31,3% và 32,7%) và câu chỉ lọc (39,5% và 27,7%). Như vậy, phản hồi thực thi đã xử lý phần lớn lỗi mà thực thi phát hiện được, phần còn lại là lỗi hiểu câu hỏi, không để lại dấu vết trong cơ sở dữ liệu. Muốn giảm phần này phải thay đổi chính mô hình (mục 4.4.2).

### 4.4.2. Tinh chỉnh thay đổi các nhóm lỗi như thế nào

Hình 4.9 so bốn nhóm câu của Bảng 4.12 giữa mô hình gốc và mô hình SFT.

![Hình 4.9. Bốn nhóm câu trên tập kiểm tra: mô hình gốc và mô hình SFT](hinh/hinh-4-10-nhom-loi.png)

*Hình 4.9. Bốn nhóm câu trên tập kiểm tra: mô hình gốc và mô hình SFT*

SFT làm nhóm đúng ngay lần đầu lớn lên và nhóm có dấu hiệu lỗi nhỏ đi, nhưng tỷ lệ lỗi im lặng gần như không đổi: 26,47% → 26,34% ở Qwen và 25,75% → 25,03% ở Gemma. Vì vậy, mức EX tối đa PHTT có thể đạt cũng gần như không đổi: từ 73,53% lên 73,66% ở Qwen, từ 74,25% lên 74,97% ở Gemma. Tỷ lệ này đứng yên không phải vì SFT không động tới lỗi im lặng. SFT sửa được một phần lỗi im lặng nhưng cũng tạo ra số lỗi im lặng mới gần bằng (Bảng 4.14).

**Bảng 4.14.** Nhóm của từng câu trước và sau SFT (tập kiểm tra)

| Nhóm ở mô hình gốc | Mô hình | Đúng ngay | PHTT sửa đúng | Kích hoạt, sửa trượt | Lỗi im lặng |
|:---|:---|:---:|:---:|:---:|:---:|
| Đúng ngay | Qwen | 601 | 11 | 27 | 71 |
|  | Gemma | 757 | 23 | 8 | 44 |
| PHTT sửa đúng | Qwen | 41 | 31 | 10 | 10 |
|  | Gemma | 36 | 58 | 13 | 5 |
| Kích hoạt, sửa trượt | Qwen | 66 | 18 | 169 | 73 |
|  | Gemma | 22 | 15 | 123 | 35 |
| Lỗi im lặng | Qwen | 112 | 10 | 34 | 250 |
|  | Gemma | 68 | 1 | 26 | 300 |

*Hàng là nhóm của câu ở mô hình gốc, cột là nhóm của cùng câu ở mô hình SFT. Đường chéo là số câu giữ nguyên nhóm.*

SFT sửa được một phần lỗi im lặng: trong 406 câu lỗi im lặng của Qwen gốc, Qwen-SFT trả lời đúng ngay 112 câu, ở Gemma là 68/395 câu. PHTT không chạm tới loại lỗi này, nên đây là phần đóng góp riêng của SFT.

SFT cũng tạo ra lỗi im lặng mới. Mô hình SFT viết câu SQL chạy được với tên cột đúng, nhưng khi vẫn hiểu sai câu hỏi thì câu sai không còn báo lỗi và PHTT mất tín hiệu để sửa. 71 câu Qwen gốc trả lời đúng ngay thành lỗi im lặng sau SFT, và 73 câu trước đây có dấu hiệu lỗi (vòng sửa kích hoạt nhưng sửa trượt) nay chạy ra một kết quả sai mà không còn dấu hiệu gì. Ở Gemma, hai con số này là 44 và 35 câu. Ở Qwen, số câu lỗi im lặng trả về đúng số dòng và số cột như đáp án nhưng sai giá trị tăng từ 199 lên 227 câu.

Nhóm kích hoạt nhưng sửa trượt thu hẹp (326 → 240 câu ở Qwen, 195 → 170 câu ở Gemma) chủ yếu vì có ít câu được kích hoạt hơn, còn tỷ lệ sửa đúng trong nhóm được kích hoạt gần như không đổi (mục 4.3.3).

PHTT chỉ đụng tới câu có dấu hiệu lỗi, nên không làm sai câu nào nhưng không với tới lỗi im lặng. SFT thay đổi cách mô hình viết SQL cho mọi câu, nên sửa được cả lỗi có dấu hiệu lẫn lỗi im lặng, nhưng cũng làm sai 109 câu (Qwen) và 75 câu (Gemma) vốn đúng (Bảng 4.8), phần lớn thành lỗi im lặng. Vì hai hướng sửa những câu khác nhau, dùng cả hai cho kết quả cao nhất, nhưng khoảng một phần tư tập kiểm tra vẫn là lỗi im lặng sau cả hai.

### 4.4.3. Theo độ khó

![Hình 4.10. EX trước và sau PHTT theo độ khó trên tập kiểm tra (đầu vào D)](hinh/hinh-4-7-do-kho.png)

*Hình 4.10. EX trước và sau PHTT theo độ khó trên tập kiểm tra (đầu vào D)*

PHTT tăng EX ở cả ba nhóm độ khó (Hình 4.10). Ở Qwen, mức tăng là +5,73 điểm ở nhóm dễ, +5,82 điểm ở nhóm trung bình và +8,28 điểm ở 145 câu khó, còn ở Gemma là +6,59, +8,62 và +7,59 điểm. Câu trung bình và khó thường dài, nhiều phép nối và nhiều điều kiện lọc chuỗi, nên dễ sai tên cột hoặc sai dạng giá trị, đúng loại lỗi mà các gợi ý nhắm tới. Kết quả theo loại câu SQL ở mục 4.4.1 và Phụ lục C.

### 4.4.4. Khoảng cách tiếng Việt – tiếng Anh

![Hình 4.11. EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (đầu vào D, PHTT cơ bản)](hinh/hinh-4-8-viet-anh.png)

*Hình 4.11. EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (đầu vào D, PHTT cơ bản)*

Nhóm chạy lại hai mô hình gốc trên cùng 1.534 câu, nhưng dùng câu hỏi và kiến thức ngoài tiếng Anh gốc của BIRD, với PHTT cơ bản (cấu hình duy nhất đã chạy bằng tiếng Anh). Kết quả: câu hỏi tiếng Việt thấp hơn 6,45 điểm ở zero-shot và 7,17 điểm sau PHTT cơ bản ở Qwen, 2,61 và 2,28 điểm ở Gemma (Hình 4.11, p ≤ 0,013). Phản hồi tăng EX gần như nhau ở hai ngôn ngữ (tiếng Anh: +5,35 điểm ở Qwen, +4,43 điểm ở Gemma), nên không thu hẹp khoảng cách. So với Điều kiện A (5,21 và 3,13 điểm ở zero-shot, Phụ lục C), mô tả cột nới khoảng cách của Qwen và thu hẹp khoảng cách của Gemma. Gemma tiếng Việt sau PHTT (61,54%) đã vượt chính nó ở zero-shot tiếng Anh (56,78%).

Để biết phần chênh lệch nằm ở loại lỗi nào, nhóm dùng các lượt chạy ở Điều kiện A, trước khi có đầu vào D, với PHTT cơ bản (L4). Bảng 4.15 so lần thử đầu của cùng mô hình khi câu hỏi bằng tiếng Việt và khi câu hỏi bằng tiếng Anh gốc.

**Bảng 4.15.** Trạng thái lần thử đầu theo ngôn ngữ câu hỏi (tập kiểm tra, Điều kiện A)

| Mô hình | Ngôn ngữ | Đúng | Lỗi hoặc quá hạn | Rỗng hoặc toàn NULL | Chạy ra dữ liệu nhưng sai | PHTT cơ bản sửa đúng / được kích hoạt |
|:---|:---|:---:|:---:|:---:|:---:|:---:|
| Qwen2.5-Coder-7B | Việt | 732 | 172 | 180 | 450 | 60 / 352 (17,0%) |
|  | Anh | 810 | 144 | 142 | 438 | 70 / 286 (24,5%) |
|  | **Chênh lệch** | **−78** | **+28** | **+38** | **+12** |  |
| Gemma 4 E4B | Việt | 785 | 98 | 173 | 478 | 84 / 271 (31,0%) |
|  | Anh | 834 | 76 | 161 | 463 | 79 / 237 (33,3%) |
|  | **Chênh lệch** | **−49** | **+22** | **+12** | **+15** |  |

Phần lớn số câu đúng bị mất khi chuyển sang tiếng Việt rơi vào nhóm lỗi hoặc rỗng: 66/78 câu (85%) ở Qwen và 34/49 câu (69%) ở Gemma. Nhóm chạy ra dữ liệu nhưng sai chỉ tăng 12–15 câu. Câu hỏi tiếng Việt vì vậy chủ yếu làm mô hình nối sai sang tên cột hoặc giá trị tiếng Anh, còn mức hiểu ý câu hỏi gần như ngang bản tiếng Anh. Dù phản hồi nhắm đúng vào loại lỗi này, khoảng cách vẫn không thu hẹp vì hai lý do: bản tiếng Anh cũng được sửa với tỷ lệ tương đương, và với Qwen, phản hồi kém hiệu quả hơn khi câu hỏi bằng tiếng Việt (tỷ lệ sửa đúng trong nhóm được kích hoạt là 17,0% so với 24,5%). Vì thế khoảng cách của Qwen nới từ 5,21 lên 5,74 điểm, còn ở Gemma, nơi hai tỷ lệ gần nhau, khoảng cách hẹp lại chút ít (3,13 xuống 2,87 điểm).

Một nguyên nhân dễ thấy nhưng chiếm phần nhỏ là chuỗi tiếng Việt lọt vào câu SQL, gặp ở 29 câu với Qwen (1,9%) và 26 câu với Gemma (1,7%). Có hai dạng:

- **Nhãn đầu ra tiếng Việt**, chẳng hạn CASE WHEN label = '+' THEN 'Có' ELSE 'Không' END trong khi SQL chuẩn trả 'YES'/'NO'. Dạng này chiếm 21/29 câu ở Qwen. Về nội dung, câu trả lời không sai, nhưng EX chấm sai vì so khớp chuỗi.
- **Giá trị lọc bị dịch**, chẳng hạn A3 = 'Đông Bohemia' thay cho giá trị được lưu 'east Bohemia'. Dạng này chiếm 15/26 câu ở Gemma.

Trong 26/29 và 23/26 trường hợp, chuỗi tiếng Việt được chép từ câu hỏi hoặc kiến thức ngoài đã dịch. Có chỗ chính bản dịch đã đổi nghĩa: câu bird-dev-00090 dịch “east Bohemia” thành “Đông Bắc Bohemia”. Phản hồi thực thi gần như không cứu được nhóm này. Ở PHTT cơ bản, chỉ 8/29 câu (Qwen) và 10/26 câu (Gemma) kích hoạt vòng sửa. Lý do là câu đếm trả về số 0 hay câu trả nhãn 'Có'/'Không' vẫn có một dòng kết quả, nên bị coi là chạy bình thường. Sau phản hồi vẫn còn 26 và 17 câu chứa chuỗi tiếng Việt. Cùng các câu đó, bản tiếng Anh sau phản hồi đúng 10 câu ở mỗi mô hình, bản tiếng Việt chỉ đúng 3 câu (Qwen) và 6 câu (Gemma). Phần chênh này tương đương 0,3–0,5 điểm, chưa tới một phần mười khoảng cách Việt–Anh. Phát hiện này dẫn tới hai dấu hiệu đáng ngờ của PHTT (kết quả là một số 0, chuỗi tiếng Việt không có trong cột). Với đầu vào D, dấu hiệu chuỗi tiếng Việt chỉ còn kích hoạt 1 câu ở mỗi mô hình, vì mô tả cột giúp mô hình dùng đúng giá trị được lưu.

## 4.5. THẢO LUẬN

### 4.5.1. Độ tin cậy của các lựa chọn trên tập kiểm định

Tập kiểm định được dùng cho hai loại quyết định, và hai loại này chuyển sang tập kiểm tra với mức độ khác nhau. Các quyết định về phương pháp, so trên cùng một mô hình, chuyển sang tập kiểm tra tốt. Mức tăng của PHTT so với lần thử đầu là +5,81 và +6,90 điểm trên tập kiểm định so với +6,00 và +7,30 điểm trên tập kiểm tra. Kiểm tra kết quả đáng ngờ tăng EX ở cả hai tập, còn chẩn đoán nguyên nhân không đổi EX ở cả hai tập. Few-shot không vượt zero-shot trên tập kiểm định và không giúp hoặc làm giảm EX trên tập kiểm tra. Đây là so sánh cặp (cùng mô hình, cùng câu hỏi, chỉ khác phương pháp), nên ít phụ thuộc vào việc tập kiểm định có những cơ sở dữ liệu nào. SFT là ngoại lệ một phần. Mức tăng chuyển sang tập kiểm tra tốt ở Qwen (+6,17 điểm trên tập kiểm định, +7,18 điểm trên tập kiểm tra) nhưng giảm hơn một nửa ở Gemma (+7,26 và +3,32 điểm). SFT thay đổi cách mô hình viết SQL cho mọi câu, nên tác dụng của nó phụ thuộc vào cơ sở dữ liệu nhiều hơn tác dụng của PHTT (mục 4.3.3).

Xếp hạng giữa hai mô hình thì không chuyển sang tập kiểm tra. Trên tập kiểm định, Qwen2.5-Coder-7B hơn Gemma 4 E4B 4,72 điểm, và khi rút ngẫu nhiên lại các cơ sở dữ liệu của tập kiểm định 10.000 lần (bootstrap), Qwen vẫn hơn trong 99,6% số lần, nên thứ hạng trên tập kiểm định không phải do nhiễu (Điều kiện A). Trên tập kiểm tra với đầu vào D, Gemma thắng ở 9/11 cơ sở dữ liệu ở zero-shot và ở cả 11/11 sau PHTT, cách xa nhất ở debit_card_specializing (56,2% so với 32,8% ở zero-shot) và thrombosis_prediction (50,9% so với 31,3%). Gemma cũng thắng với câu hỏi tiếng Anh (56,78% so với 52,41%), nên sự đảo chiều không do ngôn ngữ. Độ phức tạp SQL không giải thích được sự đảo chiều (SQL chuẩn của tập kiểm định trung bình 176 ký tự so với 161 ký tự ở tập kiểm tra, cùng khoảng 0,9 phép JOIN mỗi câu), nguồn dịch cũng vậy (trên tập kiểm định, Qwen dẫn ở cả ba nhóm dịch bởi người, GPT và mô hình mở). Cách giải thích còn lại là mỗi mô hình mạnh yếu khác nhau theo từng cơ sở dữ liệu, trong khi tập kiểm định chỉ có 7 cơ sở dữ liệu, một trong số đó chỉ có 6 câu.

Hệ quả là việc chọn cấu hình phản hồi trên tập kiểm định đáng tin, việc chọn checkpoint và hệ số α cho SFT tin được ở mức vừa phải, còn việc chọn Qwen2.5-Coder-7B làm mô hình chính chỉ đúng với 7 cơ sở dữ liệu của tập kiểm định. Nhờ giữ Gemma trong toàn bộ thực nghiệm, báo cáo vẫn có kết quả đầy đủ cho mô hình tốt hơn trên tập kiểm tra. Nếu làm lại, nên chọn mô hình trên một tập kiểm định có nhiều cơ sở dữ liệu hơn, kể cả khi mỗi cơ sở dữ liệu có ít câu hơn.

### 4.5.2. So sánh với các công trình đã công bố

Hiện chưa có nhiều kết quả công bố trên ViBIRD với mô hình mở cỡ nhỏ. Công trình gần nhất (Dinh & Tran, 2026) tập trung vào cách chọn ví dụ few-shot. Bảng 4.16 vì vậy đặt kết quả của đề tài cạnh các công trình trên BIRD dev tiếng Anh để tham khảo.

**Bảng 4.16.** Kết quả của đề tài (tập kiểm tra) và một số công trình trên BIRD dev

| Công trình | Câu hỏi | Mô hình nền | Phương pháp | EX (%) |
|:---|:---|:---|:---|:---:|
| BIRD (Li et al., 2023) | Anh | GPT-4 | Zero-shot + kiến thức ngoài | 46,35 |
| DIN-SQL (Pourreza & Rafiei, 2023) | Anh | GPT-4 | Phân rã nhiều bước, tự sửa | 50,72 |
| DAIL-SQL (Gao et al., 2024) | Anh | GPT-4 | Chọn ví dụ few-shot | 54,76 |
| CodeS-7B (Li et al., 2024) | Anh | CodeS-7B | Tiền huấn luyện SQL + SFT | 57,00 |
| SQL-R1 (Ma et al., 2025) | Anh | Qwen2.5-Coder-14B | Học tăng cường, suy luận dài, chọn trong 8 ứng viên | 67,10 |
| Arctic-Text2SQL-R1 (Yao et al., 2025) | Anh | Mô hình mở 32B | Học tăng cường, suy luận dài | 70,47 |
| Đề tài (đầu vào D) | Anh | Qwen2.5-Coder-7B | Zero-shot + PHTT cơ bản | 57,76 |
| Đề tài (đầu vào D) | Anh | Gemma 4 E4B | Zero-shot + PHTT cơ bản | 61,21 |
| Đề tài (đầu vào D) | Việt | Qwen2.5-Coder-7B | Zero-shot + PHTT | 52,28 |
| Đề tài (đầu vào D) | Việt | Gemma 4 E4B | Zero-shot + PHTT | 61,54 |
| Đề tài (đầu vào D) | Việt | Qwen2.5-Coder-7B | LoRA SFT + PHTT | 58,02 |
| Đề tài (đầu vào D) | Việt | Gemma 4 E4B | LoRA SFT + PHTT | 63,89 |

Các con số trong bảng không so sánh trực tiếp được, vì khác nhau về ngôn ngữ câu hỏi, cỡ mô hình, chế độ suy luận và cách lọc lược đồ. Với câu hỏi tiếng Anh, hai mô hình của đề tài (4,5–7,6B, tắt chế độ suy nghĩ, dùng PHTT cơ bản với trung bình 1,2–1,3 lần gọi mỗi câu) đạt 57,76–61,21%, ngang các hệ thống dùng GPT-4 năm 2023 và CodeS-7B. Với câu hỏi tiếng Việt, Gemma 4 E4B kèm PHTT đạt 61,54%, và 63,89% khi thêm SFT. Các hệ thống học tăng cường có suy luận dài vẫn cao hơn khoảng 3–7 điểm.

---

# CHƯƠNG 5: ỨNG DỤNG MINH HỌA VISQL

Để đưa kết quả của đề tài vào một tình huống sử dụng thật, nhóm xây dựng ứng dụng web cục bộ ViSQL. Ứng dụng có hai chế độ trên cùng một máy chủ: chế độ người dùng là một khung chat hỏi dữ liệu bằng tiếng Việt, còn chế độ nhà phát triển cho xem từng bước của vòng phản hồi thực thi.

## 5.1. KIẾN TRÚC VÀ CƠ CHẾ AN TOÀN

ViSQL gồm một máy chủ Python chạy trên địa chỉ nội bộ 127.0.0.1 và hai trang web viết bằng HTML, CSS và JavaScript thuần. Máy chủ gọi trực tiếp các thành phần của hệ thống thực nghiệm: prompt đầu vào D, các phương pháp zero-shot và phản hồi thực thi, và hàm thực thi SQL (mục 3.3.3). Vì vậy câu trả lời trong ứng dụng được tạo đúng như trong các thí nghiệm ở Chương 4.

Ứng dụng dùng được hai loại mô hình: mô hình nhỏ chạy ngay trên máy Mac qua MLX, hoặc bất kỳ endpoint nào tương thích OpenAI, chẳng hạn vLLM phục vụ Qwen2.5-Coder-7B hay mô hình SFT. API key chỉ nằm trong bộ nhớ của máy chủ, không gửi lại trình duyệt. Câu SQL do mô hình sinh ra phải bắt đầu bằng SELECT hoặc WITH và được chạy ở chế độ chỉ đọc với các giới hạn ở Bảng 5.1.

**Bảng 5.1.** Các tham số vận hành mặc định của ViSQL

| Thành phần | Giá trị |
|:---|:---|
| Mô hình | MLX trên máy (Qwen2.5-Coder-3B, Qwen3.5-0.8B) hoặc endpoint tương thích OpenAI |
| Giải mã | Tham lam (temperature = 0), tối đa 512 token |
| Phản hồi thực thi | Chế độ người dùng: PHTT bản cuối kèm mô tả cột. Chế độ nhà phát triển: chọn một trong bảy cấu hình của thang phản hồi (mục 4.3.2) |
| Thực thi SQL | Chỉ SELECT/WITH, chỉ đọc, tối đa 5 giây và 100 dòng |
| Cơ sở dữ liệu | 80 cơ sở dữ liệu SQLite của ViBIRD (69 của phần train, 11 của tập kiểm tra) |
| Câu hỏi và kiến thức ngoài | Mỗi phần tối đa 1.500 ký tự, xử lý lần lượt từng câu |

## 5.2. CHẾ ĐỘ NGƯỜI DÙNG

![Hình 5.1. Chế độ người dùng: một cuộc trò chuyện nhiều lượt](hinh/hinh-5-1-che-do-nguoi-dung.png)

*Hình 5.1. Chế độ người dùng: một cuộc trò chuyện nhiều lượt*

Chế độ người dùng được thiết kế như một chatbot thông thường (Hình 5.1). Mỗi đoạn chat gắn với một cơ sở dữ liệu, được chọn khi mở đoạn chat mới, nên đổi đoạn chat là đổi cơ sở dữ liệu. Lịch sử các đoạn chat nằm ở cột bên trái và được lưu ngay trong trình duyệt.

Giữa người dùng và đường ống sinh SQL có một lớp hội thoại. Với mỗi tin nhắn, một lượt gọi mô hình quyết định tin nhắn có cần truy vấn dữ liệu hay không, dựa trên lược đồ rút gọn và khoảng tám lượt hội thoại gần nhất:

- **Cần truy vấn** (hỏi một con số, danh sách, so sánh…): tin nhắn được viết lại thành một câu hỏi đứng riêng đủ nghĩa. Chẳng hạn sau câu “Có bao nhiêu đoàn tàu chạy theo hướng đông?”, tin nhắn “Còn hướng tây thì sao?” được hiểu là “Có bao nhiêu đoàn tàu chạy theo hướng tây?”, và ứng dụng hiện dòng “Đã hiểu là…” để người dùng kiểm tra. Câu hỏi này đi qua đúng cấu hình tốt nhất của báo cáo, PHTT bản cuối kèm toàn bộ mô tả cột, rồi mô hình viết câu trả lời tiếng Việt từ các dòng kết quả. Bảng kết quả, số lần hệ thống đã tự sửa truy vấn và câu SQL vẫn được giữ bên dưới để đối chiếu.
- **Không cần truy vấn** (lời chào, hỏi lược đồ, hỏi về câu SQL vừa chạy…): mô hình trả lời như một chatbot, dựa trên lược đồ và các lượt trước, kể cả câu SQL và vài dòng kết quả của chúng. Mô hình được dặn không nêu số liệu không có trong các kết quả trước, và mỗi câu trả lời loại này có nút “Truy vấn dữ liệu cho câu này” phòng khi lớp hội thoại phân loại sai.

Khi phân vân, lớp hội thoại chọn truy vấn, vì trả lời một câu hỏi dữ liệu mà không truy vấn là cách dễ bịa số nhất. Người dùng cũng có thể ép bằng lệnh /sql hoặc /chat. Mọi lượt gọi của lớp hội thoại và lượt viết câu trả lời chỉ có trong ứng dụng, không thuộc các thí nghiệm ở Chương 4, còn phần sinh SQL thì giữ nguyên. Khi câu SQL chạy được nhưng vẫn có dấu hiệu đáng ngờ sau vòng sửa (mục 3.4.1), như phép đếm trả về 0 hay điều kiện lọc bằng chuỗi tiếng Việt, ứng dụng hiện một dòng cảnh báo.

![Hình 5.2. Ô chat: gõ “/” ở giữa câu để mở danh sách lệnh](hinh/hinh-5-2-o-chat.png)

*Hình 5.2. Ô chat: gõ “/” ở giữa câu để mở danh sách lệnh*

Ô chat (Hình 5.2) gom các thao tác phụ để giao diện gọn:

- **Lệnh gạch chéo.** Gõ “/” ở bất kỳ đâu trong câu để hiện danh sách lệnh: /sql và /chat ép cách trả lời, /evidence thêm kiến thức ngoài cho câu hỏi đang gõ (cách nhập kiến thức ngoài như trong ViBIRD mà không cần thêm ô nhập riêng), /new mở đoạn chat mới.
- **Nút +** mở menu gồm kết nối mô hình qua API key (URL, tên mô hình, khóa), thêm kiến thức ngoài và xem lược đồ.
- **Chọn mô hình** ở bên phải ô chat, đổi giữa các mô hình chạy trên máy và endpoint đã kết nối.

![Hình 5.3. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ](hinh/hinh-5-3-luoc-do.png)

*Hình 5.3. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ*

Nút Lược đồ ở góc phải mở sơ đồ của cơ sở dữ liệu (Hình 5.3): mỗi bảng là một khối liệt kê cột, kiểu dữ liệu, khóa chính và khóa ngoại, và các khóa ngoại được vẽ thành đường nối giữa đúng hai cột. Người dùng kéo, phóng to và sắp lại các bảng, và khi di chuột vào một bảng thì các đường nối của bảng đó được tô đậm.

## 5.3. CHẾ ĐỘ NHÀ PHÁT TRIỂN

Chế độ nhà phát triển dành cho việc trình bày và kiểm tra phương pháp. Người dùng chọn một trong bảy cấu hình của thang phản hồi (từ zero-shot tới PHTT bản cuối, và tự xem lại), bật hoặc tắt mô tả cột, rồi xem ba tab: Kết quả, So sánh SQL (lần thử đầu đặt cạnh câu sau vòng sửa) và Nhật ký thực thi (từng câu SQL đã thử, phản hồi của SQLite, gợi ý giá trị, gợi ý lược đồ, chẩn đoán nguyên nhân và toàn bộ thông điệp gửi mô hình).

![Hình 5.4. Chế độ nhà phát triển: lần thử đầu và câu SQL sau vòng sửa](hinh/hinh-5-4-che-do-nha-phat-trien.png)

*Hình 5.4. Chế độ nhà phát triển: lần thử đầu và câu SQL sau vòng sửa*

![Hình 5.5. Nhật ký thực thi: gợi ý giá trị và chẩn đoán đã gửi cho mô hình](hinh/hinh-5-5-nhat-ky-thuc-thi.png)

*Hình 5.5. Nhật ký thực thi: gợi ý giá trị và chẩn đoán đã gửi cho mô hình*

Các hình minh họa lấy từ một lượt chạy với mô hình DeepSeek V4 Flash qua API, câu hỏi “Liệt kê mã các đoàn tàu chạy theo hướng đông.” trên cơ sở dữ liệu Đoàn tàu (Hình 5.4). Ở lần thử đầu, mô hình lọc direction = 'đông' và nhận về 0 dòng. Nhật ký thực thi (Hình 5.5) cho thấy thông điệp gửi lại mô hình: gợi ý giá trị báo cột trains.direction không có 'đông' mà chỉ lưu 'east', 'west', và chẩn đoán cho biết riêng điều kiện đó đã không khớp dòng nào. Ở lần thử thứ hai, mô hình đổi thành direction = 'east' và trả về 10 đoàn tàu. Đây là loại lỗi có dấu hiệu mà PHTT sửa được (mục 4.4.1).

## 5.4. ĐÁNH GIÁ ỨNG DỤNG

Để kiểm tra ứng dụng sau khi tích hợp, nhóm kết nối ViSQL với cấu hình tốt nhất của Chương 4: Gemma 4 E4B kèm adapter SFT (checkpoint 1022, α = 16), phục vụ bằng vLLM ở bf16 trên một GPU L4. Một script đánh giá gọi trực tiếp các hàm của chế độ người dùng, nên mỗi câu đi đúng luồng như khi người dùng gõ vào khung chat: bộ định tuyến, PHTT kèm mô tả cột, rồi bước viết câu trả lời. Đánh giá gồm hai phần.

**Phần 1: câu hỏi dữ liệu.** Nhóm chọn ngẫu nhiên 30 câu của tập kiểm tra, phân tầng theo độ khó (18 dễ, 9 trung bình, 3 khó, gần với tỷ lệ của cả tập). Prompt mà ViSQL gửi cho mô hình trùng từng byte với prompt của lượt chạy SFT + PHTT trên tập kiểm tra ở cả 30 câu. Bảng 5.2 tóm tắt kết quả.

**Bảng 5.2.** Kết quả của ViSQL trên 30 câu của tập kiểm tra

| Chỉ số | Kết quả |
|:---|:---|
| EX ở lần sinh đầu | 19/30 (63,3%) |
| EX sau PHTT, câu hỏi giữ nguyên | 20/30 (66,7%), lượt thực nghiệm trên cùng 30 câu cũng 20/30 |
| EX của toàn luồng (câu hỏi đã qua bộ định tuyến) | 21/30 (70,0%) |
| Câu kích hoạt vòng sửa | 5/30, sửa đúng 1 câu, không làm sai câu nào |
| Số lần gọi mô hình để sinh SQL | Trung bình 1,30, tối đa 3 |
| Thời gian từ lúc hỏi tới lúc có câu trả lời | Trung vị 5,8 giây, tối đa 26,5 giây |
| Thời gian theo trường hợp | Không kích hoạt: trung vị 5,6 giây. Có kích hoạt: trung vị 11,5 giây |

*Ghi chú: thời gian gồm bước định tuyến (trung vị 1,5 giây), PHTT và bước viết câu trả lời. 30 câu là mẫu nhỏ, nên bảng này dùng để kiểm tra ứng dụng hoạt động như hệ thống thực nghiệm, không thay cho số liệu ở Chương 4.*

Ứng dụng tái hiện đúng hệ thống thực nghiệm: 27/30 câu SQL cuối trùng hoàn toàn với lượt thực nghiệm, và EX bằng nhau. Hai câu đổi kết quả theo hai chiều ngược nhau, do vLLM không hoàn toàn tất định giữa các phiên và giữa hai loại GPU (L4 so với L40S). Với người dùng, mỗi câu hỏi mất khoảng 6 giây, và gấp đôi khi phải qua vòng sửa.

Bộ định tuyến xếp đúng cả 30 câu vào nhóm truy vấn dữ liệu, nhưng viết lại 21 câu dù câu gốc đã đầy đủ. Phần lớn chỉ đổi cách diễn đạt. Ba câu đổi kết quả: hai câu từ sai thành đúng và một câu từ đúng thành sai. Ở câu sai, “khách hàng thanh toán bằng euro” bị viết lại thành “khách hàng có Segment là 'Euro'”, trong khi tiền tệ nằm ở cột Currency. Dòng “Đã hiểu là…” trên giao diện giúp người dùng nhận ra trường hợp này.

**Phần 2: hội thoại nhiều lượt.** Nhóm soạn 4 đoạn hội thoại trên 4 cơ sở dữ liệu của tập kiểm tra, tổng cộng 20 tin nhắn có nhãn đúng: 9 tin nhắn trò chuyện (chào hỏi, cảm ơn, hỏi lược đồ, nhờ giải thích câu SQL hoặc kết quả vừa có) và 11 câu hỏi dữ liệu, trong đó 4 câu hỏi tiếp như “Còn quận Fresno thì sao?” hay “Trong số đó có bao nhiêu người là nữ?”. Bộ định tuyến phân loại đúng 20/20 tin nhắn. Cả 4 câu hỏi tiếp được viết lại thành câu độc lập đúng ý, chẳng hạn “Trong số 234 siêu anh hùng có mắt màu xanh dương, có bao nhiêu người là nữ?”. Mỗi tin nhắn mất trung vị 3,5 giây.

Điểm yếu quan sát được nằm ở bước viết câu trả lời. Với câu “Quận nào có nhiều tài khoản nhất?”, câu SQL trả về mã quận nhưng câu trả lời không nêu mã đó. Ở một câu của phần 1, bước này không trả về nội dung nên ứng dụng chỉ hiện bảng kết quả. Bảng kết quả và câu SQL luôn hiện kèm câu trả lời, nên người dùng vẫn đối chiếu được.

## 5.5. GIỚI HẠN CỦA ỨNG DỤNG

- Mô hình chạy trên máy chỉ có 0,8–3 tỉ tham số, nhỏ hơn các mô hình đã đánh giá ở Chương 4. Muốn có chất lượng như mục 5.4 phải kết nối endpoint phục vụ mô hình SFT trên GPU.
- Ứng dụng chỉ làm việc với tệp SQLite có sẵn, chưa cho tải cơ sở dữ liệu khác hay kết nối PostgreSQL, MySQL.
- Bộ định tuyến hay viết lại cả câu hỏi đã đầy đủ và đôi khi làm đổi nghĩa (mục 5.4). Dòng “Đã hiểu là…”, nút truy vấn lại và hai lệnh /sql, /chat giúp người dùng phát hiện và sửa. Đánh giá ở mục 5.4 còn nhỏ (30 câu và 20 tin nhắn do nhóm soạn).
- Câu SQL chạy được không có nghĩa là đúng. Khi dùng thật không có SQL chuẩn, nên lỗi im lặng (mục 4.4) vẫn có thể lọt qua và người dùng cần đối chiếu câu SQL với kết quả.

---

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. KẾT QUẢ ĐẠT ĐƯỢC

Đề tài xây dựng quy trình đánh giá Text-to-SQL tiếng Việt trên ViBIRD. Nhóm lựa chọn mô hình, cấu hình phản hồi, checkpoint và hệ số LoRA trên tập kiểm định. Phân tích lỗi trong đợt khảo sát ban đầu trên tập kiểm tra đã gợi ý hai dấu hiệu dùng để kiểm tra kết quả bất thường (mục 3.8.1). Trên quy trình đó, nhóm đánh giá hai hướng cải thiện độc lập cho mô hình mở cỡ nhỏ: phản hồi thực thi lúc suy luận và tinh chỉnh có giám sát bằng LoRA, trên cùng hai mô hình và cùng một thiết lập đo. Bốn câu hỏi nghiên cứu được trả lời như sau.

- **RQ1 (năng lực zero-shot, khoảng cách ngôn ngữ và hai loại lỗi).** Trên tập kiểm định, EX của 12 mô hình mở trải từ 22,87% đến 58,80%. Qwen2.5-Coder-7B và Gemma 4 E4B dẫn đầu, còn mô hình mới hơn chưa chắc tốt hơn. Trên tập kiểm tra, zero-shot đạt 46,28% (Qwen) và 54,24% (Gemma), và thứ hạng giữa hai mô hình đảo chiều so với tập kiểm định, vì tập kiểm định chỉ có 7 cơ sở dữ liệu. Câu hỏi tiếng Việt thấp hơn câu hỏi tiếng Anh gốc 6,45 điểm ở Qwen và 2,61 điểm ở Gemma (p ≤ 0,013), chủ yếu do khó nối câu hỏi tiếng Việt với tên cột và giá trị tiếng Anh. Khoảng 26% câu của tập kiểm tra là lỗi im lặng, tức câu SQL chạy ra dữ liệu sai mà không có dấu hiệu nào.
- **RQ2 (phản hồi thực thi sửa được gì).** PHTT tăng EX từ 46,28% lên 52,28% ở Qwen và từ 54,24% lên 61,54% ở Gemma (p < 10<sup>−27</sup>), không làm sai câu nào, với 1,27–1,36 lần gọi mỗi câu. Báo lỗi hoặc báo kết quả rỗng đóng góp nhiều nhất (+2,42 và +3,65 điểm), kiểm tra kết quả đáng ngờ đứng thứ hai (+1,56 và +2,41 điểm), gợi ý giá trị thêm khoảng 1,2–1,4 điểm, còn gợi ý lược đồ và chẩn đoán nguyên nhân không thay đổi EX có ý nghĩa. Câu không sửa được có hai nguồn: lỗi im lặng không kích hoạt vòng sửa, và trong nhóm được kích hoạt mô hình chỉ sửa đúng 22,0% (Qwen) và 36,5% (Gemma). Mức tăng đến từ thông tin thực thi chứ không từ việc gọi thêm. Tự xem lại tốn gấp đôi lượt gọi mà làm giảm EX ở Qwen và chỉ tăng 1,56 điểm ở Gemma. Few-shot cũng không giúp Qwen và làm Gemma giảm 2,81 điểm.
- **RQ3 (SFT thay đổi gì).** Tinh chỉnh LoRA trên 8.162 mẫu tăng EX lên 53,46% ở Qwen (+7,18 điểm) và 57,56% ở Gemma (+3,32 điểm). SFT giảm mạnh lỗi thực thi (câu SQL lỗi ở lần đầu từ 181 xuống 87 ở Qwen) và gần như loại bỏ chuỗi tiếng Việt trong SQL, nhưng không chọn lọc. Mô hình đúng thêm 219 và 126 câu, đồng thời làm sai 109 và 75 câu vốn đúng. SFT có sửa được một phần lỗi im lặng (112 câu ở Qwen, 68 câu ở Gemma) nhưng cũng tạo ra lỗi im lặng mới với số lượng tương đương, nên tỷ lệ lỗi im lặng gần như không đổi (26,47% → 26,34% và 25,75% → 25,03%).
- **RQ4 (kết hợp hai hướng).** PHTT vẫn tăng thêm 4,56 điểm trên Qwen-SFT và 6,32 điểm trên Gemma-SFT mà không làm sai câu nào, đạt 58,02% và 63,89%, cao nhất ở cả hai mô hình. Trên mô hình SFT, PHTT còn tốn ít token hơn trên mô hình gốc vì ít câu cần sửa hơn. Chi phí thêm của SFT là một lần huấn luyện 4,9–8,0 giờ trên một GPU A100.

Hai hướng bổ sung cho nhau. PHTT an toàn nhưng chỉ chạm tới câu có dấu hiệu lỗi. SFT chạm tới mọi câu, sửa được cả lỗi im lặng, nhưng cũng làm hỏng một phần câu vốn đúng. Sau cả hai, khoảng một phần tư tập kiểm tra vẫn là lỗi im lặng, vì chưa có cách phát hiện câu SQL chạy được nhưng sai nghĩa khi không có đáp án.

Ngoài ra, nhóm xây dựng ứng dụng web cục bộ ViSQL dùng lại đúng prompt, vòng lặp phản hồi và hàm thực thi chỉ đọc của hệ thống thực nghiệm, để minh họa quá trình tự sửa SQL với câu hỏi tiếng Việt. Khi kết nối với Gemma-SFT, ViSQL cho cùng EX với hệ thống thực nghiệm trên 30 câu của tập kiểm tra, trả lời trong khoảng 6 giây mỗi câu, và phân loại đúng 20/20 tin nhắn của các đoạn hội thoại thử (mục 5.4).

## 2. ƯU ĐIỂM VÀ HẠN CHẾ

**Ưu điểm.**

- **Đánh giá tái lập và công bằng.** Mọi lựa chọn (mô hình, cấu hình phản hồi, checkpoint, hệ số α) được làm trên tập kiểm định. Tập kiểm tra chỉ chạy một lần cho mỗi cấu hình cuối, không lọc câu nào. Mọi lần gọi mô hình và chạy SQL đều được lưu, nên mọi bảng ở Chương 4 tính lại được từ nhật ký. Mỗi so sánh có khoảng tin cậy 95% và kiểm định McNemar.
- **PHTT an toàn và rẻ.** PHTT không cần huấn luyện, không gọi thêm mô hình để tạo phản hồi và không làm sai câu nào vốn đúng trên tập kiểm tra, với 1,27–1,36 lần gọi mỗi câu. PHTT dùng được cho cả mô hình gốc lẫn mô hình SFT.
- **Kết quả tốt với mô hình nhỏ.** SFT kết hợp PHTT đạt 58,02% (Qwen) và 63,89% (Gemma), cao nhất ở cả hai mô hình, với mô hình mở dưới 10 tỉ tham số chạy trên một GPU.
- **Giải thích được vì sao mỗi hướng có ích.** Phân tích theo loại lỗi cho thấy PHTT sửa lỗi lộ ra khi chạy, SFT sửa cả lỗi im lặng nhưng cũng làm sai câu đúng, nên hai hướng bổ sung cho nhau.

**Hạn chế.**

- **Phản hồi thực thi không thấy lỗi ngữ nghĩa.** Lỗi im lặng không kích hoạt vòng sửa, ở cả mô hình gốc lẫn mô hình SFT (mục 4.4.2).
- **SFT có tác dụng phụ.** SFT làm sai 109 câu (Qwen) và 75 câu (Gemma) vốn đúng, phần lớn thành lỗi im lặng, và làm một số cơ sở dữ liệu giảm EX (financial giảm 4,72 điểm ở Gemma). Nguyên nhân chưa được phân tích ở mức từng truy vấn.
- **SFT chỉ thử một công thức.** Hai mô hình dùng chung một công thức (r = 16, 2 epoch, SFT trực tiếp) và chỉ chọn checkpoint và hệ số α, chưa thử dữ liệu sinh có lọc hay các siêu tham số khác. Mức tăng của Gemma-SFT trên tập kiểm tra (+3,32 điểm) thấp hơn nhiều so với trên tập kiểm định (+7,26 điểm).
- **Tập kiểm định chỉ có 7 cơ sở dữ liệu.** Các quyết định so trên cùng một mô hình (cấu hình phản hồi) chuyển sang tập kiểm tra tốt, nhưng xếp hạng giữa các mô hình thì không: Qwen2.5-Coder-7B dẫn trên tập kiểm định nhưng thua Gemma ở 9/11 cơ sở dữ liệu của tập kiểm tra ở zero-shot và ở cả 11/11 sau PHTT.
- **EX chấm sai một số câu trả lời chấp nhận được.** Ví dụ, nhãn 'Có'/'Không' thay cho 'YES'/'NO' bị tính là sai. Báo cáo chưa có phân tích lỗi thủ công để đo tỷ lệ những trường hợp như vậy.
- **Giới hạn của dữ liệu và hạ tầng.** BIRD không công bố tập test nên mọi kết quả cuối đo trên tập kiểm tra. Tập này có 7 câu đáp án không hoàn toàn tất định và toàn bộ được dịch bằng mô hình mở. vLLM cũng không hoàn toàn tất định giữa các phiên (lệch tới 0,3–0,4 điểm), và đề tài chỉ xét mô hình mở ≤ 10B đã tắt chế độ suy nghĩ.

## 3. HƯỚNG PHÁT TRIỂN

- Tìm cách giảm số câu SFT làm sai: phân tích từng câu bị làm sai, thử hạng LoRA và số epoch khác, và thử lấy mẫu có lọc theo kết quả thực thi (rejection sampling) để tạo thêm dữ liệu huấn luyện.
- Kết hợp phản hồi với sinh nhiều ứng viên rồi chọn theo kết quả thực thi, để chạm tới nhóm câu chạy ra dữ liệu nhưng sai mà không có dấu hiệu đáng ngờ nào.
- Nâng tỷ lệ sửa đúng trong nhóm được kích hoạt, hiện mới 22–37%. Thông điệp chi tiết hơn (chẩn đoán nguyên nhân) không giúp, nên hướng hợp lý hơn là dùng mô hình tự sửa tốt hơn (như Gemma) làm bộ sửa cho câu do mô hình khác sinh ra.
- Chọn mô hình trên tập kiểm định có nhiều cơ sở dữ liệu hơn, và phân tích thủ công một mẫu câu sai để đo phần EX chấm sai câu trả lời chấp nhận được.
- Thử học tăng cường với phần thưởng từ kết quả thực thi, theo hướng của SQL-R1 và Arctic-Text2SQL-R1, và so sánh chế độ suy nghĩ có giới hạn token với cách “viết nhanh rồi sửa bằng phản hồi”.
- Phát triển ViSQL: kết nối PostgreSQL và MySQL, hỗ trợ hội thoại nhiều lượt và dùng mô hình SFT kèm phản hồi thực thi.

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

### A.1. Prompt ở Điều kiện A

Tin nhắn hệ thống, dùng chung cho mọi mô hình:

```text
You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. The question may be in Vietnamese; table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.
```

Tin nhắn người dùng ở chế độ zero-shot:

```text
Database schema:
<DDL các bảng và khóa ngoại đọc từ sqlite_master>

External knowledge: <kiến thức ngoài tiếng Việt (bỏ qua dòng này nếu rỗng)>

Question: <câu hỏi tiếng Việt>
```

Tin nhắn người dùng ở chế độ few-shot (3 ví dụ ngẫu nhiên). Lược đồ được đặt lên đầu để tận dụng bộ nhớ đệm tiền tố của vLLM:

```text
Database schema:
<DDL cơ sở dữ liệu hiện tại>

Examples of questions and their SQL queries, on other databases:

Question: <câu hỏi mẫu 1>
External knowledge: <kiến thức ngoài mẫu 1 (nếu có)>
SQL: <SQL chuẩn mẫu 1>

... (tổng cộng 3 ví dụ) ...

Now write the query for the database above.

External knowledge: <kiến thức ngoài hiện tại (nếu có)>

Question: <câu hỏi hiện tại>
```

### A.2. Prompt đầu vào D

Đầu vào D dùng cho mọi kết quả trên tập kiểm tra và cho dữ liệu SFT. So với Điều kiện A, tin nhắn hệ thống bỏ câu “The question may be in Vietnamese;”, và tin nhắn người dùng có thêm khối mô tả cột cùng dòng kiến thức ngoài luôn hiện diện:

```text
Database schema:
<DDL các bảng và khóa ngoại đọc từ sqlite_master>

Column descriptions:
<mô tả tiếng Anh cho từng bảng.cột đã xác thực từ metadata.jsonl>

External knowledge: <kiến thức ngoài hoặc "Not provided." / "Không có thông tin.">

Question: <câu hỏi tiếng Việt>
```

### A.3. Thông điệp của các cấu hình

Mọi thông điệp đều tất định, không dùng thêm mô hình và không đọc SQL chuẩn. Cấu hình tự xem lại gửi cùng một lời nhắc rà soát cho mọi câu, không kèm kết quả chạy:

```text
Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.
```

Các cấu hình PHTT dựng thông điệp theo trạng thái của lần chạy. Cấu hình + báo lỗi/rỗng gửi phần mô tả trạng thái, cấu hình + gợi ý giá trị thêm khối gợi ý giá trị, và PHTT đầy đủ thêm khối gợi ý lược đồ:

- Khi lỗi: “I executed your query on the database and it failed: <lỗi SQLite>”, kèm khối gợi ý lược đồ nếu lỗi liên quan đến tên, rồi yêu cầu sửa câu SQL.
- Khi quá hạn: “I executed your query on the database and it did not finish within 30 seconds. Write a more efficient query.”
- Khi rỗng hoặc toàn NULL: “It ran but returned 0 rows.” (hoặc “returned only NULL”), kèm khối gợi ý giá trị nếu có, rồi yêu cầu kiểm tra giá trị lọc và phép nối, cho phép giữ nguyên câu cũ nếu chắc chắn đáp án rỗng.

### A.4. Hai vết phản hồi trên tập kiểm tra

Hai ví dụ dưới đây lấy từ nhật ký của Qwen2.5-Coder-7B với PHTT đầy đủ trên tập kiểm tra, trong đợt chạy với prompt chưa có mô tả cột.

**Ví dụ 1: gợi ý giá trị** (bird-dev-00011, california_schools). Câu hỏi: “Đối với trường có điểm trung bình cao nhất trong bài kiểm tra SAT ở môn Reading, số lượng FRPM cho học sinh từ 5 đến 17 tuổi là bao nhiêu?”. Lần thử đầu trả về 0 dòng vì cột rtype không lưu chuỗi 'Reading':

```text
SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
WHERE T2.rtype = 'Reading' ORDER BY T2.AvgScrRead DESC LIMIT 1
```

Thông điệp phản hồi gửi lại mô hình:

```text
I executed your query on the database. It ran but returned 0 rows.

Literals in your query that do not match the stored values:
- satscores.rtype has no value 'Reading'. Stored values include: 'D', 'S'.

Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
```

Lần thử thứ hai chạy được, trả về 1 dòng và khớp SQL chuẩn:

```text
SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
WHERE T2.rtype = 'S' ORDER BY T2.AvgScrRead DESC LIMIT 1
```

**Ví dụ 2: gợi ý lược đồ** (bird-dev-00012, california_schools). Câu hỏi: “Vui lòng liệt kê các mã trường có tổng số học sinh vượt quá 500.”, với kiến thức ngoài cho biết tổng số học sinh là `Enrollment (K-12)` + `Enrollment (Ages 5-17)`. Ở lần thử đầu, mô hình tự thay khoảng trắng và dấu ngoặc bằng dấu gạch dưới:

```text
SELECT CDSCode FROM frpm
WHERE Enrollment_K_12 + Enrollment_Ages_5_17 > 500
```

Thông điệp phản hồi gửi lại mô hình:

```text
I executed your query on the database and it failed:
OperationalError: no such column: Enrollment_K_12

About the names in the error, from the database schema:
- No table has a column named Enrollment_K_12. Similar names: Enrollment (K-12) (frpm); enroll12 (satscores).

Fix the query so that it answers the question. Return only the SQL query inside a ```sql code block.
```

Lần thử thứ hai chạy được và khớp SQL chuẩn:

```text
SELECT CDSCode FROM frpm
WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500
```

### A.5. Quy tắc tra cứu và chẩn đoán lỗi

**Gợi ý giá trị.** Mỗi truy vấn thăm dò có giới hạn 5 giây.

- Tìm tối đa 5 hằng chuỗi trong các phép so sánh với cột (=, !=, LIKE không có ký tự đại diện, phần tử đầu của IN) và xác định cột tương ứng, kể cả khi cột viết qua bí danh bảng.
- Nếu chuỗi đã có trong cột thì bỏ qua. Nếu không, tìm giá trị gần nhất theo thứ tự: trùng khi bỏ qua hoa/thường và khoảng trắng, rồi giá trị chứa chuỗi đó, rồi giá trị gần giống về ký tự. Nếu vẫn không có, đưa tối đa 5 giá trị mẫu của cột để mô hình thấy cách mã hóa.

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

Các lỗi về tên bảng hoặc cột đã có gợi ý lược đồ nên hệ thống chỉ lưu mã chẩn đoán tương ứng. Thông điệp lần lượt gồm trạng thái thực thi, gợi ý lược đồ, bằng chứng chẩn đoán, gợi ý giá trị và yêu cầu sửa truy vấn. Các phần không có thông tin được bỏ qua.

### A.6. Khảo sát cấu hình phản hồi từ nhật ký

**Bảng A.3.** Các lựa chọn khảo sát trên tập kiểm định

| Thành phần | Các giá trị đã thử | Cấu hình được chọn |
|:---|:---|:---|
| Điều kiện kích hoạt | error ⊂ empty ⊂ always | empty (lỗi, quá hạn, rỗng, toàn NULL) |
| Gợi ý giá trị | bật / tắt | bật |
| Gợi ý lược đồ | bật / tắt | bật |
| Kết quả đáng ngờ | tắt / một số 0 / chuỗi tiếng Việt / chia số nguyên | một số 0 và chuỗi tiếng Việt |
| Chẩn đoán nguyên nhân | bật / tắt | bật |
| Số dòng kết quả gửi kèm | 0–5 | 0 |
| Số vòng sửa tối đa | 0–4 | 2 |

Ở mức error, hệ thống chỉ yêu cầu sửa khi truy vấn lỗi hoặc quá hạn. Mức empty bổ sung trường hợp kết quả rỗng và toàn NULL. Mức always còn yêu cầu mô hình xem lại các truy vấn có trạng thái ok.

Khi các cấu hình chỉ khác điều kiện dừng và có cùng thông điệp cho mọi lượt trước khi dừng, nhóm có thể đánh giá cấu hình hẹp hơn từ nhật ký của cấu hình rộng hơn. Chẳng hạn, nếu lần đầu truy vấn trả về 0 dòng, cấu hình error dừng ngay ở lần này dù cấu hình empty tiếp tục sửa. Với giới hạn ít lượt sửa hơn, nhóm áp dụng lại quy tắc chọn truy vấn cuối cùng trên phần nhật ký tương ứng.

Ở Điều kiện A, cấu hình rộng nhất dùng mức always, tối đa 5 dòng kết quả và 4 lượt sửa. Nhóm kiểm tra quy tắc suy ra cấu hình con bằng kiểm thử đơn vị. Phép phân tích này dùng lại các dự đoán đã ghi nhận trong cùng lượt chạy. Hai lượt chạy độc lập vẫn có thể cho kết quả khác nhau (mục 4.1). Khi thay đổi nội dung phản hồi hoặc bổ sung điều kiện có thể tạo ra một lượt sửa mới, nhóm chạy riêng cấu hình đó.

## PHỤ LỤC B. CẤU HÌNH 12 MÔ HÌNH ỨNG VIÊN

Cả 12 mô hình được ghim phiên bản trọng số, chạy bằng vLLM 0.34.0 (bf16) trên một GPU NVIDIA L4 24 GB, giải mã tham lam với tối đa 1.024 token và tắt chế độ suy nghĩ ở mọi mô hình có hỗ trợ.

**Bảng B.1.** Cấu hình phục vụ vLLM của 12 mô hình ứng viên

| Tên mô hình | Hugging Face ID | Revision | Ngữ cảnh tối đa | Cờ vLLM / tham số request riêng | Ghi chú điều chỉnh kỹ thuật |
|:---|:---|:---|:---:|:---|:---|
| qwen2.5-coder-7b | Qwen/Qwen2.5-Coder-7B-Instruct | c03e6d3582 | 16.384 | Mặc định | Chạy trực tiếp, không cần điều chỉnh |
| gemma-4-e4b | google/gemma-4-E4B-it | 4ecc2ba63b | 8.192 | --language-model-only, --max-num-seqs 64, --max-num-batched-tokens 2048, --kv-cache-memory-bytes 3221225472, enable_thinking: false | Cấp cố định 3 GiB KV cache để tránh profiler giữ 5,2 GB. Sửa regex extract_sql khớp ```sqlite trước ```sql |
| qwen3.5-9b | Qwen/Qwen3.5-9B | c202236235 | 16.384 | --reasoning-parser qwen3, --language-model-only, --max-num-seqs 64, enable_thinking: false | Kiến trúc lai linear-attention giới hạn số chuỗi đồng thời trên 24 GB |
| qwen3-8b | Qwen/Qwen3-8B | b968826d9c | 16.384 | enable_thinking: false | Tắt suy nghĩ qua chat_template_kwargs |
| seed-coder-8b | ByteDance-Seed/Seed-Coder-8B-Instruct | 1c5af72afa | 16.384 | Mặc định | Chạy trực tiếp, không cần điều chỉnh |
| gemma-2-9b | google/gemma-2-9b-it | 11c9b309ab | 3.072 | gpu_memory_utilization: 0.97, --max-num-seqs 64, --max-num-batched-tokens 2048, merge_system: true | 9,2B bf16 còn ít VRAM cho KV cache. Template không nhận vai system nên ghép vào đầu user |
| ministral-3-8b | mistralai/Ministral-3-8B-Instruct-2512-BF16 | f6fae97957 | 16.384 | --language-model-only | Phục vụ chỉ nhánh ngôn ngữ của bản đa phương thức |
| granite-4.2-8b | ibm-granite/granite-4.2-8b | a704214412 | 16.384 | gpu_memory_utilization: 0.95, enable_thinking: false | Tăng tỷ lệ VRAM lên 0,95 để đủ 2,5 GB KV cache cho ngữ cảnh 16k |
| nemotron-nano-9b-v2 | nvidia/NVIDIA-Nemotron-Nano-9B-v2 | 6533e8de2c | 16.384 | --trust-remote-code, --mamba-ssm-cache-dtype float32, --max-num-seqs 64, system_suffix: " /no_think" | Template bỏ qua enable_thinking, cần gắn thẻ /no_think vào cuối tin nhắn hệ thống |
| exaone-3.5-7.8b | LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct | 553ea250b9 | 16.384 | --trust-remote-code | Cần cho phép mã kiến trúc tùy biến của LG AI Research |
| olmo-3-7b | allenai/Olmo-3-7B-Instruct | 6e5971d9eb | 16.384 | Mặc định | Thay thế Llama 3.1 8B (repo gated). Ghi nhận 3 câu bị cắt ở 1.024 token |
| phi-4-mini | microsoft/Phi-4-mini-instruct | cfbefacb99 | 16.384 | Mặc định | Mô hình nhỏ nhất (3,8B), tốc độ sinh cao nhất trên L4 |

## PHỤ LỤC C. KẾT QUẢ Ở ĐIỀU KIỆN A VÀ KẾT QUẢ CHI TIẾT TRÊN TẬP KIỂM TRA

Trước khi có đầu vào D, hai mô hình gốc được đánh giá trên tập kiểm tra ở Điều kiện A (prompt không có mô tả cột, vLLM bf16 trên L4, giới hạn 30 giây khi chạy) theo thang thông tin L0–L4. L0 là zero-shot. L1 gọi lại mọi câu với lời nhắc tự xem lại. L2 gọi lại chỉ những câu lỗi, rỗng hoặc toàn NULL với cùng lời nhắc. L3 báo cho mô hình biết câu đó có vấn đề mà không nêu chi tiết. L4 là PHTT cơ bản (lỗi SQLite, gợi ý giá trị, gợi ý lược đồ). Các lượt này được chấm lại như mọi kết quả trên tập kiểm tra (mục 4.1). Bảng C.1 giữ lại các kết quả này, Bảng C.2 tóm tắt các kết quả phụ khác ở Điều kiện A. Các kết luận rút ra từ chúng trùng với kết quả chính ở mục 4.3: phần quyết định là nội dung thông điệp, few-shot không giúp, và câu hỏi tiếng Việt thấp hơn tiếng Anh.

**Bảng C.1.** EX (%) trên tập kiểm tra theo thang thông tin L0–L4 (Điều kiện A)

| Mô hình | L0 | L1 | L2 | L3 | L4 | L4 − L0 | Gọi/câu (L4) |
|:---|:---:|:---:|:---:|:---:|:---:|---:|:---:|
| Qwen2.5-Coder-7B | 47,59 | 46,61<br>(18/34) | 48,50<br>(13/0) | 49,15<br>(23/0) | 51,63<br>(60/0) | +4,04 | 1,30 |
| Gemma 4 E4B | 51,43 | 53,52<br>(58/24) | 53,32<br>(31/0) | 54,69<br>(50/0) | 56,65<br>(84/0) | +5,22 | 1,24 |

*Trong ngoặc: số câu sửa đúng / số câu làm sai so với lần thử đầu trong cùng lượt chạy. Ở Điều kiện A, L0 là một lượt chạy zero-shot riêng. L1 tốn 2,10–2,28 lần gọi mỗi câu, L2–L4 tốn 1,19–1,30.*

**Bảng C.2.** Các kết quả phụ trên tập kiểm tra ở Điều kiện A, EX (%)

| So sánh | Qwen2.5-Coder-7B | Gemma 4 E4B |
|:---|:---:|:---:|
| Few-shot (3 ví dụ ngẫu nhiên) / L0 | 44,78 / 47,59 (p = 0,005) | 48,63 / 51,43 (p = 0,004) |
| Few-shot + L4 / L4 | 50,78 / 51,63 (p = 0,39) | 55,87 / 56,65 (p = 0,43) |
| Tiếng Anh / tiếng Việt, L0 | 52,80 / 47,59 | 54,56 / 51,43 |
| Tiếng Anh / tiếng Việt, L4 | 57,37 / 51,63 | 59,52 / 56,65 |
| L4 chỉ báo lỗi/rỗng, so với L0 (cùng phiên) | +2,80 điểm | +3,85 điểm |
| Thêm gợi ý giá trị (cùng phiên) | +1,04 điểm (p = 0,002) | +1,17 điểm (p = 0,003) |
| Thêm gợi ý lược đồ (cùng phiên) | khoảng +0,5 điểm (p = 0,077) | khoảng +0,5 điểm (p = 0,057) |

Các bảng C.3–C.5 phân rã EX (%) trên 1.534 câu của tập kiểm tra ở Điều kiện A. “Qwen” và “Gemma” là Qwen2.5-Coder-7B và Gemma 4 E4B với câu hỏi tiếng Việt (vi) hoặc tiếng Anh gốc (en). Ở các bảng này, L0 là lượt chạy zero-shot riêng. Phân rã theo độ khó và theo loại câu SQL với đầu vào D ở mục 4.4.3 và 4.4.1.

**Bảng C.3.** EX (%) theo loại câu SQL trên tập kiểm tra (Điều kiện A)

| Loại câu SQL | Số câu | Qwen<br>vi L0 | Qwen<br>vi L4 | Qwen<br>en L0 | Qwen<br>en L4 | Gemma<br>vi L0 | Gemma<br>vi L4 | Gemma<br>en L0 | Gemma<br>en L4 |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| JOIN | 843 | 49,11 | 53,38 | 54,80 | 60,38 | 52,19 | 57,30 | 57,89 | 63,23 |
| JOIN_ORDER | 160 | 40,62 | 45,62 | 48,75 | 53,12 | 45,62 | 55,62 | 41,88 | 49,38 |
| AGG_ONLY | 150 | 64,00 | 66,00 | 66,67 | 70,00 | 61,33 | 63,33 | 66,67 | 67,33 |
| NESTED | 123 | 34,96 | 37,40 | 38,21 | 39,02 | 39,02 | 44,72 | 37,40 | 42,28 |
| SELECT_WHERE | 119 | 51,26 | 57,14 | 53,78 | 61,34 | 59,66 | 66,39 | 62,18 | 68,91 |
| GROUP_BY | 76 | 32,89 | 35,53 | 36,84 | 36,84 | 43,42 | 46,05 | 42,11 | 44,74 |
| ORDER_LIMIT | 49 | 44,90 | 48,98 | 51,02 | 53,06 | 55,10 | 57,14 | 48,98 | 53,06 |
| GROUP_HAVING | 11 | 27,27 | 36,36 | 45,45 | 45,45 | 36,36 | 36,36 | 45,45 | 45,45 |
| SET_OP | 3 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 |
| **Tổng** | **1.534** | **47,59** | **51,63** | **52,80** | **57,37** | **51,43** | **56,65** | **54,56** | **59,52** |

**Bảng C.4.** EX (%) theo cơ sở dữ liệu trên tập kiểm tra (Điều kiện A)

| Cơ sở dữ liệu (db_id) | Số câu | Qwen<br>vi L0 | Qwen<br>vi L4 | Qwen<br>en L0 | Qwen<br>en L4 | Gemma<br>vi L0 | Gemma<br>vi L4 | Gemma<br>en L0 | Gemma<br>en L4 |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| california_schools | 89 | 24,72 | 30,34 | 34,83 | 38,20 | 25,84 | 32,58 | 25,84 | 33,71 |
| card_games | 191 | 43,46 | 47,64 | 50,26 | 56,02 | 44,50 | 50,26 | 50,26 | 57,07 |
| codebase_community | 186 | 54,84 | 58,60 | 57,53 | 61,83 | 54,30 | 60,75 | 60,22 | 66,67 |
| debit_card_specializing | 64 | 34,38 | 39,06 | 46,88 | 50,00 | 57,81 | 62,50 | 56,25 | 62,50 |
| european_football_2 | 129 | 57,36 | 61,24 | 66,67 | 67,44 | 62,02 | 65,89 | 62,02 | 64,34 |
| financial | 106 | 38,68 | 42,45 | 38,68 | 43,40 | 42,45 | 53,77 | 40,57 | 47,17 |
| formula_1 | 174 | 40,80 | 45,98 | 44,25 | 50,57 | 45,40 | 48,85 | 45,98 | 50,57 |
| student_club | 158 | 66,46 | 68,99 | 70,89 | 74,68 | 63,29 | 65,82 | 68,35 | 70,25 |
| superhero | 129 | 79,07 | 85,27 | 78,29 | 85,27 | 76,74 | 84,50 | 80,62 | 86,82 |
| thrombosis_prediction | 163 | 34,36 | 38,65 | 42,94 | 47,85 | 47,85 | 52,15 | 57,67 | 60,12 |
| toxicology | 145 | 35,86 | 37,24 | 40,69 | 44,83 | 42,76 | 45,52 | 42,07 | 46,90 |

**Bảng C.5.** EX (%) theo độ khó trên tập kiểm tra (Điều kiện A)

| Mức độ khó | Số câu | Qwen<br>vi L0 | Qwen<br>vi L4 | Qwen<br>en L0 | Qwen<br>en L4 | Gemma<br>vi L0 | Gemma<br>vi L4 | Gemma<br>en L0 | Gemma<br>en L4 |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| simple | 925 | 55,14 | 59,03 | 60,76 | 65,30 | 57,30 | 62,05 | 59,68 | 64,11 |
| moderate | 464 | 37,28 | 40,52 | 42,67 | 46,34 | 44,61 | 49,78 | 46,98 | 53,02 |
| challenging | 145 | 32,41 | 40,00 | 34,48 | 42,07 | 35,86 | 44,14 | 46,21 | 51,03 |

## PHỤ LỤC D. TÊN CÁC TẬP DỮ LIỆU VÀ CÁC CÂU BỊ LOẠI

Bảng D.1 đối chiếu tên các tập trong báo cáo với tên gốc của ViBIRD và tên dùng trong mã nguồn, thư mục kết quả. Mọi bước loại câu chỉ áp dụng trên phần train của ViBIRD (mục 3.2), còn tập kiểm tra giữ nguyên. Danh sách từng câu và lý do được lưu trong kho mã nguồn (splits/vibird_train.json và tệp loại trừ của dữ liệu SFT).

**Bảng D.1.** Tên các tập dữ liệu

| Tên trong báo cáo | Tên gốc trong ViBIRD | Tên trong mã nguồn | Số câu | Số CSDL |
|:---|:---|:---|:---:|:---:|
| Tập huấn luyện | train (một phần) | fit (dữ liệu SFT: vibird_sft_vi) | 8.270 (8.162 cho SFT) | 62 |
| Tập kiểm định | train (một phần) | tune, thư mục vibird-train.tune-* | 551 | 7 |
| Tập kiểm tra | dev | dev, thư mục vibird-dev-* | 1.534 | 11 |
| (bị loại, mục 3.2.2) | train (một phần) | excluded trong splits/vibird_train.json | 607 | — |

**Bảng D.2.** Các câu bị loại khỏi phần train trước khi chia tập huấn luyện và tập kiểm định

| Nhóm lý do loại | Số câu | Tỷ lệ trên tập nguồn (%) | Đặc điểm chính |
|:---|:---:|:---:|:---|
| SQL chuẩn báo lỗi thực thi SQLite (OperationalError) | 350 | 3,71 | Tập trung 330 câu tại retail_world (sai tên bảng Order Details, EmployeeTerritories hoặc sai tên cột CompanyName, Salary) |
| SQL chuẩn vượt quá thời gian 30 giây (timeout) | 125 | 1,33 | Truy vấn ghép bảng lớn hoặc thiếu chỉ mục làm mất ổn định đánh giá |
| Giá trị lọc trong SQL chuẩn lệch định dạng lưu trữ | 103 | 1,09 | Chênh chữ hoa/thường ('Russell' vs 'RUSSELL'), thiếu hậu tố .0 ở mốc thời gian, hoặc thiếu dấu \ trong đường dẫn |
| SQL chuẩn đọc bảng không có dòng dữ liệu nào | 25 | 0,27 | Chủ yếu bảng mountain (22 câu) và Customer (3 câu) rỗng |
| Chạy lại SQL chuẩn không ổn định (timeout lần hai) | 4 | 0,04 | Không đảm bảo kết quả tham chiếu tái lập |
| **Tổng số câu bị loại bước chia tập** | **607** | **6,44** | **Còn lại 8.821 câu hợp lệ (551 câu kiểm định + 8.270 câu huấn luyện)** |

**Bảng D.3.** Các câu bị loại thêm khi đóng gói dữ liệu SFT

| Giai đoạn kiểm tra | Lý do loại | Số câu |
|:---|:---|:---:|
| Sàng lọc SQL nguồn | Câu hỏi và SQL có điểm cần xác minh ngữ nghĩa/cấu trúc | 66 |
| Sàng lọc SQL nguồn | Giá trị hằng trong SQL chưa có căn cứ từ câu hỏi hoặc kiến thức ngoài | 18 |
| Sàng lọc SQL nguồn | Kiến thức ngoài (evidence) tiếng Anh không hợp lệ | 12 |
| Sàng lọc SQL nguồn | Trùng hoàn toàn cả đầu vào và SQL chuẩn | 4 |
| Sàng lọc SQL nguồn | Cùng đầu vào tiếng Anh nhưng gán SQL chuẩn khác nhau | 2 |
| Sàng lọc SQL nguồn | Chưa xác nhận lại được SQL chuẩn khi chạy lại (kết quả rỗng) | 1 |
| Sàng lọc SQL nguồn | Chưa xác nhận lại được SQL chuẩn khi chạy lại (lệch tập kết quả) | 1 |
| Kiểm tra bản tiếng Việt | Cùng đầu vào tiếng Việt nhưng gán SQL chuẩn khác nhau | 4 |
| **Tổng số câu bị loại bước đóng gói SFT** | **8 lý do tự động kiểm chứng** | **108** |
