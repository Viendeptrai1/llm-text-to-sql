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

---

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

---

# CHƯƠNG 1: TỔNG QUAN

## 1.1. BÀI TOÁN TEXT-TO-SQL

Text-to-SQL là bài toán chuyển một câu hỏi ngôn ngữ tự nhiên *q*, cùng lược đồ *S* của cơ sở dữ liệu và có thể kèm một đoạn kiến thức ngoài *e* mô tả quy ước nghiệp vụ, thành một câu SQL *ŷ* sao cho khi chạy trên cơ sở dữ liệu *D*, *ŷ* trả về đúng câu trả lời cho *q*. Khó khăn của bài toán nằm ở ba bước:

- **Liên kết lược đồ** (schema linking): tìm đúng bảng và cột ứng với các thực thể trong câu hỏi, nhất là khi tên cột viết tắt hoặc khác ngôn ngữ với câu hỏi.
- **Dựng cấu trúc truy vấn:** chọn phép nối theo khóa ngoại, điều kiện lọc, gộp nhóm, truy vấn lồng và biểu thức điều kiện.
- **Khớp giá trị lưu trữ** (value grounding): chuyển ràng buộc trong câu hỏi thành đúng chuỗi hoặc mã có trong cơ sở dữ liệu, chẳng hạn “trường học trực tuyến” ứng với `Virtual = 'F'`.

Bảng 1.1 là một mẫu thật trong ViBIRD dev có đủ cả ba bước trên.

**Bảng 1.1.** Một mẫu Text-to-SQL tiếng Việt trong ViBIRD dev (cơ sở dữ liệu california_schools)

| Thành phần | Nội dung |
|:---|:---|
| Câu hỏi (q) | *Có bao nhiêu trường có điểm trung bình môn Toán lớn hơn 400 trong kỳ SAT và chỉ là trường học trực tuyến?* |
| Kiến thức ngoài (e) | *Chỉ là trường học trực tuyến ám chỉ* `Virtual = 'F'` |
| Lược đồ rút gọn (S) | `satscores(cds, AvgScrMath, ...), schools(CDSCode, School, Virtual, ...)` |
| SQL chuẩn | `SELECT COUNT(DISTINCT T2.School) FROM satscores AS T1 INNER JOIN schools AS T2 ON T1.cds = T2.CDSCode WHERE T2.Virtual = 'F' AND T1.AvgScrMath > 400` |

## 1.2. CÁC BỘ DỮ LIỆU TEXT-TO-SQL

**Spider** (Yu et al., 2018) là bộ dữ liệu lớn đầu tiên chia tập theo cơ sở dữ liệu, gồm 10.181 câu hỏi trên 200 cơ sở dữ liệu, buộc mô hình làm việc với lược đồ chưa từng thấy. Tuy nhiên, phần lớn cơ sở dữ liệu của Spider nhỏ, tên cột rõ nghĩa và dữ liệu khá sạch.

**BIRD** (Li et al., 2023) gần với dữ liệu vận hành thực tế hơn: 12.751 cặp câu hỏi–SQL trên 95 cơ sở dữ liệu lớn thuộc 37 lĩnh vực, với giá trị không chuẩn hóa, tên cột có khoảng trắng hoặc viết tắt (kèm tệp mô tả cột) và nhiều câu hỏi cần kiến thức ngoài (evidence). Tập dev của BIRD gồm 1.534 câu trên 11 cơ sở dữ liệu, chia ba mức độ khó; tập test được giữ kín.

Với tiếng Việt, **ViText2SQL** (Nguyen et al., 2020) dịch thủ công Spider, kể cả tên bảng và tên cột, sang tiếng Việt. Cách này hợp với cơ sở dữ liệu thuần Việt nhưng không phản ánh tình huống phổ biến là người dùng hỏi bằng tiếng Việt trên cơ sở dữ liệu đặt tên bằng tiếng Anh. **ViBIRD** (hoadm/vibird) đi theo hướng ngược lại: giữ nguyên cơ sở dữ liệu, tên cột, giá trị và mô tả cột tiếng Anh của BIRD, chỉ dịch câu hỏi và kiến thức ngoài. Tập train được dịch bởi người, GPT và mô hình mở; tập dev được dịch hoàn toàn bằng mô hình mở. Bảng 1.2 so sánh các bộ dữ liệu này.

**Bảng 1.2.** So sánh các bộ dữ liệu Text-to-SQL liên quan

| Bộ dữ liệu | Câu hỏi | Lược đồ và giá trị | Train / Dev | Số CSDL | Kiến thức ngoài |
|:---|:---|:---|:---:|:---:|:---:|
| Spider (2018) | Anh | Anh | 8.659 / 1.034 | 200 | Không |
| ViText2SQL (2020) | Việt | Việt (đã dịch) | 6.831 / 954 | 200 | Không |
| BIRD (2023) | Anh | Anh | 9.428 / 1.534 | 95 | Có |
| **ViBIRD (dùng trong đề tài)** | **Việt** | **Anh (giữ nguyên)** | **9.428 / 1.534** | **80 công bố** | **Có** |

*Ghi chú: 80 cơ sở dữ liệu công bố của BIRD và ViBIRD gồm 69 ở train và 11 ở dev; 15 cơ sở dữ liệu còn lại thuộc tập test ẩn.*

## 1.3. MÔ HÌNH NGÔN NGỮ LỚN CHO TEXT-TO-SQL

Các phương pháp dùng LLM chia thành hai hướng. Hướng thứ nhất dùng kỹ thuật prompt trên mô hình có sẵn. DIN-SQL (Pourreza & Rafiei, 2023) chia bài toán thành liên kết lược đồ, phân loại độ khó, sinh SQL và tự sửa, đạt 50,72% EX trên BIRD dev với GPT-4; DAIL-SQL (Gao et al., 2024) khảo sát cách biểu diễn câu hỏi và cách chọn ví dụ few-shot, đạt 54,76%. Các hệ thống này phụ thuộc vào mô hình thương mại cỡ lớn và tốn nhiều token.

Hướng thứ hai tinh chỉnh mô hình mở. CodeS (Li et al., 2024) tiền huấn luyện thêm trên dữ liệu SQL rồi tinh chỉnh có giám sát, đạt 57,00% trên BIRD dev với bản 7B. Các mô hình mở mới như Qwen2.5-Coder (Hui et al., 2024) và Gemma 4 (Gemma Team, 2026) sinh SQL khá tốt ngay ở cỡ 4–8 tỉ tham số, và có thể tinh chỉnh trên một GPU bằng LoRA (Hu et al., 2022) hoặc QLoRA (Dettmers et al., 2023).

## 1.4. PHẢN HỒI THỰC THI TRONG CÁC NGHIÊN CỨU TRƯỚC

Vì câu SQL chạy được trực tiếp trên cơ sở dữ liệu, nhiều công trình đã dùng kết quả thực thi, cả lúc suy luận lẫn lúc huấn luyện. Lúc suy luận có ba cơ chế tiêu biểu:

- **Giải mã có hướng dẫn bằng thực thi** (Wang et al., 2018): chạy thử từng phần câu SQL trong tìm kiếm chùm và loại sớm các nhánh lỗi hoặc rỗng; cách này phải can thiệp vào quá trình giải mã của mô hình.
- **Chọn theo đồng thuận kết quả thực thi** (MBR-Exec, Shi et al., 2022): sinh nhiều ứng viên, chạy tất cả rồi chọn câu có kết quả trùng với nhiều ứng viên nhất; hiệu quả nhưng nhân chi phí lên theo số ứng viên.
- **Tự sửa dựa trên phản hồi** (Self-Debugging, Chen et al., 2024): gửi lại cho mô hình thông báo lỗi hoặc kết quả chạy để mô hình sửa qua nhiều vòng.

Huang et al. (2024) lưu ý rằng LLM hiện nay chưa tự sửa suy luận ổn định khi không có tín hiệu kiểm chứng bên ngoài; mức cải thiện chủ yếu đến khi có phản hồi đáng tin cậy từ trình biên dịch hoặc cơ sở dữ liệu. Lúc huấn luyện, tín hiệu thực thi được dùng để lọc lời giải tự sinh (STaR, Zelikman et al., 2022) hoặc làm phần thưởng cho học tăng cường; SQL-R1 (Ma et al., 2025) và Arctic-Text2SQL-R1 (Yao et al., 2025) đạt 67,10% và 70,47% EX trên BIRD dev tiếng Anh với mô hình 7B–32B và chuỗi suy luận dài.

Trên BIRD, các hệ thống nhiều tác tử ghép các cơ chế này với việc đọc dữ liệu thật. MAC-SQL (Wang et al., 2025) có tác tử Refiner chạy thử câu SQL và sửa khi gặp lỗi. CHESS (Talaei et al., 2024) và CodeS (Li et al., 2024) truy xuất giá trị lưu trong cơ sở dữ liệu theo từ khóa của câu hỏi để đưa vào prompt trước khi sinh SQL. Các hệ thống này đo trên câu hỏi tiếng Anh và báo cáo kết quả của cả hệ thống, ít tách riêng phần đóng góp của nội dung phản hồi.

Phương pháp phản hồi của đề tài thuộc nhánh tự sửa và kế thừa hai ý tưởng trên: kích hoạt cả khi câu SQL chạy được nhưng trả về rỗng hoặc toàn NULL, và kèm gợi ý giá trị, gợi ý lược đồ lấy từ cơ sở dữ liệu. Điểm đề tài bổ sung không nằm ở từng thành phần mà ở cách đánh giá: một thang đối chứng tách nội dung phản hồi khỏi việc gọi thêm mô hình, để kiểm tra nhận định của Huang et al. (2024) trên Text-to-SQL tiếng Việt; phép đo kết hợp với tinh chỉnh QLoRA; và phân tích loại lỗi mà mỗi hướng sửa được.

## 1.5. TEXT-TO-SQL TIẾNG VIỆT VÀ KHOẢNG TRỐNG NGHIÊN CỨU

Nghiên cứu Text-to-SQL tiếng Việt dùng LLM còn ít. ViText2SQL (Nguyen et al., 2020) dùng kiến trúc encoder–decoder trước thời LLM, trên cơ sở dữ liệu đã dịch hoàn toàn sang tiếng Việt. Gần đây, Dinh & Tran (2026) đề xuất ViR², một cách chọn ví dụ few-shot hai giai đoạn kết hợp ngữ nghĩa và cú pháp cho prompt Text-to-SQL tiếng Việt. Từ đó, nhóm nhận thấy ba khoảng trống trên ViBIRD:

- Chưa có bảng so sánh thống nhất nhiều mô hình mở cỡ nhỏ thế hệ mới trong bối cảnh câu hỏi tiếng Việt, lược đồ tiếng Anh, cùng phép đo khoảng cách Việt–Anh trên từng câu hỏi.
- Chưa rõ phản hồi thực thi giúp được bao nhiêu trên ViBIRD so với tự xem lại và few-shot, và từng thành phần của phản hồi đóng góp bao nhiêu.
- Chưa có thực nghiệm cho thấy sau khi tinh chỉnh QLoRA trên dữ liệu tiếng Việt, phản hồi thực thi còn mang lại thêm lợi ích hay không, và hai hướng này sửa cùng hay khác loại lỗi.

---

# CHƯƠNG 2: CƠ SỞ LÝ THUYẾT

Chương này tóm tắt các kiến thức nền được dùng ở Chương 3 và Chương 4.

## 2.1. MÔ HÌNH NGÔN NGỮ LỚN VÀ MÔ HÌNH CHỈ DẪN

Các LLM dùng để sinh mã và SQL hiện nay chủ yếu là Transformer chỉ có bộ giải mã (decoder-only), dự đoán token tiếp theo dựa trên toàn bộ ngữ cảnh trước đó:

$$
P\left(x_1,\ldots,x_T\right) = \prod_{t=1}^{T} P_\theta\left(x_t \mid x_{<t}\right)
$$

Mô hình được tiền huấn luyện trên kho văn bản và mã nguồn lớn, sau đó tinh chỉnh theo chỉ dẫn (instruction tuning) để làm theo yêu cầu, chẳng hạn chỉ trả về một khối mã SQL. Mô hình chỉ dẫn nhận đầu vào là danh sách tin nhắn có vai trò system, user và assistant, được ghép thành chuỗi token theo mẫu hội thoại riêng của từng mô hình; một số mô hình như Gemma 2 không nhận vai system, nên nội dung hệ thống phải ghép vào tin nhắn user.

Nhiều mô hình phát hành 2025–2026 (Qwen3, Qwen3.5, Gemma 4, Granite 4.2, Nemotron Nano v2) có chế độ suy nghĩ, sinh chuỗi lập luận trước câu trả lời. Chế độ này làm tăng mạnh số token và thời gian, và khiến việc so sánh với mô hình không có chế độ này kém công bằng. Đề tài tắt chế độ suy nghĩ ở mọi mô hình để so sánh ở cùng ngân sách sinh và tách riêng tác dụng của phản hồi thực thi.

## 2.2. GIẢI MÃ THAM LAM VÀ ĐỘNG CƠ PHỤC VỤ VLLM

Giải mã tham lam (greedy decoding) luôn chọn token có xác suất cao nhất ở mỗi bước:

$$
\hat{x}_t = \operatorname*{arg\,max}_{v \in V} P_\theta\left(v \mid x_{<t}\right)
$$

Cách giải mã này không có yếu tố ngẫu nhiên, nên kết quả tái lập được và cho phép suy ra cấu hình con từ cùng một nhật ký chạy (mục 3.4.4). Để chạy hàng nghìn câu hỏi trên một GPU 24 GB, đề tài dùng vLLM (Kwon et al., 2023): bộ nhớ đệm khóa–giá trị được quản lý theo trang (PagedAttention), và phần prompt chung giữa các câu cùng cơ sở dữ liệu được tính một lần (prefix caching). Khi vLLM gom nhiều yêu cầu thành batch động, thứ tự phép cộng số thực thay đổi nhẹ giữa các lần chạy, nên ngay cả giải mã tham lam cũng không hoàn toàn tất định; độ lệch đo được giữa hai lần chạy độc lập là tối đa 0,3–0,4 điểm EX.

## 2.3. KỸ THUẬT PROMPT CHO TEXT-TO-SQL

Chất lượng SQL sinh ra phụ thuộc nhiều vào những gì được đưa vào prompt:

- **Lược đồ dạng DDL:** các câu lệnh CREATE TABLE lấy trực tiếp từ cơ sở dữ liệu, giữ tên bảng, tên cột, kiểu dữ liệu, khóa chính và khóa ngoại. Dạng này gần với mã SQL mà mô hình đã thấy khi tiền huấn luyện.
- **Mô tả cột:** trên BIRD, nhiều cột có tên viết tắt khó đoán (chẳng hạn `A2` là tên quận). Thêm mô tả cột từ tệp CSV của cơ sở dữ liệu giúp liên kết lược đồ, đổi lại prompt dài gấp đôi (trung bình từ khoảng 960 lên khoảng 1.920 token trên tập kiểm tra).
- **Kiến thức ngoài:** đoạn chú thích nghiệp vụ đi kèm câu hỏi, giải thích công thức hoặc quy ước giá trị.
- **Zero-shot và few-shot:** zero-shot chỉ có chỉ dẫn, lược đồ, kiến thức ngoài và câu hỏi; few-shot thêm k cặp câu hỏi–SQL đã có lời giải làm ví dụ.

## 2.4. TINH CHỈNH HIỆU QUẢ THAM SỐ: LORA VÀ QLORA

Tinh chỉnh toàn bộ một mô hình 7 tỉ tham số đòi hỏi lưu trọng số, gradient và trạng thái bộ tối ưu, vượt bộ nhớ của GPU cỡ trung. LoRA (Hu et al., 2022) giữ nguyên ma trận trọng số gốc W<sub>0</sub> ∈ ℝ<sup>d×k</sup> và chỉ huấn luyện một cập nhật hạng thấp:

$$
W = W_0 + \frac{\alpha}{r} BA
$$

trong đó B ∈ ℝ<sup>d×r</sup>, A ∈ ℝ<sup>r×k</sup> với hạng r ≪ min(d, k), và α là hệ số tỉ lệ. B được khởi tạo bằng 0 nên ở bước đầu mô hình giữ nguyên hành vi ban đầu. QLoRA (Dettmers et al., 2023) kết hợp LoRA với ba kỹ thuật tiết kiệm bộ nhớ: lượng tử hóa trọng số gốc xuống kiểu 4-bit NF4, lượng tử hóa kép các hằng số tỉ lệ, và tính toán ở bfloat16 trên các adapter gắn vào mọi phép chiếu tuyến tính của tầng chú ý và tầng truyền thẳng.

Trong Text-to-SQL, prompt (lược đồ, mô tả cột) dài hơn nhiều so với câu SQL cần học. Vì vậy hàm mất mát chỉ tính trên các token của câu SQL và token kết thúc; toàn bộ prompt bị che:

$$
\mathcal{L}(\varphi) = -\frac{1}{\sum_{i \in \mathcal{B}} |T_i|} \sum_{i \in \mathcal{B}} \sum_{t \in T_i} \log P_{\theta_0,\varphi}\left(y_{i,t} \mid x_i, y_{i,<t}\right)
$$

với φ là tham số LoRA, T<sub>i</sub> là các vị trí token SQL của mẫu i trong một lần tích lũy gradient ℬ. Chuẩn hóa theo tổng số token có nhãn của cả lần tích lũy giúp câu SQL ngắn và dài được tính trọng số như nhau theo token.

## 2.5. ĐỘ ĐO EXECUTION ACCURACY (EX)

