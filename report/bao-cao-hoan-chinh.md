# LỜI CẢM ƠN

Để hoàn thành tiểu luận chuyên ngành với đề tài *"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"*, nhóm chúng em xin bày tỏ lòng biết ơn chân thành và sâu sắc đến tất cả quý thầy cô, bạn bè và gia đình đã luôn đồng hành, hỗ trợ trong suốt quá trình thực hiện.

Trước hết, nhóm xin gửi lời cảm ơn trân trọng nhất đến **TS. Phan Thị Huyền Trang**, giảng viên hướng dẫn trực tiếp của đề tài. Cô đã tận tình định hướng nghiên cứu, góp ý sắc bén về phương pháp thực nghiệm, kiểm định thống kê cũng như cấu trúc trình bày khoa học, giúp nhóm hoàn thiện công trình một cách chặt chẽ và trung thực nhất.

Nhóm xin chân thành cảm ơn quý thầy cô **Bộ môn Trí tuệ Nhân tạo**, **Khoa Công nghệ Thông tin** và **Trường Đại học Công nghệ Kỹ thuật TP. Hồ Chí Minh** đã truyền đạt nền tảng kiến thức vững chắc về khoa học máy tính, học sâu và xử lý ngôn ngữ tự nhiên trong suốt quá trình học tập tại trường.

Nhóm cũng xin cảm ơn các tác giả của bộ dữ liệu BIRD, ViBIRD cùng cộng đồng nghiên cứu mã nguồn mở đã công bố dữ liệu, mô hình trọng số mở và các công cụ huấn luyện, suy luận giúp thực nghiệm có thể tái lập minh bạch.

Cuối cùng, nhóm xin gửi lời cảm ơn đến gia đình và bạn bè đã luôn động viên, tạo điều kiện thuận lợi để nhóm hoàn thành tốt tiểu luận chuyên ngành này. Dù đã nỗ lực tối đa trong quá trình nghiên cứu và kiểm chứng, báo cáo khó tránh khỏi những thiếu sót nhất định. Nhóm rất mong nhận được những ý kiến đóng góp quý báu từ quý thầy cô trong hội đồng để hoàn thiện hơn trong các nghiên cứu tiếp theo.

*TP. Hồ Chí Minh, tháng 11 năm 2026*

**Nhóm sinh viên thực hiện**

Phan Quốc Viễn – Nghiêm Quang Huy

# TÓM TẮT

Text-to-SQL là bài toán chuyển câu hỏi bằng ngôn ngữ tự nhiên thành câu lệnh SQL để truy vấn cơ sở dữ liệu. Đề tài nghiên cứu bài toán này với câu hỏi tiếng Việt, trên bộ dữ liệu ViBIRD, dùng các mô hình ngôn ngữ lớn mã nguồn mở cỡ nhỏ (dưới khoảng 10 tỉ tham số) chạy được trên một GPU.

Câu SQL sai có hai loại. Loại thứ nhất có dấu hiệu khi chạy: báo lỗi, không trả về dòng nào, trả về NULL, hoặc ra kết quả bất thường. Loại thứ hai chạy bình thường và ra một kết quả trông hợp lý, nhưng không đúng điều người dùng hỏi. Báo cáo gọi đây là **lỗi im lặng**. Đề tài đánh giá hai cách cải thiện. Cách thứ nhất là phản hồi thực thi (PHTT): chạy thử câu SQL, nếu thấy dấu hiệu lỗi thì gửi lại cho mô hình thông báo lỗi và các gợi ý lấy từ cơ sở dữ liệu để mô hình sửa. Cách này chỉ sửa được loại thứ nhất. Cách thứ hai là tinh chỉnh mô hình bằng LoRA trên 8.162 câu hỏi tiếng Việt có đáp án, nhằm giúp mô hình hiểu câu hỏi tốt hơn ngay từ đầu, kể cả những câu dễ mắc lỗi im lặng.

Trên tập kiểm tra (1.534 câu), PHTT tăng độ chính xác thực thi (EX) của Qwen2.5-Coder-7B từ 46,28% lên 52,28% và của Gemma 4 E4B từ 54,24% lên 61,54%, không làm sai câu nào vốn đúng. Cho mô hình tự xem lại câu SQL mà không chạy thử thì không tăng được như vậy, nên điều quyết định là thông tin lấy từ việc chạy thử. Tinh chỉnh đưa EX lên 53,46% (Qwen) và 57,56% (Gemma), nhưng không chọn lọc như PHTT. Mô hình sau tinh chỉnh trả lời đúng thêm nhiều câu, đồng thời làm sai 109 câu (Qwen) và 75 câu (Gemma) vốn đúng. Dùng cả hai cách cho kết quả cao nhất: 58,02% và 63,89%.

Ở cả hai mô hình, trước và sau tinh chỉnh, khoảng 25–26% câu hỏi là lỗi im lặng. Tinh chỉnh sửa được một phần lỗi im lặng cũ nhưng cũng sinh ra lỗi im lặng mới, nên tỷ lệ này gần như không đổi. Vì vậy, dù sửa hoàn hảo mọi câu có dấu hiệu lỗi, EX cũng chỉ đạt tối đa khoảng 73–75%. Lỗi im lặng vì thế là giới hạn chính còn lại.

Ngoài ra, cùng câu hỏi nhưng viết bằng tiếng Anh thì mô hình trả lời đúng hơn 2–7 điểm, cho thấy một phần lỗi đến từ việc hiểu câu hỏi tiếng Việt. Đề tài cũng xây dựng ứng dụng minh họa ViSQL.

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

Phần lớn dữ liệu vận hành của trường học, bệnh viện hay doanh nghiệp nằm trong cơ sở dữ liệu quan hệ, nhưng đa số người dùng không viết được SQL. Bài toán Text-to-SQL tự động chuyển câu hỏi ngôn ngữ tự nhiên thành câu SQL chạy được trên cơ sở dữ liệu. Các mô hình ngôn ngữ lớn (LLM) đã nâng đáng kể độ chính xác của Text-to-SQL tiếng Anh trên các chuẩn đánh giá gần thực tế như BIRD (Li et al., 2023).

Với người dùng Việt Nam, bài toán khó hơn ở hai điểm. Thứ nhất, câu hỏi viết bằng tiếng Việt, nhưng tên bảng, tên cột và dữ liệu thường bằng tiếng Anh hoặc là mã viết tắt. Thứ hai, để giữ dữ liệu trong nội bộ và tiết kiệm chi phí, nhiều nơi cần dùng mô hình mở cỡ nhỏ chạy trên một GPU, mà các mô hình này còn trả lời sai khá nhiều.

Khi mô hình viết sai câu SQL, có hai trường hợp. Trường hợp thứ nhất, lỗi **có dấu hiệu** khi chạy. Ví dụ mô hình viết sai tên cột thì SQLite báo lỗi, hoặc mô hình lọc theo giá trị 'Nam' trong khi cột lưu 'M' thì câu lệnh không trả về dòng nào. Trường hợp thứ hai là **lỗi im lặng**: câu lệnh chạy bình thường và ra kết quả trông hợp lý, nhưng sai. Ví dụ người dùng hỏi trường có nhiều học sinh nhất, mô hình lại sắp xếp theo số giáo viên. Câu lệnh vẫn trả về một tên trường, chỉ là trường sai.

Text-to-SQL có một thuận lợi: câu SQL chạy thử được ngay trên cơ sở dữ liệu. Phản hồi thực thi tận dụng điều này. Hệ thống chạy thử câu SQL, nếu thấy dấu hiệu lỗi thì gửi lại cho mô hình thông báo lỗi cùng vài gợi ý (ví dụ các giá trị thật có trong cột) để mô hình viết lại. Cách này chỉ giúp được trường hợp thứ nhất, và chỉ khi mô hình biết cách sửa. Với lỗi im lặng, hệ thống không có gì để báo. Muốn giảm loại lỗi này phải dạy lại chính mô hình, tức tinh chỉnh trên dữ liệu tiếng Việt có đáp án. Đề tài đánh giá cả hai cách và xem mỗi cách sửa được loại lỗi nào.

## 2. MỤC TIÊU VÀ CÂU HỎI NGHIÊN CỨU

Mục tiêu của đề tài là xây dựng và đánh giá hai cách cải thiện mô hình mở cỡ nhỏ cho Text-to-SQL tiếng Việt trên ViBIRD: phản hồi thực thi và tinh chỉnh bằng LoRA. Báo cáo trả lời bốn câu hỏi:

- **RQ1.** Khi chưa cải thiện gì, mô hình trả lời đúng bao nhiêu câu? Câu hỏi tiếng Việt kém câu hỏi tiếng Anh bao nhiêu? Trong các câu sai, bao nhiêu câu có dấu hiệu lỗi và bao nhiêu là lỗi im lặng?
- **RQ2.** Phản hồi thực thi sửa được bao nhiêu câu có dấu hiệu lỗi? Những câu không sửa được là do hệ thống không phát hiện ra, hay do mô hình không biết sửa? Mức tăng có thật sự nhờ việc chạy thử, hay chỉ nhờ cho mô hình làm thêm một lần (so với cho mô hình tự xem lại, và với few-shot)?
- **RQ3.** Tinh chỉnh trên dữ liệu tiếng Việt giúp mỗi mô hình trả lời đúng thêm bao nhiêu câu, và có giảm được lỗi im lặng không?
- **RQ4.** Dùng cả tinh chỉnh lẫn phản hồi thực thi thì hai cách có bù trừ cho nhau không, và tốn thêm bao nhiêu chi phí?

## 3. ĐỐI TƯỢNG VÀ PHẠM VI NGHIÊN CỨU

- **Đối tượng:** 12 LLM mã nguồn mở cỡ tối đa khoảng 10 tỉ tham số, phát hành 2024–2026. Hai mô hình được đánh giá đầy đủ và tinh chỉnh LoRA là Qwen2.5-Coder-7B-Instruct và Gemma 4 E4B-it. Để gọn, báo cáo gọi chúng là **Qwen** và **Gemma**, và gọi bản sau tinh chỉnh là **Qwen-SFT** và **Gemma-SFT**.
- **Dữ liệu:** ViBIRD, gồm phần train (9.428 câu, 69 cơ sở dữ liệu) và phần dev (1.534 câu, 11 cơ sở dữ liệu), dùng cơ sở dữ liệu SQLite và mô tả cột gốc của BIRD. Báo cáo gọi các tập theo vai trò: **tập huấn luyện** (8.270 câu) và **tập kiểm định** (551 câu) tách từ phần train, **tập kiểm tra** là phần dev, giữ nguyên và chỉ dùng để báo cáo (mục 3.2).
- **Phần cứng:** suy luận bằng vLLM trên một GPU NVIDIA L4 hoặc L40S, huấn luyện trên một GPU NVIDIA A100 80 GB.
- **Ngoài phạm vi:** mô hình thương mại đóng (như GPT-4), học tăng cường, các hệ quản trị khác SQLite và hội thoại nhiều lượt.

## 4. PHƯƠNG PHÁP NGHIÊN CỨU

- **Tách phát triển và báo cáo.** Chọn mô hình, thiết kế phản hồi, chọn cấu hình few-shot và chọn checkpoint đều làm trên tập kiểm định. Tập kiểm tra chỉ chạy sau khi đã chốt cấu hình.
- **Đánh giá có kiểm định.** EX được tính theo định nghĩa của BIRD với mẫu số là toàn bộ tập. Mỗi tỷ lệ kèm khoảng tin cậy Wilson 95%, mỗi so sánh trên cùng tập câu hỏi dùng kiểm định McNemar chính xác. Soft F1 được báo cáo kèm để biết câu sai lệch xa hay gần đáp án.
- **Phân loại câu sai.** Mỗi câu của tập kiểm tra được xếp vào một trong bốn nhóm: đúng ngay lần đầu, có dấu hiệu lỗi và được sửa đúng, có dấu hiệu lỗi nhưng sửa không được, và lỗi im lặng. Nhờ đó biết được mỗi cách cải thiện sửa được những câu nào và không với tới những câu nào.
- **So sánh đối chứng.** Các thành phần của phản hồi được thêm vào lần lượt để đo đóng góp của từng thành phần. Phương án cho mô hình tự xem lại câu SQL mà không chạy thử được dùng để tách tác dụng của việc chạy thử khỏi tác dụng của việc cho mô hình làm thêm một lần. Mô hình sau tinh chỉnh được chạy cùng điều kiện với mô hình gốc (cùng prompt, cùng cách phục vụ) để so sánh công bằng.
- **Kiểm tra dữ liệu.** SQL chuẩn được chạy lại tự động để loại các câu không chấm được, và bản dịch được kiểm tra hình thức tự động trước khi diễn giải kết quả.

## 5. CÁC ĐÓNG GÓP CHÍNH

- Phân loại từng câu sai theo việc nó có dấu hiệu khi chạy hay không. Ở cả hai mô hình, khoảng 26% câu của tập kiểm tra là lỗi im lặng, nên phản hồi thực thi tối đa chỉ đạt khoảng 73–75%. Mô hình giỏi hơn, kể cả sau tinh chỉnh, cũng không có ít lỗi im lặng hơn.
- Một vòng lặp phản hồi thực thi chỉ đọc cơ sở dữ liệu và không cần đáp án, gồm thông báo lỗi, gợi ý giá trị, gợi ý lược đồ, kiểm tra kết quả bất thường và chẩn đoán nguyên nhân. Vòng lặp tăng EX của hai mô hình thêm 6,00 và 7,30 điểm (có ý nghĩa thống kê) mà không làm sai câu nào vốn đúng.
- Tinh chỉnh LoRA cả hai mô hình với cùng dữ liệu và cùng cấu hình, đo cùng điều kiện với mô hình gốc. Tinh chỉnh tăng EX 7,18 điểm ở Qwen và 3,32 điểm ở Gemma nhưng làm sai một phần câu vốn đúng và không giảm tỷ lệ lỗi im lặng. Kết hợp với phản hồi thực thi, hai mô hình đạt 58,02% và 63,89%, cao nhất trong các cấu hình.
- Bảng so sánh 12 mô hình mở trên ViBIRD, các phát hiện về chất lượng dữ liệu và bản dịch ViBIRD, và ứng dụng minh họa ViSQL chạy cục bộ.

## 6. BỐ CỤC BÁO CÁO

Ngoài phần Mở đầu, báo cáo gồm năm chương, phần Kết luận và bốn phụ lục:

- **Chương 1** tổng quan bài toán Text-to-SQL, các bộ dữ liệu, các hướng dùng LLM và phản hồi thực thi, và khoảng trống nghiên cứu với tiếng Việt.
- **Chương 2** trình bày kiến thức nền: LLM, giải mã, kỹ thuật prompt, LoRA, độ đo EX và Soft F1, và các công cụ thống kê.
- **Chương 3** mô tả hệ thống, dữ liệu và cách xử lý dữ liệu, vòng lặp phản hồi thực thi, các phương án đối chứng và cách tinh chỉnh LoRA.
- **Chương 4** trình bày thiết lập thực nghiệm, các lựa chọn trên tập kiểm định, kết quả trên tập kiểm tra, phân tích lỗi và thảo luận.
- **Chương 5** giới thiệu ứng dụng minh họa ViSQL.
- **Kết luận** trả lời bốn câu hỏi nghiên cứu, nêu hạn chế và hướng phát triển.

---

# CHƯƠNG 1: TỔNG QUAN

## 1.1. BÀI TOÁN TEXT-TO-SQL

Text-to-SQL là bài toán chuyển một câu hỏi ngôn ngữ tự nhiên *q*, cùng lược đồ *S* của cơ sở dữ liệu và có thể kèm một đoạn kiến thức ngoài *e* mô tả quy ước nghiệp vụ, thành một câu SQL *ŷ* sao cho khi chạy trên cơ sở dữ liệu *D*, *ŷ* trả về đúng câu trả lời cho *q*. Khó khăn của bài toán nằm ở ba bước:

- **Liên kết lược đồ** (schema linking): tìm đúng bảng và cột ứng với các thực thể trong câu hỏi, nhất là khi tên cột viết tắt hoặc khác ngôn ngữ với câu hỏi.
- **Dựng cấu trúc truy vấn:** chọn phép nối theo khóa ngoại, điều kiện lọc, gộp nhóm, truy vấn lồng và biểu thức điều kiện.
- **Khớp giá trị lưu trữ** (value grounding): chuyển ràng buộc trong câu hỏi thành đúng chuỗi hoặc mã có trong cơ sở dữ liệu, chẳng hạn “trường học trực tuyến” ứng với `Virtual = 'F'`.

Bảng 1.1 là một mẫu thật trong ViBIRD có đủ cả ba bước trên.

**Bảng 1.1.** Một mẫu Text-to-SQL tiếng Việt trong ViBIRD (cơ sở dữ liệu california_schools)

| Thành phần | Nội dung |
|:---|:---|
| Câu hỏi (q) | *Có bao nhiêu trường có điểm trung bình môn Toán lớn hơn 400 trong kỳ SAT và chỉ là trường học trực tuyến?* |
| Kiến thức ngoài (e) | *Chỉ là trường học trực tuyến ám chỉ* `Virtual = 'F'` |
| Lược đồ rút gọn (S) | `satscores(cds, AvgScrMath, ...), schools(CDSCode, School, Virtual, ...)` |
| SQL chuẩn | `SELECT COUNT(DISTINCT T2.School) FROM satscores AS T1 INNER JOIN schools AS T2 ON T1.cds = T2.CDSCode WHERE T2.Virtual = 'F' AND T1.AvgScrMath > 400` |

## 1.2. CÁC BỘ DỮ LIỆU TEXT-TO-SQL

**Spider** (Yu et al., 2018) là bộ dữ liệu lớn đầu tiên chia tập theo cơ sở dữ liệu, gồm 10.181 câu hỏi trên 200 cơ sở dữ liệu, buộc mô hình làm việc với lược đồ chưa từng thấy. Tuy nhiên, phần lớn cơ sở dữ liệu của Spider nhỏ, tên cột rõ nghĩa và dữ liệu khá sạch.

**BIRD** (Li et al., 2023) gần với dữ liệu vận hành thực tế hơn: 12.751 cặp câu hỏi–SQL trên 95 cơ sở dữ liệu lớn thuộc 37 lĩnh vực, với giá trị không chuẩn hóa, tên cột có khoảng trắng hoặc viết tắt (kèm tệp mô tả cột) và nhiều câu hỏi cần kiến thức ngoài (evidence). Tập dev của BIRD gồm 1.534 câu trên 11 cơ sở dữ liệu, chia ba mức độ khó, còn tập test được giữ kín.

Với tiếng Việt, **ViText2SQL** (Nguyen et al., 2020) dịch thủ công Spider, kể cả tên bảng và tên cột, sang tiếng Việt. Cách này hợp với cơ sở dữ liệu thuần Việt nhưng không phản ánh tình huống phổ biến là người dùng hỏi bằng tiếng Việt trên cơ sở dữ liệu đặt tên bằng tiếng Anh. **ViBIRD** (hoadm/vibird) đi theo hướng ngược lại: giữ nguyên cơ sở dữ liệu, tên cột, giá trị và mô tả cột tiếng Anh của BIRD, chỉ dịch câu hỏi và kiến thức ngoài. Phần train được dịch bởi người, GPT và mô hình mở, còn phần dev được dịch hoàn toàn bằng mô hình mở. Bảng 1.2 so sánh các bộ dữ liệu này.

**Bảng 1.2.** So sánh các bộ dữ liệu Text-to-SQL liên quan

| Bộ dữ liệu | Câu hỏi | Lược đồ và giá trị | Train / Dev | Số CSDL | Kiến thức ngoài |
|:---|:---|:---|:---:|:---:|:---:|
| Spider (2018) | Anh | Anh | 8.659 / 1.034 | 200 | Không |
| ViText2SQL (2020) | Việt | Việt (đã dịch) | 6.831 / 954 | 200 | Không |
| BIRD (2023) | Anh | Anh | 9.428 / 1.534 | 95 | Có |
| **ViBIRD (dùng trong đề tài)** | **Việt** | **Anh (giữ nguyên)** | **9.428 / 1.534** | **80 công bố** | **Có** |

*Ghi chú: 80 cơ sở dữ liệu công bố của BIRD và ViBIRD gồm 69 ở train và 11 ở dev. 15 cơ sở dữ liệu còn lại thuộc tập test ẩn.*

## 1.3. MÔ HÌNH NGÔN NGỮ LỚN CHO TEXT-TO-SQL

Các phương pháp dùng LLM chia thành hai hướng. Hướng thứ nhất dùng kỹ thuật prompt trên mô hình có sẵn. DIN-SQL (Pourreza & Rafiei, 2023) chia bài toán thành liên kết lược đồ, phân loại độ khó, sinh SQL và tự sửa, đạt 50,72% EX trên BIRD dev với GPT-4. DAIL-SQL (Gao et al., 2024) khảo sát cách biểu diễn câu hỏi và cách chọn ví dụ few-shot, đạt 54,76%. Các hệ thống này phụ thuộc vào mô hình thương mại cỡ lớn và tốn nhiều token.

Hướng thứ hai tinh chỉnh mô hình mở. CodeS (Li et al., 2024) tiền huấn luyện thêm trên dữ liệu SQL rồi tinh chỉnh có giám sát, đạt 57,00% trên BIRD dev với bản 7B. Các mô hình mở mới như Qwen2.5-Coder (Hui et al., 2024) và Gemma 4 (Gemma Team, 2026) sinh SQL khá tốt ngay ở cỡ 4–8 tỉ tham số, và có thể tinh chỉnh trên một GPU bằng LoRA (Hu et al., 2022) hoặc QLoRA (Dettmers et al., 2023).

## 1.4. PHẢN HỒI THỰC THI TRONG CÁC NGHIÊN CỨU TRƯỚC

Vì câu SQL chạy được trực tiếp trên cơ sở dữ liệu, nhiều công trình đã dùng kết quả thực thi, cả lúc suy luận lẫn lúc huấn luyện. Lúc suy luận có ba cơ chế tiêu biểu:

- **Giải mã có hướng dẫn bằng thực thi** (Wang et al., 2018): chạy thử từng phần câu SQL trong tìm kiếm chùm và loại sớm các nhánh lỗi hoặc rỗng. Cách này phải can thiệp vào quá trình giải mã của mô hình.
- **Chọn theo đồng thuận kết quả thực thi** (MBR-Exec, Shi et al., 2022): sinh nhiều ứng viên, chạy tất cả rồi chọn câu có kết quả trùng với nhiều ứng viên nhất. Cách này hiệu quả nhưng nhân chi phí lên theo số ứng viên.
- **Tự sửa dựa trên phản hồi** (Self-Debugging, Chen et al., 2024): gửi lại cho mô hình thông báo lỗi hoặc kết quả chạy để mô hình sửa qua nhiều vòng.

Huang et al. (2024) lưu ý rằng LLM hiện nay chưa tự sửa suy luận ổn định khi không có tín hiệu kiểm chứng bên ngoài, và mức cải thiện chủ yếu đến khi có phản hồi đáng tin cậy từ trình biên dịch hoặc cơ sở dữ liệu. Lúc huấn luyện, tín hiệu thực thi được dùng để lọc lời giải tự sinh (STaR, Zelikman et al., 2022) hoặc làm phần thưởng cho học tăng cường. SQL-R1 (Ma et al., 2025) và Arctic-Text2SQL-R1 (Yao et al., 2025) đạt 67,10% và 70,47% EX trên BIRD dev tiếng Anh với mô hình 14B–32B và chuỗi suy luận dài.

Trên BIRD, các hệ thống nhiều tác tử ghép các cơ chế này với việc đọc dữ liệu thật. MAC-SQL (Wang et al., 2025) có tác tử Refiner chạy thử câu SQL và sửa khi gặp lỗi. CHESS (Talaei et al., 2024) và CodeS (Li et al., 2024) truy xuất giá trị lưu trong cơ sở dữ liệu theo từ khóa của câu hỏi để đưa vào prompt trước khi sinh SQL. Các hệ thống này đo trên câu hỏi tiếng Anh và báo cáo kết quả của cả hệ thống, ít tách riêng phần đóng góp của nội dung phản hồi.

Phương pháp phản hồi của đề tài thuộc nhánh tự sửa và kế thừa hai ý tưởng trên: kích hoạt cả khi câu SQL chạy được nhưng trả về rỗng hoặc toàn NULL, và kèm gợi ý giá trị, gợi ý lược đồ lấy từ cơ sở dữ liệu. Điểm đề tài bổ sung không nằm ở từng thành phần mà ở cách đánh giá: một thang đối chứng tách nội dung phản hồi khỏi việc gọi thêm mô hình, để kiểm tra nhận định của Huang et al. (2024) trên Text-to-SQL tiếng Việt, phép đo khi kết hợp với tinh chỉnh LoRA, và phân tích loại lỗi mà mỗi hướng sửa được.

Bảng 1.3 tóm tắt các công trình trên: ý tưởng chính, dữ liệu đánh giá, ưu điểm, hạn chế và phần đề tài kế thừa hoặc dùng để so sánh.

**Bảng 1.3.** Tóm tắt các công trình liên quan và phần đề tài kế thừa

| Công trình | Ý tưởng chính | Dữ liệu | Ưu điểm | Hạn chế | Dùng trong đề tài |
|:---|:---|:---|:---|:---|:---|
| DIN-SQL (2023) | Chia bài toán thành nhiều bước, có bước tự sửa | Spider, BIRD | Không cần huấn luyện | Dựa vào GPT-4, nhiều lần gọi mỗi câu | Mốc so sánh, đề tài chỉ gọi thêm khi có dấu hiệu lỗi |
| DAIL-SQL (2024) | Chọn ví dụ few-shot và cách biểu diễn câu hỏi | Spider, BIRD | Prompt gọn, ít token | Cần mô hình lớn và kho ví dụ | Đối chứng few-shot (mục 3.6.2) |
| CodeS (2024) | Tiền huấn luyện thêm trên SQL rồi SFT, truy xuất giá trị | Spider, BIRD | Mô hình mở cỡ nhỏ đạt EX cao | Tốn chi phí tiền huấn luyện, chỉ tiếng Anh | Hướng SFT mô hình mở (mục 3.7), ý tưởng tra giá trị |
| MBR-Exec (2022) | Sinh nhiều ứng viên, chọn theo đồng thuận kết quả chạy | MBPP, Spider, NL2Bash | Không cần huấn luyện | Chi phí nhân theo số ứng viên | Hướng phát triển |
| Self-Debugging (2024) | Mô hình tự sửa dựa trên lỗi và kết quả chạy | Spider, MBPP, TransCoder | Ít lần gọi, không cần huấn luyện | Phản hồi không có thông tin từ dữ liệu | Khung vòng lặp tự sửa của PHTT (mục 3.5) |
| Huang et al. (2024) | LLM chưa tự sửa ổn định khi thiếu tín hiệu bên ngoài | GSM8K, HotpotQA, CommonSenseQA | Chỉ ra điều kiện để tự sửa có ích | Không xét Text-to-SQL | Đối chứng tự xem lại (mục 3.6.1) |
| MAC-SQL (2025) | Nhiều tác tử, tác tử Refiner chạy thử và sửa | Spider, BIRD | Sửa được lỗi thực thi | Nhiều tác tử, nhiều lần gọi | Chạy thử và sửa khi lỗi |
| CHESS (2024) | Truy xuất giá trị theo từ khóa, rút gọn lược đồ | BIRD | EX cao trên BIRD | Quy trình phức tạp, tốn chi phí | Gợi ý giá trị, chỉ tra khi cần (mục 3.5.2) |
| SQL-R1 (2025) | Học tăng cường với phần thưởng từ kết quả thực thi | Spider, BIRD | EX cao với mô hình mở | Cần GPU lớn, chuỗi suy luận dài | Hướng phát triển |
| ViText2SQL (2020) | Dịch Spider sang tiếng Việt, kể cả lược đồ | ViText2SQL | Bộ dữ liệu tiếng Việt đầu tiên | Lược đồ đã dịch, mô hình trước thời LLM | Bối cảnh nghiên cứu |
| ViR² (2026) | Chọn ví dụ few-shot hai giai đoạn cho tiếng Việt | ViBIRD | Công bố ViBIRD | Chỉ cải thiện prompt | Bộ dữ liệu ViBIRD |

## 1.5. TEXT-TO-SQL TIẾNG VIỆT VÀ KHOẢNG TRỐNG NGHIÊN CỨU

Nghiên cứu Text-to-SQL tiếng Việt dùng LLM còn ít. ViText2SQL (Nguyen et al., 2020) dùng kiến trúc encoder–decoder trước thời LLM, trên cơ sở dữ liệu đã dịch hoàn toàn sang tiếng Việt. Gần đây, Dinh & Tran (2026) đề xuất ViR², một cách chọn ví dụ few-shot hai giai đoạn kết hợp ngữ nghĩa và cú pháp cho prompt Text-to-SQL tiếng Việt. Từ đó, nhóm nhận thấy ba khoảng trống trên ViBIRD:

- Chưa có bảng so sánh thống nhất nhiều mô hình mở cỡ nhỏ thế hệ mới trong bối cảnh câu hỏi tiếng Việt, lược đồ tiếng Anh, cùng phép đo khoảng cách Việt–Anh trên từng câu hỏi.
- Chưa rõ phản hồi thực thi giúp được bao nhiêu trên ViBIRD so với tự xem lại và few-shot, và từng thành phần của phản hồi đóng góp bao nhiêu.
- Chưa có thực nghiệm cho thấy sau khi tinh chỉnh LoRA trên dữ liệu tiếng Việt, phản hồi thực thi còn mang lại thêm lợi ích hay không, và hai hướng này sửa cùng hay khác loại lỗi.

---

# CHƯƠNG 2: CƠ SỞ LÝ THUYẾT

Chương này tóm tắt các kiến thức nền được dùng ở Chương 3 và Chương 4.

## 2.1. MÔ HÌNH NGÔN NGỮ LỚN VÀ MÔ HÌNH CHỈ DẪN

Các LLM dùng để sinh mã và SQL hiện nay chủ yếu là Transformer chỉ có bộ giải mã (decoder-only), dự đoán token tiếp theo dựa trên toàn bộ ngữ cảnh trước đó:

$$
P\left(x_1,\ldots,x_T\right) = \prod_{t=1}^{T} P_\theta\left(x_t \mid x_{<t}\right)
$$

Mô hình được tiền huấn luyện trên kho văn bản và mã nguồn lớn, sau đó tinh chỉnh theo chỉ dẫn (instruction tuning) để làm theo yêu cầu, chẳng hạn chỉ trả về một khối mã SQL. Mô hình chỉ dẫn nhận đầu vào là danh sách tin nhắn có vai trò system, user và assistant, được ghép thành chuỗi token theo mẫu hội thoại riêng của từng mô hình. Một số mô hình như Gemma 2 không nhận vai system, nên nội dung hệ thống phải ghép vào tin nhắn user.

Nhiều mô hình phát hành 2025–2026 (Qwen3, Qwen3.5, Gemma 4, Granite 4.2, Nemotron Nano v2) có chế độ suy nghĩ, sinh chuỗi lập luận trước câu trả lời. Chế độ này làm tăng mạnh số token và thời gian, và khiến việc so sánh với mô hình không có chế độ này kém công bằng. Đề tài tắt chế độ suy nghĩ ở mọi mô hình để so sánh ở cùng ngân sách sinh và tách riêng tác dụng của phản hồi thực thi.

## 2.2. GIẢI MÃ THAM LAM VÀ ĐỘNG CƠ PHỤC VỤ VLLM

Giải mã tham lam (greedy decoding) luôn chọn token có xác suất cao nhất ở mỗi bước:

$$
\hat{x}_t = \operatorname*{arg\,max}_{v \in V} P_\theta\left(v \mid x_{<t}\right)
$$

Cách giải mã này không có yếu tố ngẫu nhiên, nên kết quả tái lập được và cho phép suy ra cấu hình con từ cùng một nhật ký chạy (mục 3.5.4). Để chạy hàng nghìn câu hỏi trên một GPU, đề tài dùng vLLM (Kwon et al., 2023): bộ nhớ đệm khóa–giá trị được quản lý theo trang (PagedAttention), và phần prompt chung giữa các câu cùng cơ sở dữ liệu được tính một lần (prefix caching). Khi vLLM gom nhiều yêu cầu thành batch động, thứ tự phép cộng số thực thay đổi nhẹ giữa các lần chạy, nên ngay cả giải mã tham lam cũng không hoàn toàn tất định. Độ lệch đo được giữa hai lần chạy độc lập là tối đa 0,3–0,4 điểm EX.