Một câu hỏi có thể được trả lời đúng bằng nhiều câu SQL khác nhau, nên so khớp chuỗi dễ chấm sai câu đúng. Đề tài dùng độ chính xác thực thi (EX) theo định nghĩa của BIRD (Li et al., 2023): câu dự đoán ŷ đúng khi và chỉ khi cả ŷ và SQL chuẩn y đều chạy thành công trên cơ sở dữ liệu D và trả về cùng tập các dòng:

$$
\mathrm{EX}(\hat{y}, y, D) = \mathbb{1}\left[\mathrm{exec}(\hat{y}, D)\ \text{chạy được} \wedge \mathrm{set}(\mathrm{exec}(\hat{y}, D)) = \mathrm{set}(\mathrm{exec}(y, D))\right]
$$

- Thứ tự dòng và dòng trùng lặp được bỏ qua, nhưng thứ tự cột được giữ: trả về (A, B) thay vì (B, A) bị tính là sai.
- Mẫu số luôn là toàn bộ tập đánh giá: câu thiếu dự đoán, lỗi hoặc quá thời gian đều bị tính sai.
- Khác với cách chấm bằng bộ cơ sở dữ liệu tổng hợp của Spider (Zhong et al., 2020), BIRD và đề tài chạy trên đúng cơ sở dữ liệu của từng câu hỏi, nên EX của đề tài tương thích với cách chấm của BIRD.

Ngoài EX, báo cáo dùng thêm tỷ lệ SQL chạy được (không lỗi, dù đúng hay sai) và tỷ lệ SQL lỗi, để tách lỗi kỹ thuật (sai cú pháp, sai tên) khỏi lỗi ngữ nghĩa (chạy ra dữ liệu nhưng sai đáp án).

EX chấm theo kiểu đúng hoặc sai, nên một câu chỉ thừa một cột cũng bị tính sai như một câu sai hoàn toàn. Để thấy câu sai cách đáp án bao xa, báo cáo dùng thêm **Soft F1** của bộ BIRD Mini-Dev, cài lại đúng theo mã chấm chính thức. Sau khi bỏ dòng trùng, dòng thứ i của kết quả dự đoán được so với dòng thứ i của kết quả chuẩn theo thứ tự SQLite trả về. Trong mỗi cặp dòng, số giá trị của dòng dự đoán có mặt trong dòng chuẩn (không xét thứ tự cột), chia cho số cột của dòng chuẩn, được cộng vào tp; phần giá trị chỉ có ở dòng dự đoán cộng vào fp, phần chỉ có ở dòng chuẩn cộng vào fn; mỗi dòng thừa ở một bên cộng 1 vào fp hoặc fn. Khi đó P = tp/(tp + fp), R = tp/(tp + fn) và:

$$
\text{Soft F1} = \frac{2PR}{P + R}
$$

Soft F1 bằng 1 khi cả hai kết quả đều rỗng và bằng 0 khi câu dự đoán lỗi hoặc quá thời gian. Báo cáo lấy trung bình trên toàn tập đánh giá. Đây là độ đo phụ; mọi kết luận vẫn dựa trên EX.

## 2.6. KIỂM ĐỊNH THỐNG KÊ

Vì tập đánh giá hữu hạn (551 câu của tập kiểm định, 1.534 câu của tập kiểm tra), báo cáo dùng hai công cụ thống kê. Với một tỷ lệ quan sát p̂ = k/n, khoảng tin cậy Wilson 95% (Wilson, 1927) với z = 1,96 là:

$$
\frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}
$$

Khác với xấp xỉ chuẩn, khoảng Wilson luôn nằm trong [0, 1] và vẫn đúng khi cỡ mẫu nhỏ hoặc tỷ lệ gần 0% hay 100%, như ở các nhóm độ khó hay loại câu SQL ít mẫu.

Khi so sánh hai phương pháp A và B trên cùng tập câu hỏi, kết quả hai bên tương quan mạnh, nên so hai khoảng tin cậy độc lập là quá bảo thủ. Kiểm định McNemar chính xác (McNemar, 1947) chỉ xét các câu hai bên bất đồng: b là số câu chỉ B đúng (sửa đúng) và c là số câu chỉ A đúng (làm sai). Dưới giả thuyết hai phương pháp như nhau, b tuân theo phân phối nhị thức Binomial(b + c; 0,5), và giá trị p hai phía là:

$$
p = \min\left(1;\ 2\sum_{i=0}^{\min(b,c)} \binom{b+c}{i}\, 0{,}5^{\,b+c}\right)
$$

Báo cáo dùng ngưỡng p < 0,05 và luôn ghi kèm cặp (b, c), để người đọc thấy cả độ lớn thực tế lẫn mức tin cậy thống kê của mỗi khác biệt.

---

# CHƯƠNG 3: PHƯƠNG PHÁP

Chương này mô tả hệ thống thực nghiệm và hai hướng cải thiện mô hình mở cỡ nhỏ cho Text-to-SQL tiếng Việt: phản hồi thực thi lúc suy luận (mục 3.4) và tinh chỉnh có giám sát bằng QLoRA (mục 3.6). Hai hướng được thiết kế độc lập, nên có thể đo riêng từng hướng và đo khi kết hợp. Các phương pháp đối chứng ở mục 3.5 dùng chung hạ tầng với phản hồi thực thi.

## 3.1. TỔNG QUAN HỆ THỐNG

Mỗi lần chạy đi qua cùng một quy trình (Hình 3.1). Với mỗi câu hỏi, hệ thống dựng prompt từ câu hỏi, kiến thức ngoài và lược đồ của cơ sở dữ liệu, gọi mô hình để sinh SQL, có thể chạy thử SQL và gửi phản hồi lại cho mô hình, rồi ghi câu SQL cuối cùng cùng toàn bộ nhật ký. Sau đó, bộ chấm chạy câu SQL dự đoán và SQL chuẩn trên cùng cơ sở dữ liệu để tính EX. Mô hình đã tinh chỉnh được dùng bằng cách nạp adapter QLoRA vào mô hình gốc; mọi bước còn lại giữ nguyên.

![Hình 3.1. Kiến trúc hệ thống với hai hướng cải thiện](hinh/hinh-3-1-kien-truc-he-thong.png)

*Hình 3.1. Kiến trúc hệ thống với hai hướng cải thiện*

Hệ thống tuân theo ba nguyên tắc:

- **Một hàm chạy SQL duy nhất.** Mọi câu SQL, dù để tạo phản hồi hay để chấm điểm, đều đi qua cùng một hàm (mục 3.2), nên điều mô hình thấy trong vòng sửa khớp với điều bộ chấm thấy.
- **Không đọc SQL chuẩn khi suy luận.** SQL chuẩn chỉ dùng ở bước chấm EX và khi đóng gói dữ liệu huấn luyện từ tập huấn luyện. Phản hồi chỉ dựa trên cơ sở dữ liệu và chính câu SQL mô hình vừa viết.
- **Lưu đủ nhật ký thô.** Mỗi lần gọi mô hình (prompt, câu trả lời, số token, thời gian) và mỗi lần chạy SQL (trạng thái, thông báo lỗi, số dòng, gợi ý đã gửi) đều được lưu, nên mọi phân tích ở Chương 4 tính lại được từ nhật ký mà không cần gọi lại mô hình. Câu nào thiếu dự đoán vẫn nằm trong mẫu số và bị tính sai.

## 3.2. THỰC THI SQL AN TOÀN

SQL do mô hình sinh ra được coi là đầu vào không đáng tin: có thể sai cú pháp, gọi nhầm tên hoặc tạo phép nối chéo chạy rất lâu. Hàm thực thi mở cơ sở dữ liệu SQLite ở chế độ chỉ đọc, nên mọi lệnh ghi hay sửa lược đồ đều bị từ chối, và chỉ chạy câu lệnh đầu tiên. Giới hạn thời gian được thực hiện bằng một hàm kiểm tra tiến trình mà SQLite gọi định kỳ; truy vấn quá hạn bị ngắt mà không phải dừng chương trình. Mọi kết quả (thành công, lỗi hay quá hạn) được trả về dưới cùng một cấu trúc gồm các dòng, tên cột và thông báo lỗi nguyên văn của SQLite, thay vì ném ngoại lệ. Khi chạy để tạo phản hồi, số dòng đọc về được giới hạn để một truy vấn thiếu điều kiện lọc không làm tràn bộ nhớ.

## 3.3. BASELINE ZERO-SHOT

Baseline zero-shot gọi mô hình đúng một lần với hai tin nhắn. Tin nhắn hệ thống giữ bằng tiếng Anh cho mọi mô hình và nói rõ đặc thù của ViBIRD: câu hỏi có thể bằng tiếng Việt, còn tên bảng, tên cột và giá trị phải giữ đúng như trong lược đồ:

> You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. The question may be in Vietnamese; table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.

Tin nhắn người dùng gồm bốn phần: lược đồ dưới dạng các câu lệnh CREATE TABLE lấy trực tiếp từ tệp SQLite (giữ khóa chính, khóa ngoại và tên cột có khoảng trắng); khối mô tả cột; kiến thức ngoài tiếng Việt nếu có; và câu hỏi. Khối mô tả cột lấy từ các tệp CSV đi kèm cơ sở dữ liệu của BIRD, gồm tên đầy đủ, ý nghĩa, định dạng và cách mã hóa giá trị của từng cột; mọi cột có mô tả đều được đưa vào, không chọn lọc theo SQL chuẩn. Báo cáo gọi prompt này là **đầu vào D**. Đầu vào D dùng chung cho mọi mô hình và mọi cấu hình trong các kết quả trên tập kiểm tra, và trùng từng byte với prompt dùng khi huấn luyện Qwen-SFT. Các bước sàng lọc mô hình và thiết kế phản hồi trên tập kiểm định (mục 4.2 và 4.3) được làm trước, với prompt chưa có khối mô tả cột. Mẫu prompt đầy đủ ở Phụ lục A.

Vì mô hình đôi khi kèm lời giải thích, câu SQL được tách theo quy tắc cố định: lấy khối mã cuối cùng nếu có; nếu không, lấy đoạn bắt đầu từ WITH hoặc SELECT; sau đó giữ câu lệnh đầu tiên. Nếu không tách được, dự đoán là chuỗi rỗng và bị chấm sai.

## 3.4. PHẢN HỒI THỰC THI LÚC SUY LUẬN

Phương pháp thuộc nhóm tự sửa lỗi dựa trên phản hồi từ môi trường thực thi (Chen et al., 2024), với ba điểm thiết kế riêng cho cơ sở dữ liệu kiểu BIRD. Thứ nhất, vòng sửa được kích hoạt không chỉ khi SQLite báo lỗi mà cả khi truy vấn chạy được nhưng trả về 0 dòng, toàn NULL, hoặc trả về kết quả đáng ngờ. Thứ hai, thông điệp phản hồi kèm gợi ý giá trị và gợi ý lược đồ lấy trực tiếp từ cơ sở dữ liệu. Thứ ba, hệ thống chẩn đoán nguyên nhân thất bại bằng các truy vấn thăm dò, chẳng hạn điều kiện lọc hay phép nối nào làm mất hết dòng. Phần tạo phản hồi hoàn toàn tất định, không gọi thêm mô hình và không đọc SQL chuẩn. Báo cáo gọi cấu hình cuối cùng, gồm đủ các thành phần trên, là **PHTT**.

Cả hai thành phần đều có tiền lệ: tác tử Refiner của MAC-SQL (Wang et al., 2025) chạy thử SQL và sửa khi gặp lỗi, còn CodeS (Li et al., 2024) và CHESS (Talaei et al., 2024) truy xuất giá trị lưu trong cơ sở dữ liệu để đưa vào prompt trước khi sinh SQL. Khác biệt của đề tài là chỉ tra giá trị khi kết quả rỗng hoặc toàn NULL và chỉ cho đúng các hằng chuỗi mô hình đã viết, nên prompt ban đầu giữ nguyên và chi phí chỉ phát sinh ở những câu cần sửa.

### 3.4.1. Phân loại kết quả thực thi

Mỗi lần chạy SQL được xếp vào một trong năm trạng thái (Bảng 3.1).

**Bảng 3.1.** Năm trạng thái của một lần chạy SQL

| Trạng thái | Điều kiện |
|:---|:---|
| error | SQLite báo lỗi (sai cú pháp, sai tên bảng hoặc cột, ...) hoặc không tách được SQL |
| timeout | Truy vấn vượt giới hạn thời gian |
| empty | Chạy thành công nhưng trả về 0 dòng |
| null | Chạy thành công, mọi ô kết quả đều là NULL |
| ok | Chạy thành công và có ít nhất một giá trị khác NULL |

Trạng thái ok không bảo đảm câu SQL đúng nghĩa, và empty cũng không chắc là sai vì một số câu hỏi có đáp án rỗng thật. Vì vậy thông điệp cho empty và null luôn cho phép mô hình giữ nguyên câu cũ nếu chắc chắn kết quả rỗng là đúng.

**Kiểm tra kết quả đáng ngờ.** Với trạng thái ok, hệ thống còn kiểm tra hai dấu hiệu cho thấy kết quả nhiều khả năng sai dù chạy ra dữ liệu: kết quả chỉ là một số 0 (thường do đếm hoặc cộng trên một điều kiện lọc không khớp dữ liệu), và câu SQL lọc theo một hằng chuỗi tiếng Việt mà cột không lưu. Nếu có, câu được xử lý như trạng thái thất bại: mô hình nhận thông điệp nêu dấu hiệu, kèm gợi ý giá trị và điều kiện gây ra kết quả 0, và vẫn được phép giữ câu cũ nếu chắc chắn. Hai dấu hiệu này được chọn trên tập kiểm định vì hiếm khi gắn cờ nhầm câu đúng (mục 4.3.2); dấu hiệu thứ ba đã cài là phép chia số nguyên làm tròn kết quả, nhưng không gắn cờ câu nào trên tập kiểm định nên không được dùng.

### 3.4.2. Thông điệp phản hồi và các gợi ý

Phản hồi được tham số hóa theo bảy trục, mỗi trục ứng với một chiều thí nghiệm trên tập kiểm định ở mục 4.3 (Bảng 3.2).

**Bảng 3.2.** Các trục thiết kế của phản hồi thực thi và cấu hình được chọn

| Trục | Các giá trị đã thử | Cấu hình chốt |
|:---|:---|:---|
| Điều kiện kích hoạt | error ⊂ empty ⊂ always | empty (lỗi, quá hạn, rỗng, toàn NULL) |
| Gợi ý giá trị | bật / tắt | bật |
| Gợi ý lược đồ | bật / tắt | bật |
| Kết quả đáng ngờ | tắt / một số 0 / chuỗi tiếng Việt / chia số nguyên | một số 0 và chuỗi tiếng Việt |
| Chẩn đoán nguyên nhân | bật / tắt | bật |
| Số dòng kết quả gửi kèm | 0–5 | 0 |
| Số vòng sửa tối đa | 0–4 | 2 |

Mức error chỉ sửa khi lỗi hoặc quá hạn; mức empty thêm hai trạng thái rỗng và toàn NULL; mức always phản hồi cả khi ok bằng cách gửi vài dòng kết quả đầu để mô hình tự kiểm tra.

**Gợi ý giá trị.** Khi truy vấn trả về rỗng hoặc toàn NULL, nguyên nhân thường gặp trên BIRD là hằng chuỗi trong điều kiện lọc không khớp cách dữ liệu được lưu, chẳng hạn 'narrator' thay vì 'Narrator', hay 'Reading' trong khi cột chỉ lưu mã 'S'. Mô-đun gợi ý giá trị làm như sau:

- Tìm tối đa 5 hằng chuỗi trong các phép so sánh với cột (=, !=, LIKE không có ký tự đại diện, phần tử đầu của IN) và xác định cột tương ứng, kể cả khi cột viết qua bí danh bảng.
- Nếu chuỗi đã có trong cột thì bỏ qua. Nếu không, tìm giá trị gần nhất theo thứ tự: trùng khi bỏ qua hoa/thường và khoảng trắng; giá trị chứa chuỗi đó; giá trị gần giống về ký tự; và nếu vẫn không có, đưa tối đa 5 giá trị mẫu của cột để mô hình thấy cách mã hóa.
- Mỗi truy vấn dò bị giới hạn 5 giây để không làm chậm vòng sửa.

**Gợi ý schema.** Khi SQLite báo lỗi tên (no such column, no such table, ambiguous column name), thông báo gốc chỉ nêu tên bị thiếu. Mô-đun gợi ý lược đồ bổ sung thông tin đọc từ lược đồ (Bảng 3.3).

**Bảng 3.3.** Thông tin gợi ý lược đồ bổ sung theo từng loại lỗi

| Lỗi SQLite | Thông tin bổ sung |
|:---|:---|
| no such column: T.x (bảng của T không có x) | Các bảng thực sự có x; các cột của bảng T |
| no such column: x (bảng khác có x) | Các bảng chứa x, nhắc nối bảng và ghi rõ tiền tố |
| no such column: x (không bảng nào có x) | Tối đa 3 tên cột gần giống nhất kèm tên bảng |
| no such table: t | Các tên bảng gần giống nhất |
| ambiguous column name: x | Các bảng trong truy vấn cùng có x, nhắc ghi rõ tiền tố |

**Chẩn đoán nguyên nhân.** Thông báo của SQLite và câu “trả về 0 dòng” cho biết điều gì đã xảy ra nhưng không cho biết vì sao. Mô-đun chẩn đoán dựa vào cây cú pháp của câu SQL (thư viện sqlglot) và các truy vấn thăm dò chỉ đọc, mỗi truy vấn tối đa 5 giây, để chỉ ra nguyên nhân cụ thể. Mỗi nguyên nhân có một mã, ghi vào nhật ký của từng lần thử (Bảng 3.4). Mô-đun chỉ đưa bằng chứng, không viết sẵn câu SQL đúng.

**Bảng 3.4.** Các nguyên nhân được chẩn đoán theo trạng thái