## 2.3. KỸ THUẬT PROMPT CHO TEXT-TO-SQL

Chất lượng SQL sinh ra phụ thuộc nhiều vào những gì được đưa vào prompt:

- **Lược đồ dạng DDL:** các câu lệnh CREATE TABLE lấy trực tiếp từ cơ sở dữ liệu, giữ tên bảng, tên cột, kiểu dữ liệu, khóa chính và khóa ngoại. Dạng này gần với mã SQL mà mô hình đã thấy khi tiền huấn luyện.
- **Mô tả cột:** trên BIRD, nhiều cột có tên viết tắt khó đoán (chẳng hạn `A2` là tên quận). Thêm mô tả cột từ tệp CSV của cơ sở dữ liệu giúp liên kết lược đồ, đổi lại prompt dài gấp đôi (trung bình từ khoảng 960 lên khoảng 1.920 token trên tập kiểm tra).
- **Kiến thức ngoài:** đoạn chú thích nghiệp vụ đi kèm câu hỏi, giải thích công thức hoặc quy ước giá trị.
- **Zero-shot và few-shot:** zero-shot chỉ có chỉ dẫn, lược đồ, kiến thức ngoài và câu hỏi, còn few-shot thêm k cặp câu hỏi–SQL đã có lời giải làm ví dụ.

## 2.4. TINH CHỈNH HIỆU QUẢ THAM SỐ BẰNG LORA

Tinh chỉnh toàn bộ một mô hình 7 tỉ tham số đòi hỏi lưu trọng số, gradient và trạng thái bộ tối ưu, vượt bộ nhớ của GPU cỡ trung. LoRA (Hu et al., 2022) giữ nguyên ma trận trọng số gốc W<sub>0</sub> ∈ ℝ<sup>d×k</sup> và chỉ huấn luyện một cập nhật hạng thấp:

$$
W = W_0 + \frac{\alpha}{r} BA
$$

trong đó B ∈ ℝ<sup>d×r</sup>, A ∈ ℝ<sup>r×k</sup> với hạng r ≪ min(d, k), và α là hệ số tỉ lệ. B được khởi tạo bằng 0 nên ở bước đầu mô hình giữ nguyên hành vi ban đầu. QLoRA (Dettmers et al., 2023) tiết kiệm bộ nhớ hơn nữa bằng cách lượng tử hóa trọng số gốc xuống 4 bit trong lúc huấn luyện. Đề tài không dùng QLoRA: GPU A100 80 GB đủ bộ nhớ để huấn luyện trên trọng số gốc bf16, và adapter học trên trọng số đã lượng tử hóa không khớp hoàn toàn với trọng số bf16 mà vLLM dùng khi suy luận.

Trong Text-to-SQL, prompt (lược đồ, mô tả cột) dài hơn nhiều so với câu SQL cần học. Vì vậy hàm mất mát chỉ tính trên các token của câu SQL và token kết thúc, còn toàn bộ prompt bị che:

$$
\mathcal{L}(\varphi) = -\frac{1}{\sum_{i \in \mathcal{B}} |T_i|} \sum_{i \in \mathcal{B}} \sum_{t \in T_i} \log P_{\theta_0,\varphi}\left(y_{i,t} \mid x_i, y_{i,<t}\right)
$$

với φ là tham số LoRA, T<sub>i</sub> là các vị trí token SQL của mẫu i trong một lần tích lũy gradient ℬ. Chuẩn hóa theo tổng số token có nhãn của cả lần tích lũy giúp câu SQL ngắn và dài được tính trọng số như nhau theo token.

## 2.5. ĐỘ ĐO EXECUTION ACCURACY (EX)

Một câu hỏi có thể được trả lời đúng bằng nhiều câu SQL khác nhau, nên so khớp chuỗi dễ chấm sai câu đúng. Đề tài dùng độ chính xác thực thi (EX) theo định nghĩa của BIRD (Li et al., 2023): câu dự đoán ŷ đúng khi và chỉ khi cả ŷ và SQL chuẩn y đều chạy thành công trên cơ sở dữ liệu D và trả về cùng tập các dòng:

$$
\mathrm{EX}(\hat{y}, y, D) = \mathbb{1}\left[\mathrm{exec}(\hat{y}, D)\ \text{chạy được} \wedge \mathrm{set}(\mathrm{exec}(\hat{y}, D)) = \mathrm{set}(\mathrm{exec}(y, D))\right]
$$

- Thứ tự dòng và dòng trùng lặp được bỏ qua, nhưng thứ tự cột được giữ, nên trả về (A, B) thay vì (B, A) bị tính là sai.
- Mẫu số luôn là toàn bộ tập đánh giá, nên câu thiếu dự đoán, lỗi hoặc quá thời gian đều bị tính sai.
- Khác với cách chấm bằng bộ cơ sở dữ liệu tổng hợp của Spider (Zhong et al., 2020), BIRD và đề tài chạy trên đúng cơ sở dữ liệu của từng câu hỏi, nên EX của đề tài tương thích với cách chấm của BIRD.

Ngoài EX, báo cáo dùng thêm tỷ lệ SQL chạy được (không lỗi, dù đúng hay sai) và tỷ lệ SQL lỗi, để tách lỗi kỹ thuật (sai cú pháp, sai tên) khỏi lỗi ngữ nghĩa (chạy ra dữ liệu nhưng sai đáp án).

EX chấm theo kiểu đúng hoặc sai, nên một câu chỉ thừa một cột cũng bị tính sai như một câu sai hoàn toàn. Để thấy câu sai cách đáp án bao xa, báo cáo dùng thêm **Soft F1** của bộ BIRD Mini-Dev, cài lại đúng theo mã chấm chính thức. Sau khi bỏ dòng trùng, dòng thứ i của kết quả dự đoán được so với dòng thứ i của kết quả chuẩn theo thứ tự SQLite trả về. Trong mỗi cặp dòng, số giá trị của dòng dự đoán có mặt trong dòng chuẩn (không xét thứ tự cột), chia cho số cột của dòng chuẩn, được cộng vào tp. Phần giá trị chỉ có ở dòng dự đoán cộng vào fp, phần chỉ có ở dòng chuẩn cộng vào fn, và mỗi dòng thừa ở một bên cộng 1 vào fp hoặc fn. Khi đó P = tp/(tp + fp), R = tp/(tp + fn) và:

$$
\text{Soft F1} = \frac{2PR}{P + R}
$$

Soft F1 bằng 1 khi cả hai kết quả đều rỗng và bằng 0 khi câu dự đoán lỗi hoặc quá thời gian. Báo cáo lấy trung bình trên toàn tập đánh giá. Đây là độ đo phụ, mọi kết luận vẫn dựa trên EX.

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

Chương này mô tả hệ thống thực nghiệm, dữ liệu và cách xử lý dữ liệu (mục 3.2), rồi hai hướng cải thiện mô hình mở cỡ nhỏ cho Text-to-SQL tiếng Việt: phản hồi thực thi lúc suy luận (mục 3.5) và tinh chỉnh có giám sát bằng LoRA (mục 3.7). Hai hướng được thiết kế độc lập, nên có thể đo riêng từng hướng và đo khi kết hợp. Các phương pháp đối chứng ở mục 3.6 dùng chung hạ tầng với phản hồi thực thi.

## 3.1. TỔNG QUAN HỆ THỐNG

Mỗi lần chạy đi qua cùng một quy trình (Hình 3.1). Với mỗi câu hỏi, hệ thống dựng prompt từ câu hỏi, kiến thức ngoài và lược đồ của cơ sở dữ liệu, gọi mô hình để sinh SQL, có thể chạy thử SQL và gửi phản hồi lại cho mô hình, rồi ghi câu SQL cuối cùng cùng toàn bộ nhật ký. Sau đó, bộ chấm chạy câu SQL dự đoán và SQL chuẩn trên cùng cơ sở dữ liệu để tính EX. Mô hình đã tinh chỉnh được dùng bằng cách nạp adapter LoRA vào mô hình gốc, mọi bước còn lại giữ nguyên.

![Hình 3.1. Kiến trúc hệ thống với hai hướng cải thiện](hinh/hinh-3-1-kien-truc-he-thong.png)

*Hình 3.1. Kiến trúc hệ thống với hai hướng cải thiện*

Hệ thống tuân theo ba nguyên tắc:

- **Một hàm chạy SQL duy nhất.** Mọi câu SQL, dù để tạo phản hồi hay để chấm điểm, đều đi qua cùng một hàm (mục 3.3), nên điều mô hình thấy trong vòng sửa khớp với điều bộ chấm thấy.
- **Không đọc SQL chuẩn khi suy luận.** SQL chuẩn chỉ dùng ở bước chấm EX và khi đóng gói dữ liệu huấn luyện từ tập huấn luyện. Phản hồi chỉ dựa trên cơ sở dữ liệu và chính câu SQL mô hình vừa viết.
- **Lưu đủ nhật ký thô.** Mỗi lần gọi mô hình (prompt, câu trả lời, số token, thời gian) và mỗi lần chạy SQL (trạng thái, thông báo lỗi, số dòng, gợi ý đã gửi) đều được lưu, nên mọi phân tích ở Chương 4 tính lại được từ nhật ký mà không cần gọi lại mô hình. Câu nào thiếu dự đoán vẫn nằm trong mẫu số và bị tính sai.

Bảng 3.1 nêu mục tiêu, đầu vào và đầu ra của từng bước. Cách làm và lý do chọn của mỗi bước được trình bày ở mục tương ứng.

**Bảng 3.1.** Các bước của quy trình, đầu vào và đầu ra

| Bước | Mục tiêu | Đầu vào | Đầu ra | Mục |
|:---|:---|:---|:---|:---:|
| 1. Làm sạch và chia dữ liệu | Bỏ câu không chấm được bằng thực thi, tạo ba tập | Phần train và dev của ViBIRD, cơ sở dữ liệu SQLite | Tập huấn luyện, tập kiểm định, tập kiểm tra | 3.2 |
| 2. Đóng gói dữ liệu SFT | Tạo dữ liệu huấn luyện đúng định dạng prompt | Tập huấn luyện | 8.162 hội thoại (prompt → SQL chuẩn) | 3.2.3 |
| 3. Tinh chỉnh LoRA (tùy chọn) | Dạy mô hình viết SQL theo cách của ViBIRD | Mô hình gốc, dữ liệu SFT, tập kiểm định | Adapter LoRA, checkpoint và hệ số α đã chọn | 3.7 |
| 4. Dựng prompt | Đưa đủ thông tin cần để viết SQL | Câu hỏi, kiến thức ngoài, lược đồ, mô tả cột | Prompt đầu vào D | 3.4 |
| 5. Sinh SQL | Có câu SQL đầu tiên | Prompt, mô hình (gốc hoặc có adapter) | Câu SQL đầu tiên | 3.4 |
| 6. Thực thi an toàn | Chạy SQL không đáng tin mà không hỏng dữ liệu | Câu SQL, cơ sở dữ liệu | Trạng thái, các dòng kết quả, thông báo lỗi | 3.3 |
| 7. Phản hồi thực thi (tùy chọn) | Sửa câu SQL có dấu hiệu lỗi | Câu SQL, kết quả thực thi, cơ sở dữ liệu | Câu SQL nộp, nhật ký các lần thử | 3.5 |
| 8. Chấm điểm | Đo độ chính xác | Câu SQL nộp, SQL chuẩn, cơ sở dữ liệu | EX, khoảng tin cậy, kiểm định McNemar | 2.5, 4.1 |

Thuật toán 3.1 ghép các bước thành quy trình cho một cấu hình đánh giá. Vòng lặp phản hồi ở dòng 10 được trình bày chi tiết ở Thuật toán 3.2 (mục 3.5.3). Cấu hình phản hồi, checkpoint và hệ số α đều đã được chọn trên tập kiểm định trước khi chạy tập kiểm tra.

**Thuật toán 3.1. Quy trình thực nghiệm cho một cấu hình**

Đầu vào: phần train và dev của ViBIRD, mô hình gốc M, có dùng SFT hay không, có dùng PHTT hay không

```text
 1  (Tr, Tu) ← làm sạch và chia phần train;  Te ← phần dev
 2  if dùng SFT:
 3      S ← đóng gói hội thoại SFT từ Tr
 4      huấn luyện adapter LoRA trên S, lưu các checkpoint
 5      (c*, α*) ← checkpoint và hệ số α có EX cao nhất trên Tu
 6      M ← M kèm adapter c* với hệ số α*
 7  for mỗi câu x ∈ Te:
 8      H ← prompt(câu hỏi, kiến thức ngoài, lược đồ, mô tả cột)
 9      s ← tách SQL từ M(H)
10      if dùng PHTT:  s ← vòng lặp phản hồi(x, M, H, s)
11      lưu s cùng nhật ký
12  for mỗi câu x ∈ Te:
13      đúng(x) ← tập dòng của chạy(s) = tập dòng của chạy(SQL chuẩn)
14  return EX = số câu đúng / |Te|
```

## 3.2. DỮ LIỆU VÀ XỬ LÝ DỮ LIỆU

Đề tài chỉ dùng ViBIRD, bản tiếng Việt của BIRD (Li et al., 2023). ViBIRD dịch câu hỏi và kiến thức ngoài sang tiếng Việt, còn cơ sở dữ liệu SQLite, tên bảng, tên cột, giá trị và mô tả cột giữ nguyên tiếng Anh (Bảng 1.1). Bộ dữ liệu công bố hai phần: train (9.428 câu, 69 cơ sở dữ liệu) và dev (1.534 câu, 11 cơ sở dữ liệu). Vì BIRD không công bố tập test, phần dev được dùng làm **tập kiểm tra**, giữ nguyên và chỉ dùng để báo cáo. Phần train được làm sạch rồi chia thành **tập huấn luyện** và **tập kiểm định**. Từ đây báo cáo chỉ dùng ba tên này. Bảng đối chiếu với tên gốc và tên trong mã nguồn nằm ở Phụ lục D.

### 3.2.1. Đặc điểm dữ liệu

Hình 3.2 so ba tập theo nguồn dịch câu hỏi, việc có kiến thức ngoài hay không, và loại câu SQL chuẩn. Ba tập có phân bố loại câu SQL gần như nhau, nhưng khác nhau rõ về nguồn dịch. Tập kiểm tra do mô hình mở dịch toàn bộ, trong khi tập kiểm định có 23% câu do người dịch.

![Hình 3.2. Nguồn dịch, kiến thức ngoài và loại câu SQL của ba tập](hinh/hinh-3-2-dac-diem-du-lieu.png)

*Hình 3.2. Nguồn dịch, kiến thức ngoài và loại câu SQL của ba tập*

Ngoài ra có bốn điểm cần lưu ý khi đọc kết quả:

- **Thiếu kiến thức ngoài không phải do dịch.** Đối chiếu 545 câu thiếu thuộc các cơ sở dữ liệu dùng để huấn luyện với BIRD gốc cho thấy chúng cũng thiếu ngay từ bản tiếng Anh.
- **Tên cột viết tắt.** Ở tập kiểm tra, 300 câu (19,6%) dùng ít nhất một cột có tên khó đoán (chẳng hạn A2 là tên quận) mà kiến thức ngoài không nêu. Đây là lý do prompt chính đưa toàn bộ mô tả cột vào (mục 3.4). Mô tả cột có ở 3.052/3.272 cột của các cơ sở dữ liệu huấn luyện và 652/798 cột của tập kiểm tra.
- **Độ khó.** Chỉ tập kiểm tra có nhãn độ khó: 925 câu dễ, 464 câu trung bình, 145 câu khó.
- **Lỗi bản dịch và đáp án.** Bộ luật kiểm tra hình thức gắn cờ 20 câu của tập kiểm tra (1,30%), như lẫn chữ Hán hoặc mất giá trị lọc. Ngoài ra, 7 câu có SQL chuẩn trả về tập dòng khác khi đổi thứ tự quét bảng.

### 3.2.2. Làm sạch và chia tập

Toàn bộ SQL chuẩn của phần train được chạy lại tự động, và 607 câu bị loại vì không chấm được một cách đáng tin bằng thực thi (Hình 3.3). Lớn nhất là 350 câu SQL chuẩn báo lỗi, 330 câu trong số đó thuộc retail_world, nơi SQL gọi bảng và cột không có trong tệp SQLite. 103 câu lọc theo giá trị không khớp dữ liệu, chẳng hạn 'Little Mermaid' trong khi cơ sở dữ liệu lưu 'The Little Mermaid'. Nhóm này được phát hiện khi thiết kế phản hồi thực thi (mục 4.2.2). Tập kiểm tra không bị loại câu nào. Nộp chính SQL chuẩn làm dự đoán đạt 100% khi không giới hạn thời gian.