| Trạng thái | Mã | Bằng chứng gửi cho mô hình |
|:---|:---|:---|
| error | unknown_function | Hàm không có trong SQLite (YEAR, CONCAT, DATEDIFF, ...) và dạng tương đương |
|  | unquoted_name | Tên cột có khoảng trắng hoặc ký hiệu chưa đặt trong dấu ` |
|  | dialect_syntax | Cú pháp của hệ quản trị khác (TOP, ILIKE, ::, INTERVAL, EXTRACT) |
|  | aggregate_misuse | Hàm gộp đặt trong WHERE; gợi ý HAVING hoặc truy vấn con |
| timeout | cross_join | Bảng được nối mà không có điều kiện nối |
|  | correlated_subquery | Truy vấn con chạy lại cho từng dòng (đọc từ EXPLAIN QUERY PLAN) |
| empty | filter_empty | Điều kiện lọc tự nó không khớp dòng nào, kèm khoảng giá trị hoặc định dạng của cột |
|  | filters_conflict | Từng điều kiện đều khớp, nhưng không dòng nào thỏa tất cả |
|  | join_empty | Phép nối làm mất hết dòng, kèm khóa ngoại đúng giữa hai bảng |
|  | having_empty, empty_table | HAVING loại hết nhóm; bảng không có dữ liệu |
| null | aggregate_empty | Hàm gộp chạy trên 0 dòng, kèm điều kiện gây rỗng |
|  | divide_by_zero | Mẫu số bằng 0 (SQLite trả NULL thay vì báo lỗi) |
|  | null_column | Cột được chọn để trống ở các dòng khớp |

Lỗi sai tên bảng hoặc cột đã có gợi ý lược đồ nên chỉ được gán mã, không thêm bằng chứng. Thông điệp phản hồi ghép theo thứ tự: mô tả kết quả vừa chạy (lỗi SQLite nguyên văn, quá hạn, 0 dòng, toàn NULL hoặc dấu hiệu đáng ngờ), khối gợi ý lược đồ nếu có, khối bằng chứng chẩn đoán nếu có, khối gợi ý giá trị nếu có, và yêu cầu sửa câu SQL. Phụ lục A.4 trình bày hai vết sửa đầy đủ trên tập kiểm tra.

### 3.4.3. Vòng lặp sửa và quy tắc chọn câu nộp

Thuật toán 3.1 mô tả vòng lặp cho một câu hỏi. Hình 3.2 vẽ vòng lặp cơ bản, chỉ kích hoạt theo trạng thái thực thi; Hình 3.3 vẽ PHTT với kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (dòng 4 và dòng 7 của thuật toán).

**Thuật toán 3.1. Vòng lặp phản hồi thực thi cho một câu hỏi**

Đầu vào: câu hỏi q, cơ sở dữ liệu D, mô hình M, cấu hình (kích hoạt, gợi ý, kiểm tra đáng ngờ, chẩn đoán, R vòng)

```text
 1  H ← prompt ban đầu của q;  s ← tách SQL từ M(H);  T ← []
 2  for r = 0, 1, …, R:
 3      kq ← chạy(D, s);  tt ← phân loại(kq);  thêm (s, tt) vào T
 4      ng ← dấu hiệu đáng ngờ(D, s, kq) nếu tt = ok
 5      if tt không kích hoạt và không có ng:  dừng (accepted)
 6      if r = R:  dừng (max_rounds)
 7      cd ← chẩn đoán(D, s, kq) nếu tt thất bại
 8      p ← thông điệp(kq, ng, cd, gợi ý lược đồ nếu lỗi,
                          gợi ý giá trị nếu rỗng/NULL)
 9      H ← H + [trả lời của M, p];  s' ← tách SQL từ M(H)
10      if s' = s:  dừng (unchanged)
11      if s' ∈ T:  dừng (repeated)
12      s ← s'
13  nộp lần thử cuối trong T; nếu lần đó lỗi hoặc quá hạn
    mà T có lần chạy được, nộp lần chạy được gần nhất
```

![Hình 3.2. Vòng lặp phản hồi thực thi cơ bản](hinh/hinh-3-2-vong-lap-phan-hoi.png)

*Hình 3.2. Vòng lặp phản hồi thực thi cơ bản*

![Hình 3.3. PHTT: vòng lặp có kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (ô xám: bước gọi mô hình)](hinh/hinh-3-3-chan-doan-phan-hoi.png)

*Hình 3.3. PHTT: vòng lặp có kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (ô xám: bước gọi mô hình)*

Bốn điều kiện dừng tránh lặp vô ích khi mô hình giữ nguyên ý kiến hoặc quay lại câu đã thử. Quy tắc ở bước 13 bảo đảm một lần sửa hỏng không kéo câu trả lời từ trạng thái chạy được xuống trạng thái lỗi; quy tắc này chỉ dùng cờ thực thi, không dùng đáp án.

### 3.4.4. Suy ra cấu hình con từ một lượt chạy

Toàn bộ việc thiết kế được làm trên tập kiểm định; tập kiểm tra không được dùng cho tới khi chốt cấu hình. Vì thông điệp cho các trạng thái thất bại không phụ thuộc vào mức kích hoạt hay số vòng, với giải mã tham lam, một cấu hình yếu hơn đi trùng quỹ đạo với cấu hình mạnh nhất cho tới bước đầu tiên nó không kích hoạt rồi dừng. Nhờ tính chất này, được kiểm tra bằng unit test, chỉ cần một lượt chạy ở cấu hình rộng nhất (always, 5 dòng, 4 vòng) để suy ra chính xác kết quả của mọi mức kích hoạt và số vòng nhỏ hơn. Ba thành phần bổ sung sau (gợi ý lược đồ, kiểm tra kết quả đáng ngờ, chẩn đoán nguyên nhân) thay đổi nội dung thông điệp hoặc điều kiện kích hoạt, nên mỗi thành phần được đánh giá bằng một lượt chạy thật trên tập kiểm định (mục 4.3).

## 3.5. CÁC PHƯƠNG PHÁP ĐỐI CHỨNG

### 3.5.1. Các cấu hình của phản hồi thực thi và đối chứng tự xem lại

So với zero-shot, phản hồi thực thi (PHTT) khác ở hai điểm cùng lúc: mô hình có thêm lượt để sửa, và mô hình nhận thông tin cụ thể từ cơ sở dữ liệu. Vì LLM được cho là khó tự sửa khi thiếu tín hiệu bên ngoài (Huang et al., 2024), cần tách hai điểm này, đồng thời đo riêng từng thành phần của thông điệp. Đề tài đánh giá bảy cấu hình trên cùng vòng lặp, cùng prompt ban đầu và cùng giới hạn 2 vòng sửa (Bảng 3.5). Năm cấu hình phản hồi cộng dần từng thành phần, nên hiệu giữa hai cột liền nhau là đóng góp của thành phần vừa thêm; cấu hình cuối của thang là PHTT. Cấu hình tự xem lại là đối chứng cho việc gọi thêm mô hình mà không có thông tin thực thi.

**Bảng 3.5.** Các cấu hình được đánh giá

| Cấu hình | Khi nào gọi lại | Mô hình nhận được |
|:---|:---|:---|
| Zero-shot | Không gọi lại | Không có |
| + Báo lỗi/rỗng | Lỗi, quá hạn, rỗng, NULL | Lỗi SQLite nguyên văn hoặc thông báo kết quả rỗng, toàn NULL |
| + Gợi ý giá trị | Như trên | Như trên, thêm giá trị thật trong cột khi kết quả rỗng hoặc toàn NULL |
| + Gợi ý lược đồ | Như trên | Như trên, thêm gợi ý lược đồ khi SQLite báo sai tên bảng hoặc cột |
| + Kết quả đáng ngờ | Như trên, thêm kết quả đáng ngờ | Như trên, thêm dấu hiệu đáng ngờ và bằng chứng của nó |
| **PHTT (+ Chẩn đoán)** | **Như trên** | **Như trên, thêm bằng chứng về nguyên nhân thất bại (Bảng 3.4)** |
| Tự xem lại (đối chứng) | Mọi câu | Lời nhắc rà soát, không có thông tin thực thi |

Lời nhắc của cấu hình tự xem lại:

> Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.

Để so sánh công bằng, cấu hình tự xem lại không dùng kết quả thực thi ở bất kỳ khâu nào, kể cả quy tắc chọn câu nộp, và lời nhắc không thay đổi theo kết quả chạy. Nếu cấu hình này tăng EX ngang PHTT thì mức tăng đến từ việc gọi thêm một lượt; nếu không, phần quyết định là nội dung phản hồi. Cột zero-shot được lấy từ lần thử đầu của chính lượt chạy PHTT.

### 3.5.2. Few-shot

Đối chứng few-shot trả lời hai câu hỏi: phản hồi thực thi có tốt hơn cách chỉ thêm ví dụ vào prompt (theo hướng của Gao et al., 2024) hay không, và ghép hai cách có cộng dồn hay không. Ví dụ được lấy từ tập huấn luyện, thuộc các cơ sở dữ liệu khác với tập kiểm định và tập kiểm tra, gồm câu hỏi, kiến thức ngoài và SQL chuẩn, không kèm lược đồ vì lược đồ BIRD dài hàng nghìn token. Hai cách chọn được thử trên tập kiểm định: ngẫu nhiên 3 ví dụ, và 3 hoặc 5 câu gần nhất theo độ tương đồng TF-IDF của câu hỏi. Khối ví dụ được đặt sau lược đồ để tận dụng bộ nhớ đệm tiền tố của vLLM. Khi ghép với phản hồi, prompt few-shot chỉ dùng cho lần thử đầu.

## 3.6. TINH CHỈNH CÓ GIÁM SÁT BẰNG QLORA

Phản hồi thực thi chỉ can thiệp khi câu SQL lỗi, trả về rỗng hoặc có dấu hiệu đáng ngờ, trong khi phần lớn câu còn sai là câu chạy ra dữ liệu nhưng sai nghĩa (mục 4.6.1). Để cải thiện chính mô hình, đề tài tinh chỉnh có giám sát Qwen2.5-Coder-7B-Instruct bằng QLoRA (Dettmers et al., 2023; Hu et al., 2022). Mô hình học trực tiếp từ lược đồ, mô tả cột, kiến thức ngoài và câu hỏi tiếng Việt sang SQL chuẩn; không dùng quỹ đạo sửa lỗi hay dữ liệu tự sinh, để hai hướng cải thiện độc lập với nhau.

### 3.6.1. Dữ liệu huấn luyện

Dữ liệu xuất phát từ tập huấn luyện (8.270 câu, 62 cơ sở dữ liệu) đã loại các câu SQL chuẩn không chấm được (mục 4.1.1). Trước khi huấn luyện, nhóm loại thêm 108 câu: 66 câu có nghi vấn giữa câu hỏi và SQL chuẩn, 18 câu lọc theo giá trị không có căn cứ trong câu hỏi hay kiến thức ngoài, 12 câu có kiến thức ngoài gốc không hợp lệ, 10 câu trùng hoặc xung đột đầu vào và 2 câu không xác nhận lại được khi chạy (chi tiết ở Phụ lục D). Dữ liệu SFT cuối cùng gồm 8.162 mẫu huấn luyện và 551 mẫu kiểm định; tập kiểm tra không tham gia.

Mỗi mẫu là một hội thoại ba lượt. Tin nhắn người dùng gồm lược đồ, toàn bộ mô tả cột có sẵn của cơ sở dữ liệu (không dùng SQL chuẩn để chọn cột), kiến thức ngoài (ghi “Không có thông tin.” khi thiếu) và câu hỏi tiếng Việt; lượt trả lời là SQL chuẩn trong khối mã. Theo tokenizer của Qwen2.5-Coder, mẫu dài nhất có 13.435 token và không mẫu nào vượt 16.384 token, nên độ dài ngữ cảnh được đặt là 16.384 để không phải cắt lược đồ hay mô tả cột; các mẫu không được ghép chung (no packing).

### 3.6.2. Cấu hình huấn luyện

Bộ huấn luyện được viết trực tiếp trên PyTorch và PEFT, để kiểm soát cách chuẩn hóa hàm mất mát và tiết kiệm bộ nhớ với ngữ cảnh dài. Hàm mất mát chỉ tính trên phần SQL và token kết thúc; toàn bộ prompt bị che (mục 2.4). Bảng 3.6 tóm tắt cấu hình.

**Bảng 3.6.** Cấu hình huấn luyện QLoRA cho Qwen2.5-Coder-7B-Instruct

| Thành phần | Cấu hình |
|:---|:---|
| Lượng tử hóa | NF4 4-bit, lượng tử hóa kép, tính toán bfloat16 |
| Adapter LoRA | r = 16, α = 32, dropout 0,05, gắn vào cả 7 phép chiếu tuyến tính; 40,4 triệu tham số (0,53%) |
| Bộ tối ưu | AdamW, tốc độ học đỉnh 10<sup>−4</sup>, khởi động 3%, giảm theo cosine về 0, weight decay 0,01, cắt chuẩn gradient tại 1,0 |
| Lô và số bước | Lô hiệu dụng 16 (1 × tích lũy 16), 2 epoch = 1.022 bước cập nhật |
| Ngữ cảnh | 16.384 token, không ghép mẫu, gradient checkpointing |
| Hàm mất mát | NLL trên SQL và token kết thúc, chuẩn hóa theo tổng token có nhãn trong cửa sổ tích lũy |
| Phần cứng | 1 × NVIDIA A100 80 GB; lưu checkpoint mỗi 50 bước và cuối mỗi epoch |

Trước khi huấn luyện chính thức, hệ thống kiểm tra mặt nạ nhãn trên toàn bộ 8.162 + 551 mẫu (không có lỗi) và chạy thử 20 bước có chứa mẫu dài nhất, kèm kiểm tra khôi phục từ checkpoint.

### 3.6.3. Chọn checkpoint và điều kiện đánh giá

Checkpoint được chọn theo EX trên tập kiểm định sau mỗi epoch, không theo loss, vì loss khi mô hình được mớm đáp án (teacher forcing) không phản ánh lỗi lúc tự sinh SQL; tập kiểm tra không được dùng để chọn. Qwen-SFT được đánh giá đúng như lúc huấn luyện: Transformers + PEFT, mô hình gốc ở NF4, trên GPU T4, không giới hạn thời gian chạy SQL (Điều kiện B, mục 4.1.2).

Điều kiện B khác thiết lập của hai mô hình gốc trên tập kiểm tra (vLLM, bf16, 30 giây). Nhóm đã thử đưa Qwen-SFT về cùng thiết lập bằng cách nạp adapter lên mô hình gốc bf16 trong vLLM, nhưng adapter học trên trọng số NF4 không chuyển được nguyên vẹn sang trọng số bf16: EX giảm từ 56,13% xuống 51,37% (cùng cấu hình phản hồi), và câu SQL đầu tiên chỉ trùng với bản NF4 ở 610/1.534 câu. Vì vậy báo cáo giữ kết quả Điều kiện B cho Qwen-SFT và không so trực tiếp với hai mô hình gốc. Huấn luyện lại bằng LoRA trên mô hình gốc bf16, để Qwen-SFT chạy được cùng thiết lập, là việc tiếp theo của đề tài.

---

# CHƯƠNG 4: THỰC NGHIỆM VÀ ĐÁNH GIÁ

Chương này trình bày dữ liệu và thiết lập đo, các bước chọn mô hình và thiết kế phản hồi thực thi trên tập kiểm định, kết quả trên tập kiểm tra, các phân tích đi kèm và phần thảo luận về loại lỗi mà mỗi hướng cải thiện sửa được. Mọi quyết định thiết kế được đưa ra trên tập kiểm định; tập kiểm tra chỉ dùng để báo cáo.

## 4.1. DỮ LIỆU VÀ THIẾT LẬP THỰC NGHIỆM

### 4.1.1. Dữ liệu ViBIRD và cách chia tập

ViBIRD giữ nguyên cơ sở dữ liệu SQLite, tên bảng, tên cột, giá trị và mô tả cột tiếng Anh của BIRD, chỉ dịch câu hỏi và kiến thức ngoài sang tiếng Việt, và công bố hai tập: train và dev. Báo cáo đặt tên các tập theo vai trò của chúng trong thực nghiệm (Bảng 4.1). Tập train của ViBIRD, gọi là tập nguồn ViBIRD-train, được tách thành tập huấn luyện và tập kiểm định. Vì BIRD không công bố tập test, tập dev của ViBIRD được dùng làm tập kiểm tra: chỉ để báo cáo kết quả cuối, không dùng cho bất kỳ lựa chọn nào. Cột cuối của bảng ghi tên tương ứng trong mã nguồn và thư mục kết quả.

**Bảng 4.1.** Các tập dữ liệu và vai trò trong thực nghiệm

| Tập | Số câu | Số CSDL | Nguồn dịch câu hỏi | Vai trò | Tên trong mã nguồn |
|:---|:---:|:---:|:---|:---|:---:|
| Tập nguồn ViBIRD-train | 9.428 | 69 | Người 15%, GPT 25%,<br>mô hình mở 60% | Nguồn của hai tập dưới (loại 607 câu, xem dưới) | train |
| Tập huấn luyện | 8.270 | 62 | Mô hình mở 60,4% | Kho ví dụ few-shot; nguồn của dữ liệu SFT | fit |
| Dữ liệu SFT | 8.162 | 62 | Mô hình mở 60,4% | Tinh chỉnh QLoRA (loại thêm 108 câu, mục 3.6.1) | vibird_sft_vi |
| Tập kiểm định | 551 | 7 | Mô hình mở 37,6% | Chọn mô hình, thiết kế phản hồi, chọn few-shot và checkpoint | tune |
| Tập kiểm tra | 1.534 | 11 | Mô hình mở 100% | Báo cáo; mỗi cấu hình chốt chạy một lần, không lọc câu nào | dev |

Tập nguồn ViBIRD-train được chia theo nguyên cơ sở dữ liệu, nên mọi câu hỏi của cùng một cơ sở dữ liệu nằm trọn về một phía; nhờ đó tập kiểm định mô phỏng đúng tình huống gặp lược đồ chưa từng thấy như ở tập kiểm tra. Các cơ sở dữ liệu có hơn 120 câu không được đưa vào tập kiểm định. Trong 200 hạt giống ngẫu nhiên, nhóm chọn hạt giống làm phân bố loại câu SQL của tập kiểm định gần với tập nguồn ViBIRD-train nhất theo khoảng cách biến phân toàn phần:

$$
d_{\mathrm{TV}}(P,Q) = \frac{1}{2}\sum_{c} \left|P(c) - Q(c)\right|
$$

Hạt giống 123 cho d<sub>TV</sub> = 2,19%, với 7 cơ sở dữ liệu ở tập kiểm định và 62 ở tập huấn luyện; phân bố loại câu SQL của hai phần chênh với tập nguồn không quá 1,2 điểm phần trăm ở mọi loại.

Trước khi chia, toàn bộ SQL chuẩn của tập nguồn ViBIRD-train được chạy lại tự động. Có 607 câu bị loại vì không chấm được một cách đáng tin cậy bằng thực thi: 350 câu SQL chuẩn báo lỗi (330 câu thuộc retail_world, nơi SQL gọi bảng và cột không có trong tệp SQLite), 129 câu quá 30 giây hoặc lúc kịp lúc không, 25 câu đọc bảng rỗng và 103 câu lọc theo giá trị không khớp với dữ liệu lưu trữ. Dữ liệu SFT loại thêm 108 câu có nghi vấn về nội dung (mục 3.6.1). Tập kiểm tra được giữ nguyên.

Kiểm tra tự động trên tập kiểm tra ghi nhận ba điểm cần lưu ý khi đọc kết quả:

- Có 300 câu (19,6%) dùng ít nhất một cột có tên viết tắt khó đoán (chẳng hạn A2 là tên quận) mà kiến thức ngoài không nêu tên cột đó. Đây là lý do nhánh SFT đưa toàn bộ mô tả cột vào prompt.
- Có 7 câu mà SQL chuẩn trả về tập dòng khác khi đổi thứ tự quét bảng, tức đáp án chuẩn không hoàn toàn tất định.
- Bộ luật kiểm tra hình thức bản dịch gắn cờ 20/1.534 câu (1,30%), như lẫn chữ Hán hoặc mất giá trị lọc trong kiến thức ngoài. Không có câu hỏi nào trùng giữa tập nguồn ViBIRD-train và tập kiểm tra.

Để kiểm tra đường ống chấm, nhóm nộp chính SQL chuẩn làm dự đoán. Kết quả đạt 99,87% trên tập kiểm tra với giới hạn 30 giây (2 câu SQL chuẩn chạy quá hạn, vẫn giữ trong mẫu số) và 100% khi không giới hạn thời gian.

### 4.1.2. Thiết lập đo

Thực nghiệm đi qua ba giai đoạn trên hai hạ tầng phục vụ mô hình (Bảng 4.2). Giai đoạn sàng lọc chọn mô hình và thiết kế phản hồi ban đầu trên tập kiểm định, khi prompt chưa có mô tả cột (Điều kiện A). Mọi kết quả chính trên tập kiểm tra, cùng việc chọn hai thành phần cuối của PHTT, dùng đầu vào D (mục 3.3) trên cùng hạ tầng vLLM. Qwen-SFT được đánh giá ở Điều kiện B (mục 3.6.3). Báo cáo chỉ so sánh trong cùng một thiết lập.

**Bảng 4.2.** Các thiết lập đo

| Thành phần | Điều kiện A (sàng lọc) | Đầu vào D (kết quả chính) | Điều kiện B (Qwen-SFT) |
|:---|:---|:---|:---|
| Dùng cho | Chọn mô hình, thiết kế phản hồi ban đầu, few-shot trên tập kiểm định | Chọn thành phần cuối của PHTT trên tập kiểm định; mọi kết quả của hai mô hình gốc trên tập kiểm tra | Chọn checkpoint; so sánh trước/sau SFT |
| Phục vụ mô hình | vLLM 0.34.0, bf16, NVIDIA L4 | vLLM 0.34.0, bf16, NVIDIA L40S | Transformers + PEFT, NF4, NVIDIA T4 |
| Mô tả cột trong prompt | Không | Có, toàn bộ | Có, toàn bộ |
| Giới hạn chạy SQL | 30 giây | 30 giây | Không giới hạn |

Mọi thí nghiệm dùng giải mã tham lam (temperature = 0), tối đa 1.024 token sinh, tắt chế độ suy nghĩ ở mọi mô hình và ghim phiên bản trọng số. Không prompt nào bị cắt. Do vLLM gom batch động, hai lần chạy độc lập có thể lệch tới 0,3–0,4 điểm EX, nên lần thử đầu của các cấu hình trong cùng bảng có thể lệch nhau vài câu; vì vậy số câu sửa đúng và làm sai luôn được tính so với lần thử đầu của chính lượt chạy đó. Kết quả thang L0–L4 ở Điều kiện A trên tập kiểm tra, đo trước khi có đầu vào D, được giữ ở Phụ lục C.

## 4.2. CHỌN MÔ HÌNH TRÊN TẬP KIỂM ĐỊNH

Nhóm đánh giá zero-shot 12 mô hình mở cỡ tối đa khoảng 10 tỉ tham số, phát hành 2024–2026, trên 551 câu của tập kiểm định ở Điều kiện A (Bảng 4.3, Hình 4.1). Llama 3.1 8B được thay bằng Olmo 3 7B vì kho trọng số bị giới hạn truy cập; cấu hình phục vụ từng mô hình ở Phụ lục B.

**Bảng 4.3.** EX zero-shot của 12 mô hình ứng viên trên tập kiểm định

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

*Ghi chú: lúc chạy, tập kiểm định có 560 câu; EX được tính lại trên 551 câu sau khi loại 9 câu SQL chuẩn lọc sai dạng giá trị (thứ hạng ba mô hình đầu không đổi).*

![Hình 4.1. EX zero-shot của 12 mô hình trên tập kiểm định](hinh/hinh-4-1-chon-mo-hinh-tune.png)

*Hình 4.1. EX zero-shot của 12 mô hình trên tập kiểm định*

Ba mô hình đầu bỏ xa phần còn lại khoảng 8 điểm. Theo kiểm định McNemar, Qwen2.5-Coder-7B hơn Gemma 4 E4B (72 câu chỉ Qwen đúng so với 46 câu chỉ Gemma đúng, p = 0,021) và hơn Qwen3.5-9B (p = 0,003); Gemma và Qwen3.5-9B không khác biệt có ý nghĩa (p = 0,53). Mô hình mới hơn chưa chắc tốt hơn: Qwen3-8B thấp hơn Qwen2.5-Coder-7B 13,8 điểm. Nhóm chọn Qwen2.5-Coder-7B làm mô hình chính và Gemma 4 E4B làm mô hình thứ hai, khác hãng và khác thế hệ, để kiểm tra phản hồi thực thi có hiệu quả trên nhiều họ mô hình hay không.

## 4.3. THIẾT KẾ PHẢN HỒI THỰC THI TRÊN TẬP KIỂM ĐỊNH

### 4.3.1. Điều kiện kích hoạt, gợi ý và số vòng (Điều kiện A)

Nhờ tính chất suy ra cấu hình con (mục 3.4.4), chỉ cần một lần chạy ở cấu hình rộng nhất để có kết quả của mọi mức kích hoạt và số vòng nhỏ hơn. Bảng 4.4 và Hình 4.2 so sánh các mức kích hoạt, tác dụng của gợi ý giá trị và số vòng sửa.

**Bảng 4.4.** EX (%) trên tập kiểm định theo điều kiện kích hoạt và gợi ý giá trị (tối đa 2 vòng)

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

Sau bước này, lỗi còn nhiều nhất ở Qwen là sai tên cột (28 câu). Nhóm bổ sung gợi ý lược đồ và chạy song song hai phiên bản trong cùng một phiên máy: trên Qwen, gợi ý lược đồ nâng EX từ 60,80% lên 62,43% (9 câu sửa thêm, không câu nào bị làm sai, p = 0,004); trên Gemma, vốn ít viết sai tên cột, kết quả gần như không đổi (57,89% và 57,71%, p = 1,00). Mốc 60,80% của Qwen thấp hơn 60,98% ở Bảng 4.4 vì đây là lượt chạy lại trong phiên mới (mục 4.1.2). Cấu hình chốt ở giai đoạn này, gọi là **PHTT cơ bản**, gồm kích hoạt empty, gợi ý giá trị, gợi ý lược đồ và tối đa 2 vòng (cột cuối của Hình 4.2).

Bước này cũng làm lộ ra lỗi trong dữ liệu. Ở phiên bản tập kiểm định cũ (560 câu), gợi ý giá trị bị ghi nhận 9 câu “làm sai” ở mỗi mô hình; khi xem lại, 17/18 trường hợp rơi vào 9 câu có SQL chuẩn lọc sai dạng giá trị (chẳng hạn 'Little Mermaid' thay vì 'The Little Mermaid'). Mô hình đã truy vấn đúng dữ liệu thật, nhưng EX lại thưởng cho kết quả rỗng của SQL chuẩn. Phát hiện này dẫn tới bước kiểm tra SQL chuẩn tự động ở mục 4.1.1.

Cũng trên tập kiểm định, nhóm thử ba cấu hình few-shot. Không cấu hình nào vượt zero-shot; chọn ví dụ gần nhất theo TF-IDF còn làm Qwen giảm 4,35–4,72 điểm (p < 0,05). Cấu hình ba ví dụ ngẫu nhiên (random-k3) được giữ làm đại diện few-shot khi chạy trên tập kiểm tra.

### 4.3.2. Kết quả đáng ngờ và chẩn đoán nguyên nhân (đầu vào D)

PHTT cơ bản không động tới câu chạy ra dữ liệu, mà đây là nhóm sai lớn nhất. Trước khi gọi mô hình, nhóm đo trên các lần thử đầu đã có của tập kiểm định xem mỗi dấu hiệu đáng ngờ gắn cờ bao nhiêu câu sai và bao nhiêu câu đúng (Bảng 4.5). Phép đo này chỉ chạy lại SQL trên cơ sở dữ liệu, không cần mô hình.

**Bảng 4.5.** Số câu bị gắn cờ theo từng dấu hiệu đáng ngờ trên tập kiểm định (lần thử đầu, Điều kiện A)

| Dấu hiệu | Qwen: câu sai / câu đúng | Gemma: câu sai / câu đúng |
|:---|:---:|:---:|
| Kết quả chỉ là một số 0 | 22 / 3 | 34 / 2 |
| Lọc theo hằng chuỗi tiếng Việt không có trong cột | 1 / 0 | 3 / 0 |
| Phép chia số nguyên làm tròn kết quả | 0 / 0 | 0 / 0 |

*Tính trên 469 (Qwen) và 475 (Gemma) lần thử đầu có trạng thái ok.*

Hai dấu hiệu đầu gắn cờ câu sai nhiều gấp 7–17 lần câu đúng nên được giữ; dấu hiệu thứ ba không gắn cờ câu nào nên bị bỏ. Sau đó nhóm chạy bốn cấu hình trên tập kiểm định với đầu vào D, trên cùng hạ tầng sẽ dùng cho tập kiểm tra (Bảng 4.6).

**Bảng 4.6.** Hai thành phần cuối của PHTT trên tập kiểm định (đầu vào D)

| Cấu hình | Qwen: EX (%) | Gemma: EX (%) | Lần gọi / câu |
|:---|:---:|:---:|:---:|
| PHTT cơ bản | 61,89 | 57,53 | 1,19–1,20 |
| + Chẩn đoán | 61,71 (+2/−3) | 57,35 (+2/−3) | 1,19 |
| + Kết quả đáng ngờ | 63,52 (+11/−2) | 60,25 (+18/−3) | 1,24–1,28 |
| **+ Kết quả đáng ngờ + Chẩn đoán (PHTT)** | **64,07 (+12/−0)** | **60,07 (+19/−5)** | **1,25–1,29** |

*Trong ngoặc: số câu đúng thêm / sai thêm so với PHTT cơ bản. Lần thử đầu của các lượt: 57,53–58,26% (Qwen), 52,99–53,36% (Gemma).*

Kiểm tra kết quả đáng ngờ mang lại toàn bộ mức tăng: +1,63 điểm ở Qwen (p = 0,022) và +2,72 điểm ở Gemma (p = 0,001). Chẩn đoán nguyên nhân không làm EX thay đổi có ý nghĩa, dù đứng riêng hay thêm vào sau kiểm tra đáng ngờ (+4/−1, p = 0,38 ở Qwen; +5/−6, p = 1,00 ở Gemma). Chẩn đoán vẫn được giữ trong cấu hình cuối vì hai lý do: chi phí không đáng kể (thông điệp dài thêm khoảng 55–65 ký tự, tức khoảng 15 token, tổng token mỗi câu tăng dưới 1%), và mã nguyên nhân ghi trong nhật ký là căn cứ cho phân tích lỗi ở mục 4.6.1. Cấu hình cuối này được gọi là **PHTT**. Bảng kết quả trên tập kiểm tra vẫn tách riêng đóng góp của từng thành phần.

## 4.4. KẾT QUẢ TRÊN TẬP KIỂM TRA

Mọi kết quả trong mục này được đo trên đủ 1.534 câu của tập kiểm tra, không thiếu dự đoán nào. Trừ mục 4.4.3, mọi cấu hình dùng đầu vào D.

### 4.4.1. Bảng kết quả cuối

Bảng 4.7 và Hình 4.3 trình bày thang cấu hình của mục 3.5.1 trên hai mô hình gốc. Mỗi cột cộng thêm một thành phần của phản hồi; cột PHTT là cấu hình cuối; cột tự xem lại là đối chứng.

**Bảng 4.7.** EX và Soft F1 (%) trên tập kiểm tra (đầu vào D)

| Cấu hình | Qwen: EX | Qwen: Soft F1 | Gemma: EX | Gemma: Soft F1 | Lần gọi / câu |
|:---|:---:|:---:|:---:|:---:|:---:|
| Zero-shot | 46,22 | 49,32 | 54,17 | 56,80 | 1,00 |
| + Báo lỗi/rỗng | 48,63 (34/0) | 52,17 | 57,82 (56/0) | 60,94 | 1,23–1,29 |
| + Gợi ý giá trị | 49,80 (57/0) | 53,66 | 59,26 (79/0) | 62,60 | 1,21–1,30 |
| + Gợi ý lược đồ | 50,52 (71/0) | 54,51 | 58,87 (73/0) | 62,25 | 1,21–1,30 |
| + Kết quả đáng ngờ | 52,09 (89/0) | 56,02 | 61,28 (104/0) | 64,75 | 1,26–1,36 |
| **PHTT (+ Chẩn đoán)** | **52,22 (92/0)** | **56,13** | **61,47 (112/0)** | **65,01** | **1,27–1,36** |
| Tự xem lại | 45,31 (16/29) | 48,34 | 55,74 (45/21) | 58,29 | 2,22–2,25 |

*Trong ngoặc: số câu sửa đúng / làm sai so với lần thử đầu của chính lượt chạy. Zero-shot là lần thử đầu của lượt PHTT. Khoảng tin cậy Wilson 95% của PHTT: [49,71; 54,71] ở Qwen và [59,01; 63,88] ở Gemma.*

![Hình 4.3. EX trên tập kiểm tra theo thang cấu hình (đầu vào D)](hinh/hinh-4-3-bang-cuoi-dev.png)

*Hình 4.3. EX trên tập kiểm tra theo thang cấu hình (đầu vào D)*

So với zero-shot, PHTT tăng EX 6,00 điểm ở Qwen2.5-Coder-7B (46,22% → 52,22%) và 7,30 điểm ở Gemma 4 E4B (54,17% → 61,47%), với khoảng 1,3 lần gọi mỗi câu. Trong cùng lượt chạy, PHTT sửa đúng 92 câu ở Qwen và 112 câu ở Gemma mà không làm sai câu nào (p < 10<sup>−27</sup>). Tỷ lệ SQL chạy được tăng từ 88,20% lên 98,24% ở Qwen và từ 94,26% lên 99,35% ở Gemma. Soft F1 đi cùng chiều với EX ở mọi cột và luôn cao hơn EX khoảng 3–4 điểm, nghĩa là phần lớn câu sai không gần đúng mà sai hẳn (mục 4.6.1).

Đọc theo từng bậc của thang:

- **Báo lỗi/rỗng** mang lại mức tăng lớn nhất: +2,41 điểm ở Qwen và +3,65 điểm ở Gemma.
- **Gợi ý giá trị** thêm 1,17 và 1,44 điểm.
- **Gợi ý lược đồ** thêm 0,72 điểm ở Qwen nhưng bớt 0,39 điểm ở Gemma; cả hai đều không có ý nghĩa thống kê (p = 0,06 và 0,11). Gemma ít khi viết sai tên cột nên ít được kích hoạt hơn.
- **Kết quả đáng ngờ** thêm 1,57 điểm ở Qwen và 2,41 điểm ở Gemma, mức tăng lớn thứ hai của thang, trên nhóm câu chạy ra dữ liệu mà các bậc trước không chạm tới.
- **Chẩn đoán nguyên nhân** thêm 0,13 và 0,19 điểm, không có ý nghĩa thống kê, khớp với kết quả trên tập kiểm định (mục 4.3.2).
- **Tự xem lại** tốn gần gấp đôi lượt gọi nhưng làm Qwen giảm 0,91 điểm và chỉ giúp Gemma 1,57 điểm, kém xa mọi cấu hình có thông tin thực thi. Phần quyết định là nội dung phản hồi, không phải việc được gọi thêm một lượt.

Mức tăng trên tập kiểm tra tương đương mức đã thấy trên tập kiểm định (+5,63 điểm ở Qwen và +6,71 điểm ở Gemma). Gemma vượt Qwen ở cả zero-shot và PHTT (p < 10<sup>−10</sup>), ngược với thứ hạng trên tập kiểm định; mục 4.6.4 phân tích sự đảo chiều này.

### 4.4.2. So sánh với few-shot

![Hình 4.4. EX trên tập kiểm tra của few-shot (3 ví dụ ngẫu nhiên) và PHTT cơ bản (đầu vào D)](hinh/hinh-4-4-fewshot-dev.png)

*Hình 4.4. EX trên tập kiểm tra của few-shot (3 ví dụ ngẫu nhiên) và PHTT cơ bản (đầu vào D)*

Với đầu vào D, few-shot không giúp Qwen (46,61% so với 46,22% của zero-shot, p = 0,73) và làm Gemma giảm 2,87 điểm (51,30% so với 54,17%, p = 0,001; Hình 4.4), trong khi tốn thêm 360–380 token mỗi câu. Kết quả này lặp lại kết luận ở Điều kiện A (Phụ lục C): ví dụ thuộc cơ sở dữ liệu khác không giúp mô hình bám lược đồ mục tiêu. Ghép few-shot với PHTT cơ bản cho Qwen 52,28%, cao hơn PHTT cơ bản 1,76 điểm nhưng chưa có ý nghĩa thống kê (p = 0,065) và ngang PHTT (52,22%). Cấu hình ghép này chưa được chạy cho Gemma.

### 4.4.3. Tinh chỉnh QLoRA và kết hợp với phản hồi thực thi (Điều kiện B)

Mục này đo ở Điều kiện B, nên không so trực tiếp với Bảng 4.7 (mục 3.6.3). Phiên huấn luyện chính thức chạy đủ 2 epoch (1.022 bước cập nhật) trên 8.162 mẫu, mất 5,81 giờ trên một GPU A100 80 GB, bộ nhớ cấp phát đỉnh 20,8 GiB; cấu hình chi tiết ở mục 3.6.2. Hai checkpoint cuối epoch được chấm EX trên tập kiểm định ở Điều kiện B (Bảng 4.8).

**Bảng 4.8.** Chọn checkpoint trên tập kiểm định (Điều kiện B)

| Mốc | Loss trên tập kiểm định | EX (%) | SQL chạy được (%) | Câu SQL lỗi |
|:---|:---:|:---:|:---:|:---:|
| Mô hình gốc | 0,188 | 57,17 | 92,74 | 40 |
| SFT, epoch 1 (bước 511) | 0,118 | 64,07 | 96,37 | 20 |
| **SFT, epoch 2 (bước 1.022)** | **0,129** | **64,61** | **97,10** | **16** |

![Hình 4.5. Loss trên dữ liệu SFT và tập kiểm định theo bước cập nhật](hinh/hinh-4-5-loss-sft.png)

*Hình 4.5. Loss trên dữ liệu SFT và tập kiểm định theo bước cập nhật*

Loss trên tập kiểm định chạm đáy rất sớm (0,115 ở bước 100) rồi tăng nhẹ, trong khi EX trên tập kiểm định vẫn tăng tới cuối epoch 2 (Hình 4.5, Bảng 4.8). Vì loss và EX đi ngược nhau, nhóm chọn checkpoint theo EX và cố định checkpoint 1022 trước khi chạy trên tập kiểm tra.

**Bảng 4.9.** Qwen gốc và Qwen-SFT trên tập kiểm tra (Điều kiện B, zero-shot)

| Chỉ số | Qwen2.5-Coder-7B gốc | Sau SFT (checkpoint 1022) | Chênh lệch |
|:---|:---:|:---:|:---:|
| Số câu đúng / 1.534 | 723 | 807 | +84 |
| EX (%) | 47,13 | 52,61 | +5,48 |
| KTC Wilson 95% (%) | [44,64; 49,63] | [50,11; 55,10] |  |
| Sửa đúng / làm sai |  | 193 / 109 | p = 1,5 × 10<sup>−6</sup> |
| SQL chạy được (%) | 89,37 | 94,98 | +5,61 |
| Chạy được nhưng sai (%) | 42,24 | 42,37 | +0,13 |
| Thời gian sinh trung bình (s/câu, T4) | 7,62 | 9,89 | +2,27 |

SFT tăng EX 5,48 điểm (Bảng 4.9), thấp hơn mức +7,44 điểm trên tập kiểm định, tức có suy giảm khi chuyển sang 11 cơ sở dữ liệu mới nhưng vẫn rõ rệt. Phần tăng đến chủ yếu từ việc giảm lỗi thực thi: số câu SQL lỗi giảm từ 163 xuống 77, riêng lỗi sai tên cột từ 139 xuống 68. Tỷ lệ câu chạy được nhưng sai nghĩa gần như không đổi, nên SFT chủ yếu giúp mô hình đọc đúng tên cột và mô tả cột hơn là hiểu đúng ý câu hỏi.

Mức tăng không đều. Theo độ khó, SFT tăng 9,70 điểm ở nhóm trung bình và 5,62 điểm ở nhóm dễ, nhưng giảm 8,97 điểm ở 145 câu khó (37,93% → 28,97%). Theo cơ sở dữ liệu, thrombosis_prediction và debit_card_specializing tăng khoảng 20 điểm, còn formula_1, toxicology và european_football_2 giảm 3–4 điểm. Ngoài ra, adapter chưa gộp vào trọng số gốc làm thời gian sinh tăng khoảng 2,3 giây mỗi câu trên T4.

Áp dụng PHTT cơ bản (cấu hình L4 trong Phụ lục C) lên Qwen-SFT tăng thêm 3,52 điểm, đạt 56,13%, tức cao hơn mô hình gốc cùng Điều kiện B 9,00 điểm. Trong cùng lượt chạy, PHTT cơ bản sửa đúng 54 câu và không làm sai câu nào (p = 1,1 × 10<sup>−16</sup>); 51 câu được sửa ngay ở vòng thứ nhất. Hai hướng nhắm cùng một loại lỗi nhưng ở hai thời điểm khác nhau: SFT giảm lỗi tên cột ngay ở lần thử đầu, còn phản hồi thực thi sửa phần lỗi và lệch giá trị còn lại khi có tín hiệu thực thi (mục 4.6.1). PHTT (có kiểm tra đáng ngờ và chẩn đoán) chưa được chạy trên Qwen-SFT.

## 4.5. PHÂN TÍCH

### 4.5.1. Phản hồi thực thi sửa được những lỗi nào

![Hình 4.6. Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu](hinh/hinh-4-6-sua-theo-trang-thai.png)

*Hình 4.6. Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu*

Hình 4.6 cho thấy tỷ lệ câu sai được PHTT sửa đúng theo trạng thái của lần thử đầu. Với câu báo lỗi, PHTT sửa được 23,9% ở Qwen và 35,4% ở Gemma; với câu trả về 0 dòng, 18,8% và 33,3%; với câu trả về toàn NULL, 25,7% và 51,7%; với câu chạy ra dữ liệu nhưng bị gắn cờ đáng ngờ, 21,6% (16/74 câu) và 41,3% (26/63 câu). Không câu quá hạn nào được sửa (1 câu ở Qwen, 7 câu ở Gemma). Số câu SQL nộp cuối còn lỗi hoặc quá hạn giảm từ 181 xuống 27 ở Qwen và từ 89 xuống 11 ở Gemma.

Ở cả hai mô hình, PHTT không làm sai câu nào. Điều này không có nghĩa mô hình luôn sửa đúng: gần như mọi câu được kích hoạt đều đã sai từ đầu (418/419 câu ở Qwen, 307/309 câu ở Gemma), và quy tắc chọn câu nộp còn lùi về lần chạy được gần nhất. Con số 0 cho thấy cách chọn câu cần sửa là an toàn; mô hình sửa giỏi đến đâu thì đo bằng tỷ lệ sửa đúng ở trên. Phần còn lại của giới hạn, các câu chạy ra dữ liệu nhưng sai mà không có dấu hiệu nào, được bàn ở mục 4.6.1.

### 4.5.2. Theo độ khó

![Hình 4.7. EX trước và sau PHTT theo độ khó trên tập kiểm tra (đầu vào D)](hinh/hinh-4-7-do-kho.png)

*Hình 4.7. EX trước và sau PHTT theo độ khó trên tập kiểm tra (đầu vào D)*

PHTT tăng EX ở cả ba nhóm độ khó (Hình 4.7). Ở Qwen, mức tăng là +5,73 điểm ở nhóm dễ, +5,82 điểm ở nhóm trung bình và +8,28 điểm ở 145 câu khó; ở Gemma là +6,59, +8,62 và +7,59 điểm. Câu trung bình và khó thường dài, nhiều phép nối và nhiều điều kiện lọc chuỗi, nên dễ sai tên cột hoặc sai dạng giá trị, đúng loại lỗi mà các gợi ý nhắm tới. Kết quả theo loại câu SQL ở mục 4.6.1 và Phụ lục C.

### 4.5.3. Khoảng cách tiếng Việt – tiếng Anh

![Hình 4.8. EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (đầu vào D, PHTT cơ bản)](hinh/hinh-4-8-viet-anh.png)

*Hình 4.8. EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (đầu vào D, PHTT cơ bản)*

Chạy lại hai mô hình gốc với câu hỏi và kiến thức ngoài tiếng Anh gốc của BIRD trên cùng 1.534 câu, với PHTT cơ bản (cấu hình duy nhất đã chạy bằng tiếng Anh), cho thấy câu hỏi tiếng Việt thấp hơn 6,52 điểm ở zero-shot và 7,17 điểm sau PHTT cơ bản ở Qwen, 2,61 và 2,28 điểm ở Gemma (Hình 4.8; p ≤ 0,013). Phản hồi tăng EX gần như nhau ở hai ngôn ngữ (tiếng Anh: +5,28 điểm ở Qwen, +4,44 điểm ở Gemma), nên không thu hẹp khoảng cách. So với Điều kiện A (5,21 và 3,19 điểm ở zero-shot, Phụ lục C), mô tả cột nới khoảng cách của Qwen và thu hẹp khoảng cách của Gemma. Gemma tiếng Việt sau PHTT (61,47%) đã vượt chính nó ở zero-shot tiếng Anh (56,71%). Mục 4.6.3 phân tích phần chênh lệch này theo loại lỗi.

### 4.5.4. Chi phí suy luận

**Bảng 4.10.** Chi phí suy luận trung bình mỗi câu trên tập kiểm tra (đầu vào D)

| Mô hình | Cấu hình | EX (%) | Lần gọi / câu | Token / câu (vào + ra) |
|:---|:---|:---:|:---:|:---:|
| Qwen2.5-Coder-7B | Zero-shot | 46,22 | 1,00 | 1.975 |
|  | Few-shot | 46,61 | 1,00 | 2.336 |
|  | PHTT | 52,22 | 1,36 | 2.756 |
|  | Tự xem lại | 45,31 | 2,22 | 4.669 |
| Gemma 4 E4B | Zero-shot | 54,17 | 1,00 | 2.137 |
|  | Few-shot | 51,30 | 1,00 | 2.516 |
|  | PHTT | 61,47 | 1,27 | 2.807 |
|  | Tự xem lại | 55,74 | 2,25 | 5.049 |

*Token đếm theo tokenizer của từng mô hình, cộng mọi lần gọi.*

![Hình 4.9. EX theo số token mỗi câu: zero-shot, PHTT và tự xem lại (đầu vào D)](hinh/hinh-4-9-chi-phi.png)

*Hình 4.9. EX theo số token mỗi câu: zero-shot, PHTT và tự xem lại (đầu vào D)*

So với zero-shot, PHTT tăng tổng token 40% ở Qwen và 31% ở Gemma (Bảng 4.10, Hình 4.9), vì trung bình mỗi câu chỉ cần thêm 0,27–0,36 lượt gọi. Few-shot thêm token vào mọi câu (18%) mà không tăng EX. Tự xem lại tốn 2,4 lần token mà chỉ đổi EX −0,91 và +1,57 điểm. Chi phí huấn luyện SFT là một lần: 5,81 giờ huấn luyện, 8,67 giờ cho cả phiên tính cả chấm EX trên tập kiểm định và sao lưu.

## 4.6. THẢO LUẬN

Các mục trên cho biết mỗi phương pháp tăng bao nhiêu điểm. Mục này đặt các kết quả cạnh nhau để trả lời bốn câu hỏi: phản hồi thực thi còn sai ở đâu và vì sao, tinh chỉnh thay đổi hành vi mô hình ra sao, phần chênh lệch Việt–Anh nằm ở đâu, và các quyết định đưa ra trên tập kiểm định đáng tin đến mức nào. Trừ khi ghi khác, “lần thử đầu” là câu SQL đầu tiên trong chính lượt chạy PHTT.

### 4.6.1. Phản hồi thực thi còn sai ở đâu

Bảng 4.11 chia 1.534 câu của tập kiểm tra theo trạng thái lần thử đầu.

**Bảng 4.11.** Trạng thái lần thử đầu và số câu PHTT sửa đúng trên tập kiểm tra (đầu vào D)

| Mô hình | Đúng ngay | Lỗi hoặc quá hạn | Rỗng hoặc toàn NULL | Đáng ngờ | Chạy ra dữ liệu, không dấu hiệu | PHTT sửa đúng | EX sau PHTT (%) | Trần (%) |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Qwen2.5-Coder-7B | 709 | 181 | 163 | 74 | 407 | 92 (22,0%) | 52,22 | 73,47 |
| Gemma 4 E4B | 831 | 89 | 155 | 63 | 396 | 112 (36,5%) | 61,47 | 74,19 |

*Các nhóm sau cột “Đúng ngay” chỉ gồm câu sai ở lần thử đầu. Trong ngoặc: tỷ lệ sửa đúng trong nhóm được kích hoạt (lỗi, quá hạn, rỗng, toàn NULL, đáng ngờ). Trần: EX đạt được nếu mọi câu được kích hoạt đều được sửa đúng, tức giới hạn trên của mọi phương pháp chỉ kích hoạt theo tín hiệu thực thi.*

Bảng này cho ba nhận xét.

**Thứ nhất, phương pháp kích hoạt theo tín hiệu thực thi có trần khoảng 73–74%.** Kiểm tra kết quả đáng ngờ nâng trần này thêm khoảng 4–5 điểm so với chỉ kích hoạt khi lỗi hoặc rỗng, nhưng vẫn còn 407 câu ở Qwen và 396 câu ở Gemma (26–27% tập kiểm tra) chạy ra dữ liệu mà không có dấu hiệu nào để vòng sửa bám vào.

**Thứ hai, PHTT còn cách xa trần của chính nó.** PHTT sửa đúng 22,0% số câu được kích hoạt ở Qwen và 36,5% ở Gemma, nên còn cách trần 21,3 và 12,7 điểm. Thêm vòng sửa không thu hẹp khoảng này: ở giai đoạn thiết kế, vòng thứ ba và thứ tư chỉ thêm tối đa 0,18 điểm (mục 4.3.1). Trên tập kiểm định, khoảng hai phần ba số câu sửa trượt kết thúc bằng một câu chạy ra dữ liệu nhưng vẫn sai, tức mô hình đã sửa hết lỗi mà thông điệp chỉ ra nhưng chọn sai ý; chỉ khoảng một phần ba còn lỗi hoặc rỗng. Nút thắt vì vậy nằm ở khả năng của mô hình, không nằm ở khâu phát hiện câu sai hay ở lượng thông tin trong thông điệp, điều cũng khớp với việc thêm chẩn đoán nguyên nhân gần như không đổi EX.

**Thứ ba, khả năng dùng phản hồi khác nhau giữa các mô hình.** Gemma sửa được 36,5% số câu được kích hoạt, gần 1,7 lần Qwen. Khác biệt này cũng xuất hiện ở cấu hình tự xem lại, không có thông tin thực thi. Qwen đổi SQL ở 18,8% số câu (289 câu); trong 79 câu đúng bị đổi, 29 câu thành sai, và chỉ 8 câu thuộc nhóm chạy ra dữ liệu nhưng sai được sửa đúng. Gemma đổi SQL ở 21,3% số câu (326 câu); trong 100 câu đúng bị đổi, chỉ 21 câu thành sai, và có 23 câu thuộc nhóm chạy ra dữ liệu nhưng sai được sửa đúng. Như vậy nhận định của Huang et al. (2024) rằng mô hình khó tự sửa khi không có tín hiệu bên ngoài đúng với Qwen2.5-Coder-7B nhưng không hoàn toàn đúng với Gemma: khả năng tự sửa là thuộc tính của từng mô hình, không phải giới hạn chung của LLM cỡ nhỏ.

Bảng 4.12 phân rã các câu còn sai sau PHTT theo hình dạng kết quả so với đáp án chuẩn.

**Bảng 4.12.** Câu còn sai sau PHTT theo hình dạng kết quả trả về (tập kiểm tra, đầu vào D)

| Kết quả so với đáp án | Qwen: không kích hoạt | Qwen: kích hoạt, sửa trượt | Gemma: không kích hoạt | Gemma: kích hoạt, sửa trượt |
|:---|:---:|:---:|:---:|:---:|
| Không chạy được | 0 | 27 | 1 | 12 |
| Rỗng | 0 | 74 | 0 | 39 |
| Sai số cột | 86 | 26 | 73 | 21 |
| Đúng số cột, sai số dòng | 122 | 47 | 127 | 38 |
| Cùng kích thước, sai giá trị | 199 | 152 | 195 | 85 |
| **Tổng** | **407** | **326** | **396** | **195** |

Phân rã này cho thấy bốn điều.

- **Loại sai nhiều nhất là cùng kích thước nhưng sai giá trị** (48% số câu sai ở cả hai mô hình): câu trả lời đúng cấu trúc nhưng chọn nhầm thực thể, nhầm cột hoặc nhầm điều kiện. Đây là lỗi về nghĩa thuần túy.
- **Câu sai thường sai hẳn chứ không gần đúng.** Soft F1 trung bình của các câu sai chỉ là 8,6 ở Qwen và 10,2 ở Gemma; 75% câu sai của Qwen có Soft F1 bằng 0, chỉ khoảng 10% có Soft F1 từ 0,5 trở lên.
- **Sai số cột (15–16% số câu sai) một phần là sai hình thức**: mô hình trả thừa hoặc thiếu cột so với câu hỏi, mà EX của BIRD chấm chặt số và thứ tự cột.
- **Trong nhóm đã kích hoạt mà sửa trượt**, ba mã chẩn đoán chiếm phần lớn: sai tên cột (122 câu ở Qwen, 41 ở Gemma), điều kiện lọc không khớp (94 và 74) và kết quả là một số 0 (57 và 37). Qwen yếu rõ ở khâu ghép tên cột với lược đồ.

Theo loại câu SQL chuẩn, tỷ lệ sai cao nhất ở câu có truy vấn con lồng nhau (64,2% ở Qwen, 56,1% ở Gemma), câu GROUP BY (61,8% và 44,7%) và câu nối bảng có sắp xếp (60,0% và 45,0%), thấp nhất ở câu chỉ gộp (31,3% và 32,7%) và câu chỉ lọc (39,5% và 27,7%). Tóm lại, phản hồi thực thi đã xử lý phần lớn lỗi mà thực thi phát hiện được; phần còn lại là lỗi hiểu câu hỏi, không để lại dấu vết trong cơ sở dữ liệu. Đây là lý do cần hướng thay đổi chính mô hình (mục 4.6.2).

### 4.6.2. Tinh chỉnh thay đổi hành vi mô hình như thế nào

Mục này dùng kết quả Điều kiện B (mục 4.4.3). Ngoài việc giảm lỗi tên cột, SFT để lại ba dấu vết trong nhật ký.

- **Không còn viết chuỗi tiếng Việt vào câu SQL.** Qwen2.5-Coder-7B gốc ở Điều kiện A viết chuỗi tiếng Việt vào SQL ở 29 câu của tập kiểm tra (mục 4.6.3); Qwen-SFT không còn câu nào. Vì Điều kiện B còn thêm mô tả cột vào prompt, phần này chưa tách được tác dụng riêng của SFT.
- **Ít đổi câu trả lời khi được yêu cầu xem lại.** Ở cấu hình tự xem lại (L1, Phụ lục C), Qwen-SFT chỉ đổi SQL ở 9,0% số câu (138 câu), so với 18,1% của Qwen gốc ở Điều kiện A. Lời nhắc chung chung ở L2 và L3 chỉ làm Qwen-SFT sửa được 3 câu, còn thông điệp cụ thể của PHTT cơ bản sửa được 54 câu.
- **Đổi đúng và đổi sai cùng lúc.** So với mô hình gốc trong cùng Điều kiện B, SFT sửa đúng 193 câu nhưng làm sai 109 câu vốn đúng, và nhóm 145 câu khó giảm từ 37,93% xuống 28,97%. Báo cáo chưa phân tích từng câu trong 109 câu bị làm sai, nên chưa xác định được nguyên nhân.

Về mặt thực tế, Qwen-SFT kèm PHTT cơ bản đạt 56,13% ở Điều kiện B, còn Gemma gốc kèm PHTT đạt 61,47% với đầu vào D mà không cần huấn luyện. Hai con số này không so trực tiếp được vì khác điều kiện đo (mục 3.6.3). Muốn biết SFT có xứng với 8,67 giờ A100 hay không, cần huấn luyện lại adapter trên mô hình gốc bf16 rồi đo cùng thiết lập với hai mô hình gốc. Phân tích ở mục 4.6.1 cho thấy đây là hướng đáng làm: phần lớn câu còn sai là lỗi hiểu câu hỏi mà phản hồi thực thi không chạm tới, còn SFT tác động trực tiếp lên cách mô hình đọc câu hỏi và lược đồ.

### 4.6.3. Phần chênh lệch tiếng Việt – tiếng Anh nằm ở đâu

Phân tích theo loại lỗi dưới đây được làm ở Điều kiện A, trước khi có đầu vào D, với PHTT cơ bản (L4). Bảng 4.13 so lần thử đầu của cùng mô hình khi câu hỏi bằng tiếng Việt và khi câu hỏi bằng tiếng Anh gốc.

**Bảng 4.13.** Trạng thái lần thử đầu theo ngôn ngữ câu hỏi (tập kiểm tra, Điều kiện A)

| Mô hình | Ngôn ngữ | Đúng | Lỗi hoặc quá hạn | Rỗng hoặc toàn NULL | Chạy ra dữ liệu nhưng sai | PHTT cơ bản sửa đúng / được kích hoạt |
|:---|:---|:---:|:---:|:---:|:---:|:---:|
| Qwen2.5-Coder-7B | Việt | 732 | 172 | 180 | 450 | 59 / 352 (16,8%) |
|  | Anh | 810 | 144 | 142 | 438 | 69 / 286 (24,1%) |
|  | **Chênh lệch** | **−78** | **+28** | **+38** | **+12** |  |
| Gemma 4 E4B | Việt | 784 | 98 | 173 | 479 | 84 / 271 (31,0%) |
|  | Anh | 834 | 76 | 161 | 463 | 79 / 237 (33,3%) |
|  | **Chênh lệch** | **−50** | **+22** | **+12** | **+16** |  |

Phần lớn số câu đúng bị mất khi chuyển sang tiếng Việt rơi vào nhóm lỗi hoặc rỗng: 66/78 câu (85%) ở Qwen và 34/50 câu (68%) ở Gemma. Nhóm chạy ra dữ liệu nhưng sai chỉ tăng 12–16 câu. Câu hỏi tiếng Việt vì vậy chủ yếu làm mô hình nối sai sang tên cột hoặc giá trị tiếng Anh, còn mức hiểu ý câu hỏi gần như ngang bản tiếng Anh. Dù đây đúng là loại lỗi phản hồi nhắm tới, khoảng cách vẫn không thu hẹp vì hai lý do: bản tiếng Anh cũng được sửa với tỷ lệ tương đương, và với Qwen, phản hồi kém hiệu quả hơn khi câu hỏi bằng tiếng Việt (16,8% so với 24,1%). Vì thế khoảng cách của Qwen nới từ 5,21 lên 5,74 điểm, còn ở Gemma, nơi hai tỷ lệ gần nhau, khoảng cách hẹp lại chút ít (3,19 xuống 2,94 điểm).

Một nguyên nhân dễ thấy nhưng chiếm phần nhỏ là chuỗi tiếng Việt lọt vào câu SQL, gặp ở 29 câu với Qwen (1,9%) và 26 câu với Gemma (1,7%). Có hai dạng:

- **Nhãn đầu ra tiếng Việt**, chẳng hạn CASE WHEN label = '+' THEN 'Có' ELSE 'Không' END trong khi SQL chuẩn trả 'YES'/'NO'. Dạng này chiếm 21/29 câu ở Qwen. Về nội dung, câu trả lời không sai; EX chấm sai vì so khớp chuỗi.
- **Giá trị lọc bị dịch**, chẳng hạn A3 = 'Đông Bohemia' thay cho giá trị được lưu 'east Bohemia'. Dạng này chiếm 15/26 câu ở Gemma.

Trong 26/29 và 23/26 trường hợp, chuỗi tiếng Việt được chép từ câu hỏi hoặc kiến thức ngoài đã dịch. Có chỗ chính bản dịch đã đổi nghĩa: câu bird-dev-00090 dịch “east Bohemia” thành “Đông Bắc Bohemia”. Phản hồi thực thi gần như không cứu được nhóm này: chỉ 8/29 và 10/26 câu được kích hoạt, vì truy vấn đếm trả về 0 hoặc nhãn CASE vẫn được xem là có dữ liệu; sau phản hồi vẫn còn 26 và 17 câu chứa chuỗi tiếng Việt. Cùng các câu đó, bản tiếng Anh sau phản hồi đúng 10 câu ở mỗi mô hình, bản tiếng Việt chỉ đúng 3 câu (Qwen) và 6 câu (Gemma). Phần chênh này tương đương 0,3–0,5 điểm, chưa tới một phần mười khoảng cách Việt–Anh. Phát hiện này dẫn tới hai dấu hiệu đáng ngờ của PHTT (kết quả là một số 0, chuỗi tiếng Việt không có trong cột). Với đầu vào D, dấu hiệu chuỗi tiếng Việt chỉ còn kích hoạt 1 câu ở mỗi mô hình, vì mô tả cột giúp mô hình dùng đúng giá trị được lưu.

### 4.6.4. Các quyết định trên tập kiểm định đáng tin đến mức nào

Tập kiểm định được dùng cho hai loại quyết định, và hai loại này chuyển sang tập kiểm tra với mức độ khác nhau. Các quyết định về phương pháp, so trên cùng một mô hình, chuyển sang tập kiểm tra tốt: mức tăng của PHTT so với lần thử đầu là +5,63 và +6,71 điểm trên tập kiểm định so với +6,00 và +7,30 điểm trên tập kiểm tra; kiểm tra kết quả đáng ngờ tăng EX ở cả hai tập còn chẩn đoán nguyên nhân không đổi EX ở cả hai tập; few-shot không vượt zero-shot trên tập kiểm định và không giúp hoặc làm giảm EX trên tập kiểm tra; SFT tăng 7,44 điểm trên tập kiểm định và 5,48 điểm trên tập kiểm tra. Đây là so sánh cặp (cùng mô hình, cùng câu hỏi, chỉ khác phương pháp), nên ít phụ thuộc vào việc tập kiểm định có những cơ sở dữ liệu nào.

Xếp hạng giữa hai mô hình thì không chuyển sang tập kiểm tra. Trên tập kiểm định, Qwen2.5-Coder-7B hơn Gemma 4 E4B 4,72 điểm, và khi lấy mẫu lại có hoàn lại theo cơ sở dữ liệu (10.000 lần), Qwen thắng trong 99,6% số lần, nên thứ hạng trên tập kiểm định không phải do nhiễu (Điều kiện A). Trên tập kiểm tra với đầu vào D, Gemma thắng ở 9/11 cơ sở dữ liệu ở zero-shot và ở cả 11/11 sau PHTT, cách xa nhất ở debit_card_specializing (56,2% so với 32,8% ở zero-shot) và thrombosis_prediction (50,9% so với 31,3%); Gemma cũng thắng với câu hỏi tiếng Anh (56,71% so với 52,41%), nên sự đảo chiều không do ngôn ngữ. Độ phức tạp SQL không giải thích được sự đảo chiều (SQL chuẩn của tập kiểm định trung bình 176 ký tự so với 161 ký tự ở tập kiểm tra, cùng khoảng 0,9 phép JOIN mỗi câu), nguồn dịch cũng vậy (trên tập kiểm định, Qwen dẫn ở cả ba nhóm dịch bởi người, GPT và mô hình mở). Cách giải thích còn lại là mỗi mô hình mạnh yếu khác nhau theo từng cơ sở dữ liệu, trong khi tập kiểm định chỉ có 7 cơ sở dữ liệu, một trong số đó chỉ có 6 câu.

Hệ quả là việc chọn cấu hình phản hồi và chọn checkpoint trên tập kiểm định đáng tin, còn việc chọn Qwen2.5-Coder-7B làm mô hình chính chỉ đúng với 7 cơ sở dữ liệu của tập kiểm định. Giữ Gemma trong toàn bộ thực nghiệm là biện pháp phòng ngừa, và trên tập kiểm tra nó đã phát huy tác dụng. Nếu làm lại, nên chọn mô hình trên một tập kiểm định có nhiều cơ sở dữ liệu hơn, kể cả khi mỗi cơ sở dữ liệu có ít câu hơn.

## 4.7. SO SÁNH VỚI CÁC CÔNG TRÌNH ĐÃ CÔNG BỐ

Hiện chưa có nhiều kết quả công bố trên ViBIRD dev với mô hình mở cỡ nhỏ; công trình gần nhất (Dinh & Tran, 2026) tập trung vào cách chọn ví dụ few-shot. Bảng 4.14 vì vậy đặt kết quả của đề tài cạnh các công trình trên BIRD dev tiếng Anh để tham khảo.

**Bảng 4.14.** Kết quả của đề tài và một số công trình trên BIRD dev / ViBIRD dev

| Công trình | Câu hỏi | Mô hình nền | Phương pháp | EX (%) |
|:---|:---|:---|:---|:---:|
| BIRD (Li et al., 2023) | Anh | GPT-4 | Zero-shot + kiến thức ngoài | 46,35 |
| DIN-SQL (Pourreza & Rafiei, 2023) | Anh | GPT-4 | Phân rã nhiều bước, tự sửa | 50,72 |
| DAIL-SQL (Gao et al., 2024) | Anh | GPT-4 | Chọn ví dụ few-shot | 54,76 |
| CodeS-7B (Li et al., 2024) | Anh | CodeS-7B | Tiền huấn luyện SQL + SFT | 57,00 |
| SQL-R1 (Ma et al., 2025) | Anh | Qwen2.5-Coder-7B | Học tăng cường, suy luận dài | 67,10 |
| Arctic-Text2SQL-R1 (Yao et al., 2025) | Anh | Mô hình mở 32B | Học tăng cường, suy luận dài | 70,47 |
| Đề tài (đầu vào D) | Anh | Qwen2.5-Coder-7B | Zero-shot + PHTT cơ bản | 57,69 |
| Đề tài (đầu vào D) | Anh | Gemma 4 E4B | Zero-shot + PHTT cơ bản | 61,15 |
| Đề tài (đầu vào D) | Việt | Qwen2.5-Coder-7B | Zero-shot + PHTT | 52,22 |
| Đề tài (đầu vào D) | Việt | Gemma 4 E4B | Zero-shot + PHTT | 61,47 |
| Đề tài (B) | Việt | Qwen2.5-Coder-7B | QLoRA SFT + PHTT cơ bản | 56,13 |

Các con số trong bảng không so sánh trực tiếp được, vì khác nhau về ngôn ngữ câu hỏi, cỡ mô hình, chế độ suy luận và cách lọc lược đồ. Bảng chỉ cho thấy vị trí tương đối. Với câu hỏi tiếng Anh, mô hình mở 4,5–7,6B tắt chế độ suy nghĩ cùng vòng phản hồi khoảng 1,2–1,3 lần gọi mỗi câu đạt 57,69–61,15%, cùng khoảng với các hệ thống dùng GPT-4 năm 2023 và với CodeS-7B. Với câu hỏi tiếng Việt, Gemma 4 E4B kèm PHTT đạt 61,47%. Các hệ thống học tăng cường có suy luận dài vẫn cao hơn khoảng 6–9 điểm. Đây là hướng mở rộng được bàn ở phần Kết luận.

---

# CHƯƠNG 5: ỨNG DỤNG MINH HỌA VISQL

Để minh họa cách phản hồi thực thi hoạt động trong một tình huống tra cứu thực tế, nhóm xây dựng ứng dụng web cục bộ ViSQL. Người dùng nhập câu hỏi tiếng Việt trên một cơ sở dữ liệu SQLite, xem câu SQL của lần thử đầu đặt cạnh câu SQL sau vòng sửa, và xem lại từng thông điệp đã gửi cho mô hình.

## 5.1. KIẾN TRÚC VÀ CƠ CHẾ AN TOÀN

ViSQL gồm một máy chủ Python chạy trên địa chỉ nội bộ 127.0.0.1 và một giao diện viết bằng HTML, CSS và JavaScript thuần. Máy chủ không viết lại logic mà gọi trực tiếp các thành phần của hệ thống thực nghiệm: prompt, hai phương pháp zero-shot và phản hồi thực thi, và hàm thực thi SQL. Vì vậy thông điệp phản hồi, gợi ý giá trị và gợi ý lược đồ trong ứng dụng giống hệt cấu hình PHTT cơ bản đã đánh giá ở Chương 4.

Mặc định, ứng dụng tự khởi chạy Qwen2.5-Coder-3B-Instruct (BF16) qua MLX trên máy Mac dùng chip Apple. Khi đặt biến môi trường trỏ tới một endpoint tương thích OpenAI, ứng dụng có thể dùng mô hình 7B hoặc mô hình đã tinh chỉnh đang được phục vụ ở nơi khác. Câu SQL do mô hình sinh ra phải qua hai lớp kiểm tra trước khi chạy: phải bắt đầu bằng SELECT hoặc WITH, và được chạy ở chế độ chỉ đọc với các giới hạn ở Bảng 5.1.

**Bảng 5.1.** Các tham số vận hành mặc định của ViSQL

| Thành phần | Giá trị mặc định |
|:---|:---|
| Mô hình cục bộ | Qwen2.5-Coder-3B-Instruct, BF16, qua MLX |
| Giải mã | Tham lam (temperature = 0), tối đa 512 token |
| Phản hồi thực thi | PHTT cơ bản: kích hoạt khi lỗi, quá hạn, rỗng hoặc toàn NULL; tối đa 2 vòng |
| Thực thi SQL | Chỉ SELECT/WITH, chỉ đọc, tối đa 5 giây và 100 dòng |
| Câu hỏi | Tối đa 1.500 ký tự; xử lý lần lượt từng câu |

## 5.2. GIAO DIỆN VÀ LUỒNG SỬ DỤNG

![Hình 5.1. Giao diện chính của ViSQL](hinh/hinh-5-1-giao-dien-visql.png)

*Hình 5.1. Giao diện chính của ViSQL*

Giao diện (Hình 5.1) gồm cột chính và một thanh bên. Thanh bên cho chọn cơ sở dữ liệu, xem lược đồ (tên cột, kiểu dữ liệu, khóa chính, khóa ngoại) và chọn câu hỏi mẫu. Ứng dụng có sẵn hai cơ sở dữ liệu lấy từ tập nguồn ViBIRD-train: Đoàn tàu (trains) và Cửa hàng bán lẻ (retail_world). Cột chính có ô nhập câu hỏi, công tắc Tự sửa SQL và ba tab: Kết quả, So sánh SQL và Nhật ký thực thi.

Ví dụ trong hình là câu hỏi “Liệt kê mã các đoàn tàu chạy theo hướng đông.” trên cơ sở dữ liệu Đoàn tàu. Ở lần thử đầu, mô hình viết điều kiện lọc bằng tiếng Việt (direction = 'đông'); truy vấn chạy được nhưng trả về 0 dòng. Tab So sánh SQL (Hình 5.2) đặt câu này cạnh câu sau vòng sửa, đã đổi thành 'east' và trả về 10 dòng.

![Hình 5.2. Tab So sánh SQL: lần thử đầu và câu sau vòng sửa](hinh/hinh-5-2-so-sanh-sql.png)

*Hình 5.2. Tab So sánh SQL: lần thử đầu và câu sau vòng sửa*

Tab Nhật ký thực thi (Hình 5.3) cho thấy lý do của thay đổi: thông điệp gửi lại cho mô hình báo rằng cột trains.direction không có giá trị 'đông' và các giá trị đang lưu là 'east', 'west'. Đây chính là gợi ý giá trị mô tả ở mục 3.4.2. Nhật ký cũng ghi lý do dừng vòng lặp và cho xem toàn bộ đầu vào, đầu ra của mô hình ở mỗi lượt.

![Hình 5.3. Tab Nhật ký thực thi với thông điệp phản hồi đã gửi](hinh/hinh-5-3-nhat-ky-thuc-thi.png)

*Hình 5.3. Tab Nhật ký thực thi với thông điệp phản hồi đã gửi*

Nhãn Đã thực thi chỉ cho biết câu SQL chạy được và có dữ liệu, không bảo đảm câu trả lời đúng ý câu hỏi. Vì ứng dụng không có SQL chuẩn khi dùng thật, người dùng vẫn cần đối chiếu câu SQL và bảng kết quả.

## 5.3. GIỚI HẠN CỦA ỨNG DỤNG

- Mô hình mặc định chỉ có 3 tỉ tham số để chạy được trên máy cá nhân, nhỏ hơn các mô hình đã đánh giá ở Chương 4. Muốn có chất lượng tương đương, cần trỏ ứng dụng tới endpoint phục vụ mô hình 7B hoặc Qwen-SFT.
- Ứng dụng chỉ làm việc với tệp SQLite và hai cơ sở dữ liệu cấu hình sẵn; chưa cho tải cơ sở dữ liệu khác hay kết nối PostgreSQL, MySQL.
- Mỗi câu hỏi được xử lý độc lập, không có hội thoại nhiều lượt, và ô kiến thức ngoài để trống.
- Điểm mù của phản hồi thực thi vẫn còn. Với câu mẫu “Có bao nhiêu đoàn tàu chạy theo hướng đông?”, mô hình 3B cũng viết direction = 'đông', nhưng COUNT(*) trả về một dòng có giá trị 0 nên được xem là chạy thành công và vòng sửa không được kích hoạt. Người dùng cần tự kiểm tra những trường hợp như vậy.

---

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. KẾT QUẢ ĐẠT ĐƯỢC

Đề tài xây dựng một quy trình thực nghiệm tái lập được cho Text-to-SQL tiếng Việt trên ViBIRD, trong đó mọi quyết định thiết kế được đưa ra trên tập kiểm định và tập kiểm tra chỉ dùng để báo cáo. Trên quy trình đó, nhóm đánh giá hai hướng cải thiện độc lập cho mô hình mở cỡ nhỏ: phản hồi thực thi lúc suy luận và tinh chỉnh có giám sát bằng QLoRA. Bốn câu hỏi nghiên cứu được trả lời như sau.

- **RQ1 (năng lực zero-shot và khoảng cách ngôn ngữ).** Trên tập kiểm định, EX của 12 mô hình mở trải từ 22,87% đến 58,80%; Qwen2.5-Coder-7B và Gemma 4 E4B dẫn đầu, còn mô hình mới hơn chưa chắc tốt hơn. Thứ hạng giữa hai mô hình đầu đảo chiều trên tập kiểm tra, vì tập kiểm định chỉ có 7 cơ sở dữ liệu. Trên tập kiểm tra, câu hỏi tiếng Việt thấp hơn câu hỏi tiếng Anh gốc 6,52 điểm ở Qwen và 2,61 điểm ở Gemma ở zero-shot với đầu vào D (p ≤ 0,005), và phản hồi thực thi không thu hẹp khoảng cách này. Ở Điều kiện A, phần chênh lệch chủ yếu là câu lỗi và câu rỗng (85% ở Qwen, 68% ở Gemma), tức khó khăn khi nối câu hỏi tiếng Việt với tên cột và giá trị tiếng Anh; chuỗi tiếng Việt lọt vào SQL chỉ chiếm 0,3–0,5 điểm.
- **RQ2 (phản hồi thực thi sửa được gì).** PHTT tăng EX trên tập kiểm tra từ 46,22% lên 52,22% ở Qwen và từ 54,17% lên 61,47% ở Gemma (p < 10<sup>−27</sup>), không làm sai câu nào, với 1,27–1,36 lần gọi mỗi câu. Thang ablation cho thấy báo lỗi hoặc báo kết quả rỗng đóng góp nhiều nhất (+2,41 và +3,65 điểm), kiểm tra kết quả đáng ngờ đứng thứ hai (+1,57 và +2,41 điểm), gợi ý giá trị thêm khoảng 1,2–1,4 điểm, còn gợi ý lược đồ và chẩn đoán nguyên nhân không thay đổi EX có ý nghĩa. PHTT sửa đúng 22,0% (Qwen) và 36,5% (Gemma) số câu được kích hoạt; khoảng 26% câu của tập kiểm tra chạy ra dữ liệu nhưng sai mà không có dấu hiệu nào thì nằm ngoài tầm. Tự xem lại không có thông tin thực thi tốn gấp đôi lượt gọi, làm giảm EX ở Qwen và chỉ tăng ít ở Gemma; few-shot với ví dụ từ cơ sở dữ liệu khác không giúp Qwen và làm Gemma giảm 2,87 điểm.
- **RQ3 (SFT thay đổi gì).** Tinh chỉnh QLoRA trên 8.162 mẫu đã sàng lọc tăng EX của Qwen2.5-Coder-7B trên tập kiểm tra từ 47,13% lên 52,61% so với chính mô hình gốc ở cùng Điều kiện B (p = 1,5 × 10<sup>−6</sup>). Mức tăng đến từ việc giảm lỗi thực thi (163 xuống 77 câu), còn tỷ lệ câu chạy được nhưng sai nghĩa gần như không đổi. SFT không phải cải thiện thuần: mô hình sửa đúng 193 câu nhưng làm sai 109 câu vốn đúng, và nhóm câu khó giảm 8,97 điểm.
- **RQ4 (kết hợp hai hướng).** PHTT cơ bản vẫn tăng thêm 3,52 điểm trên Qwen-SFT, đạt 56,13% (54 câu sửa đúng), tức cao hơn mô hình gốc cùng điều kiện 9,00 điểm, với chi phí tăng khoảng 24% token. Hai hướng sửa cùng một loại lỗi nhưng ở hai thời điểm: SFT giảm lỗi tên cột ngay từ lần thử đầu, còn phản hồi xử lý phần lỗi và lệch giá trị còn lại khi có tín hiệu thực thi.

Gộp lại, cả hai hướng cải thiện đều tác động chủ yếu lên những câu sai vì neo vào cơ sở dữ liệu chưa đúng. Còn hai khoảng trống: trong nhóm được kích hoạt, PHTT còn cách trần 13–21 điểm vì mô hình chưa dùng hết thông tin phản hồi; ngoài nhóm đó, khoảng 26% câu của tập kiểm tra hiểu sai ý câu hỏi mà phản hồi thực thi không chạm tới, vì chưa có cách phát hiện câu SQL chạy được nhưng sai nghĩa khi không có đáp án.

Ngoài ra, nhóm xây dựng ứng dụng web cục bộ ViSQL dùng lại đúng prompt, vòng lặp phản hồi và hàm thực thi chỉ đọc của hệ thống thực nghiệm, để minh họa quá trình tự sửa SQL với câu hỏi tiếng Việt.

## 2. HẠN CHẾ CỦA NGHIÊN CỨU

- **Qwen-SFT chưa đo cùng thiết lập với mô hình gốc.** Hai mô hình gốc được đánh giá trên vLLM bf16 với đầu vào D; Qwen-SFT trên Transformers NF4 và không giới hạn thời gian, vì adapter QLoRA học trên trọng số NF4 không chuyển nguyên vẹn sang trọng số bf16. Báo cáo chỉ so sánh trong cùng điều kiện, nên chưa có so sánh trực tiếp giữa Gemma và Qwen-SFT.
- **SFT mới làm trên một mô hình** (Qwen2.5-Coder-7B), bằng SFT trực tiếp, chưa thử trên Gemma hay với dữ liệu sinh có lọc.
- **Phản hồi thực thi không thấy lỗi ngữ nghĩa.** Khoảng 56–67% câu còn sai sau PHTT chạy ra dữ liệu ngay từ lần đầu mà không có dấu hiệu đáng ngờ nào, nên không kích hoạt vòng sửa.
- **SFT có tác dụng phụ.** SFT làm sai 109 câu vốn đúng, EX ở nhóm câu khó giảm, một số cơ sở dữ liệu giảm 3–4 điểm, và adapter chưa gộp làm thời gian sinh tăng khoảng 2,3 giây mỗi câu. Nguyên nhân chưa được phân tích ở mức từng truy vấn.
- **Tập kiểm định chỉ có 7 cơ sở dữ liệu.** Các quyết định so trên cùng một mô hình (cấu hình phản hồi, checkpoint) chuyển sang tập kiểm tra tốt, nhưng xếp hạng giữa các mô hình thì không: Qwen2.5-Coder-7B dẫn trên tập kiểm định nhưng thua Gemma ở 9/11 cơ sở dữ liệu của tập kiểm tra ở zero-shot và ở cả 11/11 sau PHTT.
- **EX chấm sai một số câu trả lời chấp nhận được.** Ví dụ, nhãn 'Có'/'Không' thay cho 'YES'/'NO' bị tính là sai. Báo cáo chưa có phân tích lỗi thủ công để đo tỷ lệ những trường hợp như vậy.
- **Giới hạn của dữ liệu và hạ tầng.** BIRD không công bố tập test nên mọi kết quả cuối đo trên tập kiểm tra (tập dev của ViBIRD); tập này có 7 câu đáp án không hoàn toàn tất định và toàn bộ được dịch bằng mô hình mở. vLLM cũng không hoàn toàn tất định giữa các phiên (lệch tới 0,3–0,4 điểm), và đề tài chỉ xét mô hình mở ≤ 10B đã tắt chế độ suy nghĩ.

## 3. HƯỚNG PHÁT TRIỂN

- Huấn luyện lại adapter bằng LoRA trên mô hình gốc bf16 (mã nguồn đã sẵn sàng) và phục vụ bằng vLLM, để so sánh mô hình gốc và Qwen-SFT trên cùng thiết lập, chạy đủ thang PHTT và đo đúng tốc độ suy luận.
- Tinh chỉnh Gemma 4 E4B trên cùng gói dữ liệu, và thử lấy mẫu có lọc theo kết quả thực thi (rejection sampling) để tạo thêm dữ liệu huấn luyện.
- Kết hợp phản hồi với sinh nhiều ứng viên rồi chọn theo kết quả thực thi, để chạm tới nhóm câu chạy ra dữ liệu nhưng sai mà không có dấu hiệu đáng ngờ nào.
- Nâng tỷ lệ sửa đúng trong nhóm được kích hoạt, hiện mới 22–37%: thông điệp chi tiết hơn (chẩn đoán nguyên nhân) không giúp, nên hướng hợp lý hơn là dùng mô hình tự sửa tốt hơn (như Gemma) làm bộ sửa cho câu do mô hình khác sinh ra.
- Chọn mô hình trên tập kiểm định có nhiều cơ sở dữ liệu hơn, và phân tích thủ công một mẫu câu sai để đo phần EX chấm sai câu trả lời chấp nhận được.
- Thử học tăng cường với phần thưởng từ kết quả thực thi, theo hướng của SQL-R1 và Arctic-Text2SQL-R1, và so sánh chế độ suy nghĩ có giới hạn token với cách “viết nhanh rồi sửa bằng phản hồi”.
- Phát triển ViSQL: kết nối PostgreSQL và MySQL, hỗ trợ hội thoại nhiều lượt và dùng Qwen-SFT đã gộp trọng số.

---

# DANH MỤC TÀI LIỆU THAM KHẢO

Các tài liệu dưới đây được sắp xếp theo thứ tự bảng chữ cái theo họ tác giả đầu tiên và đã được đối chiếu thông tin xuất bản với bản gốc.

[1] Chen, X., Lin, M., Schärli, N., & Zhou, D. (2024). Teaching large language models to self-debug. *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*, 8746–8825. arXiv:2304.05128.

[2] Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). QLoRA: Efficient finetuning of quantized LLMs. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 10088–10115.

[3] Dinh, M. H., & Tran, T. K. (2026). ViR²: Beam-guided semantic and syntactic example selection for prompting Vietnamese Text-to-SQL. *Vietnam Journal of Science, Technology and Engineering*. DOI: 10.31276/VJSTE.2025.0089. (Kèm bộ dữ liệu ViBIRD công bố tại https://huggingface.co/datasets/hoadm/vibird).

[4] Gao, D., Wang, H., Li, Y., Sun, X., Qian, Y., Ding, B., & Zhou, J. (2024). Text-to-SQL empowered by large language models: A benchmark evaluation. *Proceedings of the VLDB Endowment (PVLDB)*, 17(5), 1132–1145.

[5] Gemma Team. (2026). Gemma 4 Technical Report. *Google DeepMind*, arXiv:2607.02770.

[6] Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2022). LoRA: Low-rank adaptation of large language models. *Proceedings of the Tenth International Conference on Learning Representations (ICLR 2022)*. arXiv:2106.09685.

[7] Huang, J., Chen, X., Mishra, S., Zheng, H. S., Yu, A. W., Song, X., & Zhou, D. (2024). Large language models cannot self-correct reasoning yet. *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*. arXiv:2310.01798.

[8] Hui, B., Yang, J., Cui, Z., Yang, J., Liu, D., Zhang, L., Liu, T., Zhang, J., Yu, B., Lu, K., Dang, K., Fan, Y., Zhang, Y., Yang, A., Men, R., Huang, F., Zheng, B., Miao, Y., Quan, S., Feng, Y., Ren, X., Ren, X., Zhou, J., & Lin, J. (2024). Qwen2.5-Coder Technical Report. *Qwen Team, Alibaba*, arXiv:2409.12186.

[9] Kwon, W., Li, Z., Zhuang, S., Sheng, Y., Zheng, L., Yu, C. H., Gonzalez, J., Zhang, H., & Stoica, I. (2023). Efficient memory management for large language model serving with PagedAttention. *Proceedings of the 29th Symposium on Operating Systems Principles (SOSP '23)*, 611–626.

[10] Li, H., Zhang, J., Liu, H., Fan, J., Zhang, X., Zhu, J., Wei, R., Pan, H., Li, C., & Chen, H. (2024). CodeS: Towards building open-source language models for Text-to-SQL. *Proceedings of the ACM on Management of Data (SIGMOD 2024)*, 2(3), Article 127. arXiv:2402.16347.

[11] Li, J., Hui, B., Qu, G., Yang, J., Li, B., Li, B., Wang, B., Qin, B., Geng, R., Huo, N., Zhou, X., Ma, C., Li, G., Chang, K. C. C., Huang, F., Cheng, R., & Li, Y. (2023). Can LLM already serve as a database interface? A big bench for large-scale database grounded Text-to-SQLs. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 42330–42357.

[12] Ma, P., Zhuang, X., Xu, C., Jiang, X., Chen, R., & Guo, J. (2025). SQL-R1: Training natural language to SQL reasoning model by reinforcement learning. *Advances in Neural Information Processing Systems (NeurIPS 2025)*. arXiv:2504.08600.

[13] McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or percentages. *Psychometrika*, 12(2), 153–157.

[14] Nguyen, A. T., Dao, M. H., & Nguyen, D. Q. (2020). A pilot study of Text-to-SQL semantic parsing for Vietnamese. *Findings of the Association for Computational Linguistics: EMNLP 2020*, 4079–4085.

[15] Pourreza, M., & Rafiei, D. (2023). DIN-SQL: Decomposed in-context learning of Text-to-SQL with self-correction. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 36339–36348.

[16] Shi, F., Fried, D., Ghazvininejad, M., Zettlemoyer, L., & Wang, S. I. (2022). Natural language to code translation with execution. *Proceedings of the 2022 Conference on Empirical Methods in Natural Language Processing (EMNLP 2022)*, 3533–3546.

[17] Talaei, S., Pourreza, M., Chang, Y.-C., Mirhoseini, A., & Saberi, A. (2024). CHESS: Contextual harnessing for efficient SQL synthesis. arXiv:2405.16755.

[18] Wang, B., Ren, C., Yang, J., Liang, X., Bai, J., Chai, L., Yan, Z., Zhang, Q.-W., Yin, D., Sun, X., & Li, Z. (2025). MAC-SQL: A multi-agent collaborative framework for Text-to-SQL. *Proceedings of the 31st International Conference on Computational Linguistics (COLING 2025)*, 540–557. arXiv:2312.11242.

[19] Wang, C., Tatwawadi, K., Brockschmidt, M., Huang, P.-S., Mao, Y., Polozov, O., & Singh, R. (2018). Robust Text-to-SQL generation with execution-guided decoding. arXiv:1807.03100.

[20] Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*, 22(158), 209–212.

[21] Yao, Z., Sun, G., Borchmann, Ł., Shen, Z., Deng, M., Zhai, B., Zhang, H., Li, A., & He, Y. (2025). Arctic-Text2SQL-R1: Simple rewards, strong reasoning in Text-to-SQL. *Snowflake AI Research*, arXiv:2505.20315.

[22] Yu, T., Zhang, R., Yang, K., Yasunaga, M., Wang, D., Li, Z., Ma, J., Li, I., Yao, Q., Roman, S., Zhang, Z., & Radev, D. (2018). Spider: A large-scale human-labeled dataset for complex and cross-domain semantic parsing and Text-to-SQL task. *Proceedings of the 2018 Conference on Empirical Methods in Natural Language Processing (EMNLP 2018)*, 3911–3921.

[23] Zelikman, E., Wu, Y., Mu, J., & Goodman, N. (2022). STaR: Bootstrapping reasoning with reasoning. *Advances in Neural Information Processing Systems (NeurIPS 2022)*, 35, 15476–15488.

[24] Zhong, R., Yu, T., & Klein, D. (2020). Semantic evaluation for Text-to-SQL with distilled test suites. *Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP 2020)*, 396–411.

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

### A.2. Prompt ở Điều kiện B

Ở Điều kiện B (Qwen-SFT và mốc so sánh), tin nhắn hệ thống bỏ câu “The question may be in Vietnamese;”, và tin nhắn người dùng có thêm khối mô tả cột cùng dòng kiến thức ngoài luôn hiện diện:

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

Các cấu hình PHTT dựng thông điệp theo trạng thái của lần chạy. Cấu hình + báo lỗi/rỗng gửi phần mô tả trạng thái; + gợi ý giá trị thêm khối gợi ý giá trị; PHTT đầy đủ thêm khối gợi ý lược đồ:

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

## PHỤ LỤC B. CẤU HÌNH 12 MÔ HÌNH ỨNG VIÊN

Cả 12 mô hình được ghim phiên bản trọng số, chạy bằng vLLM 0.34.0 (bf16) trên một GPU NVIDIA L4 24 GB, giải mã tham lam với tối đa 1.024 token và tắt chế độ suy nghĩ ở mọi mô hình có hỗ trợ.

**Bảng B.1.** Cấu hình phục vụ vLLM của 12 mô hình ứng viên

| Tên mô hình | Hugging Face ID | Revision | Ngữ cảnh tối đa | Cờ vLLM / tham số request riêng | Ghi chú điều chỉnh kỹ thuật |
|:---|:---|:---|:---:|:---|:---|
| qwen2.5-coder-7b | Qwen/Qwen2.5-Coder-7B-Instruct | c03e6d3582 | 16.384 | Mặc định | Chạy trực tiếp, không cần điều chỉnh |
| gemma-4-e4b | google/gemma-4-E4B-it | 4ecc2ba63b | 8.192 | --language-model-only, --max-num-seqs 64, --max-num-batched-tokens 2048, --kv-cache-memory-bytes 3221225472; enable_thinking: false | Cấp cố định 3 GiB KV cache để tránh profiler giữ 5,2 GB; sửa regex extract_sql khớp ```sqlite trước ```sql |
| qwen3.5-9b | Qwen/Qwen3.5-9B | c202236235 | 16.384 | --reasoning-parser qwen3, --language-model-only, --max-num-seqs 64; enable_thinking: false | Kiến trúc lai linear-attention giới hạn số chuỗi đồng thời trên 24 GB |
| qwen3-8b | Qwen/Qwen3-8B | b968826d9c | 16.384 | enable_thinking: false | Tắt suy nghĩ qua chat_template_kwargs |
| seed-coder-8b | ByteDance-Seed/Seed-Coder-8B-Instruct | 1c5af72afa | 16.384 | Mặc định | Chạy trực tiếp, không cần điều chỉnh |
| gemma-2-9b | google/gemma-2-9b-it | 11c9b309ab | 3.072 | gpu_memory_utilization: 0.97, --max-num-seqs 64, --max-num-batched-tokens 2048; merge_system: true | 9,2B bf16 còn ít VRAM cho KV cache; template không nhận vai system nên ghép vào đầu user |
| ministral-3-8b | mistralai/Ministral-3-8B-Instruct-2512-BF16 | f6fae97957 | 16.384 | --language-model-only | Phục vụ chỉ nhánh ngôn ngữ của bản đa phương thức |
| granite-4.2-8b | ibm-granite/granite-4.2-8b | a704214412 | 16.384 | gpu_memory_utilization: 0.95; enable_thinking: false | Tăng tỷ lệ VRAM lên 0,95 để đủ 2,5 GB KV cache cho ngữ cảnh 16k |
| nemotron-nano-9b-v2 | nvidia/NVIDIA-Nemotron-Nano-9B-v2 | 6533e8de2c | 16.384 | --trust-remote-code, --mamba-ssm-cache-dtype float32, --max-num-seqs 64; system_suffix: " /no_think" | Template bỏ qua enable_thinking, cần gắn thẻ /no_think vào cuối tin nhắn hệ thống |
| exaone-3.5-7.8b | LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct | 553ea250b9 | 16.384 | --trust-remote-code | Cần cho phép mã kiến trúc tùy biến của LG AI Research |
| olmo-3-7b | allenai/Olmo-3-7B-Instruct | 6e5971d9eb | 16.384 | Mặc định | Thay thế Llama 3.1 8B (repo gated); ghi nhận 3 câu bị cắt ở 1.024 token |
| phi-4-mini | microsoft/Phi-4-mini-instruct | cfbefacb99 | 16.384 | Mặc định | Mô hình nhỏ nhất (3,8B), tốc độ sinh cao nhất trên L4 |

## PHỤ LỤC C. KẾT QUẢ Ở ĐIỀU KIỆN A VÀ KẾT QUẢ CHI TIẾT TRÊN TẬP KIỂM TRA

Trước khi có đầu vào D, hai mô hình gốc được đánh giá trên tập kiểm tra ở Điều kiện A (prompt không có mô tả cột, vLLM bf16 trên L4, giới hạn 30 giây) theo thang thông tin L0–L4: L0 là zero-shot; L1 gọi lại mọi câu với lời nhắc tự xem lại; L2 gọi lại chỉ những câu lỗi, rỗng hoặc toàn NULL với cùng lời nhắc; L3 báo cho mô hình biết câu đó có vấn đề mà không nêu chi tiết; L4 là PHTT cơ bản (lỗi SQLite, gợi ý giá trị, gợi ý lược đồ). Qwen-SFT được đo cùng thang ở Điều kiện B. Bảng C.1 giữ lại các kết quả này; Bảng C.2 tóm tắt các kết quả phụ khác ở Điều kiện A. Các kết luận rút ra từ chúng trùng với kết quả chính ở mục 4.4: phần quyết định là nội dung thông điệp, few-shot không giúp, và câu hỏi tiếng Việt thấp hơn tiếng Anh.

**Bảng C.1.** EX (%) trên tập kiểm tra theo thang thông tin L0–L4 (Điều kiện A và B)

| Mô hình (điều kiện) | L0 | L1 | L2 | L3 | L4 | L4 − L0 | Gọi/câu (L4) |
|:---|:---:|:---:|:---:|:---:|:---:|---:|:---:|
| Qwen2.5-Coder-7B (A) | 47,59 | 46,61<br>(18/34) | 48,50<br>(13/0) | 49,15<br>(23/0) | 51,56<br>(59/0) | +3,97 | 1,30 |
| Gemma 4 E4B (A) | 51,37 | 53,46<br>(58/24) | 53,26<br>(31/0) | 54,63<br>(50/0) | 56,58<br>(84/0) | +5,21 | 1,24 |
| Qwen2.5-Coder-7B SFT (B) | 52,61 | 51,76<br>(8/21) | 52,80<br>(3/0) | 52,80<br>(3/0) | 56,13<br>(54/0) | +3,52 | 1,21 |

*Trong ngoặc: số câu sửa đúng / số câu làm sai so với lần thử đầu trong cùng lượt chạy. Ở Điều kiện A, L0 là một lượt chạy zero-shot riêng. L1 tốn 2,10–2,28 lần gọi mỗi câu; L2–L4 tốn 1,19–1,30.*

**Bảng C.2.** Các kết quả phụ trên tập kiểm tra ở Điều kiện A, EX (%)

| So sánh | Qwen2.5-Coder-7B | Gemma 4 E4B |
|:---|:---:|:---:|
| Few-shot (3 ví dụ ngẫu nhiên) / L0 | 44,78 / 47,59 (p = 0,005) | 48,57 / 51,37 (p = 0,004) |
| Few-shot + L4 / L4 | 50,72 / 51,56 (p = 0,39) | 55,80 / 56,58 (p = 0,43) |
| Tiếng Anh / tiếng Việt, L0 | 52,80 / 47,59 | 54,56 / 51,37 |
| Tiếng Anh / tiếng Việt, L4 | 57,30 / 51,56 | 59,52 / 56,58 |
| L4 chỉ báo lỗi/rỗng, so với L0 (cùng phiên) | +2,74 điểm | +3,85 điểm |
| Thêm gợi ý giá trị (cùng phiên) | +1,04 điểm (p = 0,002) | +1,17 điểm (p = 0,003) |
| Thêm gợi ý lược đồ (cùng phiên) | khoảng +0,5 điểm (p = 0,077) | khoảng +0,5 điểm (p = 0,057) |

Các bảng C.3–C.5 phân rã EX (%) trên 1.534 câu của tập kiểm tra ở Điều kiện A. “Qwen” và “Gemma” là Qwen2.5-Coder-7B và Gemma 4 E4B với câu hỏi tiếng Việt (vi) hoặc tiếng Anh gốc (en); cột “SFT” là Qwen-SFT với L4, thuộc Điều kiện B. Ở các bảng này, L0 là lượt chạy zero-shot riêng. Phân rã theo độ khó và theo loại câu SQL với đầu vào D ở mục 4.5.2 và 4.6.1.

**Bảng C.3.** EX (%) theo loại câu SQL trên tập kiểm tra (Điều kiện A, B)

| Loại câu SQL | Số câu | Qwen<br>vi L0 | Qwen<br>vi L4 | Qwen<br>en L0 | Qwen<br>en L4 | Gemma<br>vi L0 | Gemma<br>vi L4 | Gemma<br>en L0 | Gemma<br>en L4 | SFT<br>vi L4 |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| JOIN | 843 | 49,11 | 53,38 | 54,80 | 60,38 | 52,19 | 57,30 | 57,89 | 63,23 | 58,36 |
| JOIN_ORDER | 160 | 40,62 | 45,62 | 48,75 | 53,12 | 45,62 | 55,62 | 41,88 | 49,38 | 55,00 |
| AGG_ONLY | 150 | 64,00 | 66,00 | 66,67 | 70,00 | 61,33 | 63,33 | 66,67 | 67,33 | 63,33 |
| NESTED | 123 | 34,96 | 36,59 | 38,21 | 38,21 | 38,21 | 43,90 | 37,40 | 42,28 | 43,09 |
| SELECT_WHERE | 119 | 51,26 | 57,14 | 53,78 | 61,34 | 59,66 | 66,39 | 62,18 | 68,91 | 61,34 |
| GROUP_BY | 76 | 32,89 | 35,53 | 36,84 | 36,84 | 43,42 | 46,05 | 42,11 | 44,74 | 38,16 |
| ORDER_LIMIT | 49 | 44,90 | 48,98 | 51,02 | 53,06 | 55,10 | 57,14 | 48,98 | 53,06 | 55,10 |
| GROUP_HAVING | 11 | 27,27 | 36,36 | 45,45 | 45,45 | 36,36 | 36,36 | 45,45 | 45,45 | 36,36 |
| SET_OP | 3 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 0,00 |
| **Tổng** | **1.534** | **47,59** | **51,56** | **52,80** | **57,30** | **51,37** | **56,58** | **54,56** | **59,52** | **56,13** |

**Bảng C.4.** EX (%) theo cơ sở dữ liệu trên tập kiểm tra (Điều kiện A, B)

| Cơ sở dữ liệu (db_id) | Số câu | Qwen<br>vi L0 | Qwen<br>vi L4 | Qwen<br>en L0 | Qwen<br>en L4 | Gemma<br>vi L0 | Gemma<br>vi L4 | Gemma<br>en L0 | Gemma<br>en L4 | SFT<br>vi L4 |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| california_schools | 89 | 24,72 | 30,34 | 34,83 | 38,20 | 25,84 | 32,58 | 25,84 | 33,71 | 34,83 |
| card_games | 191 | 43,46 | 47,64 | 50,26 | 56,02 | 44,50 | 50,26 | 50,26 | 57,07 | 59,16 |
| codebase_community | 186 | 54,84 | 58,06 | 57,53 | 61,29 | 53,76 | 60,22 | 60,22 | 66,67 | 55,91 |
| debit_card_specializing | 64 | 34,38 | 39,06 | 46,88 | 50,00 | 57,81 | 62,50 | 56,25 | 62,50 | 56,25 |
| european_football_2 | 129 | 57,36 | 61,24 | 66,67 | 67,44 | 62,02 | 65,89 | 62,02 | 64,34 | 60,47 |
| financial | 106 | 38,68 | 42,45 | 38,68 | 43,40 | 42,45 | 53,77 | 40,57 | 47,17 | 52,83 |
| formula_1 | 174 | 40,80 | 45,98 | 44,25 | 50,57 | 45,40 | 48,85 | 45,98 | 50,57 | 41,95 |
| student_club | 158 | 66,46 | 68,99 | 70,89 | 74,68 | 63,29 | 65,82 | 68,35 | 70,25 | 72,15 |
| superhero | 129 | 79,07 | 85,27 | 78,29 | 85,27 | 76,74 | 84,50 | 80,62 | 86,82 | 87,60 |
| thrombosis_prediction | 163 | 34,36 | 38,65 | 42,94 | 47,85 | 47,85 | 52,15 | 57,67 | 60,12 | 53,37 |
| toxicology | 145 | 35,86 | 37,24 | 40,69 | 44,83 | 42,76 | 45,52 | 42,07 | 46,90 | 38,62 |

**Bảng C.5.** EX (%) theo độ khó trên tập kiểm tra (Điều kiện A, B)

| Mức độ khó | Số câu | Qwen<br>vi L0 | Qwen<br>vi L4 | Qwen<br>en L0 | Qwen<br>en L4 | Gemma<br>vi L0 | Gemma<br>vi L4 | Gemma<br>en L0 | Gemma<br>en L4 | SFT<br>vi L4 |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| simple | 925 | 55,14 | 59,03 | 60,76 | 65,30 | 57,30 | 62,05 | 59,68 | 64,11 | 62,16 |
| moderate | 464 | 37,28 | 40,52 | 42,67 | 46,34 | 44,61 | 49,78 | 46,98 | 53,02 | 50,86 |
| challenging | 145 | 32,41 | 39,31 | 34,48 | 41,38 | 35,17 | 43,45 | 46,21 | 51,03 | 34,48 |

## PHỤ LỤC D. CÁC CÂU BỊ LOẠI KHỎI TẬP NGUỒN VIBIRD-TRAIN VÀ DỮ LIỆU SFT

Mọi bước loại câu chỉ áp dụng trên tập nguồn ViBIRD-train; tập kiểm tra giữ nguyên. Danh sách từng câu và lý do được lưu trong kho mã nguồn (splits/vibird_train.json và tệp loại trừ của dữ liệu SFT).

**Bảng D.1.** Các câu bị loại khi chia tập nguồn ViBIRD-train thành tập kiểm định và tập huấn luyện

| Nhóm lý do loại | Số câu | Tỷ lệ trên tập nguồn (%) | Đặc điểm chính |
|:---|:---:|:---:|:---|
| SQL chuẩn báo lỗi thực thi SQLite (OperationalError) | 350 | 3,71 | Tập trung 330 câu tại retail_world (sai tên bảng Order Details, EmployeeTerritories hoặc sai tên cột CompanyName, Salary) |
| SQL chuẩn vượt quá thời gian 30 giây (timeout) | 125 | 1,33 | Truy vấn ghép bảng lớn hoặc thiếu chỉ mục làm mất ổn định đánh giá |
| Giá trị lọc trong SQL chuẩn lệch định dạng lưu trữ | 103 | 1,09 | Chênh chữ hoa/thường ('Russell' vs 'RUSSELL'), thiếu hậu tố .0 ở mốc thời gian, hoặc thiếu dấu \ trong đường dẫn |
| SQL chuẩn đọc bảng không có dòng dữ liệu nào | 25 | 0,27 | Chủ yếu bảng mountain (22 câu) và Customer (3 câu) rỗng |
| Chạy lại SQL chuẩn không ổn định (timeout lần hai) | 4 | 0,04 | Không đảm bảo kết quả tham chiếu tái lập |
| **Tổng số câu bị loại bước chia tập** | **607** | **6,44** | **Còn lại 8.821 câu hợp lệ (551 câu kiểm định + 8.270 câu huấn luyện)** |

**Bảng D.2.** Các câu bị loại thêm khi đóng gói dữ liệu SFT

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