![Hình 3.3. Từ phần train của ViBIRD đến dữ liệu SFT](hinh/hinh-3-3-sang-loc-du-lieu.png)

*Hình 3.3. Từ phần train của ViBIRD đến dữ liệu SFT*

Phần còn lại được chia theo nguyên cơ sở dữ liệu, nên tập kiểm định gồm các lược đồ mô hình chưa thấy, giống tập kiểm tra (Bảng 3.2). Cỡ mục tiêu là khoảng 500 câu, đủ nhỏ để chạy hàng chục lượt thử cấu hình với chi phí thấp và để dành phần lớn dữ liệu cho SFT. Vì phải lấy trọn từng cơ sở dữ liệu, tập kiểm định thực tế có 551 câu. Cơ sở dữ liệu có hơn 120 câu không được đưa vào tập kiểm định. Nhóm thử 200 cách chia ngẫu nhiên và chọn cách chia có phân bố loại câu SQL của tập kiểm định gần với phần train nhất, đo bằng khoảng cách biến phân toàn phần:

$$
d_{\mathrm{TV}}(P,Q) = \frac{1}{2}\sum_{c} \left|P(c) - Q(c)\right|
$$

Cách chia được chọn (seed 123) cho d<sub>TV</sub> = 2,19%, và mọi loại câu SQL chênh không quá 1,2 điểm phần trăm.

**Bảng 3.2.** Ba tập dữ liệu và vai trò trong thực nghiệm

| Tập | Số câu | Số CSDL | Vai trò |
|:---|:---:|:---:|:---|
| Tập huấn luyện | 8.270 (8.162 cho SFT) | 62 | Huấn luyện SFT, kho ví dụ few-shot |
| Tập kiểm định | 551 | 7 | Mọi lựa chọn: mô hình, cấu hình phản hồi, few-shot, checkpoint |
| Tập kiểm tra | 1.534 | 11 | Chỉ báo cáo, không lọc câu nào |

### 3.2.3. Dữ liệu huấn luyện SFT

Khi đóng gói dữ liệu SFT, nhóm loại thêm 108 câu của tập huấn luyện: 66 câu có nghi vấn giữa câu hỏi và SQL chuẩn, 18 câu lọc theo giá trị không có căn cứ trong câu hỏi hay kiến thức ngoài, 12 câu có kiến thức ngoài không hợp lệ, 10 câu trùng hoặc xung đột đầu vào và 2 câu không xác nhận lại được khi chạy (Phụ lục D). Dữ liệu SFT còn 8.162 mẫu, còn 551 mẫu của tập kiểm định dùng để theo dõi loss.

Mỗi mẫu là một hội thoại ba lượt: lời dặn hệ thống, tin nhắn người dùng theo đúng prompt dùng khi đánh giá (lược đồ, toàn bộ mô tả cột, kiến thức ngoài và câu hỏi tiếng Việt, thiếu kiến thức ngoài thì ghi “Không có thông tin.”) và lượt trả lời là SQL chuẩn. Hai mô hình dùng cùng bộ hội thoại, chỉ khác mẫu hội thoại (chat template). Mẫu dài nhất có 13.435 token (Qwen) và 14.590 token (Gemma), nên độ dài ngữ cảnh 16.384 đủ để không phải cắt lược đồ hay mô tả cột.

## 3.3. THỰC THI SQL AN TOÀN

SQL do mô hình sinh ra được coi là đầu vào không đáng tin, vì có thể sai cú pháp, gọi nhầm tên hoặc tạo phép nối chéo chạy rất lâu. Hàm thực thi mở cơ sở dữ liệu SQLite ở chế độ chỉ đọc, nên mọi lệnh ghi hay sửa lược đồ đều bị từ chối, và chỉ chạy câu lệnh đầu tiên. Giới hạn thời gian được thực hiện bằng một hàm kiểm tra tiến trình mà SQLite gọi định kỳ, nên truy vấn quá hạn bị ngắt mà không phải dừng chương trình. Mọi kết quả (thành công, lỗi hay quá hạn) được trả về dưới cùng một cấu trúc gồm các dòng, tên cột và thông báo lỗi nguyên văn của SQLite, thay vì ném ngoại lệ. Khi chạy để tạo phản hồi, số dòng đọc về được giới hạn để một truy vấn thiếu điều kiện lọc không làm tràn bộ nhớ.

Trong vòng phản hồi, mỗi câu SQL được chạy tối đa 30 giây, quá hạn thì được báo lại cho mô hình như một lỗi cần sửa. Khi chấm EX, câu SQL của mô hình được chạy tối đa 300 giây, còn SQL chuẩn được chạy đến khi xong. Lý do: có câu SQL chuẩn cần tới 456 giây, nếu cắt ở 30 giây thì mọi phương pháp đều bị tính sai câu đó dù viết đúng. Nới giới hạn cho SQL của mô hình từ 30 lên 300 giây chỉ làm thêm một câu đúng, ở một lượt chạy (mục 4.1).

## 3.4. BASELINE ZERO-SHOT

Baseline zero-shot gọi mô hình đúng một lần với hai tin nhắn. Tin nhắn hệ thống giữ bằng tiếng Anh cho mọi mô hình và nói rõ đặc thù của ViBIRD: tên bảng, tên cột và giá trị giữ nguyên ngôn ngữ gốc, nên phải viết đúng như trong lược đồ:

> You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. Table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.

Tin nhắn người dùng gồm bốn phần: lược đồ dưới dạng các câu lệnh CREATE TABLE lấy trực tiếp từ tệp SQLite (giữ khóa chính, khóa ngoại và tên cột có khoảng trắng), khối mô tả cột, kiến thức ngoài tiếng Việt nếu có, và câu hỏi. Khối mô tả cột lấy từ các tệp CSV đi kèm cơ sở dữ liệu của BIRD, gồm tên đầy đủ, ý nghĩa, định dạng và cách mã hóa giá trị của từng cột. Mọi cột có mô tả đều được đưa vào, không chọn lọc theo SQL chuẩn. Báo cáo gọi prompt này là **đầu vào D**. Đầu vào D dùng chung cho mọi mô hình và mọi cấu hình trong các kết quả trên tập kiểm tra, và trùng từng byte với prompt dùng khi huấn luyện hai mô hình SFT. Các bước sàng lọc mô hình và thiết kế phản hồi trên tập kiểm định (mục 4.2) được làm trước, với prompt chưa có khối mô tả cột. Mẫu prompt đầy đủ ở Phụ lục A.

Vì mô hình đôi khi kèm lời giải thích, câu SQL được tách theo quy tắc cố định: lấy khối mã cuối cùng nếu có, nếu không thì lấy đoạn bắt đầu từ WITH hoặc SELECT, sau đó giữ câu lệnh đầu tiên. Nếu không tách được, dự đoán là chuỗi rỗng và bị chấm sai.

## 3.5. PHẢN HỒI THỰC THI LÚC SUY LUẬN

Phương pháp thuộc nhóm tự sửa lỗi dựa trên phản hồi từ môi trường thực thi (Chen et al., 2024), với ba điểm thiết kế riêng cho cơ sở dữ liệu kiểu BIRD. Thứ nhất, vòng sửa được kích hoạt không chỉ khi SQLite báo lỗi mà cả khi truy vấn chạy được nhưng trả về 0 dòng, toàn NULL, hoặc trả về kết quả đáng ngờ. Thứ hai, thông điệp phản hồi kèm gợi ý giá trị và gợi ý lược đồ lấy trực tiếp từ cơ sở dữ liệu. Thứ ba, hệ thống chẩn đoán nguyên nhân thất bại bằng các truy vấn thăm dò, chẳng hạn điều kiện lọc hay phép nối nào làm mất hết dòng. Phần tạo phản hồi hoàn toàn tất định, không gọi thêm mô hình và không đọc SQL chuẩn. Báo cáo gọi cấu hình cuối cùng, gồm đủ các thành phần trên, là **PHTT**.

Việc chạy thử để sửa và việc tra giá trị đều có tiền lệ: tác tử Refiner của MAC-SQL (Wang et al., 2025) chạy thử SQL và sửa khi gặp lỗi, còn CodeS (Li et al., 2024) và CHESS (Talaei et al., 2024) truy xuất giá trị lưu trong cơ sở dữ liệu để đưa vào prompt trước khi sinh SQL. Khác biệt của đề tài là chỉ tra giá trị khi kết quả rỗng, toàn NULL hoặc đáng ngờ, và chỉ cho đúng các hằng chuỗi mô hình đã viết, nên prompt ban đầu giữ nguyên và chi phí chỉ phát sinh ở những câu cần sửa.

### 3.5.1. Phân loại kết quả thực thi

Mỗi lần chạy SQL được xếp vào một trong năm trạng thái (Bảng 3.3).

**Bảng 3.3.** Năm trạng thái của một lần chạy SQL

| Trạng thái | Điều kiện |
|:---|:---|
| error | SQLite báo lỗi (sai cú pháp, sai tên bảng hoặc cột, ...) hoặc không tách được SQL |
| timeout | Truy vấn vượt giới hạn thời gian |
| empty | Chạy thành công nhưng trả về 0 dòng |
| null | Chạy thành công, mọi ô kết quả đều là NULL |
| ok | Chạy thành công và có ít nhất một giá trị khác NULL |

Trạng thái ok không bảo đảm câu SQL đúng nghĩa, và empty cũng không chắc là sai vì một số câu hỏi có đáp án rỗng thật. Vì vậy thông điệp cho empty và null luôn cho phép mô hình giữ nguyên câu cũ nếu chắc chắn kết quả rỗng là đúng.

**Kiểm tra kết quả đáng ngờ.** Với trạng thái ok, hệ thống còn kiểm tra hai dấu hiệu cho thấy kết quả nhiều khả năng sai dù chạy ra dữ liệu: kết quả chỉ là một số 0 (thường do đếm hoặc cộng trên một điều kiện lọc không khớp dữ liệu), và câu SQL lọc theo một hằng chuỗi tiếng Việt mà cột không lưu. Nếu có, câu được xử lý như trạng thái thất bại: mô hình nhận thông điệp nêu dấu hiệu, kèm gợi ý giá trị và điều kiện gây ra kết quả 0, và vẫn được phép giữ câu cũ nếu chắc chắn. Hai dấu hiệu này được chọn trên tập kiểm định vì hiếm khi gắn cờ nhầm câu đúng (mục 4.2.3). Dấu hiệu thứ ba đã cài là phép chia số nguyên làm tròn kết quả, nhưng không gắn cờ câu nào trên tập kiểm định nên không được dùng.

### 3.5.2. Thông điệp phản hồi và các gợi ý

Phản hồi được tham số hóa theo bảy trục, mỗi trục ứng với một chiều thí nghiệm trên tập kiểm định ở mục 4.2 (Bảng 3.4).

**Bảng 3.4.** Các trục thiết kế của phản hồi thực thi và cấu hình được chọn

| Trục | Các giá trị đã thử | Cấu hình chốt |
|:---|:---|:---|
| Điều kiện kích hoạt | error ⊂ empty ⊂ always | empty (lỗi, quá hạn, rỗng, toàn NULL) |
| Gợi ý giá trị | bật / tắt | bật |
| Gợi ý lược đồ | bật / tắt | bật |
| Kết quả đáng ngờ | tắt / một số 0 / chuỗi tiếng Việt / chia số nguyên | một số 0 và chuỗi tiếng Việt |
| Chẩn đoán nguyên nhân | bật / tắt | bật |
| Số dòng kết quả gửi kèm | 0–5 | 0 |
| Số vòng sửa tối đa | 0–4 | 2 |

Mức error chỉ sửa khi lỗi hoặc quá hạn. Mức empty thêm hai trạng thái rỗng và toàn NULL. Mức always phản hồi cả khi ok bằng cách gửi vài dòng kết quả đầu để mô hình tự kiểm tra.

**Gợi ý giá trị.** Khi truy vấn trả về rỗng hoặc toàn NULL, nguyên nhân thường gặp trên BIRD là hằng chuỗi trong điều kiện lọc không khớp cách dữ liệu được lưu, chẳng hạn 'narrator' thay vì 'Narrator', hay 'Reading' trong khi cột chỉ lưu mã 'S'. Mô-đun gợi ý giá trị làm như sau:

- Tìm tối đa 5 hằng chuỗi trong các phép so sánh với cột (=, !=, LIKE không có ký tự đại diện, phần tử đầu của IN) và xác định cột tương ứng, kể cả khi cột viết qua bí danh bảng.
- Nếu chuỗi đã có trong cột thì bỏ qua. Nếu không, tìm giá trị gần nhất theo thứ tự: trùng khi bỏ qua hoa/thường và khoảng trắng, rồi giá trị chứa chuỗi đó, rồi giá trị gần giống về ký tự. Nếu vẫn không có, đưa tối đa 5 giá trị mẫu của cột để mô hình thấy cách mã hóa.
- Mỗi truy vấn dò bị giới hạn 5 giây để không làm chậm vòng sửa.

**Gợi ý lược đồ.** Khi SQLite báo lỗi tên (no such column, no such table, ambiguous column name), thông báo gốc chỉ nêu tên bị thiếu. Mô-đun gợi ý lược đồ bổ sung thông tin đọc từ lược đồ (Bảng 3.5).

**Bảng 3.5.** Thông tin gợi ý lược đồ bổ sung theo từng loại lỗi

| Lỗi SQLite | Thông tin bổ sung |
|:---|:---|
| no such column: T.x (bảng của T không có x) | Các bảng thực sự có x và các cột của bảng T |
| no such column: x (bảng khác có x) | Các bảng chứa x, nhắc nối bảng và ghi rõ tiền tố |
| no such column: x (không bảng nào có x) | Tối đa 3 tên cột gần giống nhất kèm tên bảng |
| no such table: t | Các tên bảng gần giống nhất |
| ambiguous column name: x | Các bảng trong truy vấn cùng có x, nhắc ghi rõ tiền tố |

**Chẩn đoán nguyên nhân.** Thông báo của SQLite và câu “trả về 0 dòng” cho biết điều gì đã xảy ra nhưng không cho biết vì sao. Mô-đun chẩn đoán dựa vào cây cú pháp của câu SQL (thư viện sqlglot) và các truy vấn thăm dò chỉ đọc, mỗi truy vấn tối đa 5 giây, để chỉ ra nguyên nhân cụ thể. Mỗi nguyên nhân có một mã, ghi vào nhật ký của từng lần thử (Bảng 3.6). Mô-đun chỉ đưa bằng chứng, không viết sẵn câu SQL đúng.

**Bảng 3.6.** Các nguyên nhân được chẩn đoán theo trạng thái

| Trạng thái | Mã | Bằng chứng gửi cho mô hình |
|:---|:---|:---|
| error | unknown_function | Hàm không có trong SQLite (YEAR, CONCAT, DATEDIFF, ...) và dạng tương đương |
|  | unquoted_name | Tên cột có khoảng trắng hoặc ký hiệu chưa đặt trong dấu ` |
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

Lỗi sai tên bảng hoặc cột đã có gợi ý lược đồ nên chỉ được gán mã, không thêm bằng chứng. Thông điệp phản hồi ghép theo thứ tự: mô tả kết quả vừa chạy (lỗi SQLite nguyên văn, quá hạn, 0 dòng, toàn NULL hoặc dấu hiệu đáng ngờ), khối gợi ý lược đồ nếu có, khối bằng chứng chẩn đoán nếu có, khối gợi ý giá trị nếu có, và yêu cầu sửa câu SQL. Phụ lục A.4 trình bày hai vết sửa đầy đủ trên tập kiểm tra.

### 3.5.3. Vòng lặp sửa và quy tắc chọn câu nộp

Thuật toán 3.2 mô tả vòng lặp cho một câu hỏi và Hình 3.4 vẽ lại dưới dạng lưu đồ. Phiên bản cơ bản chỉ kích hoạt theo trạng thái thực thi, còn PHTT cuối cùng thêm kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (dòng 4 và dòng 7 của thuật toán).

**Thuật toán 3.2. Vòng lặp phản hồi thực thi cho một câu hỏi**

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

![Hình 3.4. PHTT: vòng lặp có kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (ô xám: bước gọi mô hình)](hinh/hinh-3-2-vong-lap-phan-hoi.png)

*Hình 3.4. PHTT: vòng lặp có kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (ô xám: bước gọi mô hình)*

Bốn điều kiện dừng tránh lặp vô ích khi mô hình giữ nguyên ý kiến hoặc quay lại câu đã thử. Quy tắc ở bước 13 bảo đảm một lần sửa hỏng không kéo câu trả lời từ trạng thái chạy được xuống trạng thái lỗi. Quy tắc này chỉ dùng cờ thực thi, không dùng đáp án.

### 3.5.4. Suy ra cấu hình con từ một lượt chạy

Toàn bộ việc thiết kế được làm trên tập kiểm định, tập kiểm tra không được dùng cho tới khi chốt cấu hình. Vì thông điệp cho các trạng thái thất bại không phụ thuộc vào mức kích hoạt hay số vòng, với giải mã tham lam, một cấu hình yếu hơn đi trùng quỹ đạo với cấu hình mạnh nhất cho tới bước đầu tiên nó không kích hoạt rồi dừng. Nhờ tính chất này, được kiểm tra bằng unit test, chỉ cần một lượt chạy ở cấu hình rộng nhất (always, 5 dòng, 4 vòng) để suy ra chính xác kết quả của mọi mức kích hoạt và số vòng nhỏ hơn. Ba thành phần bổ sung sau (gợi ý lược đồ, kiểm tra kết quả đáng ngờ, chẩn đoán nguyên nhân) thay đổi nội dung thông điệp hoặc điều kiện kích hoạt, nên mỗi thành phần được đánh giá bằng một lượt chạy thật trên tập kiểm định (mục 4.2).

## 3.6. CÁC PHƯƠNG PHÁP ĐỐI CHỨNG

### 3.6.1. Các cấu hình của phản hồi thực thi và đối chứng tự xem lại

So với zero-shot, phản hồi thực thi (PHTT) khác ở hai điểm cùng lúc: mô hình có thêm lượt để sửa, và mô hình nhận thông tin cụ thể từ cơ sở dữ liệu. Vì LLM được cho là khó tự sửa khi thiếu tín hiệu bên ngoài (Huang et al., 2024), cần tách hai điểm này, đồng thời đo riêng từng thành phần của thông điệp. Đề tài đánh giá bảy cấu hình trên cùng vòng lặp, cùng prompt ban đầu và cùng giới hạn 2 vòng sửa (Bảng 3.7). Năm cấu hình phản hồi cộng dần từng thành phần, nên hiệu giữa hai cột liền nhau là đóng góp của thành phần vừa thêm. Cấu hình cuối của thang là PHTT. Cấu hình tự xem lại là đối chứng cho việc gọi thêm mô hình mà không có thông tin thực thi.

**Bảng 3.7.** Các cấu hình được đánh giá

| Cấu hình | Khi nào gọi lại | Mô hình nhận được |
|:---|:---|:---|
| Zero-shot | Không gọi lại | Không có |
| + Báo lỗi/rỗng | Lỗi, quá hạn, rỗng, NULL | Lỗi SQLite nguyên văn hoặc thông báo kết quả rỗng, toàn NULL |
| + Gợi ý giá trị | Như trên | Như trên, thêm giá trị thật trong cột khi kết quả rỗng hoặc toàn NULL |
| + Gợi ý lược đồ | Như trên | Như trên, thêm gợi ý lược đồ khi SQLite báo sai tên bảng hoặc cột |
| + Kết quả đáng ngờ | Như trên, thêm kết quả đáng ngờ | Như trên, thêm dấu hiệu đáng ngờ và bằng chứng của nó |
| **PHTT (+ Chẩn đoán)** | **Như trên** | **Như trên, thêm bằng chứng về nguyên nhân thất bại (Bảng 3.6)** |
| Tự xem lại (đối chứng) | Mọi câu | Lời nhắc rà soát, không có thông tin thực thi |

Lời nhắc của cấu hình tự xem lại:

> Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.

Để so sánh công bằng, cấu hình tự xem lại không dùng kết quả thực thi ở bất kỳ khâu nào, kể cả quy tắc chọn câu nộp, và lời nhắc không thay đổi theo kết quả chạy. Nếu cấu hình này tăng EX ngang PHTT thì mức tăng đến từ việc gọi thêm một lượt, còn nếu không thì phần quyết định là nội dung phản hồi. Cột zero-shot được lấy từ lần thử đầu của chính lượt chạy PHTT.

### 3.6.2. Few-shot

Đối chứng few-shot trả lời hai câu hỏi: phản hồi thực thi có tốt hơn cách chỉ thêm ví dụ vào prompt (theo hướng của Gao et al., 2024) hay không, và ghép hai cách có cộng dồn hay không. Ví dụ được lấy từ tập huấn luyện, thuộc các cơ sở dữ liệu khác với tập kiểm định và tập kiểm tra, gồm câu hỏi, kiến thức ngoài và SQL chuẩn, không kèm lược đồ vì lược đồ BIRD dài hàng nghìn token. Hai cách chọn được thử trên tập kiểm định: ngẫu nhiên 3 ví dụ, và 3 hoặc 5 câu gần nhất theo độ tương đồng TF-IDF của câu hỏi. Khối ví dụ được đặt sau lược đồ để tận dụng bộ nhớ đệm tiền tố của vLLM. Khi ghép với phản hồi, prompt few-shot chỉ dùng cho lần thử đầu.

## 3.7. TINH CHỈNH CÓ GIÁM SÁT BẰNG LORA

Phản hồi thực thi chỉ thấy được lỗi có dấu hiệu: câu SQL lỗi, trả về rỗng, toàn NULL hoặc có kết quả đáng ngờ. Câu SQL chạy bình thường nhưng sai nghĩa (lỗi im lặng) thì vòng sửa không biết để sửa. Muốn chạm tới loại lỗi này phải thay đổi chính mô hình. Đề tài tinh chỉnh có giám sát (SFT) cả hai mô hình chính, Qwen2.5-Coder-7B-Instruct và Gemma 4 E4B, bằng LoRA (Hu et al., 2022) trên trọng số gốc bf16. Mô hình học trực tiếp từ đầu vào D sang SQL chuẩn, không dùng quỹ đạo sửa lỗi hay dữ liệu tự sinh, để hai hướng cải thiện độc lập với nhau. Dữ liệu huấn luyện được mô tả ở mục 3.2.3. Hai mô hình sau tinh chỉnh được gọi là Qwen-SFT và Gemma-SFT.

### 3.7.1. Cấu hình huấn luyện

Hai mô hình dùng chung một công thức huấn luyện, chỉ những điểm buộc phải khác do kiến trúc mới khác nhau (Bảng 3.8). Bộ huấn luyện được viết trực tiếp trên PyTorch và PEFT để kiểm soát cách chuẩn hóa hàm mất mát với ngữ cảnh dài. Hàm mất mát là NLL chỉ tính trên phần SQL và token kết thúc lượt, còn toàn bộ prompt bị che (mục 2.4).

**Bảng 3.8.** Cấu hình huấn luyện LoRA cho hai mô hình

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

Trước khi huấn luyện chính thức, hệ thống dựng lại toàn bộ prompt từ dữ liệu gốc và chỉ cho chạy nếu trùng từng byte với gói dữ liệu, kiểm tra mặt nạ nhãn trên toàn bộ 8.162 + 551 mẫu, rồi chạy thử trên GPU với mẫu dài nhất để chắc không thiếu bộ nhớ.

### 3.7.2. Chọn checkpoint, hệ số LoRA và điều kiện đánh giá

Mọi lựa chọn đều làm trên tập kiểm định. Checkpoint được chọn theo EX, không theo loss, vì loss khi mô hình được mớm đáp án không phản ánh lỗi lúc tự sinh SQL. Sau khi chọn checkpoint trong hai checkpoint cuối epoch, hệ số α lúc suy luận được so giữa 32 (bằng lúc huấn luyện) và 16 (giảm một nửa mức tác động của adapter), cả hai trong cùng một lượt phục vụ. Kết quả chọn ở mục 4.2.4.

Mô hình SFT được đánh giá đúng như mô hình gốc: vLLM 0.34, bf16, GPU L40S, giải mã tham lam, đầu vào D. Adapter được nạp cạnh mô hình gốc trên cùng máy chủ. SFT + phản hồi thực thi dùng đúng cấu hình phản hồi cuối cùng của mục 3.5. Như với mô hình gốc, lần thử đầu của lượt SFT + phản hồi chính là câu trả lời của mô hình SFT khi không có phản hồi, nên mỗi mô hình chỉ cần hai lượt chạy để có đủ bốn cấu hình: zero-shot, phản hồi thực thi, SFT và SFT + phản hồi thực thi.

---

# CHƯƠNG 4: THỰC NGHIỆM VÀ ĐÁNH GIÁ

Chương này trình bày thiết lập thực nghiệm (mục 4.1), các lựa chọn trên tập kiểm định (mục 4.2), kết quả của bốn cấu hình zero-shot, PHTT, SFT và SFT + PHTT trên tập kiểm tra (mục 4.3), phân tích lỗi (mục 4.4) và thảo luận (mục 4.5). Mọi lựa chọn được làm trên tập kiểm định, tập kiểm tra chỉ dùng để báo cáo.

## 4.1. THIẾT LẬP THỰC NGHIỆM

Thực nghiệm dùng hai thiết lập (Bảng 4.1). Điều kiện A, với prompt chưa có mô tả cột, chỉ dùng cho giai đoạn sàng lọc trên tập kiểm định, và kết quả của nó trên tập kiểm tra nằm ở Phụ lục C. Mọi kết quả còn lại, kể cả của mô hình SFT, dùng đầu vào D (mục 3.4) trên cùng một hạ tầng vLLM. Báo cáo chỉ so sánh trong cùng một thiết lập.

**Bảng 4.1.** Các thiết lập đo

| Thành phần | Điều kiện A (sàng lọc) | Đầu vào D (kết quả chính) |
|:---|:---|:---|
| Dùng cho | Chọn mô hình, thiết kế phản hồi ban đầu, few-shot trên tập kiểm định | Chọn thành phần cuối của PHTT, checkpoint và α trên tập kiểm định. Mọi kết quả của mô hình gốc và mô hình SFT trên tập kiểm tra |
| Phục vụ mô hình | vLLM 0.34.0, bf16, NVIDIA L4 | vLLM 0.34.0, bf16, NVIDIA L40S. Adapter LoRA nạp cạnh mô hình gốc |
| Mô tả cột trong prompt | Không | Có, toàn bộ |
| Giới hạn chạy SQL | 30 giây | 30 giây trong vòng sửa. Khi chấm trên tập kiểm tra, SQL của mô hình được 300 giây, SQL chuẩn không giới hạn |

Mọi lượt chạy dùng giải mã tham lam, tối đa 1.024 token sinh, tắt chế độ suy nghĩ và ghim phiên bản trọng số. Không prompt nào bị cắt. vLLM gom batch động nên hai lần chạy độc lập có thể lệch 0,3–0,4 điểm EX, vì vậy số câu sửa đúng và làm sai luôn được tính so với lần thử đầu của chính lượt chạy đó.

Kết quả trên tập kiểm định được chấm như lúc chạy, với giới hạn 30 giây cho cả hai câu SQL. Kết quả trên tập kiểm tra được chấm lại theo mục 3.3. Việc này chỉ đổi kết quả của hai câu: bird-dev-00702 (SQL chuẩn chạy 456 giây, EX tăng 0,07 điểm ở những lượt trả lời đúng câu này) và một câu ở lượt few-shot của Gemma, có SQL của mô hình từng bị tính quá hạn nay chạy xong trong 13 giây.

## 4.2. CÁC LỰA CHỌN TRÊN TẬP KIỂM ĐỊNH

Trước khi chạy tập kiểm tra, nhóm chốt trên tập kiểm định: mô hình (mục 4.2.1), cấu hình phản hồi thực thi (mục 4.2.2 và 4.2.3) và checkpoint của SFT (mục 4.2.4).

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

Ba mô hình đầu bỏ xa phần còn lại khoảng 8 điểm. Theo kiểm định McNemar, Qwen2.5-Coder-7B hơn Gemma 4 E4B (72 câu chỉ Qwen đúng so với 46 câu chỉ Gemma đúng, p = 0,021) và hơn Qwen3.5-9B (p = 0,003), còn Gemma và Qwen3.5-9B không khác biệt có ý nghĩa (p = 0,53). Mô hình mới hơn chưa chắc tốt hơn: Qwen3-8B thấp hơn Qwen2.5-Coder-7B 13,8 điểm. Nhóm chọn Qwen2.5-Coder-7B làm mô hình chính và Gemma 4 E4B làm mô hình thứ hai, khác hãng và khác thế hệ, để kiểm tra phản hồi thực thi có hiệu quả trên nhiều họ mô hình hay không.

### 4.2.2. Điều kiện kích hoạt, gợi ý và số vòng (Điều kiện A)

Nhờ tính chất suy ra cấu hình con (mục 3.5.4), chỉ cần một lần chạy ở cấu hình rộng nhất để có kết quả của mọi mức kích hoạt và số vòng nhỏ hơn. Bảng 4.3 và Hình 4.2 so sánh các mức kích hoạt, tác dụng của gợi ý giá trị và số vòng sửa.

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

Bước này cũng làm lộ ra lỗi trong dữ liệu. Ở phiên bản tập kiểm định cũ (560 câu), 17/18 trường hợp gợi ý giá trị bị tính “làm sai” rơi vào 9 câu có SQL chuẩn lọc sai dạng giá trị. Mô hình đã truy vấn đúng dữ liệu thật, nhưng EX lại thưởng cho kết quả rỗng của SQL chuẩn. Phát hiện này dẫn tới bước kiểm tra SQL chuẩn ở mục 3.2.2.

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

Hai mô hình được huấn luyện với cùng công thức (mục 3.7.1), mỗi mô hình 2 epoch (1.022 bước cập nhật) trên một GPU A100 80 GB: Qwen mất 4,92 giờ, Gemma mất 8,04 giờ, bộ nhớ cấp phát đỉnh khoảng 24,4–24,6 GiB. Loss trên tập kiểm định chạm đáy sớm (bước 100 ở Qwen, bước 300 ở Gemma) rồi tăng nhẹ (Hình 4.3), nhưng EX trên tập kiểm định không đi theo loss. Ở Gemma, checkpoint cuối có loss cao hơn mà EX cao hơn 2,36 điểm (Bảng 4.6). Vì vậy checkpoint và hệ số α được chọn theo EX (mục 3.7.2) và cố định trước khi chạy trên tập kiểm tra.

![Hình 4.3. Loss trên dữ liệu SFT và tập kiểm định theo bước cập nhật](hinh/hinh-4-5-loss-sft.png)

*Hình 4.3. Loss trên dữ liệu SFT và tập kiểm định theo bước cập nhật*

**Bảng 4.6.** EX (%) trên tập kiểm định khi chọn checkpoint và hệ số α

| Mô hình | Gốc (zero-shot) | Bước 511 | Bước 1.022 | Cấu hình chọn |
|:---|:---:|:---:|:---:|:---|
| Qwen2.5-Coder-7B | 58,26 | 64,25 | 64,07 | Bước 511, α = 32 (64,43) |
| Gemma 4 E4B | 53,18 | 56,62 | 58,98 | Bước 1.022, α = 16 (60,44) |

*Cột gốc là lần thử đầu của lượt PHTT trên tập kiểm định. Hai cột checkpoint dùng α = 32, cột cuối là EX của cấu hình chọn trong lượt so sánh α (mục 3.7.2).*

## 4.3. KẾT QUẢ TRÊN TẬP KIỂM TRA

Mọi kết quả trong mục này được đo trên đủ 1.534 câu của tập kiểm tra, không thiếu dự đoán nào, với đầu vào D và cách chấm ở mục 3.3.

### 4.3.1. Bảng kết quả chính

Bảng 4.7 và Hình 4.4 so sánh bốn cấu hình trên hai mô hình: zero-shot, PHTT, SFT và SFT + PHTT. Mỗi mô hình chỉ cần hai lượt chạy: lần thử đầu của lượt PHTT là câu trả lời zero-shot, lần thử đầu của lượt SFT + PHTT là câu trả lời của mô hình SFT (mục 3.7.2). Bảng 4.8 so từng cặp cấu hình trên cùng câu hỏi.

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

Bảng cho bốn nhận xét.

- **PHTT không làm sai câu nào, trên cả mô hình gốc lẫn mô hình SFT.** Trên mô hình gốc, PHTT tăng 6,00 điểm ở Qwen và 7,30 điểm ở Gemma. Trên mô hình SFT, PHTT vẫn tăng thêm 4,56 và 6,32 điểm. Lý do là vòng sửa chỉ chạm vào câu có dấu hiệu lỗi, mà gần như mọi câu như vậy đều đã sai từ đầu (mục 4.4.1).
- **SFT tăng EX nhưng không chọn lọc.** SFT tăng 7,18 điểm ở Qwen và 3,32 điểm ở Gemma, nhưng phần tăng là hiệu của hai dòng ngược chiều: Qwen-SFT trả lời đúng thêm 219 câu và làm sai 109 câu vốn đúng, còn Gemma-SFT đúng thêm 126 câu và làm sai 75 câu.
- **Hai hướng cộng được với nhau.** SFT + PHTT cao nhất ở cả hai mô hình: 58,02% ở Qwen và 63,89% ở Gemma, hơn PHTT trên mô hình gốc 5,74 và 2,35 điểm. Mức tăng của PHTT trên mô hình SFT nhỏ hơn trên mô hình gốc vì mô hình SFT ít câu có dấu hiệu lỗi hơn (mục 4.3.3).
- **Với Qwen, SFT một mình đã vượt PHTT** (53,46% so với 52,28%), còn với Gemma thì ngược lại (57,56% so với 61,54%). Qwen gốc sai tên cột nhiều nên được SFT giúp nhiều, còn Gemma vốn đã tự sửa tốt nên được PHTT giúp nhiều (mục 4.4.1).

Soft F1 luôn cao hơn EX khoảng 2–4 điểm, nghĩa là phần lớn câu sai không gần đúng mà sai hẳn (mục 4.4.1). Riêng ở Qwen, SFT có EX cao hơn PHTT nhưng Soft F1 thấp hơn một chút (56,12 so với 56,20), vì câu PHTT sửa được thường là câu trước đó rỗng hoặc lỗi, tức Soft F1 bằng 0, nên mỗi câu sửa được nâng Soft F1 nhiều hơn.

### 4.3.2. Đóng góp của từng thành phần phản hồi

Bảng 4.9 và Hình 4.5 trình bày thang cấu hình của mục 3.6.1 trên hai mô hình gốc. Mỗi cột cộng thêm một thành phần của phản hồi. Cột PHTT là cấu hình cuối, cột tự xem lại là đối chứng.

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

Tỷ lệ SQL chạy được tăng từ 88,20% lên 98,31% ở Qwen và từ 94,59% lên 99,35% ở Gemma. Đọc theo từng bậc của thang:

- **Báo lỗi/rỗng** mang lại mức tăng lớn nhất: +2,42 điểm ở Qwen và +3,65 điểm ở Gemma.
- **Gợi ý giá trị** thêm 1,17 và 1,43 điểm.
- **Gợi ý lược đồ** thêm 0,72 điểm ở Qwen nhưng bớt 0,39 điểm ở Gemma, cả hai đều không có ý nghĩa thống kê (p = 0,06 và 0,11). Gemma ít khi viết sai tên cột nên ít được kích hoạt hơn.
- **Kết quả đáng ngờ** thêm 1,56 điểm ở Qwen và 2,41 điểm ở Gemma, mức tăng lớn thứ hai của thang, trên nhóm câu chạy ra dữ liệu mà các bậc trước không chạm tới.
- **Chẩn đoán nguyên nhân** thêm 0,13 và 0,20 điểm, không có ý nghĩa thống kê, khớp với kết quả trên tập kiểm định (mục 4.2.3).
- **Tự xem lại** tốn gần gấp đôi lượt gọi nhưng làm Qwen giảm 0,91 điểm và chỉ giúp Gemma 1,56 điểm, kém xa mọi cấu hình có thông tin thực thi. Phần quyết định là nội dung phản hồi, không phải việc được gọi thêm một lượt.

Mức tăng trên tập kiểm tra tương đương mức đã thấy trên tập kiểm định (+5,81 điểm ở Qwen và +6,90 điểm ở Gemma). Gemma vượt Qwen ở cả zero-shot và PHTT (p < 10<sup>−10</sup>), ngược với thứ hạng trên tập kiểm định. Mục 4.5.1 phân tích sự đảo chiều này.

### 4.3.3. Tinh chỉnh LoRA và kết hợp với phản hồi thực thi

Trên tập kiểm tra, SFT tăng EX 7,18 điểm ở Qwen (46,28% → 53,46%) và 3,32 điểm ở Gemma (54,24% → 57,56%). SFT giảm mạnh lỗi thực thi. Số câu SQL lỗi hoặc quá hạn ở lần thử đầu giảm từ 181 xuống 87 ở Qwen (riêng lỗi sai tên cột từ 157 xuống 84) và từ 89 xuống 57 ở Gemma. Nhưng phần lớn câu được SFT làm đúng không phải câu lỗi. Trong 219 câu Qwen-SFT đúng thêm, 128 câu ở mô hình gốc đã chạy ra dữ liệu (ở Gemma là 74/126 câu), tức SFT sửa cả lỗi về nghĩa. Chuỗi tiếng Việt lọt vào câu SQL gần như biến mất (18 → 1 câu ở Qwen, 19 → 4 câu ở Gemma). Mức tăng không đều giữa các cơ sở dữ liệu. Ở Qwen, thrombosis_prediction tăng 22,09 điểm, debit_card_specializing 14,06 điểm, còn student_club giảm 0,63 điểm. Ở Gemma, thrombosis_prediction tăng 6,75 điểm còn financial giảm 4,72 điểm. Theo độ khó, SFT tăng ở cả ba nhóm của hai mô hình: +6,60, +9,70 và +2,76 điểm ở nhóm dễ, trung bình và khó của Qwen, và +2,70, +3,88 và +5,52 điểm ở Gemma.

Mức tăng của Gemma trên tập kiểm tra (+3,32 điểm) thấp hơn nhiều so với trên tập kiểm định (+7,26 điểm), còn ở Qwen hai mức gần nhau (+7,18 và +6,17 điểm). Hệ số α = 16 của Gemma được chọn trên tập kiểm định với cách biệt 1,27 điểm (7 câu), nên một phần lợi thế có thể không chuyển sang tập kiểm tra.

Áp dụng PHTT lên mô hình SFT, số câu kích hoạt vòng sửa giảm từ 419 xuống 311 ở Qwen và từ 309 xuống 268 ở Gemma, vì mô hình SFT ít viết câu lỗi hơn. PHTT sửa đúng 70 câu ở Qwen-SFT và 97 câu ở Gemma-SFT, không làm sai câu nào, với 1,25 và 1,22 lần gọi mỗi câu. Tỷ lệ sửa đúng trong nhóm được kích hoạt là 22,6% và 36,3%, gần như bằng trên mô hình gốc (22,0% và 36,5%): SFT không làm mô hình dùng phản hồi tốt hơn hay kém đi, mà chỉ làm giảm số câu cần sửa.

### 4.3.4. So sánh với few-shot

![Hình 4.6. EX trên tập kiểm tra của few-shot (3 ví dụ ngẫu nhiên) và PHTT cơ bản](hinh/hinh-4-4-fewshot-dev.png)

*Hình 4.6. EX trên tập kiểm tra của few-shot (3 ví dụ ngẫu nhiên) và PHTT cơ bản*

Few-shot không giúp Qwen (46,61% so với 46,28% của zero-shot, p = 0,79) và làm Gemma giảm 2,81 điểm (51,43% so với 54,24%, p = 0,002, Hình 4.6), trong khi tốn thêm 360–380 token mỗi câu. Kết quả này lặp lại kết luận ở Điều kiện A (Phụ lục C), vì ví dụ thuộc cơ sở dữ liệu khác không giúp mô hình bám lược đồ mục tiêu. Ghép few-shot với PHTT cơ bản cho Qwen 52,35%, cao hơn PHTT cơ bản 1,76 điểm nhưng chưa có ý nghĩa thống kê (p = 0,065) và ngang PHTT (52,28%). Ở Gemma, cấu hình ghép đạt 56,98%, thấp hơn PHTT cơ bản 1,95 điểm (p = 0,021). Few-shot vì vậy không đáng thêm vào phản hồi thực thi.

### 4.3.5. Chi phí suy luận

**Bảng 4.10.** Chi phí suy luận trung bình mỗi câu trên tập kiểm tra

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

So với zero-shot, PHTT tăng tổng token 40% ở Qwen và 31% ở Gemma (Bảng 4.10, Hình 4.7), vì trung bình mỗi câu chỉ cần thêm 0,27–0,36 lượt gọi. Few-shot thêm token vào mọi câu (18%) mà không tăng EX. Tự xem lại tốn 2,4 lần token mà chỉ đổi EX −0,91 và +1,56 điểm. SFT không tốn thêm token lúc suy luận, vì adapter LoRA được vLLM nạp cạnh mô hình gốc và câu trả lời còn ngắn hơn một chút. SFT + PHTT tốn ít token hơn PHTT trên mô hình gốc (2.528 so với 2.756 ở Qwen, 2.650 so với 2.807 ở Gemma) vì ít câu cần sửa hơn. Đổi lại, SFT có chi phí huấn luyện một lần: 4,92 giờ (Qwen) và 8,04 giờ (Gemma) trên một GPU A100 80 GB.

## 4.4. PHÂN TÍCH LỖI

Mục này giải thích các kết quả trên theo loại lỗi. Trừ khi ghi khác, “lần thử đầu” là câu SQL đầu tiên trong chính lượt chạy PHTT, tức câu trả lời zero-shot.

### 4.4.1. Phản hồi thực thi sửa được gì và còn sai ở đâu

Bảng 4.11 chia 1.534 câu của tập kiểm tra theo trạng thái lần thử đầu, còn Hình 4.8 cho tỷ lệ PHTT sửa đúng trong từng nhóm.

**Bảng 4.11.** Trạng thái lần thử đầu và số câu PHTT sửa đúng trên tập kiểm tra (mô hình gốc)

| Mô hình | Đúng ngay | Lỗi hoặc quá hạn | Rỗng hoặc toàn NULL | Đáng ngờ | Chạy ra dữ liệu, không dấu hiệu | PHTT sửa đúng | EX sau PHTT (%) | Trần (%) |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Qwen2.5-Coder-7B | 710 | 181 | 163 | 74 | 406 | 92 (22,0%) | 52,28 | 73,53 |
| Gemma 4 E4B | 832 | 89 | 155 | 63 | 395 | 112 (36,5%) | 61,54 | 74,25 |

*Các nhóm sau cột “Đúng ngay” chỉ gồm câu sai ở lần thử đầu. Trong ngoặc: tỷ lệ sửa đúng trong nhóm được kích hoạt (lỗi, quá hạn, rỗng, toàn NULL, đáng ngờ). Trần: EX đạt được nếu mọi câu được kích hoạt đều được sửa đúng, tức giới hạn trên của mọi phương pháp chỉ kích hoạt theo tín hiệu thực thi.*

![Hình 4.8. Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu](hinh/hinh-4-6-sua-theo-trang-thai.png)

*Hình 4.8. Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu*

**Lỗi im lặng đặt trần cho PHTT.** 406 câu ở Qwen và 395 câu ở Gemma (khoảng 26% tập kiểm tra) chạy ra dữ liệu sai mà không có dấu hiệu nào để vòng sửa bám vào. Dù sửa đúng mọi câu được kích hoạt, EX cũng chỉ đạt 73,53% và 74,25%. Kiểm tra kết quả đáng ngờ đã nâng trần này thêm khoảng 4–5 điểm so với chỉ kích hoạt khi lỗi hoặc rỗng.

**PHTT an toàn nhưng còn xa trần.** PHTT không làm sai câu nào vì gần như mọi câu được kích hoạt đều đã sai từ đầu (418/419 câu ở Qwen, 307/309 ở Gemma) và quy tắc chọn câu nộp lùi về lần chạy được gần nhất. Số câu nộp cuối còn lỗi giảm từ 181 xuống 26 ở Qwen và từ 89 xuống 10 ở Gemma. Nhưng mô hình chỉ sửa đúng 22,0% (Qwen) và 36,5% (Gemma) số câu được kích hoạt, nên còn cách trần 21,25 và 12,71 điểm. Không câu quá hạn nào được sửa. Thêm vòng sửa không giúp (vòng thứ ba và thứ tư thêm tối đa 0,18 điểm, mục 4.2.2). Trên tập kiểm định, khoảng hai phần ba số câu sửa trượt kết thúc bằng một câu chạy ra dữ liệu nhưng vẫn sai, tức mô hình đã sửa lỗi mà thông điệp chỉ ra nhưng chọn sai ý. Nút thắt vì vậy là khả năng của mô hình, không phải khâu phát hiện câu sai, điều cũng khớp với việc thêm chẩn đoán nguyên nhân gần như không đổi EX.

**Gemma dùng phản hồi tốt hơn Qwen**, ở mọi trạng thái (Hình 4.8) và cả khi không có thông tin thực thi. Ở cấu hình tự xem lại, Qwen đổi SQL ở 289 câu: 29/79 câu đúng bị đổi thành sai, chỉ 8 câu chạy ra dữ liệu nhưng sai được sửa đúng. Gemma đổi SQL ở 326 câu: 21/100 câu đúng bị đổi thành sai, 23 câu chạy ra dữ liệu nhưng sai được sửa đúng. Nhận định của Huang et al. (2024) rằng mô hình khó tự sửa khi không có tín hiệu bên ngoài đúng với Qwen nhưng không hoàn toàn đúng với Gemma, nên khả năng tự sửa là thuộc tính của từng mô hình.

Bảng 4.12 phân rã các câu còn sai sau PHTT theo hình dạng kết quả so với đáp án chuẩn.

**Bảng 4.12.** Câu còn sai sau PHTT theo hình dạng kết quả trả về (tập kiểm tra, mô hình gốc)

| Kết quả so với đáp án | Qwen: không kích hoạt | Qwen: kích hoạt, sửa trượt | Gemma: không kích hoạt | Gemma: kích hoạt, sửa trượt |
|:---|:---:|:---:|:---:|:---:|
| Không chạy được | 0 | 26 | 0 | 10 |
| Rỗng | 0 | 75 | 0 | 39 |
| Sai số cột | 87 | 26 | 73 | 22 |
| Đúng số cột, sai số dòng | 120 | 47 | 126 | 38 |
| Cùng kích thước, sai giá trị | 199 | 152 | 196 | 86 |
| **Tổng** | **406** | **326** | **395** | **195** |

Phân rã này cho thấy:

- **Loại sai nhiều nhất là cùng kích thước nhưng sai giá trị** (48% số câu sai ở cả hai mô hình): câu trả lời đúng cấu trúc nhưng chọn nhầm thực thể, nhầm cột hoặc nhầm điều kiện. Đây là lỗi về nghĩa thuần túy.
- **Câu sai thường sai hẳn chứ không gần đúng.** Soft F1 trung bình của các câu sai chỉ là 8,6 ở Qwen và 10,2 ở Gemma. 79% câu sai của Qwen có Soft F1 bằng 0, chỉ khoảng 10% có Soft F1 từ 0,5 trở lên.
- **Sai số cột (15–16% số câu sai) một phần là sai hình thức**: mô hình trả thừa hoặc thiếu cột so với câu hỏi, mà EX của BIRD chấm chặt số và thứ tự cột.
- **Trong nhóm đã kích hoạt mà sửa trượt**, ba mã chẩn đoán chiếm phần lớn: sai tên cột (122 câu ở Qwen, 41 ở Gemma), điều kiện lọc không khớp (94 và 74) và kết quả là một số 0 (57 và 37). Qwen yếu rõ ở khâu ghép tên cột với lược đồ.

Theo loại câu SQL chuẩn, tỷ lệ sai cao nhất ở câu có truy vấn con lồng nhau (63,4% ở Qwen, 55,3% ở Gemma), câu GROUP BY (61,8% và 44,7%) và câu nối bảng có sắp xếp (60,0% và 45,0%), thấp nhất ở câu chỉ gộp (31,3% và 32,7%) và câu chỉ lọc (39,5% và 27,7%). Tóm lại, phản hồi thực thi đã xử lý phần lớn lỗi mà thực thi phát hiện được, phần còn lại là lỗi hiểu câu hỏi, không để lại dấu vết trong cơ sở dữ liệu. Đây là lý do cần hướng thay đổi chính mô hình (mục 4.4.2).

### 4.4.2. Tinh chỉnh thay đổi các nhóm lỗi như thế nào

Hình 4.9 chia 1.534 câu của tập kiểm tra thành bốn nhóm như ở Bảng 4.11, cho mô hình gốc và mô hình SFT. Ba nhóm đầu là mức EX cao nhất mà phương pháp kích hoạt theo tín hiệu thực thi có thể đạt, còn nhóm cuối, lỗi im lặng, nằm ngoài tầm của PHTT.

![Hình 4.9. Bốn nhóm câu trên tập kiểm tra: mô hình gốc và mô hình SFT](hinh/hinh-4-10-nhom-loi.png)

*Hình 4.9. Bốn nhóm câu trên tập kiểm tra: mô hình gốc và mô hình SFT*

SFT làm nhóm đúng ngay lần đầu lớn lên và nhóm có dấu hiệu lỗi nhỏ đi, nhưng tỷ lệ lỗi im lặng gần như không đổi: 26,47% → 26,34% ở Qwen và 25,75% → 25,03% ở Gemma. Trần của phương pháp kích hoạt theo tín hiệu thực thi vì vậy chỉ nhích từ khoảng 73,5–74,3% lên 73,7–75,0%. Bảng 4.13 cho thấy con số gần như không đổi này là kết quả của hai dòng ngược chiều.

**Bảng 4.13.** Nhóm của từng câu trước và sau SFT (tập kiểm tra)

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

- **SFT sửa được một phần lỗi im lặng.** Trong 406 câu lỗi im lặng của Qwen gốc, Qwen-SFT trả lời đúng ngay 112 câu, ở Gemma là 68/395 câu. Đây là loại lỗi PHTT không chạm tới được, nên đúng là phần SFT đóng góp riêng.
- **SFT cũng tạo ra lỗi im lặng mới.** 71 câu Qwen gốc trả lời đúng ngay thành lỗi im lặng sau SFT, và 73 câu trước đây có dấu hiệu lỗi (vòng sửa kích hoạt nhưng sửa trượt) nay chạy ra một kết quả sai mà không còn dấu hiệu gì. Ở Gemma, hai con số này là 44 và 35 câu. Ở Qwen, số lỗi im lặng có cùng kích thước với đáp án nhưng sai giá trị tăng từ 199 lên 227 câu. Nói cách khác, SFT dạy mô hình viết câu SQL chạy được với tên cột đúng, nhưng khi mô hình vẫn hiểu sai câu hỏi thì câu sai không còn báo lỗi nữa, và PHTT mất tín hiệu để sửa.
- **Mô hình sửa giỏi đến đâu thì vẫn vậy.** Nhóm kích hoạt nhưng sửa trượt thu hẹp (326 → 240 câu ở Qwen, 195 → 170 câu ở Gemma) chủ yếu vì có ít câu được kích hoạt hơn, còn tỷ lệ sửa đúng trong nhóm được kích hoạt gần như không đổi (mục 4.3.3).

Kết hợp với Bảng 4.8, hai hướng cải thiện khác nhau về cách tác động. PHTT là một bộ lọc an toàn vì chỉ đụng tới câu có dấu hiệu lỗi, nên không làm sai câu nào, nhưng không với tới lỗi im lặng. SFT thay đổi chính cách mô hình viết SQL cho mọi câu, nên sửa được cả lỗi có dấu hiệu lẫn lỗi im lặng, nhưng cũng làm sai 109 câu (Qwen) và 75 câu (Gemma) vốn đúng, phần lớn trong số đó thành lỗi im lặng. Vì hai hướng sửa những câu khác nhau, dùng cả hai cho kết quả cao nhất. Nhưng khoảng một phần tư tập kiểm tra vẫn là lỗi im lặng sau cả hai.

### 4.4.3. Theo độ khó

![Hình 4.10. EX trước và sau PHTT theo độ khó trên tập kiểm tra (đầu vào D)](hinh/hinh-4-7-do-kho.png)

*Hình 4.10. EX trước và sau PHTT theo độ khó trên tập kiểm tra (đầu vào D)*

PHTT tăng EX ở cả ba nhóm độ khó (Hình 4.10). Ở Qwen, mức tăng là +5,73 điểm ở nhóm dễ, +5,82 điểm ở nhóm trung bình và +8,28 điểm ở 145 câu khó, còn ở Gemma là +6,59, +8,62 và +7,59 điểm. Câu trung bình và khó thường dài, nhiều phép nối và nhiều điều kiện lọc chuỗi, nên dễ sai tên cột hoặc sai dạng giá trị, đúng loại lỗi mà các gợi ý nhắm tới. Kết quả theo loại câu SQL ở mục 4.4.1 và Phụ lục C.

### 4.4.4. Khoảng cách tiếng Việt – tiếng Anh

![Hình 4.11. EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (đầu vào D, PHTT cơ bản)](hinh/hinh-4-8-viet-anh.png)

*Hình 4.11. EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (đầu vào D, PHTT cơ bản)*

Chạy lại hai mô hình gốc với câu hỏi và kiến thức ngoài tiếng Anh gốc của BIRD trên cùng 1.534 câu, với PHTT cơ bản (cấu hình duy nhất đã chạy bằng tiếng Anh), cho thấy câu hỏi tiếng Việt thấp hơn 6,45 điểm ở zero-shot và 7,17 điểm sau PHTT cơ bản ở Qwen, 2,61 và 2,28 điểm ở Gemma (Hình 4.11, p ≤ 0,013). Phản hồi tăng EX gần như nhau ở hai ngôn ngữ (tiếng Anh: +5,35 điểm ở Qwen, +4,43 điểm ở Gemma), nên không thu hẹp khoảng cách. So với Điều kiện A (5,21 và 3,13 điểm ở zero-shot, Phụ lục C), mô tả cột nới khoảng cách của Qwen và thu hẹp khoảng cách của Gemma. Gemma tiếng Việt sau PHTT (61,54%) đã vượt chính nó ở zero-shot tiếng Anh (56,78%).

Để biết phần chênh lệch nằm ở loại lỗi nào, nhóm dùng các lượt chạy ở Điều kiện A, trước khi có đầu vào D, với PHTT cơ bản (L4). Bảng 4.14 so lần thử đầu của cùng mô hình khi câu hỏi bằng tiếng Việt và khi câu hỏi bằng tiếng Anh gốc.

**Bảng 4.14.** Trạng thái lần thử đầu theo ngôn ngữ câu hỏi (tập kiểm tra, Điều kiện A)

| Mô hình | Ngôn ngữ | Đúng | Lỗi hoặc quá hạn | Rỗng hoặc toàn NULL | Chạy ra dữ liệu nhưng sai | PHTT cơ bản sửa đúng / được kích hoạt |
|:---|:---|:---:|:---:|:---:|:---:|:---:|
| Qwen2.5-Coder-7B | Việt | 732 | 172 | 180 | 450 | 60 / 352 (17,0%) |
|  | Anh | 810 | 144 | 142 | 438 | 70 / 286 (24,5%) |
|  | **Chênh lệch** | **−78** | **+28** | **+38** | **+12** |  |
| Gemma 4 E4B | Việt | 785 | 98 | 173 | 478 | 84 / 271 (31,0%) |
|  | Anh | 834 | 76 | 161 | 463 | 79 / 237 (33,3%) |
|  | **Chênh lệch** | **−49** | **+22** | **+12** | **+15** |  |

Phần lớn số câu đúng bị mất khi chuyển sang tiếng Việt rơi vào nhóm lỗi hoặc rỗng: 66/78 câu (85%) ở Qwen và 34/49 câu (69%) ở Gemma. Nhóm chạy ra dữ liệu nhưng sai chỉ tăng 12–15 câu. Câu hỏi tiếng Việt vì vậy chủ yếu làm mô hình nối sai sang tên cột hoặc giá trị tiếng Anh, còn mức hiểu ý câu hỏi gần như ngang bản tiếng Anh. Dù đây đúng là loại lỗi phản hồi nhắm tới, khoảng cách vẫn không thu hẹp vì hai lý do: bản tiếng Anh cũng được sửa với tỷ lệ tương đương, và với Qwen, phản hồi kém hiệu quả hơn khi câu hỏi bằng tiếng Việt (17,0% so với 24,5%). Vì thế khoảng cách của Qwen nới từ 5,21 lên 5,74 điểm, còn ở Gemma, nơi hai tỷ lệ gần nhau, khoảng cách hẹp lại chút ít (3,13 xuống 2,87 điểm).

Một nguyên nhân dễ thấy nhưng chiếm phần nhỏ là chuỗi tiếng Việt lọt vào câu SQL, gặp ở 29 câu với Qwen (1,9%) và 26 câu với Gemma (1,7%). Có hai dạng:

- **Nhãn đầu ra tiếng Việt**, chẳng hạn CASE WHEN label = '+' THEN 'Có' ELSE 'Không' END trong khi SQL chuẩn trả 'YES'/'NO'. Dạng này chiếm 21/29 câu ở Qwen. Về nội dung, câu trả lời không sai, nhưng EX chấm sai vì so khớp chuỗi.
- **Giá trị lọc bị dịch**, chẳng hạn A3 = 'Đông Bohemia' thay cho giá trị được lưu 'east Bohemia'. Dạng này chiếm 15/26 câu ở Gemma.

Trong 26/29 và 23/26 trường hợp, chuỗi tiếng Việt được chép từ câu hỏi hoặc kiến thức ngoài đã dịch. Có chỗ chính bản dịch đã đổi nghĩa: câu bird-dev-00090 dịch “east Bohemia” thành “Đông Bắc Bohemia”. Phản hồi thực thi gần như không cứu được nhóm này. Chỉ 8/29 và 10/26 câu được kích hoạt, vì truy vấn đếm trả về 0 hoặc nhãn CASE vẫn được xem là có dữ liệu. Sau phản hồi vẫn còn 26 và 17 câu chứa chuỗi tiếng Việt. Cùng các câu đó, bản tiếng Anh sau phản hồi đúng 10 câu ở mỗi mô hình, bản tiếng Việt chỉ đúng 3 câu (Qwen) và 6 câu (Gemma). Phần chênh này tương đương 0,3–0,5 điểm, chưa tới một phần mười khoảng cách Việt–Anh. Phát hiện này dẫn tới hai dấu hiệu đáng ngờ của PHTT (kết quả là một số 0, chuỗi tiếng Việt không có trong cột). Với đầu vào D, dấu hiệu chuỗi tiếng Việt chỉ còn kích hoạt 1 câu ở mỗi mô hình, vì mô tả cột giúp mô hình dùng đúng giá trị được lưu.

## 4.5. THẢO LUẬN

### 4.5.1. Độ tin cậy của các lựa chọn trên tập kiểm định

Tập kiểm định được dùng cho hai loại quyết định, và hai loại này chuyển sang tập kiểm tra với mức độ khác nhau. Các quyết định về phương pháp, so trên cùng một mô hình, chuyển sang tập kiểm tra tốt. Mức tăng của PHTT so với lần thử đầu là +5,81 và +6,90 điểm trên tập kiểm định so với +6,00 và +7,30 điểm trên tập kiểm tra. Kiểm tra kết quả đáng ngờ tăng EX ở cả hai tập, còn chẩn đoán nguyên nhân không đổi EX ở cả hai tập. Few-shot không vượt zero-shot trên tập kiểm định và không giúp hoặc làm giảm EX trên tập kiểm tra. Đây là so sánh cặp (cùng mô hình, cùng câu hỏi, chỉ khác phương pháp), nên ít phụ thuộc vào việc tập kiểm định có những cơ sở dữ liệu nào. SFT là ngoại lệ một phần. Mức tăng chuyển sang tập kiểm tra tốt ở Qwen (+6,17 điểm trên tập kiểm định, +7,18 điểm trên tập kiểm tra) nhưng giảm hơn một nửa ở Gemma (+7,26 và +3,32 điểm). SFT thay đổi cách mô hình viết SQL cho mọi câu, nên tác dụng của nó phụ thuộc vào cơ sở dữ liệu nhiều hơn tác dụng của PHTT (mục 4.3.3).

Xếp hạng giữa hai mô hình thì không chuyển sang tập kiểm tra. Trên tập kiểm định, Qwen2.5-Coder-7B hơn Gemma 4 E4B 4,72 điểm, và khi lấy mẫu lại có hoàn lại theo cơ sở dữ liệu (10.000 lần), Qwen thắng trong 99,6% số lần, nên thứ hạng trên tập kiểm định không phải do nhiễu (Điều kiện A). Trên tập kiểm tra với đầu vào D, Gemma thắng ở 9/11 cơ sở dữ liệu ở zero-shot và ở cả 11/11 sau PHTT, cách xa nhất ở debit_card_specializing (56,2% so với 32,8% ở zero-shot) và thrombosis_prediction (50,9% so với 31,3%). Gemma cũng thắng với câu hỏi tiếng Anh (56,78% so với 52,41%), nên sự đảo chiều không do ngôn ngữ. Độ phức tạp SQL không giải thích được sự đảo chiều (SQL chuẩn của tập kiểm định trung bình 176 ký tự so với 161 ký tự ở tập kiểm tra, cùng khoảng 0,9 phép JOIN mỗi câu), nguồn dịch cũng vậy (trên tập kiểm định, Qwen dẫn ở cả ba nhóm dịch bởi người, GPT và mô hình mở). Cách giải thích còn lại là mỗi mô hình mạnh yếu khác nhau theo từng cơ sở dữ liệu, trong khi tập kiểm định chỉ có 7 cơ sở dữ liệu, một trong số đó chỉ có 6 câu.

Hệ quả là việc chọn cấu hình phản hồi trên tập kiểm định đáng tin, việc chọn checkpoint và hệ số α cho SFT tin được ở mức vừa phải, còn việc chọn Qwen2.5-Coder-7B làm mô hình chính chỉ đúng với 7 cơ sở dữ liệu của tập kiểm định. Giữ Gemma trong toàn bộ thực nghiệm là biện pháp phòng ngừa, và trên tập kiểm tra nó đã phát huy tác dụng. Nếu làm lại, nên chọn mô hình trên một tập kiểm định có nhiều cơ sở dữ liệu hơn, kể cả khi mỗi cơ sở dữ liệu có ít câu hơn.

### 4.5.2. So sánh với các công trình đã công bố

Hiện chưa có nhiều kết quả công bố trên ViBIRD với mô hình mở cỡ nhỏ. Công trình gần nhất (Dinh & Tran, 2026) tập trung vào cách chọn ví dụ few-shot. Bảng 4.15 vì vậy đặt kết quả của đề tài cạnh các công trình trên BIRD dev tiếng Anh để tham khảo.

**Bảng 4.15.** Kết quả của đề tài (tập kiểm tra) và một số công trình trên BIRD dev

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

Các con số trong bảng không so sánh trực tiếp được, vì khác nhau về ngôn ngữ câu hỏi, cỡ mô hình, chế độ suy luận và cách lọc lược đồ. Bảng chỉ cho thấy vị trí tương đối. Với câu hỏi tiếng Anh, mô hình mở 4,5–7,6B tắt chế độ suy nghĩ cùng vòng phản hồi khoảng 1,2–1,3 lần gọi mỗi câu đạt 57,76–61,21%, cùng khoảng với các hệ thống dùng GPT-4 năm 2023 và với CodeS-7B. Với câu hỏi tiếng Việt, Gemma 4 E4B kèm PHTT đạt 61,54%, và 63,89% khi thêm SFT. Các hệ thống học tăng cường có suy luận dài vẫn cao hơn khoảng 3–7 điểm. Đây là hướng mở rộng được bàn ở phần Kết luận.

---

# CHƯƠNG 5: ỨNG DỤNG MINH HỌA VISQL

Để đưa kết quả của đề tài vào một tình huống sử dụng thật, nhóm xây dựng ứng dụng web cục bộ ViSQL. Ứng dụng có hai chế độ trên cùng một máy chủ: chế độ người dùng là một khung chat hỏi dữ liệu bằng tiếng Việt, còn chế độ nhà phát triển cho xem từng bước của vòng phản hồi thực thi.

## 5.1. KIẾN TRÚC VÀ CƠ CHẾ AN TOÀN

ViSQL gồm một máy chủ Python chạy trên địa chỉ nội bộ 127.0.0.1 và hai trang web viết bằng HTML, CSS và JavaScript thuần. Máy chủ không viết lại logic mà gọi trực tiếp các thành phần của hệ thống thực nghiệm: prompt đầu vào D, các phương pháp zero-shot và phản hồi thực thi, và hàm thực thi SQL (mục 3.3). Vì vậy câu trả lời trong ứng dụng được tạo đúng như trong các thí nghiệm ở Chương 4.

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

Khi phân vân, lớp hội thoại chọn truy vấn, vì trả lời một câu hỏi dữ liệu mà không truy vấn là cách dễ bịa số nhất. Người dùng cũng có thể ép bằng lệnh /sql hoặc /chat. Mọi lượt gọi của lớp hội thoại và lượt viết câu trả lời chỉ có trong ứng dụng, không thuộc các thí nghiệm ở Chương 4, còn phần sinh SQL thì giữ nguyên. Khi câu SQL chạy được nhưng vẫn có dấu hiệu đáng ngờ sau vòng sửa (mục 3.5.1), như phép đếm trả về 0 hay điều kiện lọc bằng chuỗi tiếng Việt, ứng dụng hiện một dòng cảnh báo.

![Hình 5.2. Ô chat: gõ “/” ở giữa câu để mở danh sách lệnh](hinh/hinh-5-2-o-chat.png)

*Hình 5.2. Ô chat: gõ “/” ở giữa câu để mở danh sách lệnh*

Ô chat (Hình 5.2) gom các thao tác phụ để giao diện gọn:

- **Lệnh gạch chéo.** Gõ “/” ở bất kỳ đâu trong câu để hiện danh sách lệnh: /sql và /chat ép cách trả lời, /evidence thêm kiến thức ngoài cho câu hỏi đang gõ (cách nhập kiến thức ngoài như trong ViBIRD mà không cần thêm ô nhập riêng), /new mở đoạn chat mới.
- **Nút +** mở menu gồm kết nối mô hình qua API key (URL, tên mô hình, khóa), thêm kiến thức ngoài và xem lược đồ.
- **Chọn mô hình** ở bên phải ô chat, đổi giữa các mô hình chạy trên máy và endpoint đã kết nối.

![Hình 5.3. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ](hinh/hinh-5-3-luoc-do.png)

*Hình 5.3. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ*

Nút Lược đồ ở góc phải mở sơ đồ của cơ sở dữ liệu (Hình 5.3): mỗi bảng là một khối liệt kê cột, kiểu dữ liệu, khóa chính và khóa ngoại, và các khóa ngoại được vẽ thành đường nối giữa đúng hai cột. Người dùng kéo, phóng to và sắp lại các bảng, và khi di chuột vào một bảng thì các đường nối của bảng đó được tô đậm. Nhờ vậy người dùng biết dữ liệu có gì trước khi hỏi.

## 5.3. CHẾ ĐỘ NHÀ PHÁT TRIỂN

Chế độ nhà phát triển dành cho việc trình bày và kiểm tra phương pháp. Người dùng chọn một trong bảy cấu hình của thang phản hồi (từ zero-shot tới PHTT bản cuối, và tự xem lại), bật hoặc tắt mô tả cột, rồi xem ba tab: Kết quả, So sánh SQL (lần thử đầu đặt cạnh câu sau vòng sửa) và Nhật ký thực thi (từng câu SQL đã thử, phản hồi của SQLite, gợi ý giá trị, gợi ý lược đồ, chẩn đoán nguyên nhân và toàn bộ thông điệp gửi mô hình).

![Hình 5.4. Chế độ nhà phát triển: lần thử đầu và câu SQL sau vòng sửa](hinh/hinh-5-4-che-do-nha-phat-trien.png)

*Hình 5.4. Chế độ nhà phát triển: lần thử đầu và câu SQL sau vòng sửa*

![Hình 5.5. Nhật ký thực thi: gợi ý giá trị và chẩn đoán đã gửi cho mô hình](hinh/hinh-5-5-nhat-ky-thuc-thi.png)

*Hình 5.5. Nhật ký thực thi: gợi ý giá trị và chẩn đoán đã gửi cho mô hình*

Các hình minh họa lấy từ một lượt chạy với mô hình DeepSeek V4 Flash qua API, câu hỏi “Liệt kê mã các đoàn tàu chạy theo hướng đông.” trên cơ sở dữ liệu Đoàn tàu (Hình 5.4). Ở lần thử đầu, mô hình lọc direction = 'đông' và nhận về 0 dòng. Nhật ký thực thi (Hình 5.5) cho thấy thông điệp gửi lại mô hình: gợi ý giá trị báo cột trains.direction không có 'đông' mà chỉ lưu 'east', 'west', và chẩn đoán cho biết riêng điều kiện đó đã không khớp dòng nào. Ở lần thử thứ hai, mô hình đổi thành direction = 'east' và trả về 10 đoàn tàu. Đây đúng là loại lỗi có dấu hiệu mà PHTT sửa được (mục 4.4.1).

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

Bộ định tuyến xếp đúng cả 30 câu vào nhóm truy vấn dữ liệu, nhưng viết lại 21 câu dù câu gốc đã đầy đủ. Phần lớn chỉ đổi cách diễn đạt. Ba câu đổi kết quả: hai câu từ sai thành đúng và một câu từ đúng thành sai. Ở câu sai, “khách hàng thanh toán bằng euro” bị viết lại thành “khách hàng có Segment là 'Euro'”, trong khi tiền tệ nằm ở cột Currency. Đây là lý do ứng dụng hiện dòng “Đã hiểu là…” để người dùng kiểm tra.

**Phần 2: hội thoại nhiều lượt.** Nhóm soạn 4 đoạn hội thoại trên 4 cơ sở dữ liệu của tập kiểm tra, tổng cộng 20 tin nhắn có nhãn đúng: 9 tin nhắn trò chuyện (chào hỏi, cảm ơn, hỏi lược đồ, nhờ giải thích câu SQL hoặc kết quả vừa có) và 11 câu hỏi dữ liệu, trong đó 4 câu hỏi tiếp như “Còn quận Fresno thì sao?” hay “Trong số đó có bao nhiêu người là nữ?”. Bộ định tuyến phân loại đúng 20/20 tin nhắn. Cả 4 câu hỏi tiếp được viết lại thành câu độc lập đúng ý, chẳng hạn “Trong số 234 siêu anh hùng có mắt màu xanh dương, có bao nhiêu người là nữ?”. Mỗi tin nhắn mất trung vị 3,5 giây.

Điểm yếu quan sát được nằm ở bước viết câu trả lời. Với câu “Quận nào có nhiều tài khoản nhất?”, câu SQL trả về mã quận nhưng câu trả lời không nêu mã đó. Ở một câu của phần 1, bước này không trả về nội dung nên ứng dụng chỉ hiện bảng kết quả. Vì vậy bảng kết quả và câu SQL luôn được giữ trong câu trả lời để người dùng đối chiếu.

## 5.5. GIỚI HẠN CỦA ỨNG DỤNG

- Mô hình chạy trên máy chỉ có 0,8–3 tỉ tham số, nhỏ hơn các mô hình đã đánh giá ở Chương 4. Muốn có chất lượng như mục 5.4 phải kết nối endpoint phục vụ mô hình SFT trên GPU.
- Ứng dụng chỉ làm việc với tệp SQLite có sẵn, chưa cho tải cơ sở dữ liệu khác hay kết nối PostgreSQL, MySQL.
- Bộ định tuyến hay viết lại cả câu hỏi đã đầy đủ và đôi khi làm đổi nghĩa (mục 5.4). Dòng “Đã hiểu là…”, nút truy vấn lại và hai lệnh /sql, /chat giúp người dùng phát hiện và sửa. Đánh giá ở mục 5.4 còn nhỏ (30 câu và 20 tin nhắn do nhóm soạn).
- Câu SQL chạy được không có nghĩa là đúng. Ứng dụng không có SQL chuẩn khi dùng thật, nên lỗi im lặng (mục 4.4) vẫn có thể lọt qua, nên người dùng cần đối chiếu câu SQL và kết quả.

---

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. KẾT QUẢ ĐẠT ĐƯỢC

Đề tài xây dựng một quy trình thực nghiệm tái lập được cho Text-to-SQL tiếng Việt trên ViBIRD, trong đó mọi quyết định thiết kế được đưa ra trên tập kiểm định và tập kiểm tra chỉ dùng để báo cáo. Trên quy trình đó, nhóm đánh giá hai hướng cải thiện độc lập cho mô hình mở cỡ nhỏ: phản hồi thực thi lúc suy luận và tinh chỉnh có giám sát bằng LoRA, trên cùng hai mô hình và cùng một thiết lập đo. Bốn câu hỏi nghiên cứu được trả lời như sau.

- **RQ1 (năng lực zero-shot, khoảng cách ngôn ngữ và hai loại lỗi).** Trên tập kiểm định, EX của 12 mô hình mở trải từ 22,87% đến 58,80%. Qwen2.5-Coder-7B và Gemma 4 E4B dẫn đầu, còn mô hình mới hơn chưa chắc tốt hơn. Trên tập kiểm tra, zero-shot đạt 46,28% (Qwen) và 54,24% (Gemma), và thứ hạng giữa hai mô hình đảo chiều so với tập kiểm định, vì tập kiểm định chỉ có 7 cơ sở dữ liệu. Câu hỏi tiếng Việt thấp hơn câu hỏi tiếng Anh gốc 6,45 điểm ở Qwen và 2,61 điểm ở Gemma (p ≤ 0,013), chủ yếu do khó nối câu hỏi tiếng Việt với tên cột và giá trị tiếng Anh. Khoảng 26% câu của tập kiểm tra là lỗi im lặng, tức câu SQL chạy ra dữ liệu sai mà không có dấu hiệu nào.
- **RQ2 (phản hồi thực thi sửa được gì).** PHTT tăng EX từ 46,28% lên 52,28% ở Qwen và từ 54,24% lên 61,54% ở Gemma (p < 10<sup>−27</sup>), không làm sai câu nào, với 1,27–1,36 lần gọi mỗi câu. Báo lỗi hoặc báo kết quả rỗng đóng góp nhiều nhất (+2,42 và +3,65 điểm), kiểm tra kết quả đáng ngờ đứng thứ hai (+1,56 và +2,41 điểm), gợi ý giá trị thêm khoảng 1,2–1,4 điểm, còn gợi ý lược đồ và chẩn đoán nguyên nhân không thay đổi EX có ý nghĩa. Câu không sửa được có hai nguồn: lỗi im lặng không kích hoạt vòng sửa, và trong nhóm được kích hoạt mô hình chỉ sửa đúng 22,0% (Qwen) và 36,5% (Gemma). Mức tăng đến từ thông tin thực thi chứ không từ việc gọi thêm. Tự xem lại tốn gấp đôi lượt gọi mà làm giảm EX ở Qwen và chỉ tăng 1,56 điểm ở Gemma. Few-shot cũng không giúp Qwen và làm Gemma giảm 2,81 điểm.
- **RQ3 (SFT thay đổi gì).** Tinh chỉnh LoRA trên 8.162 mẫu tăng EX lên 53,46% ở Qwen (+7,18 điểm) và 57,56% ở Gemma (+3,32 điểm). SFT giảm mạnh lỗi thực thi (câu SQL lỗi ở lần đầu từ 181 xuống 87 ở Qwen) và gần như loại bỏ chuỗi tiếng Việt trong SQL, nhưng không chọn lọc. Mô hình đúng thêm 219 và 126 câu, đồng thời làm sai 109 và 75 câu vốn đúng. SFT có sửa được một phần lỗi im lặng (112 câu ở Qwen, 68 câu ở Gemma) nhưng cũng tạo ra lỗi im lặng mới với số lượng tương đương, nên tỷ lệ lỗi im lặng gần như không đổi (26,47% → 26,34% và 25,75% → 25,03%).
- **RQ4 (kết hợp hai hướng).** PHTT vẫn tăng thêm 4,56 điểm trên Qwen-SFT và 6,32 điểm trên Gemma-SFT mà không làm sai câu nào, đạt 58,02% và 63,89%, cao nhất ở cả hai mô hình. Trên mô hình SFT, PHTT còn tốn ít token hơn trên mô hình gốc vì ít câu cần sửa hơn. Chi phí thêm của SFT là một lần huấn luyện 4,9–8,0 giờ trên một GPU A100.

Gộp lại, hai hướng bổ sung cho nhau theo cách khác nhau. PHTT an toàn nhưng chỉ chạm tới câu có dấu hiệu lỗi. SFT chạm tới mọi câu, sửa được cả lỗi im lặng, nhưng cũng làm hỏng một phần câu vốn đúng. Sau cả hai, khoảng một phần tư tập kiểm tra vẫn là lỗi im lặng. Đây là giới hạn chính còn lại, vì chưa có cách phát hiện câu SQL chạy được nhưng sai nghĩa khi không có đáp án.

Ngoài ra, nhóm xây dựng ứng dụng web cục bộ ViSQL dùng lại đúng prompt, vòng lặp phản hồi và hàm thực thi chỉ đọc của hệ thống thực nghiệm, để minh họa quá trình tự sửa SQL với câu hỏi tiếng Việt. Khi kết nối với Gemma-SFT, ViSQL cho cùng EX với hệ thống thực nghiệm trên 30 câu của tập kiểm tra, trả lời trong khoảng 6 giây mỗi câu, và phân loại đúng 20/20 tin nhắn của các đoạn hội thoại thử (mục 5.4).

## 2. ƯU ĐIỂM VÀ HẠN CHẾ

**Ưu điểm.**

- **Đánh giá tái lập và công bằng.** Mọi lựa chọn (mô hình, cấu hình phản hồi, checkpoint, hệ số α) được làm trên tập kiểm định. Tập kiểm tra chỉ chạy một lần cho mỗi cấu hình cuối, không lọc câu nào. Mọi lần gọi mô hình và chạy SQL đều được lưu, nên mọi bảng ở Chương 4 tính lại được từ nhật ký. Mỗi so sánh có khoảng tin cậy 95% và kiểm định McNemar.
- **PHTT an toàn và rẻ.** PHTT không cần huấn luyện, không gọi thêm mô hình để tạo phản hồi và không làm sai câu nào vốn đúng trên tập kiểm tra, với 1,27–1,36 lần gọi mỗi câu. PHTT dùng được cho cả mô hình gốc lẫn mô hình SFT.
- **Kết quả tốt với mô hình nhỏ.** SFT kết hợp PHTT đạt 58,02% (Qwen) và 63,89% (Gemma), cao nhất ở cả hai mô hình, với mô hình mở dưới 10 tỉ tham số chạy trên một GPU.
- **Giải thích được vì sao mỗi hướng có ích.** Phân tích theo loại lỗi cho thấy PHTT sửa lỗi lộ ra khi chạy, SFT sửa cả lỗi im lặng nhưng cũng làm sai câu đúng, nên hai hướng bổ sung cho nhau.
- **Có ứng dụng minh họa.** ViSQL dùng lại đúng prompt, vòng lặp phản hồi và hàm thực thi chỉ đọc của hệ thống thực nghiệm.

**Hạn chế.**

- **Phản hồi thực thi không thấy lỗi ngữ nghĩa.** Khoảng 25–26% câu của tập kiểm tra là lỗi im lặng, ở cả mô hình gốc lẫn mô hình SFT, nên không kích hoạt vòng sửa.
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

Các tài liệu dưới đây được sắp xếp theo thứ tự bảng chữ cái theo họ tác giả đầu tiên và đã được đối chiếu thông tin xuất bản với bản gốc.

[1] Chen, X., Lin, M., Schärli, N., & Zhou, D. (2024). Teaching large language models to self-debug. *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*, 8746–8825. arXiv:2304.05128.

[2] Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). QLoRA: Efficient finetuning of quantized LLMs. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 10088–10115.

[3] Dinh, M. H., & Tran, T. K. (2026). ViR²: Beam-guided semantic and syntactic example selection for prompting Vietnamese Text-to-SQL. *Vietnam Journal of Science, Technology and Engineering* (Online First). DOI: 10.31276/VJSTE.2025.0089. (Kèm bộ dữ liệu ViBIRD công bố tại https://huggingface.co/datasets/hoadm/vibird).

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
