# Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi

# Mở đầu

## 1. Lý do chọn đề tài

Hệ quản trị cơ sở dữ liệu quan hệ là nơi lưu trữ dữ liệu vận hành của phần lớn tổ chức, từ trường học, bệnh viện đến doanh nghiệp tài chính và thương mại. Tuy nhiên, phần đông người dùng cuối không thành thạo ngôn ngữ truy vấn có cấu trúc (SQL) để trực tiếp khai thác dữ liệu. Bài toán chuyển đổi ngôn ngữ tự nhiên sang SQL (Text-to-SQL) giải quyết nhu cầu này bằng cách tự động dịch câu hỏi của người dùng thành câu lệnh SQL chạy được trên cơ sở dữ liệu mục tiêu.

Sự phát triển của các mô hình ngôn ngữ lớn (LLM) đã nâng đáng kể độ chính xác của Text-to-SQL tiếng Anh trên các chuẩn đánh giá thực tế như BIRD (Li et al., 2023). Dù vậy, khi áp dụng cho người dùng Việt Nam, bài toán phát sinh hai rào cản rõ rệt:

1. **Độ chênh ngôn ngữ chéo (cross-lingual gap).** Trong thực tế triển khai, câu hỏi của người dùng và các ghi chú nghiệp vụ là tiếng Việt, còn tên bảng, tên cột và giá trị lưu trong cơ sở dữ liệu thường giữ nguyên tiếng Anh hoặc mã viết tắt chuyên ngành. Mô hình phải vừa hiểu chính xác ý định bằng tiếng Việt, vừa ánh xạ đúng tới tên định danh và định dạng giá trị tiếng Anh trong lược đồ (schema). Thực nghiệm đối chứng trong báo cáo này đo được khoảng cách từ 2,93 đến 5,74 điểm độ chính xác thực thi (EX) giữa câu hỏi tiếng Việt và câu hỏi tiếng Anh gốc trên cùng cơ sở dữ liệu ViBIRD dev.
2. **Giới hạn phần cứng của mô hình mở cỡ nhỏ.** Các mô hình thương mại cỡ rất lớn đòi hỏi gửi lược đồ và câu hỏi nghiệp vụ qua API bên ngoài, gây lo ngại về bảo mật dữ liệu nội bộ và chi phí vận hành. Ngược lại, các mô hình mở trọng số từ 10 tỉ tham số trở xuống có thể chạy trên một GPU 24 GB nội bộ, nhưng ở chế độ zero-shot chúng thường mắc lỗi gọi nhầm tên bảng, tên cột, hoặc lọc theo chuỗi giá trị không khớp định dạng lưu trong cơ sở dữ liệu.

Text-to-SQL có một đặc tính thuận lợi mà ít bài toán sinh văn bản nào có: câu SQL sinh ra có thể chạy thử ngay trên cơ sở dữ liệu thật trong vài mili giây đến vài giây mà không cần nhãn đáp án. Thông báo lỗi của SQLite, trạng thái kết quả rỗng và các giá trị thật trong cột là nguồn **phản hồi thực thi** miễn phí. Kết hợp tín hiệu này ở bước suy luận với tinh chỉnh có giám sát (SFT) hiệu quả tham số trên dữ liệu tiếng Việt đã sàng lọc là hướng tiếp cận thiết thực để thu hẹp khoảng cách chất lượng của mô hình mở cỡ nhỏ.

## 2. Mục tiêu và câu hỏi nghiên cứu

Mục tiêu của đề tài là thiết kế, cài đặt và đánh giá có hệ thống hai hướng cải thiện LLM mở cỡ nhỏ (tối đa khoảng 10 tỉ tham số) cho bài toán Text-to-SQL tiếng Việt trên bộ dữ liệu ViBIRD: (1) vòng lặp phản hồi thực thi lúc suy luận có kèm gợi ý giá trị và gợi ý schema, và (2) tinh chỉnh có giám sát bằng QLoRA trên gói dữ liệu tiếng Việt đã sàng lọc.

Báo cáo tập trung trả lời bốn câu hỏi nghiên cứu:

- **RQ1 (Năng lực zero-shot và khoảng cách ngôn ngữ):** Các mô hình ngôn ngữ mở cỡ nhỏ (≤10B) đạt độ chính xác thực thi (EX) tới đâu ở chế độ zero-shot trên Text-to-SQL tiếng Việt (ViBIRD), và khoảng cách giữa câu hỏi tiếng Việt với câu hỏi tiếng Anh gốc lớn cỡ nào?
- **RQ2 (Hiệu quả và cơ chế của phản hồi thực thi lúc suy luận):** Phản hồi thực thi lúc suy luận cải thiện EX bao nhiêu trên ViBIRD dev? Thành phần nào (chọn lọc câu cần sửa, tín hiệu sai, thông báo lỗi SQLite, gợi ý giá trị, gợi ý schema) thực sự đóng góp, và phản hồi thực thi có vượt trội hơn đối chứng tự xem lại (self-review) cũng như baseline few-shot hay không?
- **RQ3 (Hiệu quả của tinh chỉnh có giám sát QLoRA):** Tinh chỉnh QLoRA trực tiếp từ câu hỏi và kiến thức ngoài tiếng Việt sang SQL chuẩn trên tập `fit` đã sàng lọc (8.162 mẫu, kèm toàn bộ mô tả cột) cải thiện EX và khả năng thực thi của Qwen2.5-Coder-7B bao nhiêu so với chính mô hình gốc trong cùng điều kiện đo?
- **RQ4 (Khả năng cộng dồn giữa SFT và phản hồi thực thi):** Khi áp dụng cùng vòng lặp phản hồi thực thi và thang đối chứng L0–L4 lên mô hình đã tinh chỉnh SFT, mức tăng EX có cộng dồn được hay không, và đánh đổi chi phí token ra sao?

## 3. Đối tượng và phạm vi nghiên cứu

- **Đối tượng:** 12 mô hình ngôn ngữ lớn mã nguồn mở có kích thước tối đa khoảng 10 tỉ tham số, phát hành giai đoạn 2024–2026 từ 9 đơn vị nghiên cứu (Alibaba, Google, ByteDance, IBM, NVIDIA, Mistral AI, LG AI Research, Microsoft, AI2). Hai mô hình được chọn đánh giá đầy đủ trên tập báo cáo là `Qwen2.5-Coder-7B-Instruct` và `Gemma 4 E4B-it`; mô hình chính `Qwen2.5-Coder-7B-Instruct` được tinh chỉnh QLoRA.
- **Dữ liệu:** Bộ dữ liệu Text-to-SQL tiếng Việt **ViBIRD** (`hoadm/vibird`) ghép với cơ sở dữ liệu SQLite và file mô tả cột gốc của BIRD (9.428 câu train trên 69 cơ sở dữ liệu, 1.534 câu dev trên 11 cơ sở dữ liệu). Tập train được chia tách theo nguyên cơ sở dữ liệu thành `tune` (551 câu, 7 cơ sở dữ liệu) để phát triển phương pháp và chọn checkpoint, và `fit` (8.270 câu, 62 cơ sở dữ liệu; sàng lọc còn 8.162 mẫu SFT) để huấn luyện và lấy ví dụ few-shot. Tập dev được giữ nguyên không lọc và chỉ dùng để báo cáo.
- **Phần cứng:** Các thí nghiệm suy luận trên mô hình gốc chạy trên 1 GPU NVIDIA L4 24 GB (Google Colab, vLLM bf16). Thí nghiệm huấn luyện QLoRA chạy trên 1 GPU NVIDIA A100 80 GB (Modal, NF4/bf16); thí nghiệm đối chứng trước/sau SFT và thang L0–L4 trên mô hình SFT chạy trên GPU NVIDIA T4 (Kaggle, Transformers + PEFT NF4/fp16).
- **Ngoài phạm vi:** Đề tài không đánh giá các mô hình thương mại đóng trọng số (như GPT-4 hay Claude), không huấn luyện tăng cường (RL) hay tinh chỉnh trên quỹ đạo sửa lỗi đa vòng, không mở rộng sang các hệ quản trị khác ngoài SQLite (PostgreSQL, MySQL) và không xét bài toán hội thoại truy vấn nhiều lượt.

## 4. Phương pháp nghiên cứu

- **Thiết kế thực nghiệm tách biệt phát triển và báo cáo:** Toàn bộ việc chọn mô hình, tinh chỉnh cấu hình phản hồi thực thi (ablation vòng 1 và vòng 2), chọn cấu hình few-shot và chọn checkpoint SFT được thực hiện trên tập `tune` tách theo cơ sở dữ liệu. Tập báo cáo ViBIRD dev không bị lọc và chỉ chạy sau khi chốt cấu hình.
- **Đánh giá định lượng có kiểm định thống kê:** Sử dụng độ đo EX thống nhất theo định nghĩa chính thức của BIRD (so sánh tập dòng kết quả, giữ nguyên mẫu số toàn bộ tập). Mỗi tỷ lệ EX đi kèm khoảng tin cậy Wilson 95%; mọi so sánh giữa hai cấu hình trên cùng tập câu hỏi sử dụng kiểm định McNemar chính xác hai phía.
- **Phân tách nhân quả bằng thang đối chứng và thí nghiệm loại bỏ thành phần:** Tách riêng đóng góp của việc gọi lại mô hình (L1), chọn lọc câu thất bại bằng thực thi (L2), tín hiệu sai nhị phân (L3) và nội dung chi tiết gồm thông báo lỗi, gợi ý giá trị và gợi ý schema (L4).
- **Kiểm tra chất lượng dữ liệu và lỗi thực thi tự động:** Thực hiện phân tích khám phá dữ liệu (EDA) tự động trên schema, SQL chuẩn, tính tất định khi đổi thứ tự quét và lỗi hình thức bản dịch; phân tích lỗi thực thi theo từng loại thông báo SQLite, theo trạng thái lần thử đầu, theo độ khó và theo độ dài prompt.

## 5. Các đóng góp chính

1. **Thiết kế và đánh giá phương pháp phản hồi thực thi có gợi ý giá trị và gợi ý schema:** Vòng lặp sửa lỗi hoàn toàn tất định, chỉ đọc và không dùng SQL chuẩn giúp tăng EX có ý nghĩa thống kê ($p < 0{,}001$) trên ViBIRD dev cho cả hai mô hình gốc (+3,97 điểm ở Qwen2.5-Coder-7B, +5,21 điểm ở Gemma 4 E4B) và mô hình đã tinh chỉnh SFT (+3,52 điểm ở Qwen2.5-Coder-7B SFT), đưa tỷ lệ SQL chạy được lên 98,6–99,2% với chi phí tăng thêm chỉ 0,21–0,30 lần gọi mỗi câu.
2. **Thang đối chứng thông tin L0–L4 và đối chứng few-shot:** Chứng minh thực nghiệm trên ViBIRD dev rằng tự xem lại không có thông tin thực thi (L1) tốn gấp đôi token và làm giảm EX ở Qwen2.5-Coder-7B (cả gốc lẫn SFT), few-shot không kèm schema làm giảm EX 2,8 điểm ở cả hai mô hình gốc, còn phản hồi đầy đủ L4 vượt trội có ý nghĩa so với mọi nấc L0–L3.
3. **Quy trình sàng lọc dữ liệu và tinh chỉnh QLoRA tiếng Việt cho ViBIRD:** Xây dựng gói SFT 8.162 mẫu đã xác minh tính thực thi và độ phủ mô tả cột, đạt mức tăng +5,48 điểm EX trên ViBIRD dev so với mô hình gốc cùng điều kiện đo ($47{,}13\% \rightarrow 52{,}61\%$, $p = 1{,}54 \times 10^{-6}$), và khi kết hợp phản hồi thực thi L4 đạt **56,13%** EX (tăng tổng cộng +9,00 điểm so với mốc gốc đối chứng, 54 câu sửa đúng và 0 câu sửa hỏng).
4. **Đánh giá hệ thống 12 mô hình mở ≤10B, phân tích chất lượng dữ liệu ViBIRD và xây dựng ứng dụng minh họa ViSQL:** Cung cấp bảng đối chiếu 12 mô hình phát hành 2024–2026 trên ViBIRD `tune`, phân tích tự động các vấn đề chất lượng dữ liệu (cột khó hiểu, SQL chuẩn lỗi/không tất định, khoảng cách Việt–Anh) và ứng dụng web minh họa chạy cục bộ tái sử dụng trực tiếp hệ thống phản hồi thực thi an toàn.

## 6. Bố cục báo cáo

Báo cáo gồm năm chương chính, phần kết luận, tài liệu tham khảo và bốn phụ lục:

- **Chương 1 (Tổng quan):** Trình bày bài toán Text-to-SQL, bộ dữ liệu BIRD và ViBIRD, các hướng nghiên cứu dùng LLM, các công trình sử dụng phản hồi thực thi và khoảng trống nghiên cứu với tiếng Việt.
- **Chương 2 (Cơ sở lý thuyết):** Tóm tắt kiến thức nền về mô hình ngôn ngữ lớn, giải mã, kỹ thuật prompt, tinh chỉnh hiệu quả tham số (LoRA và QLoRA), độ đo EX và hai công cụ thống kê (Wilson, McNemar).
- **Chương 3 (Phương pháp):** Mô tả kiến trúc hệ thống, cơ chế thực thi SQL an toàn, baseline zero-shot, thiết kế vòng lặp phản hồi thực thi với gợi ý giá trị và gợi ý schema, các phương pháp đối chứng (thang thông tin L0–L4, few-shot) và quy trình tinh chỉnh QLoRA.
- **Chương 4 (Thực nghiệm và đánh giá):** Trình bày chi tiết dữ liệu ViBIRD, EDA chất lượng dữ liệu, chọn 12 mô hình trên `tune`, các thí nghiệm loại bỏ thành phần, kết quả chính trên ViBIRD dev cho cả mô hình gốc lẫn mô hình SFT kết hợp L0–L4, phân tích sâu (độ khó, lỗi thực thi, khoảng cách Việt–Anh, chi phí) và so sánh với các công trình đã công bố.
- **Chương 5 (Ứng dụng minh họa):** Giới thiệu kiến trúc, giao diện, quy trình kiểm thử và giới hạn của ứng dụng web cục bộ ViSQL trên dữ liệu ViBIRD.
- **Kết luận và hướng phát triển:** Tổng kết câu trả lời cho bốn câu hỏi nghiên cứu RQ1–RQ4, nêu các hạn chế thực nghiệm và định hướng mở rộng.

---

# Chương 1. Tổng quan

## 1.1. Bài toán Text-to-SQL

Text-to-SQL là bài toán chuyển đổi một câu hỏi bằng ngôn ngữ tự nhiên $q$, đặt trong ngữ cảnh lược đồ cơ sở dữ liệu (schema) $S$ (và tùy chọn một đoạn kiến thức ngoài $e$ mô tả quy ước nghiệp vụ), thành một câu truy vấn SQL $\hat{y}$ sao cho khi thực thi trên cơ sở dữ liệu $D$, câu $\hat{y}$ trả về đúng câu trả lời cho $q$.

Khó khăn cốt lõi của bài toán nằm ở ba tầng ánh xạ:

1. **Liên kết lược đồ (schema linking):** xác định đúng bảng và cột tương ứng với các thực thể và thuộc tính được nhắc tới trong câu hỏi, đặc biệt khi tên cột là từ viết tắt chuyên ngành hoặc khác ngôn ngữ với câu hỏi.
2. **Suy luận cấu trúc truy vấn:** quyết định đường nối bảng (JOIN) theo khóa ngoại, điều kiện lọc (`WHERE`), phép gộp nhóm (`GROUP BY`, `HAVING`), truy vấn lồng (subquery) và biểu thức điều kiện (`CASE`).
3. **Khớp giá trị lưu trữ (value grounding):** chuyển đúng các ràng buộc trong câu hỏi sang định dạng chuỗi hoặc mã số thực sự tồn tại trong cơ sở dữ liệu (ví dụ "trường học trực tuyến" tương ứng `Virtual = 'F'` hoặc "nữ" tương ứng `'F'`).

Bảng 1.1 minh họa một mẫu thực tế từ tập ViBIRD dev cho thấy sự kết hợp của cả ba tầng ánh xạ trên cùng một câu hỏi tiếng Việt.

**Bảng 1.1.** Ví dụ một mẫu bài toán Text-to-SQL tiếng Việt trong tập ViBIRD dev (`bird-dev-00006`, cơ sở dữ liệu `california_schools`).

| Thành phần | Nội dung |
|---|---|
| Câu hỏi tiếng Việt ($q$) | *Có bao nhiêu trường có điểm trung bình môn Toán lớn hơn 400 trong kỳ SAT và chỉ là trường học trực tuyến?* |
| Kiến thức ngoài ($e$) | *Chỉ là trường học trực tuyến ám chỉ `Virtual = 'F'`* |
| Lược đồ rút gọn ($S$) | `satscores(cds, AvgScrMath, ...)`, `schools(CDSCode, School, Virtual, ...)` |
| SQL chuẩn ($y$) | `SELECT COUNT(DISTINCT T2.School) FROM satscores AS T1 INNER JOIN schools AS T2 ON T1.cds = T2.CDSCode WHERE T2.Virtual = 'F' AND T1.AvgScrMath > 400` |

## 1.2. Các bộ dữ liệu Text-to-SQL

Lịch sử phát triển của bài toán Text-to-SQL gắn chặt với quá trình chuyển dịch từ cơ sở dữ liệu đơn bảng, dữ liệu sạch sang cơ sở dữ liệu lớn, nhiều bảng và có dữ liệu thực tế phức tạp.

**Spider** (Yu et al., 2018) là chuẩn đánh giá đa lĩnh vực, chia tách theo cơ sở dữ liệu (cross-domain, cross-database) đầu tiên có quy mô lớn, gồm 10.181 câu hỏi trên 200 cơ sở dữ liệu thuộc 138 lĩnh vực. Điểm mạnh của Spider là buộc mô hình tổng quát hóa sang lược đồ chưa từng thấy khi kiểm thử. Tuy nhiên, phần lớn cơ sở dữ liệu của Spider có quy mô nhỏ, tên cột rõ nghĩa và nội dung dữ liệu tương đối sạch, chưa phản ánh đầy đủ độ nhiễu của cơ sở dữ liệu vận hành thực tế.

**BIRD** (*Big Bench for Large-Scale Database Grounded Text-to-SQL*, Li et al., 2023) được công bố tại NeurIPS 2023 nhằm khắc phục khoảng cách giữa chuẩn học thuật và ứng dụng thực tế. BIRD gồm 12.751 cặp câu hỏi–SQL trên 95 cơ sở dữ liệu lớn (tổng dung lượng khoảng 33,4 GB) trải rộng 37 lĩnh vực như y tế, tài chính, thể thao và giáo dục. Khác với Spider, cơ sở dữ liệu của BIRD chứa nhiều giá trị không chuẩn hóa, tên cột có khoảng trắng hoặc ký tự đặc biệt, mã viết tắt khó hiểu (kèm file CSV mô tả cột), và nhiều bảng có hàng trăm nghìn dòng. Nhiều câu hỏi đòi hỏi **kiến thức ngoài** (*evidence*) về công thức tính hoặc quy ước mã hóa nghiệp vụ. BIRD chia tập phát triển (dev, 1.534 câu trên 11 cơ sở dữ liệu) theo ba mức độ khó: dễ (`simple`), trung bình (`moderate`) và khó (`challenging`), trong khi tập kiểm thử (test) được giữ kín để chấm bảng xếp hạng.

**Các bộ dữ liệu tiếng Việt.** Công trình tiên phong cho Text-to-SQL tiếng Việt là **ViText2SQL** (Nguyen et al., 2020), dịch thủ công toàn bộ câu hỏi và tên bảng/cột của Spider sang tiếng Việt ở mức độ từ và âm tiết (gồm 9.691 cặp câu hỏi–SQL). Do dịch cả tên bảng và tên cột sang tiếng Việt, ViText2SQL phù hợp với kịch bản cơ sở dữ liệu thuần Việt nhưng không đánh giá được bài toán phổ biến trong doanh nghiệp Việt Nam hiện nay, nơi hệ thống lưu trữ dùng tên bảng, tên cột và mã giá trị tiếng Anh còn người dùng hỏi bằng tiếng Việt.

Gần đây, **ViBIRD** (`hoadm/vibird`) được công bố trên Hugging Face như bản chuyển ngữ tiếng Việt của bộ BIRD (gắn với hướng nghiên cứu Text-to-SQL tiếng Việt của Dinh & Tran, 2026). ViBIRD giữ nguyên toàn bộ cơ sở dữ liệu SQLite, tên bảng, tên cột, giá trị và file mô tả cột gốc của BIRD bằng tiếng Anh, trong khi dịch câu hỏi và kiến thức ngoài sang tiếng Việt (tập train kết hợp ba nguồn dịch gồm người dịch, GPT và mô hình mở; toàn bộ tập dev được dịch bằng mô hình mở). Bảng 1.2 so sánh các bộ dữ liệu tiêu biểu này.

**Bảng 1.2.** So sánh các bộ dữ liệu Text-to-SQL liên quan.

| Bộ dữ liệu | Ngôn ngữ câu hỏi | Ngôn ngữ schema & giá trị | Quy mô (Train / Dev) | Số DB | Kiến thức ngoài | Nhãn độ khó |
|---|---|---|---|---:|---|---|
| Spider (Yu et al., 2018) | Tiếng Anh | Tiếng Anh | 8.659 / 1.034 (+ 2.147 test) | 200 | Không | Có (4 mức) |
| ViText2SQL (Nguyen et al., 2020) | Tiếng Việt | Tiếng Việt (đã dịch) | 6.831 / 954 (+ 1.906 test) | 200 | Không | Có (từ Spider) |
| BIRD (Li et al., 2023) | Tiếng Anh | Tiếng Anh | 9.428 / 1.534 (test ẩn) | 95 | Có | Có (3 mức ở dev) |
| **ViBIRD** (`hoadm/vibird`, dùng trong đề tài) | **Tiếng Việt** | **Tiếng Anh (gốc BIRD)** | **9.428 / 1.534** | **80** *(công bố)* | **Có** | **Có (3 mức ở dev)** |

*Ghi chú: 80 cơ sở dữ liệu công bố của BIRD/ViBIRD gồm 69 cơ sở dữ liệu ở tập train và 11 ở tập dev (15 cơ sở dữ liệu còn lại thuộc tập test ẩn).*

## 1.3. Mô hình ngôn ngữ lớn cho Text-to-SQL

Các phương pháp dựa trên LLM cho Text-to-SQL chia thành hai hướng lớn: **kỹ thuật prompt trên mô hình đóng hoặc mở có sẵn** và **tinh chỉnh mô hình nguồn mở**.

Ở hướng kỹ thuật prompt, các hệ thống đầu tiên khai thác khả năng học theo ngữ cảnh (in-context learning) và phân rã bài toán của GPT-4. **DIN-SQL** (Pourreza & Rafiei, 2023) chia bài toán thành bốn bước tuần tự: liên kết lược đồ, phân loại độ khó và phân rã câu hỏi, sinh SQL, và tự kiểm tra sửa lỗi dựa trên luật nhắc, đạt 50,72% EX trên BIRD dev với GPT-4. **DAIL-SQL** (Gao et al., 2024) khảo sát có hệ thống cách biểu diễn câu hỏi, cách chọn ví dụ few-shot theo độ tương đồng câu hỏi kết hợp khung xương SQL và cách sắp xếp ví dụ trong prompt, đạt 54,76% EX trên BIRD dev với GPT-4. Điểm chung của các hệ thống prompt đa bước này là phụ thuộc mạnh vào mô hình thương mại cỡ lớn và tiêu tốn nhiều token ngữ cảnh.

Ở hướng tinh chỉnh mô hình mã nguồn mở, **CodeS** (Li et al., 2024) xây dựng họ mô hình chuyên biệt từ 1B đến 15B tham số thông qua tiền huấn luyện tăng cường trên kho dữ liệu SQL và tinh chỉnh có giám sát kết hợp lọc lược đồ và tăng cường dữ liệu, đạt 57,00% EX trên BIRD dev với bản 7B SFT (câu hỏi tiếng Anh). Các họ mô hình mã nguồn mở đa dụng về lập trình gần đây như **Qwen2.5-Coder** (Hui et al., 2024) và mô hình đa năng thế hệ mới như **Gemma 4** (Gemma Team, 2026) cho phép đạt năng lực sinh SQL tốt ngay từ cấu hình nhỏ gọn 4,5B–8B tham số hiệu dụng mà không cần tiền huấn luyện lại từ đầu, đồng thời hỗ trợ tinh chỉnh hiệu quả tham số bằng LoRA (Hu et al., 2022) hoặc QLoRA (Dettmers et al., 2023) trên một GPU đơn lẻ.

## 1.4. Phản hồi thực thi trong các nghiên cứu trước

Vì câu SQL có ngữ nghĩa hình thức và chạy được trực tiếp trên hệ quản trị cơ sở dữ liệu, nhiều công trình đã khai thác kết quả thực thi ở cả hai giai đoạn: **lúc suy luận** và **lúc huấn luyện**.

**Khai thác lúc suy luận** gồm ba cơ chế tiêu biểu:

1. **Giải mã có hướng dẫn bằng thực thi (Execution-Guided Decoding):** Wang et al. (2018) chạy thử từng phần câu SQL trong quá trình tìm kiếm theo chùm (beam search) và loại bỏ sớm các nhánh gây lỗi thực thi hoặc trả về kết quả rỗng. Cơ chế này đòi hỏi can thiệp sâu vào vòng giải mã token của mô hình.
2. **Chọn lọc theo sự đồng thuận kết quả thực thi (MBR-Exec):** Shi et al. (2022) sinh nhiều ứng viên SQL bằng lấy mẫu có nhiệt độ, thực thi tất cả trên cơ sở dữ liệu rồi chọn câu có tập kết quả trùng khớp với nhiều ứng viên khác nhất (rủi ro Bayes tối thiểu). Cách này hiệu quả nhưng nhân chi phí suy luận lên theo số mẫu sinh (thường 8–32 lần gọi).
3. **Tự sửa lỗi dựa trên phản hồi thực thi (Self-Debugging):** Chen et al. (2024) cho mô hình sinh một câu lệnh, thực thi và gửi lại thông báo lỗi hoặc kết quả chạy kèm lời giải thích vào cùng cuộc hội thoại để mô hình tự sửa qua nhiều vòng. Tuy nhiên, một câu hỏi phương pháp luận quan trọng được Huang et al. (2024) chỉ ra là các LLM hiện nay chưa thể tự sửa suy luận một cách ổn định nếu **không** có tín hiệu kiểm chứng từ bên ngoài (*intrinsic self-correction*); phần cải thiện thường chỉ bền vững khi có nguồn phản hồi đáng tin cậy từ trình biên dịch hoặc cơ sở dữ liệu.

**Khai thác lúc huấn luyện** cũng phát triển mạnh theo hai hướng:

- **Lấy mẫu có lọc và tự khởi động (Rejection sampling / STaR):** Zelikman et al. (2022) cho thấy mô hình có thể tự sinh lời giải, lọc giữ lại các mẫu cho kết quả đúng để tinh chỉnh lại chính nó.
- **Học tăng cường với phần thưởng thực thi:** Trong năm 2025, các công trình như **SQL-R1** (Ma et al., 2025) và **Arctic-Text2SQL-R1** (Yao et al., 2025) sử dụng học tăng cường (GRPO) với phần thưởng trực tiếp dựa trên khả năng thực thi và độ khớp kết quả SQL, đạt 67,1% đến 70,47% EX trên BIRD dev tiếng Anh (với mô hình 7B–32B và chế độ suy luận dài).

**Vị trí của đề tài trong bức tranh nghiên cứu.** Phương pháp phản hồi thực thi lúc suy luận trong báo cáo này thuộc nhánh Self-Debugging nhưng giải quyết hai điểm yếu thực tế trên cơ sở dữ liệu lớn kiểu BIRD: (1) không chỉ phản hồi khi SQLite báo lỗi cú pháp/tên, mà còn kích hoạt khi câu SQL chạy được nhưng trả về rỗng hoặc toàn `NULL`, đi kèm **gợi ý giá trị** truy vấn trực tiếp từ cột bị lọc; và (2) bổ sung **gợi ý schema** chỉ đích danh bảng chứa cột thiếu và danh sách cột hợp lệ của bảng đang tham chiếu. Hơn nữa, đề tài thiết kế thang đối chứng L0–L4 chặt chẽ để kiểm chứng nhận định của Huang et al. (2024) trực tiếp trên Text-to-SQL tiếng Việt, đồng thời đánh giá khả năng cộng dồn giữa phản hồi thực thi và tinh chỉnh QLoRA SFT.

## 1.5. Text-to-SQL tiếng Việt và khoảng trống nghiên cứu

So với tiếng Anh, nghiên cứu Text-to-SQL tiếng Việt sử dụng LLM hiện đại còn khá thưa thớt. Các nghiên cứu sớm như ViText2SQL (Nguyen et al., 2020) tập trung vào kiến trúc encoder–decoder trước kỷ nguyên LLM trên cơ sở dữ liệu đã dịch toàn bộ sang tiếng Việt. Gần đây, Dinh & Tran (2026) giới thiệu phương pháp chọn ví dụ few-shot hai giai đoạn **ViR²** kết hợp ngữ nghĩa (PhoBERT) và cú pháp cho prompting Text-to-SQL tiếng Việt, đặt trọng tâm vào việc cải thiện lựa chọn ví dụ đầu vào.

Từ khảo sát trên, có thể nhận diện ba khoảng trống mà đề tài hướng tới giải quyết trên bộ dữ liệu ViBIRD:

1. **Thiếu đánh giá có hệ thống trên mô hình mở cỡ nhỏ (≤10B) ở bối cảnh ngôn ngữ chéo (câu hỏi tiếng Việt – schema tiếng Anh):** Chưa có bảng đối chiếu thống nhất nhiều họ mô hình mở mới (2024–2026) trên cùng giao thức, cùng lượng hóa khoảng cách Việt–Anh trên từng câu hỏi bằng kiểm định ghép cặp.
2. **Thiếu đánh giá định lượng và phân tách nhân quả cho phản hồi thực thi trên ViBIRD:** Chưa rõ trên cơ sở dữ liệu phức tạp của ViBIRD, phản hồi thực thi giúp được bao nhiêu so với tự xem lại (L1/L2), tín hiệu sai đơn thuần (L3) và few-shot, cũng như từng thành phần (thông báo lỗi, gợi ý giá trị, gợi ý schema) đóng góp bao nhiêu.
3. **Thiếu thực nghiệm đối chứng kết hợp SFT QLoRA tiếng Việt với phản hồi thực thi:** Chưa có bằng chứng thực nghiệm trên ViBIRD cho câu hỏi liệu sau khi tinh chỉnh QLoRA để mô hình làm quen với câu hỏi tiếng Việt và mô tả cột, vòng lặp phản hồi thực thi lúc suy luận có tiếp tục mang lại mức tăng cộng dồn hay đã bão hòa.

---

# Chương 2. Cơ sở lý thuyết

Chương này trình bày ngắn gọn các khái niệm nền tảng được sử dụng xuyên suốt phần thiết kế phương pháp (Chương 3) và đánh giá thực nghiệm (Chương 4).

## 2.1. Mô hình ngôn ngữ lớn và mô hình chỉ dẫn

Các mô hình ngôn ngữ lớn hiện đại dùng cho sinh mã và SQL chủ yếu dựa trên kiến trúc **Transformer chỉ gồm bộ giải mã (decoder-only)**, dự đoán phân phối xác suất của token tiếp theo dựa trên toàn bộ ngữ cảnh trước đó:

$$P(x_1, x_2, \dots, x_T) = \prod_{t=1}^{T} P_{\theta}(x_t \mid x_{<t})$$

Một mô hình nền tảng được huấn luyện qua hai giai đoạn chính: tiền huấn luyện tự giám sát trên kho văn bản và mã nguồn quy mô lớn, sau đó **tinh chỉnh theo chỉ dẫn (instruction tuning)** và căn chỉnh để mô hình biết tuân theo yêu cầu định dạng đầu ra (như chỉ trả về khối mã SQL).

**Mẫu hội thoại (chat template).** Các mô hình chỉ dẫn nhận đầu vào dưới dạng danh sách tin nhắn gắn vai trò `system`, `user` và `assistant`, được chuyển thành chuỗi token qua chat template riêng của từng mô hình. Một số mô hình không hỗ trợ vai trò `system` (chẳng hạn `Gemma 2 9B-it`), đòi hỏi ghép nội dung hệ thống vào đầu tin nhắn `user`. Ngoài ra, token kết thúc lượt sinh (EOS, ví dụ `<|im_end|>` có mã `151645` ở Qwen2.5-Coder) đóng vai trò quyết định để dừng sinh đúng lúc khi tinh chỉnh và suy luận.

**Chế độ suy nghĩ (thinking mode).** Nhiều mô hình phát hành giai đoạn 2025–2026 (như Qwen3, Qwen3.5, Gemma 4, Granite 4.2, Nemotron Nano v2) tích hợp cơ chế sinh chuỗi lập luận nội bộ trước khi đưa ra câu trả lời cuối. Cơ chế này làm tăng mạnh số token đầu ra và thời gian suy luận, đồng thời tạo ra sự không tương đồng khi so sánh với các mô hình không có chế độ suy nghĩ như Qwen2.5-Coder. Trong đề tài, chế độ suy nghĩ được **tắt đồng bộ** ở mọi mô hình để bảo đảm so sánh công bằng ở cùng ngân sách sinh và cô lập tác dụng của phản hồi thực thi bên ngoài.

## 2.2. Giải mã tham lam và động cơ phục vụ vLLM

Tại mỗi bước sinh $t$, mô hình tạo ra phân phối xác suất $P_{\theta}(\cdot \mid x_{<t})$ trên tập từ vựng. **Giải mã tham lam (greedy decoding)** đặt nhiệt độ bằng 0 và luôn chọn token có xác suất cao nhất:

$$\hat{x}_t = \arg\max_{v \in V} P_{\theta}(v \mid x_{<t})$$

Giải mã tham lam loại bỏ nhiễu ngẫu nhiên của phép lấy mẫu, phù hợp để xây dựng mốc so sánh tái lập được và suy luận chính xác cấu hình con từ cùng một nhật ký thực thi (mục 3.4.4).

Để tăng thông lượng khi đánh giá hàng nghìn câu hỏi trên một GPU 24 GB, đề tài sử dụng **vLLM** (Kwon et al., 2023) với cơ chế **PagedAttention** quản lý bộ nhớ đệm khóa–giá trị (KV cache) theo từng trang không liên tục, kết hợp bộ nhớ đệm tiền tố (prefix caching) giúp tái sử dụng phép tính cho các câu hỏi cùng cơ sở dữ liệu. Một lưu ý kỹ thuật quan trọng là khi vLLM gom nhiều yêu cầu chạy đồng thời thành các batch động trên GPU, thứ tự phép cộng dấu phẩy động thay đổi nhẹ giữa các lần chạy nên ngay cả giải mã tham lam cũng không hoàn toàn tất định ở mức bit; thực nghiệm đo được độ lệch giữa hai lần chạy độc lập ở mức tối đa 0,3–0,4 điểm EX.

## 2.3. Kỹ thuật prompt cho Text-to-SQL

Chất lượng câu SQL sinh ra ở chế độ suy luận phụ thuộc mạnh vào cách biểu diễn ngữ cảnh trong prompt:

- **Biểu diễn lược đồ (DDL):** Truyền trực tiếp các câu lệnh `CREATE TABLE` trích từ `sqlite_master` của cơ sở dữ liệu SQLite, giữ nguyên tên bảng, tên cột, kiểu dữ liệu, khóa chính và khóa ngoại. Cách biểu diễn này sát với mã nguồn SQL mà mô hình đã thấy khi tiền huấn luyện.
- **Mô tả cột (column descriptions):** Trên BIRD/ViBIRD, nhiều cột có tên viết tắt khó đoán nghĩa (ví dụ `A2` biểu thị tên quận, `GOT` là chỉ số men gan). Đưa thêm mô tả cột lấy từ file CSV chính thức của cơ sở dữ liệu vào prompt giúp giảm lỗi liên kết lược đồ, đổi lại độ dài prompt tăng đáng kể (trung bình từ ~961 token lên ~1.919 token trên ViBIRD dev).
- **Kiến thức ngoài (external knowledge / evidence):** Chuỗi chú thích nghiệp vụ đi kèm từng câu hỏi của ViBIRD, giải thích công thức hoặc quy ước giá trị đặc thù.
- **Zero-shot và Few-shot:** Zero-shot chỉ cung cấp chỉ dẫn, lược đồ, kiến thức ngoài và câu hỏi cần trả lời; few-shot bổ sung thêm $k$ cặp câu hỏi–SQL đã có lời giải lấy từ tập `fit` (thuộc các cơ sở dữ liệu khác) trước câu hỏi mục tiêu để hướng dẫn cấu trúc truy vấn.

## 2.4. Tinh chỉnh hiệu quả tham số: LoRA và QLoRA

Tinh chỉnh toàn bộ trọng số (full fine-tuning) một mô hình 7 tỉ tham số đòi hỏi lưu đồng thời trọng số, gradient và hai trạng thái của bộ tối ưu AdamW, vượt xa dung lượng bộ nhớ của GPU cỡ trung và dễ gây quên tri thức nền. **LoRA** (*Low-Rank Adaptation*, Hu et al., 2022) đóng băng ma trận trọng số gốc $W_0 \in \mathbb{R}^{d \times k}$ và chỉ huấn luyện phần cập nhật hạng thấp biểu diễn bằng tích hai ma trận $B \in \mathbb{R}^{d \times r}$ và $A \in \mathbb{R}^{r \times k}$ với $r \ll \min(d, k)$:

$$W = W_0 + \Delta W = W_0 + \frac{\alpha}{r} B A$$

trong đó $r$ là hạng (rank) và $\alpha$ là hệ số tỉ lệ (scaling factor). Ma trận $A$ thường được khởi tạo ngẫu nhiên và $B$ khởi tạo bằng 0 để tại bước đầu $\Delta W = 0$, giữ nguyên hành vi ban đầu của mô hình gốc.

**QLoRA** (Dettmers et al., 2023) kết hợp LoRA với ba kỹ thuật tiết kiệm bộ nhớ: (1) lượng tử hóa trọng số gốc đóng băng xuống kiểu số thực chuẩn hóa 4-bit **NF4** (NormalFloat4) tối ưu cho phân phối trọng số gần chuẩn; (2) **lượng tử hóa kép (double quantization)** lượng tử hóa cả các hằng số tỉ lệ để giảm thêm bộ nhớ phụ; và (3) tính toán lan truyền xuôi/ngược ở độ chính xác `bfloat16` trên các lớp adapter LoRA gắn vào toàn bộ các phép chiếu tuyến tính của tầng tự chú ý và mạng truyền thẳng (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`).

Trong bài toán Text-to-SQL với ngữ cảnh dài (tới hơn 13.000 token khi gồm đủ lược đồ và mô tả cột), hàm mất mát chỉ nên tính trên phần lời giải SQL và token kết thúc (`assistant`-only loss masking), gán nhãn bỏ qua `-100` cho toàn bộ phần prompt đầu vào:

$$\mathcal{L}(\phi) = -\frac{1}{\sum_{i \in \mathcal{B}} |T_i|} \sum_{i \in \mathcal{B}} \sum_{t \in T_i} \log P_{\theta_0, \phi}(y_{i,t} \mid x_i, y_{i,<t})$$

với $\phi$ là tập tham số LoRA và $T_i$ là tập vị trí token thuộc phần SQL/EOS của mẫu $i$ trong một cửa sổ tích lũy gradient $\mathcal{B}$. Chuẩn hóa theo **tổng số token có nhãn trên toàn cửa sổ tích lũy** tránh làm lệch trọng số giữa câu SQL ngắn và câu SQL dài.

## 2.5. Độ đo Execution Accuracy (EX)

Một câu hỏi có thể được trả lời đúng bằng nhiều câu SQL khác nhau về mặt cú pháp (khác bí danh, thứ tự phép nối hoặc cách viết điều kiện). Do đó, so khớp chuỗi chính xác (Exact String Match) dễ chấm sai các câu SQL đúng về ngữ nghĩa.

Đề tài sử dụng **độ chính xác thực thi (Execution Accuracy — EX)** theo định nghĩa chính thức của BIRD (Li et al., 2023): một câu SQL dự đoán $\hat{y}$ được tính là đúng khi và chỉ khi cả $\hat{y}$ và SQL chuẩn $y$ đều thực thi thành công trên cơ sở dữ liệu $D$ và trả về **cùng tập hợp các dòng kết quả**:

$$\mathrm{EX}(\hat{y}, y, D) = \mathbb{I}\!\left[\mathrm{exec}(\hat{y}, D)\text{ thành công} \;\wedge\; \mathrm{set}(\mathrm{exec}(\hat{y}, D)) = \mathrm{set}(\mathrm{exec}(y, D))\right]$$

Định nghĩa này có các tính chất cần lưu ý khi diễn giải kết quả:

- **Bỏ qua thứ tự dòng và dòng trùng lặp**, nhưng **giữ nguyên thứ tự cột** trong mỗi dòng (trả về `(A, B)` thay vì `(B, A)` bị tính là sai).
- **Mẫu số cố định là toàn bộ tập đánh giá:** mọi câu không có dự đoán (do lỗi mạng, tách SQL rỗng) hoặc thực thi lỗi/quá thời gian đều tính là sai, không bao giờ bị loại khỏi mẫu số.
- **So với đánh giá bộ kiểm thử chưng cất (Test-Suite Evaluation, Zhong et al., 2020):** Bộ kiểm thử của Spider chạy SQL trên nhiều cơ sở dữ liệu tổng hợp nhỏ để giảm dương tính giả, còn BIRD và đề tài này chạy trên đúng một cơ sở dữ liệu quy mô lớn có sẵn của từng câu hỏi. Điểm EX báo cáo trong đề tài vì thế tương thích trực tiếp với chuẩn đánh giá của BIRD.

Ngoài EX, báo cáo sử dụng thêm hai chỉ số chẩn đoán: **tỷ lệ SQL chạy được (executable rate)** — tỷ lệ câu thực thi thành công không lỗi dù đúng hay sai nghĩa — và **tỷ lệ SQL lỗi (SQL error rate)** để phân biệt lỗi kỹ thuật (sai cú pháp, sai tên cột/bảng) với lỗi ngữ nghĩa (chạy ra dữ liệu nhưng sai đáp án).

## 2.6. Kiểm định thống kê

Vì các mức tăng EX giữa hai phương pháp trên một tập kiểm thử hữu hạn (551 câu ở `tune` hoặc 1.534 câu ở dev) có thể chịu ảnh hưởng của sai số chọn mẫu, báo cáo kết hợp hai công cụ thống kê cổ điển:

**Khoảng tin cậy Wilson 95% (Wilson, 1927).** Cho một tỷ lệ quan sát $\hat{p} = k / n$ trên $n$ câu hỏi độc lập, khoảng tin cậy Wilson với mức ý nghĩa $\alpha = 0{,}05$ ($z = 1{,}96$) được tính như sau:

$$\frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}$$

Khác với xấp xỉ chuẩn truyền thống, khoảng Wilson luôn nằm trong đoạn $[0, 1]$ và giữ độ phủ chính xác ngay cả khi cỡ mẫu nhỏ hoặc tỷ lệ gần 0% hay 100% (chẳng hạn ở các nhóm độ khó nhỏ hoặc nhóm loại SQL ít mẫu).

**Kiểm định McNemar chính xác hai phía (McNemar, 1947).** Khi so sánh hai phương pháp $A$ và $B$ trên **cùng một tập câu hỏi**, kết quả hai bên có tương quan mạnh vì cùng đánh giá trên những câu dễ và khó giống nhau. So sánh hai khoảng tin cậy độc lập sẽ quá bảo thủ. Thay vào đó, ta lập bảng ngẫu nhiên ghép cặp $2 \times 2$ chỉ xét hai ô bất đồng:

- $b$: số câu mà chỉ $B$ đúng ($A$ sai, $B$ đúng — "sửa đúng");
- $c$: số câu mà chỉ $A$ đúng ($A$ đúng, $B$ sai — "sửa hỏng").

Dưới giả thuyết không $H_0$ rằng hai phương pháp có hiệu năng như nhau ($P(A\text{ sai}, B\text{ đúng}) = P(A\text{ đúng}, B\text{ sai})$), số lần thành công $b$ tuân theo phân phối nhị thức $\mathrm{Binomial}(b + c,\; 0{,}5)$. Giá trị $p$ chính xác hai phía được tính trực tiếp từ đuôi phân phối nhị thức:

$$p = \min\!\left(1,\; 2 \sum_{i=0}^{\min(b, c)} \binom{b+c}{i} 0{,}5^{b+c}\right)$$

Báo cáo dùng ngưỡng ý nghĩa thống kê chuẩn $p < 0{,}05$ và luôn ghi rõ cặp $(b, c)$ bên cạnh $p$ để thấy đồng thời độ lớn thực tiễn và mức độ tin cậy thống kê của từng cải tiến.

---

# Chương 3. Phương pháp

Chương này mô tả kiến trúc hệ thống thực nghiệm và hai hướng cải thiện LLM mở cỡ nhỏ trên bài toán Text-to-SQL tiếng Việt với bộ dữ liệu ViBIRD: **phản hồi thực thi lúc suy luận** (mục 3.4) và **tinh chỉnh có giám sát bằng QLoRA** (mục 3.6). Các phương pháp đối chứng gồm thang thông tin L0–L4 và few-shot (mục 3.5) dùng chung hạ tầng ở các mục 3.1–3.3 và vòng lặp sửa ở mục 3.4.

## 3.1. Tổng quan hệ thống

Mỗi lần chạy thực nghiệm đều đi qua cùng một quy trình khép kín (Hình 3.1):

1. Đọc danh sách câu hỏi và kiến thức ngoài của tập cần chạy trên ViBIRD, kèm đường dẫn tới file cơ sở dữ liệu SQLite tương ứng.
2. Với mỗi câu hỏi, gọi một phương pháp suy luận (zero-shot, few-shot, phản hồi thực thi L1–L4, trên mô hình gốc hoặc mô hình đã nạp adapter SFT). Phương pháp dựng prompt, gửi yêu cầu tới mô hình ngôn ngữ, có thể thực thi thử SQL trên cơ sở dữ liệu và trả về câu SQL cuối cùng kèm toàn bộ nhật ký.
3. Ghi kết quả từng câu vào `predictions.jsonl` ngay khi hoàn thành.
4. Chấm độ chính xác thực thi (EX): chạy câu SQL dự đoán và SQL chuẩn trên cùng cơ sở dữ liệu SQLite, so sánh tập dòng kết quả rồi tổng hợp vào `results.jsonl`, `metrics.json` và `analysis.json`.

![Kiến trúc hệ thống thực nghiệm Text-to-SQL tiếng Việt trên ViBIRD](hinh/hinh-3-1-kien-truc-he-thong.png)

**Hình 3.1.** Kiến trúc hệ thống thực nghiệm trên ViBIRD với hai hướng cải thiện độc lập nhưng kết hợp được: phản hồi thực thi lúc suy luận và tinh chỉnh có giám sát QLoRA.

Hệ thống tuân thủ bốn nguyên tắc thiết kế:

- **Một hàm chạy SQL duy nhất:** Mọi câu SQL, dù phục vụ tạo phản hồi hay chấm điểm, đều đi qua cùng hàm `executor.execute()` (mục 3.2). Điều mô hình nhận được trong vòng sửa khớp hoàn toàn với điều bộ chấm quan sát.
- **Không bao giờ đọc SQL chuẩn trong quá trình suy luận:** SQL chuẩn chỉ xuất hiện ở bước chấm EX (và ở bước đóng gói dữ liệu huấn luyện từ tập `fit`). Phản hồi thực thi chỉ sử dụng cơ sở dữ liệu mục tiêu và chính câu SQL mà mô hình vừa viết.
- **Lưu toàn bộ dữ liệu thô:** Mỗi lần gọi mô hình (prompt, câu trả lời nguyên văn, số token vào/ra, thời gian, cờ cắt cụt) và mỗi lần thử SQL (truy vấn, trạng thái, thông báo lỗi, số dòng, mã băm tập kết quả, gợi ý và thông điệp phản hồi) đều được lưu lại. Mọi phép phân tích hậu kỳ và cấu hình suy ra ở Chương 4 được tính lại trực tiếp từ nhật ký mà không cần gọi lại mô hình.
- **Chạy tiếp an toàn khi bị ngắt:** Chạy lại cùng lệnh sẽ bỏ qua các câu đã có trong `predictions.jsonl`. Câu nào bị lỗi kết nối hoặc không tách được SQL vẫn nằm trong mẫu số và bị tính sai, ngăn việc một lần chạy dở dang làm sai lệch tỷ lệ EX.

Trong nhóm thí nghiệm trên mô hình gốc (**Điều kiện A**), các mô hình được phục vụ bằng vLLM (Kwon et al., 2023) qua giao diện tương thích OpenAI, gửi đồng thời 64 câu hỏi để vLLM gom batch trên GPU L4. Cấu hình từng mô hình (định danh Hugging Face, mã commit cố định, độ dài ngữ cảnh, tham số sinh) nằm trong một file duy nhất (`configs/models.yaml`) dùng chung cho cả phía phục vụ và phía gọi mô hình. Trong nhóm thí nghiệm trước/sau tinh chỉnh SFT (**Điều kiện B**), mô hình được phục vụ tuần tự qua Transformers + PEFT NF4/fp16 với kiểm tra mã băm SHA-256 của adapter trước mỗi lượt chạy (`--expect-adapter`).

## 3.2. Thực thi SQL an toàn

Câu SQL do mô hình sinh ra là đầu vào không đáng tin: có thể sai cú pháp, truy vấn nhầm tên, hoặc tạo phép nối chéo tiêu tốn nhiều phút. Hàm `executor.execute()` xử lý theo năm cơ chế:

- **Chế độ chỉ đọc:** Cơ sở dữ liệu SQLite luôn mở với cờ `mode=ro` qua URI, từ chối mọi thao tác ghi hoặc sửa đổi lược đồ (`INSERT`, `UPDATE`, `DELETE`, `DROP`).
- **Giới hạn thời gian theo đồng hồ thực:** Khi bật giới hạn thời gian (30 giây trong Điều kiện A), SQLite gọi hàm kiểm tra tiến trình sau mỗi 10.000 lệnh máy ảo và ngắt ngay truy vấn quá hạn. Cơ chế này chặn được các phép nối chéo bị treo mà không cần giết tiến trình chính. Trong Điều kiện B (đánh giá SFT), giới hạn thời gian được tắt (`--timeout none`) theo chính sách đánh giá riêng và được ghi rõ trong metadata của từng lần chạy.
- **Trả về cấu trúc lỗi thay vì ném ngoại lệ:** Mọi trường hợp chạy thành công, báo lỗi hoặc quá thời gian đều trả về cùng một đối tượng `ExecResult` chứa trạng thái thành công, danh sách dòng và tên cột, thông báo lỗi nguyên văn của SQLite, cờ quá thời gian và thời gian chạy.
- **Chỉ chạy một câu lệnh:** Sau bước tách SQL (mục 3.3), chỉ câu lệnh đầu tiên được gửi vào SQLite.
- **Chịu được dữ liệu không chuẩn UTF-8:** Các chuỗi byte lỗi mã hóa trong cơ sở dữ liệu được thay bằng ký tự thay thế để không làm vỡ luồng thực thi.

Khi chạy SQL để phục vụ phản hồi (không phải để chấm EX), hàm cho phép giới hạn số dòng đọc về bộ nhớ (`max_rows`), tránh tình trạng một câu truy vấn thiếu điều kiện `WHERE` kéo hàng triệu dòng gây tràn RAM. Ở bước chấm EX, kết quả của SQL chuẩn được lưu đệm trong bộ nhớ phiên chạy nên mỗi câu SQL chuẩn chỉ cần chạy một lần.

## 3.3. Baseline zero-shot

Baseline zero-shot gọi mô hình đúng một lần với hội thoại hai lượt (`system` và `user`).

**Tin nhắn hệ thống** giữ nguyên bằng tiếng Anh cho mọi mô hình để tương thích tốt nhất với năng lực tuân thủ chỉ dẫn SQL đã tiền huấn luyện:

> You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. The question may be in Vietnamese; table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a \`\`\`sql code block.

Chỉ dẫn này nêu rõ hai đặc thù của bài toán ViBIRD: câu hỏi có thể bằng tiếng Việt, nhưng tên bảng, tên cột và giá trị lưu trữ phải giữ đúng ngôn ngữ gốc trong lược đồ.

**Tin nhắn người dùng** ở Điều kiện A gồm ba phần theo thứ tự:

1. **Lược đồ (`Database schema:`):** Các câu lệnh `CREATE TABLE` trích trực tiếp từ `sqlite_master` của file SQLite (giữ nguyên khóa chính, khóa ngoại, tên cột có khoảng trắng hoặc ký tự đặc biệt), không chèn dòng dữ liệu mẫu.
2. **Kiến thức ngoài (`External knowledge:`):** Chuỗi `evidence` tiếng Việt đi kèm câu hỏi (khi câu hỏi có kiến thức ngoài).
3. **Câu hỏi (`Question:`):** Câu hỏi tiếng Việt (hoặc tiếng Anh gốc khi chạy đối chứng ngôn ngữ).

Ở Điều kiện B (gói SFT tiếng Việt và đối chứng trước/sau SFT), tin nhắn người dùng bổ sung khối **Mô tả cột (`Column descriptions:`)** ngay sau phần `CREATE TABLE`, liệt kê toàn bộ mô tả cột có sẵn trong file CSV chính thức của cơ sở dữ liệu, và khi câu hỏi thiếu kiến thức ngoài sẽ ghi rõ `External knowledge: Không có thông tin.`.

**Tách SQL từ câu trả lời.** Do các mô hình chỉ dẫn đôi khi kèm câu giải thích ngắn hoặc viết lại câu truy vấn cuối cùng, hàm `extract_sql` tách truy vấn theo ba bước tất định:

1. Nếu câu trả lời có khối mã Markdown (` ```sqlite `, ` ```sql ` hoặc ` ``` ` không nhãn; khớp nhãn dài hơn `sqlite` trước để tránh cắt nhầm phần `ite`), lấy **khối cuối cùng**.
2. Nếu không có khối mã, lấy đoạn văn bản bắt đầu từ từ khóa `WITH` hoặc `SELECT` đầu tiên.
3. Giữ lại câu lệnh đầu tiên trước dấu `;` và chuẩn hóa khoảng trắng. Nếu không trích được chuỗi giống SQL, dự đoán là chuỗi rỗng và bị chấm sai.

## 3.4. Phản hồi thực thi lúc suy luận

Phương pháp phản hồi thực thi thuộc nhóm tự sửa lỗi dựa trên phản hồi từ môi trường thực thi (Chen et al., 2024), nhưng được thiết kế chuyên biệt cho đặc thù của cơ sở dữ liệu thực tế trên ViBIRD ở hai điểm: (1) kích hoạt sửa không chỉ khi SQLite báo lỗi cú pháp/tên mà cả khi truy vấn chạy được nhưng trả về **0 dòng** hoặc **toàn NULL**; và (2) đính kèm **gợi ý giá trị** và **gợi ý schema** truy xuất trực tiếp từ cơ sở dữ liệu để chỉ đích danh sai lệch thay vì chỉ lặp lại lỗi thô. Toàn bộ mô-đun tạo phản hồi (`feedback.py`) hoàn toàn tất định, không gọi mô hình phụ và không đọc SQL chuẩn.

### 3.4.1. Phân loại kết quả thực thi

Mỗi lần thử SQL được phân vào một trong năm trạng thái rời nhau (Bảng 3.1).

**Bảng 3.1.** Năm trạng thái phân loại kết quả thực thi SQL.

| Trạng thái | Điều kiện phân loại |
|---|---|
| `error` | SQLite báo lỗi thực thi (sai cú pháp, sai tên bảng/cột, sai hàm gộp, ...) hoặc câu trả lời không tách được SQL |
| `timeout` | Truy vấn vượt quá giới hạn thời gian cho phép |
| `empty` | Truy vấn chạy thành công nhưng trả về 0 dòng |
| `null` | Truy vấn chạy thành công, không bị cắt dòng và mọi ô kết quả đều là `NULL` |
| `ok` | Truy vấn chạy thành công và trả về ít nhất một giá trị khác `NULL` |

Trạng thái `ok` không bảo đảm câu SQL đúng về mặt ngữ nghĩa: mô hình vẫn có thể chọn sai cột, thiếu điều kiện lọc hoặc hiểu nhầm yêu cầu. Ngược lại, `empty` không chắc là sai vì một số câu hỏi thực sự có đáp án rỗng. Do đó, thông điệp phản hồi cho `empty`/`null` phải cho phép mô hình giữ nguyên câu SQL cũ nếu chắc chắn kết quả rỗng là đúng.

### 3.4.2. Các trục thiết kế và cấu tạo thông điệp

Hệ thống tham số hóa phản hồi thực thi qua năm trục độc lập (`FeedbackConfig`, Bảng 3.2), mỗi trục tương ứng một chiều của thí nghiệm loại bỏ thành phần trên `tune` ở mục 4.4.

**Bảng 3.2.** Năm trục thiết kế của phản hồi thực thi và cấu hình được chọn trên ViBIRD `tune`.

| Trục thiết kế | Tập giá trị khảo sát | Cấu hình chốt (mục 4.4) |
|---|---|---|
| Điều kiện kích hoạt | `error`, `empty`, `always` | `empty` |
| Gợi ý giá trị | bật / tắt | bật |
| Gợi ý schema | bật / tắt | bật |
| Số dòng kết quả hiển thị | 0, 1, 2, ..., 5 | 0 |
| Số vòng sửa tối đa ($R$) | 0, 1, 2, 3, 4 | 2 |

**Điều kiện kích hoạt** gồm ba mức lồng nhau (`error` $\subset$ `empty` $\subset$ `always`): mức `error` chỉ sửa khi `error` hoặc `timeout`; mức `empty` mở rộng thêm `empty` và `null`; mức `always` phản hồi cả khi `ok` bằng cách đưa vài dòng đầu của kết quả để mô hình tự kiểm tra lại.

**Gợi ý giá trị (value hints).** Khi câu SQL trả về `empty` hoặc `null`, nguyên nhân phổ biến trên cơ sở dữ liệu kiểu BIRD là hằng chuỗi lọc không khớp định dạng lưu trữ (ví dụ `'narrator'` thay vì `'Narrator'`, `'Reading'` thay vì `'S'`). Mô-đun tạo gợi ý giá trị hoạt động theo bốn bước:

1. Trích tối đa 5 hằng chuỗi từ các phép so sánh `cột = 'chuỗi'`, `!=`, `<>`, `LIKE` (bỏ qua mẫu có ký tự đại diện) và phần tử đầu của `IN (...)` bằng biểu thức chính quy.
2. Ánh xạ bí danh bảng sau `FROM`/`JOIN` về tên bảng thật trong SQLite; nếu cột không có tiền tố bảng, xét mọi bảng trong câu truy vấn có chứa cột đó.
3. Kiểm tra chuỗi đó có tồn tại trong cột ứng viên nào hay không. Nếu đã tồn tại, bỏ qua không gợi ý.
4. Nếu chưa tồn tại, tìm giá trị gần nhất và dừng ở mức đầu tiên có kết quả: (i) trùng khi bỏ qua hoa/thường và khoảng trắng hai đầu; (ii) giá trị lưu chứa hằng chuỗi đó; (iii) giá trị gần giống về mặt ký tự (`difflib`, ngưỡng tương đồng 0,6 trên tối đa 1.000 giá trị khác nhau của cột); (iv) tối đa 5 giá trị mẫu có trong cột để mô hình thấy quy ước mã hóa; (v) nếu bảng không có dòng nào, thông báo thẳng bảng rỗng. Mỗi truy vấn dò bị giới hạn tối đa 5 giây để không làm chậm vòng sửa.

**Gợi ý schema (schema hints).** Khi SQLite báo lỗi định danh (`no such column`, `no such table`, `ambiguous column name`), thông báo gốc của SQLite chỉ nêu tên bị thiếu. Mô-đun gợi ý schema bổ sung thông tin trực tiếp từ lược đồ SQLite (Bảng 3.3).

**Bảng 3.3.** Các trường hợp xử lý của mô-đun gợi ý schema.

| Thông báo lỗi của SQLite | Thông tin bổ sung trong thông điệp phản hồi |
|---|---|
| `no such column: T.x` (bảng ứng với `T` không có cột `x`) | Chỉ rõ bảng của `T` không có `x`; liệt kê các bảng thực sự có `x`; liệt kê tối đa 30 cột của bảng `T` |
| `no such column: x` (không tiền tố, nhưng bảng khác có `x`) | Liệt kê các bảng chứa `x` và nhắc nối bảng kèm tiền tố |
| `no such column: x` (không bảng nào có `x`) | Đề xuất tối đa 3 tên cột gần giống nhất trong toàn cơ sở dữ liệu kèm tên bảng |
| `no such table: t` | Đề xuất các tên bảng gần giống nhất trong cơ sở dữ liệu |
| `ambiguous column name: x` | Liệt kê các bảng trong truy vấn cùng có cột `x` và nhắc ghi rõ tiền tố |

**Cấu trúc thông điệp phản hồi** ghép lần lượt: (1) mô tả kết quả vừa chạy (lỗi SQLite nguyên văn, quá thời gian, hoặc 0 dòng / toàn `NULL`); (2) vài dòng kết quả mẫu nếu kích hoạt `always`; (3) khối gợi ý schema nếu có; (4) khối gợi ý giá trị nếu có; và (5) yêu cầu sửa câu SQL (kèm điều khoản cho phép trả lại nguyên câu cũ nếu trạng thái là `empty`/`null` và mô hình chắc chắn đáp án đúng là rỗng).

Hai ví dụ thực tế trên ViBIRD `tune` với Qwen2.5-Coder-7B minh họa cách gợi ý giá trị và gợi ý schema giúp sửa đúng ngay sau một vòng:

> **Ví dụ 1 — Gợi ý giá trị (`bird-train-01354`, cơ sở dữ liệu `law_episode`):** Câu hỏi: *Nơi sinh của diễn viên có số nm0007064 chưa được ghi nhận cho vai trò "Narrator" là ở đâu?*
> - SQL lần đầu: `... WHERE T1.person_id = 'nm0007064' AND T2.role = 'narrator' AND T2.credited = 'false'` → trạng thái `empty` (0 dòng).
> - Gợi ý gửi mô hình: `Credit.role has no value 'narrator'. Stored values include: 'Narrator'.`
> - SQL sau vòng 1: đổi `'narrator'` thành `'Narrator'` → khớp đúng SQL chuẩn.

> **Ví dụ 2 — Gợi ý schema (`bird-train-01289`, cơ sở dữ liệu `law_episode`):** Câu hỏi: *Ai là stunt coordinator trong tập số 3?*
> - SQL lần đầu: `SELECT T2.name FROM Credit AS T1 INNER JOIN Person AS T2 ON T1.person_id = T2.person_id WHERE T1.episode = 3 AND T1.role = 'stunt coordinator'` → lỗi `OperationalError: no such column: T1.episode`.
> - Gợi ý gửi mô hình: `Table Credit (alias T1) has no column episode. Tables that have it: Episode. Columns of Credit: episode_id, person_id, category, role, credited.`
> - SQL sau vòng 1: nối sang bảng `Episode` qua `episode_id` → khớp đúng SQL chuẩn.

### 3.4.3. Vòng lặp sửa và quy tắc chọn câu nộp

Thuật toán 3.1 và Hình 3.2(a) mô tả chi tiết vòng lặp sửa lỗi cho mỗi câu hỏi.

```text
Thuật toán 3.1. Vòng lặp phản hồi thực thi cho một câu hỏi
Đầu vào: câu hỏi q, cơ sở dữ liệu D, mô hình M, cấu hình (kích hoạt, gợi ý, số dòng, R vòng)
 1  H ← hội thoại prompt ban đầu của q
 2  s ← tách SQL từ M(H);   T ← []
 3  for r = 0, 1, ..., R:
 4      kq ← execute(D, s);   tt ← phân loại(kq);   thêm (s, tt, kq) vào T
 5      if không kích hoạt(tt):  dừng với lý do "accepted"
 6      if r = R:                dừng với lý do "max_rounds"
 7      p ← dựng thông điệp phản hồi(kq, gợi ý giá trị nếu tt ∈ {empty, null},
                                        gợi ý schema nếu tt = error)
 8      H ← H + [câu trả lời của M, p]
 9      s' ← tách SQL từ M(H)
10      if s' = s:  dừng với lý do "unchanged"   // mô hình xác nhận câu cũ
11      if s' ∈ T:  dừng với lý do "repeated"    // quay lại câu đã thử
12      s ← s'
13  nộp lần thử cuối trong T; nếu lần cuối bị lỗi/quá hạn mà T có lần chạy được,
    nộp lần thử chạy được gần nhất (quy tắc fallback chỉ dùng tín hiệu thực thi)
```

![Vòng lặp phản hồi thực thi và thang thông tin đối chứng L0–L4](hinh/hinh-3-2-vong-lap-phan-hoi.png)

**Hình 3.2.** (a) Sơ đồ vòng lặp phản hồi thực thi theo Thuật toán 3.1; (b) Thang thông tin năm nấc L0–L4 dùng để cô lập tác dụng của từng mức thông tin thực thi.

Bốn điều kiện dừng (`accepted`, `max_rounds`, `unchanged`, `repeated`) tránh lặp vô ích khi mô hình giữ nguyên ý kiến hoặc dao động giữa hai câu đã thử. Quy tắc fallback ở dòng 13 bảo đảm một lần sửa hỏng không làm câu trả lời rơi từ trạng thái chạy được xuống trạng thái lỗi; quy tắc này chỉ dựa vào cờ thực thi, không dùng đáp án.

### 3.4.4. Quy trình phát triển trên tập `tune` và tính chất suy ra cấu hình

Toàn bộ việc thiết kế và chỉnh sửa phương pháp được thực hiện theo vòng lặp trên tập ViBIRD `tune` (551 câu); tập dev không được sử dụng cho tới khi cấu hình được chốt.

Do thông điệp cho các trạng thái thất bại (`error`, `timeout`, `empty`, `null`) không phụ thuộc vào mức kích hoạt hay số dòng kết quả, nên với giải mã tham lam, một cấu hình yếu hơn (mức kích hoạt hẹp hơn hoặc ít vòng hơn) sẽ đi trùng quỹ đạo với cấu hình mạnh nhất cho tới bước đầu tiên mà nó không kích hoạt rồi dừng. Nhờ tính chất này (được kiểm tra bằng unit test tự động), chỉ cần chạy một lần ở cấu hình rộng nhất (`always`, 5 dòng, 4 vòng) để suy ra chính xác kết quả của mọi tổ hợp mức kích hoạt × số vòng nhỏ hơn. Qua vòng lặp trên `tune`, phương pháp tiến hóa qua ba phiên bản: phiên bản 1 (khảo sát điều kiện kích hoạt, số vòng, gợi ý giá trị và phát hiện các câu SQL chuẩn rỗng sai lý do), phiên bản 1.1 (sửa lỗi regex nhận diện bảng trong cú pháp `FROM a JOIN b` không bí danh), và phiên bản 2 (bổ sung gợi ý schema, được chạy thật độc lập trong cùng phiên máy để chốt cấu hình báo cáo).

## 3.5. Các phương pháp đối chứng

### 3.5.1. Thang thông tin: tự xem lại và tín hiệu sai (L0–L4)

Phản hồi thực thi khác zero-shot ở hai yếu tố đồng thời: mô hình có thêm lượt suy luận để sửa và mô hình nhận được thông tin cụ thể từ cơ sở dữ liệu. Nhiều nghiên cứu chỉ ra rằng LLM khó tự sửa suy luận nếu không có tín hiệu kiểm chứng từ bên ngoài (Huang et al., 2024). Để phân tách hai yếu tố này, đề tài thiết lập **thang thông tin năm nấc** (Bảng 3.4 và Hình 3.2(b)) dùng chung vòng lặp Thuật toán 3.1, chung prompt đầu vào và chung giới hạn tối đa 2 vòng sửa.

**Bảng 3.4.** Thang thông tin năm nấc đối chứng trên ViBIRD.

| Nấc | Tên phương pháp | Điều kiện gọi lại | Nội dung thông điệp gửi mô hình |
|---|---|---|---|
| **L0** | Zero-shot | Không gọi lại | Không có |
| **L1** | Tự xem lại mọi câu | Mọi câu | Không có thông tin thực thi (yêu cầu rà soát lại SQL) |
| **L2** | Tự xem lại câu thất bại | `error`, `timeout`, `empty`, `null` | Cùng thông điệp với L1 (không thông tin thực thi) |
| **L3** | Chỉ tín hiệu sai | `error`, `timeout`, `empty`, `null` | Chỉ báo kết quả chạy cho thấy câu SQL chưa đúng |
| **L4** | Phản hồi thực thi đầy đủ | `error`, `timeout`, `empty`, `null` | Lỗi SQLite nguyên văn, trạng thái rỗng, gợi ý giá trị và gợi ý schema |

Thông điệp cố định của L1 và L2:

> Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a \`\`\`sql code block.

Thông điệp cố định của L3:

> I executed your query on the database, and the outcome suggests that it does not answer the question. Check the query and fix it so that it answers the question. If you are sure it is correct, return the same query unchanged. Return only the SQL query inside a \`\`\`sql code block.

Ba quy tắc đảm bảo công bằng giữa các nấc: (1) ở L1, kết quả thực thi không được dùng ở bất kỳ khâu nào, kể cả quy tắc fallback chọn câu nộp (chỉ ghi nhật ký để phân tích); (2) thông điệp của L1/L2 và L3 hoàn toàn bất biến theo kết quả chạy, không rò rỉ bất kỳ lỗi hay giá trị nào; và (3) L2 được suy ra chính xác từ nhật ký của L1 tại bước dừng khi gặp trạng thái `ok`. So sánh từng bước `L0 → L1` đo hiệu ứng gọi thêm lượt thuần túy; `L0 → L2` đo giá trị của việc lọc đúng câu cần sửa bằng thực thi; `L2 → L3` đo giá trị của một bit tín hiệu báo sai; và `L3 → L4` cô lập đóng góp riêng của nội dung phản hồi chi tiết (lỗi SQLite + gợi ý giá trị + gợi ý schema).

### 3.5.2. Đối chứng few-shot

Đối chứng few-shot kiểm tra hai câu hỏi: (1) phản hồi thực thi có vượt trội hơn một phương pháp chỉ bổ sung ví dụ trong prompt hay không (tương tự hướng in-context learning của Gao et al., 2024); và (2) ghép prompt few-shot với vòng lặp phản hồi thực thi có tạo ra mức tăng cộng dồn không.

Các ví dụ được rút hoàn toàn từ tập `fit` của ViBIRD (62 cơ sở dữ liệu tách biệt hoàn toàn với `tune` và dev, đã loại SQL chuẩn lỗi). Mỗi ví dụ gồm câu hỏi tiếng Việt, kiến thức ngoài tiếng Việt (nếu có) và SQL chuẩn, **không kèm lược đồ** của cơ sở dữ liệu ví dụ vì lược đồ ViBIRD dài hàng nghìn token. Hai chiến lược chọn $k$ ví dụ được thử nghiệm trên `tune`: chọn ngẫu nhiên theo mã câu hỏi (`random`, $k = 3$) và chọn $k$ câu gần nhất theo độ tương đồng cosin trên vectơ TF-IDF unigram + bigram của câu hỏi (`similar`, $k \in \{3, 5\}$, đặt câu gần nhất sát câu hỏi mục tiêu).

Trong prompt, khối ví dụ được đặt **sau** lược đồ của cơ sở dữ liệu đang hỏi (`schema → ví dụ trên database khác → kiến thức ngoài & câu hỏi`) nhằm tận dụng bộ nhớ đệm tiền tố (prefix caching) của vLLM cho các câu hỏi cùng cơ sở dữ liệu (mục 4.4.6). Khi ghép với phản hồi thực thi, prompt few-shot chỉ dùng cho lần sinh đầu tiên; các vòng sửa tiếp theo giữ nguyên như L4.

## 3.6. Tinh chỉnh có giám sát bằng QLoRA (SFT)

Phản hồi thực thi lúc suy luận chỉ can thiệp khi câu SQL lỗi hoặc trả về rỗng, trong khi phần lớn câu còn sai sau L4 là các câu chạy ra dữ liệu nhưng sai ngữ nghĩa (mục 4.6.3). Để cải thiện trực tiếp năng lực liên kết lược đồ tiếng Việt – tiếng Anh và suy luận SQL của mô hình nền, đề tài thực hiện tinh chỉnh có giám sát (SFT) bằng QLoRA (Dettmers et al., 2023; Hu et al., 2022) trên mô hình chính `Qwen2.5-Coder-7B-Instruct`.

Hai hướng cải thiện được thiết kế độc lập: SFT huấn luyện trực tiếp từ `(lược đồ, mô tả cột, kiến thức ngoài, câu hỏi tiếng Việt) → SQL chuẩn`, không dùng quỹ đạo sửa lỗi và không dùng dữ liệu tự sinh. Cách tách bạch này cho phép đánh giá rành mạch từng đóng góp: SFT một mình cải thiện bao nhiêu, và khi áp dụng thêm vòng lặp L0–L4 lên mô hình SFT thì hiệu quả có cộng dồn hay không.

### 3.6.1. Đóng gói và sàng lọc dữ liệu SFT tiếng Việt

Dữ liệu huấn luyện xuất phát từ tập `fit` chính thức của ViBIRD (8.270 câu thuộc 62 cơ sở dữ liệu, đã loại 607 câu SQL chuẩn lỗi/quá hạn/rỗng sai lý do ở mục 4.1.3). Trước khi huấn luyện, mô-đun `vitext2sql.preparation` thực hiện thêm một lớp sàng lọc chất lượng dữ liệu nguồn và kiểm tra nhất quán tiếng Việt:

- Đối chiếu 545 câu thiếu kiến thức ngoài với `train.json` gốc của BIRD xác nhận 533 câu trống và 12 câu chỉ là dấu giữ chỗ (như `FALSE;`), không phải lỗi thất lạc khi dịch.
- Loại thêm **108 câu** trong tập `fit` (`fit_exclusions.jsonl`) gồm: 66 câu có nghi vấn giữa câu hỏi và SQL chuẩn, 18 câu chứa chuỗi lọc không có căn cứ trong câu hỏi hoặc evidence, 12 câu có evidence gốc không hợp lệ, 4 câu trùng hoàn toàn đầu vào và SQL, 4 câu trùng đầu vào tiếng Việt nhưng khác SQL, 2 câu trùng đầu vào tiếng Anh nhưng khác SQL và 2 câu không xác nhận lại được kết quả thực thi.
- Giữ riêng 106 câu qua kiểm tra chất lượng nhưng nằm ngoài ranh giới `fit` chính thức (`clean_outside_fit.jsonl`) để không làm thay đổi quy ước chia tập ban đầu.
- Kết quả chốt gói `data/processed/vibird_sft_vi/` gồm **8.162 mẫu huấn luyện** (62 cơ sở dữ liệu) và **551 mẫu `tune`** (7 cơ sở dữ liệu, giữ đủ toàn bộ ID `tune` không lọc). Tập dev (1.534 câu, 11 cơ sở dữ liệu) hoàn toàn không tham gia vào quy trình này.

Mỗi mẫu được định dạng thành hội thoại ba lượt `system`, `user`, `assistant`:

- **Ngữ cảnh `user`:** Lược đồ DDL SQLite nguyên bản + **toàn bộ mô tả cột có sẵn** của cơ sở dữ liệu lấy từ file CSV gốc của BIRD (`metadata.jsonl`, tối đa 420 dòng mô tả, không dùng SQL chuẩn để chọn cột) + `External knowledge:` (7.629 câu dùng bản Việt có sẵn, 4 câu dịch có đối chiếu từ evidence gốc và 529 câu ghi `Không có thông tin.` trong train; tương ứng 518 / 1 / 32 trong `tune`) + câu hỏi tiếng Việt.
- **Mục tiêu `assistant`:** Câu SQL chuẩn đặt trong khối mã ` ```sql ... ``` `.

Kiểm toán độ dài bằng đúng tokenizer `Qwen/Qwen2.5-Coder-7B-Instruct` (revision `c03e6d35…`, Transformers 4.57.6) cho thấy tập train có trung vị 1.344 token, phân vị 95 là 13.267 token, dài nhất 13.435 token (`bird-train-07078`, 13.440 token sau padding bội 8), với 901 mẫu vượt 4.096 token, 456 mẫu vượt 8.192 token và **0 mẫu vượt 16.384 token** (tổng 18.803.210 token cho một epoch; tập `tune` dài nhất 3.388 token). Vì vậy giới hạn ngữ cảnh được đặt là **16.384 token**, không cắt cụt lược đồ hay mô tả cột và không ghép nối mẫu (packing) để bảo toàn ranh giới từng cơ sở dữ liệu.

### 3.6.2. Cấu hình huấn luyện QLoRA và che nhãn mất mát

Bộ huấn luyện (`vitext2sql.training`) được cài đặt trực tiếp trên PyTorch 2.9.1 và PEFT 0.17.1 (không dùng lớp bọc TRL) nhằm kiểm soát chính xác việc chuẩn hóa hàm mất mát trên toàn cửa sổ tích lũy và tiết kiệm VRAM với ngữ cảnh dài 13k token bằng kỹ thuật chỉ tính logits tại các vị trí có nhãn mục tiêu. Bảng 3.5 tóm tắt toàn bộ cấu hình huấn luyện (khai báo tại `configs/sft_qwen25_coder_7b_vi.yaml`).

**Bảng 3.5.** Cấu hình huấn luyện QLoRA cho `Qwen2.5-Coder-7B-Instruct` trên gói SFT ViBIRD tiếng Việt.

| Thành phần | Cấu hình cố định |
|---|---|
| Mô hình gốc | `Qwen/Qwen2.5-Coder-7B-Instruct` (revision `c03e6d358207e414f1eca0bb1891e29f1db0e242`) |
| Dữ liệu | 8.162 mẫu train (62 DB); 551 mẫu `tune` (7 DB) để theo dõi loss và chọn checkpoint |
| Lượng tử hóa | NF4 4-bit, lượng tử hóa kép (double quantization), kiểu tính toán `bfloat16` |
| Adapter LoRA | $r = 16$, $\alpha = 32$, dropout $0{,}05$, đủ 7 lớp chiếu (`q/k/v/o_proj`, `gate/up/down_proj`), bias `none` → **40.370.176 tham số** (0,53% tổng tham số) |
| Bộ tối ưu & lịch LR | `adamw_torch` ($\beta_1=0{,}9, \beta_2=0{,}999, \varepsilon=10^{-8}$), LR đỉnh $10^{-4}$, cosine nửa chu kỳ về 0, warmup 3% (31 update), weight decay 0,01, clip chuẩn gradient L2 tại 1,0 |
| Kích thước lô & số bước | Microbatch 1 × tích lũy gradient 16 (lô hiệu dụng 16, không bỏ mẫu dư cuối epoch); 2 epoch = **1.022 optimizer update** (511 update/epoch) |
| Ngữ cảnh & tối ưu bộ nhớ | `max_length = 16.384`, dynamic right-padding bội 8, không packing, `gradient_checkpointing` non-reentrant, PyTorch SDPA |
| Hàm mất mát & che nhãn | NLL chỉ tính trên phần SQL, code fence và EOS `<|im_end|>` (mask `-100` toàn bộ prompt, tiêu đề assistant, padding và newline sau EOS); chuẩn hóa theo tổng token có nhãn trên toàn cửa sổ tích lũy (466.795 token/epoch) |
| Hạt giống & phục hồi | `seed = 42`, `data_seed = 42`; lưu checkpoint đầy đủ (adapter, optimizer, scheduler, RNG, con trỏ dữ liệu) mỗi 50 update và ghim cuối mỗi epoch trên GPU NVIDIA A100 80 GB (Modal) |

Trước khi chạy huấn luyện chính thức, hệ thống qua ba cổng kiểm định bắt buộc: kiểm toán tiền tố/EOS/mask trên CPU cho đủ 8.162 + 551 mẫu (0 lỗi), chạy thử nghiệm (smoke) 160 mẫu (20 update, chứa mẫu dài nhất 13.440 token) trên A100 80 GB kèm kiểm tra phục hồi checkpoint giữa các tiến trình độc lập, rồi mới khởi chạy huấn luyện chính thức từ adapter khởi tạo mới.

### 3.6.3. Chọn checkpoint và tách biệt điều kiện đánh giá (Điều kiện A và Điều kiện B)

Checkpoint được chọn hoàn toàn dựa trên **EX trên tập `tune` (551 câu)** sau mỗi epoch (step 511 và step 1022), không chọn theo eval loss thuần vì teacher-forcing loss không phản ánh trọn vẹn lỗi thực thi khi tự sinh, và tuyệt đối không dùng tập dev để chọn.

Để bảo đảm tính trung thực thực nghiệm khi trình bày ở Chương 4, báo cáo phân tách rạch ròi hai điều kiện đo trên ViBIRD dev (1.534 câu):

- **Điều kiện A (nhóm mô hình gốc):** `Qwen2.5-Coder-7B-Instruct` và `Gemma 4 E4B-it` chạy trên vLLM 0.34.0 `bf16` (1 × NVIDIA L4 24 GB), prompt không kèm mô tả cột, giới hạn chạy SQL 30 giây. Các so sánh giữa zero-shot, few-shot, thang L0–L4, ablation gợi ý và đối chứng Anh–Việt đều nằm trong Điều kiện A.
- **Điều kiện B (nhóm SFT và đối chứng trước/sau SFT):** `Qwen2.5-Coder-7B-Instruct` gốc (tắt adapter) và bản SFT checkpoint 1022 (bật adapter SHA-256 `66ca5fea…aab4`) chạy trên Transformers 4.57.6 + PEFT 0.17.1 NF4/fp16 (GPU NVIDIA T4 trên Kaggle), prompt có toàn bộ mô tả cột (`metadata.jsonl`), giải mã tham lam (`repetition_penalty = 1.0`, tối đa 1.024 token mới), không giới hạn thời gian chạy SQL (`--timeout none`). Mọi phép đánh giá tác dụng riêng của SFT (Base L0 so với SFT L0) và tác dụng cộng dồn của phản hồi thực thi trên mô hình SFT (SFT L0 so với SFT L1–L4) đều được đo trong cùng Điều kiện B (1.534/1.534 prompt và lần sinh đầu trùng khớp hoàn toàn). Không so chéo trực tiếp con số EX giữa Điều kiện A và Điều kiện B vì hai điều kiện khác đồng thời mô tả cột, lượng tử hóa và chính sách timeout.

---

# Chương 4. Thực nghiệm và đánh giá

Chương này trình bày toàn bộ quy trình chuẩn bị dữ liệu trên ViBIRD, thiết lập thực nghiệm cho hai điều kiện đo, kết quả chọn 12 mô hình ứng viên trên `tune`, các thí nghiệm loại bỏ thành phần, kết quả báo cáo trên ViBIRD dev cho cả mô hình gốc lẫn mô hình tinh chỉnh QLoRA kết hợp thang phản hồi L0–L4, các phân tích định lượng chuyên sâu và so sánh với các công trình đã công bố.

## 4.1. Dữ liệu ViBIRD và phân tích khám phá tự động

### 4.1.1. Tổng quan ViBIRD và cơ sở dữ liệu gốc BIRD

Đề tài sử dụng bộ dữ liệu **ViBIRD** (`hoadm/vibird` trên Hugging Face), là bản chuyển ngữ tiếng Việt của bộ chuẩn Text-to-SQL quy mô lớn **BIRD** (Li et al., 2023). Mỗi mẫu gồm câu hỏi tiếng Việt, câu hỏi tiếng Anh gốc, kiến thức ngoài (`evidence`) bằng cả tiếng Việt lẫn tiếng Anh, câu SQL chuẩn, mã cơ sở dữ liệu (`db_id`), nhãn loại câu SQL (`sql_class`), cách dịch (`translation_method`) và nhãn độ khó (`difficulty`, chỉ có ở tập dev). Toàn bộ file SQLite và file CSV mô tả cột (`database_description/*.csv`) được lấy từ bản phát hành gốc của BIRD. Tên bảng, tên cột, giá trị dữ liệu và mô tả cột đều giữ nguyên tiếng Anh, buộc mô hình phải nối trực tiếp câu hỏi tiếng Việt với lược đồ tiếng Anh.

**Bảng 4.1.** Thống kê tổng quan bộ dữ liệu ViBIRD (đếm bảng/cột đã loại bảng nội bộ `sqlite_*`).

| Tập | Số câu | Số DB | Có kiến thức ngoài | Số bảng (tổng / TB / trung vị / tối đa) | Số cột (tổng / trung vị / tối đa) | Từ/câu (Việt / Anh) | Nguồn dịch câu hỏi |
|---|---:|---:|---:|---|---|---|---|
| Train | 9.428 | 69 | 8.769 | 522 / 7,57 / 5 / 65 | 3.272 *(62 DB fit)* | 17,7 / 14,1 | Người 15%, GPT 25%, mô hình mở 60% |
| Dev | 1.534 | 11 | 1.386 | 75 / 6,82 / 7 / 13 | 798 / 64 / 199 | 18,5 / 14,6 | Mô hình mở 100% |

*Ghi chú: Số câu có kiến thức ngoài tính theo các câu có nội dung thực tế không rỗng (trước bước lọc dấu giữ chỗ như `FALSE;`). Ở tập dev, 1.534 câu được BIRD gắn nhãn độ khó gồm 925 câu dễ (`simple`), 464 câu trung bình (`moderate`) và 145 câu khó (`challenging`). Hai tập train và dev không có cơ sở dữ liệu nào trùng nhau.*

Phân tích cấu trúc tự động (`scripts/eda.py`, `vitext2sql.analysis`) cho thấy ba đặc trưng nổi bật của ViBIRD:

- **Câu hỏi tiếng Việt dài hơn tiếng Anh khoảng 25% về số từ** (trung bình 17,7–18,5 từ so với 14,1–14,6 từ), phản ánh khác biệt ngữ pháp và cách tách từ đơn âm tiết.
- **Lược đồ lớn và phức tạp:** Cơ sở dữ liệu lớn nhất ở dev là `european_football_2` (199 cột) và `formula_1` (13 bảng, 94 cột); ở train có cơ sở dữ liệu tới 65 bảng. Nhiều tên cột có khoảng trắng hoặc ký tự đặc biệt (ví dụ `` `Percent (%) Eligible Free (K-12)` ``), và độ phủ mô tả cột trong file CSV chưa hoàn chỉnh: 3.052/3.272 cột (thiếu 220) trên 62 cơ sở dữ liệu `fit` và 652/798 cột (thiếu 146) trên 11 cơ sở dữ liệu dev.
- **Truy vấn SQL dài và nặng về phép nối:** Trung bình mỗi câu SQL chuẩn dài 25,8 token ở train và 25,4 token ở dev; **76,5%** câu train và **74,3%** câu dev chứa `JOIN`; 8,3% (train) và 7,4% (dev) dùng biểu thức `CASE` cho phép tính tỉ lệ; 7,7–8,1% chứa truy vấn lồng; 10,7% (train) và 7,8% (dev) chứa `GROUP BY`. Toàn bộ 9.428 câu train và 1.534 câu dev đều được bộ phân tích AST SQLGlot (dialect SQLite) phân tích cú pháp thành công (0 lỗi parser).

Vì BIRD giữ kín tập test cho bảng xếp hạng chính thức, đề tài dùng toàn bộ 1.534 câu ViBIRD dev làm tập báo cáo duy nhất. Mọi quyết định phát triển (chọn mô hình, thiết kế phản hồi, chọn few-shot, chọn checkpoint SFT) đều chỉ dựa trên phần tách từ tập train (Bảng 4.2).

**Bảng 4.2.** Vai trò của từng tập dữ liệu trong quy trình thực nghiệm.

| Tập | Kích thước | Vai trò | Số lần chạy |
|---|---|---|---|
| `tune` (tách từ train) | 551 câu, 7 DB | Chọn mô hình, ablation phản hồi thực thi, chọn few-shot, chọn checkpoint SFT | Nhiều lần |
| `fit` (tách từ train) | 8.270 câu, 62 DB *(8.162 sau QA SFT)* | Huấn luyện QLoRA SFT và làm kho ví dụ few-shot | Không chấm báo cáo |
| ViBIRD dev | 1.534 câu, 11 DB | Báo cáo kết quả chính thức (giữ nguyên không lọc) | Một lần cho mỗi cấu hình chốt |

### 4.1.2. Chia tập train thành `tune` và `fit`

Tập train (9.428 câu) sau khi loại 607 câu không chấm được bằng thực thi (mục 4.1.3) còn 8.821 câu, được chia theo **nguyên cơ sở dữ liệu** thành `tune` và `fit` sao cho mọi câu hỏi của cùng một cơ sở dữ liệu nằm trọn về một phía. Cách chia này tái tạo đúng kịch bản kiểm thử trên lược đồ chưa từng thấy của tập dev và ngăn hiện tượng mô hình ghi nhớ lược đồ `tune` khi tinh chỉnh trên `fit`.

Để tránh tập `tune` (~500 câu) bị chi phối bởi một cơ sở dữ liệu quá lớn, các cơ sở dữ liệu vượt 120 câu không được chọn vào `tune`. Trong 200 hạt giống ngẫu nhiên (0 đến 199), đề tài chọn hạt giống cho phân bố loại câu SQL (`sql_class`) của `tune` gần toàn bộ train nhất theo khoảng cách biến phân toàn phần:

$$d_{TV}(P, Q) = \frac{1}{2} \sum_{c} \lvert P(c) - Q(c) \rvert$$

Hạt giống được chọn là `123` với $d_{TV} = 2{,}19\%$, gồm 7 cơ sở dữ liệu `tune` (`college_completion`, `craftbeer`, `disney`, `food_inspection`, `human_resources`, `law_episode`, `menu`; 551 câu) và 62 cơ sở dữ liệu `fit` (8.270 câu). Bảng 4.3 và Hình 4.1 cho thấy phân bố loại SQL của `tune` và `fit` bám sát tập train gốc.

**Bảng 4.3.** Phân bố loại câu SQL (%) của ViBIRD train gốc (9.428 câu), `tune` (551 câu) và `fit` (8.270 câu).

| Loại câu SQL (`sql_class`) | Train gốc | `tune` | `fit` |
|---|---:|---:|---:|
| `JOIN` | 55,7 | 56,4 | 55,6 |
| `AGG_ONLY` | 9,2 | 8,7 | 9,6 |
| `JOIN_ORDER` | 8,8 | 9,3 | 8,8 |
| `NESTED` | 7,6 | 6,4 | 7,3 |
| `GROUP_BY` | 7,4 | 8,2 | 7,4 |
| `SELECT_WHERE` | 7,3 | 7,3 | 7,2 |
| `ORDER_LIMIT` | 2,7 | 2,9 | 2,8 |
| `GROUP_HAVING` | 0,9 | 0,9 | 1,0 |
| `SET_OP` | 0,3 | 0,0 | 0,3 |
| `SIMPLE` | 0,1 | 0,0 | 0,1 |

![Phân chia dữ liệu ViBIRD và phân bố loại câu SQL](hinh/hinh-4-1-chia-du-lieu-vibird.png)

**Hình 4.1.** (a) Quy trình chia tách dữ liệu ViBIRD và phễu sàng lọc gói SFT tiếng Việt; (b) Phân bố loại câu SQL giữa train gốc, `tune` và `fit`.

Một điểm khác biệt giữa `tune` và dev nằm ở nguồn dịch câu hỏi: mỗi cơ sở dữ liệu train có số câu cố định do người dịch (~21 câu) và GPT dịch (~39 câu), phần còn lại do mô hình mở dịch. Do các cơ sở dữ liệu `tune` có kích thước nhỏ hơn trung bình, tỷ lệ câu do mô hình mở dịch ở `tune` là 37,6%, so với 60,4% ở `fit` và 100% ở dev.

### 4.1.3. Loại SQL chuẩn lỗi và phân tích chất lượng dữ liệu tự động

Trước khi chia `tune`/`fit`, toàn bộ 9.428 câu SQL chuẩn của ViBIRD train được thực thi và kiểm tra tự động bằng `scripts/check_gold.py`. Có **607 câu** bị loại vì không thể chấm đáng tin cậy bằng thực thi (Bảng 4.4):

**Bảng 4.4.** Phân loại 607 câu bị loại khỏi ViBIRD train và 108 câu bị loại thêm khi đóng gói SFT.

| Bước lọc | Lý do loại | Số câu |
|---|---|---:|
| Chia tách `tune`/`fit` (607 câu) | SQL chuẩn báo lỗi thực thi (330/350 câu thuộc `retail_world` gọi bảng/cột không có trong SQLite) | 350 |
| | SQL chuẩn quá 30 giây hoặc không ổn định khi chạy lại (4 câu chạy lúc kịp lúc quá hạn) | 129 |
| | SQL chuẩn đọc bảng rỗng (mọi truy vấn trả về rỗng đều bị chấm đúng) | 25 |
| | SQL chuẩn lọc theo giá trị lưu ở dạng khác trong SQLite (khác hoa/thường, khoảng trắng, dấu hoặc chuỗi con) | 103 |
| Sàng lọc QA gói SFT (108 câu từ `fit`) | Nghi vấn câu hỏi / SQL, giá trị không có căn cứ, evidence không hợp lệ, trùng lặp hoặc xung đột SQL (mục 3.6.1) | 108 |

Tập ViBIRD dev (1.534 câu) **không bị lọc** bất kỳ câu nào để bảo đảm so sánh công bằng với các công trình khác; kiểm tra tự động xác nhận dev không có câu nào thuộc dạng bảng rỗng hay lọc sai dạng chuỗi gây rỗng sai lý do (`unscorable = 0`).

Ngoài bước lọc trên, phân tích EDA tự động (`scripts/eda.py`) trên toàn bộ ViBIRD phát hiện bốn đặc tính chất lượng quan trọng ảnh hưởng trực tiếp tới việc thiết kế và diễn giải thực nghiệm:

1. **Tên cột viết tắt khó hiểu trên ViBIRD dev:** Có 94/656 cột trên dev có tên gốc không chia sẻ từ nào với mô tả cột chính thức (như `A2` nghĩa là `district_name`, `GOT` là chỉ số men gan), tập trung ở `thrombosis_prediction` (32 cột), `financial` (19 cột) và `california_schools` (17 cột). Có 632/1.534 câu dev sử dụng ít nhất một cột như vậy, trong đó **300 câu (19,6%)** không được kiến thức ngoài nêu tên cột trực tiếp. Đây là động lực trực tiếp cho quyết định đưa **toàn bộ mô tả cột** vào prompt ở nhánh SFT (Điều kiện B).
2. **Đáp án chuẩn không tất định:** Khi chạy lại toàn bộ SQL chuẩn của ViBIRD dev với `PRAGMA reverse_unordered_selects = ON` (đảo ngược thứ tự quét bảng của SQLite), có **7 câu dev** trả về tập dòng khác so với lần chạy mặc định (cận dưới của số câu không tất định). Ngoài ra, có **109 câu train** và **3 câu dev** dùng `LIMIT n` ($n > 1$) không kèm `ORDER BY` (lấy $n$ dòng tùy ý).
3. **Kiểm tra hình thức tự động bản dịch:** Áp dụng các luật đối chiếu tự động giữa câu hỏi tiếng Việt và bản gốc tiếng Anh (phát hiện chữ Hán/Nhật/Hàn, câu chứa đoạn SQL, giá trị lọc trong `evidence` bị mất hoặc đổi, sai lệch độ dài bất thường), hệ thống gắn cờ **132/9.428 câu train (1,40%; KTC 95%: 1,18–1,66%)** — gồm 11 câu lẫn chữ Hán và 22 câu mất giá trị lọc trong evidence — và **20/1.534 câu dev (1,30%; KTC 95%: 0,85–2,01%)**, gồm 3 câu lẫn chữ Hán, 3 câu chứa đoạn SQL và 3 câu mất giá trị lọc trong evidence.
4. **Không có rò rỉ dữ liệu giữa train và dev:** Kiểm tra trùng lặp nguyên văn xác nhận có **0 câu hỏi trùng** giữa ViBIRD train và ViBIRD dev. Trong nội bộ từng tập chỉ có 6 cặp ở train và 1 cặp ở dev trùng câu hỏi trên cùng cơ sở dữ liệu với nhiều câu SQL chuẩn khác nhau.

### 4.1.4. Kiểm tra bộ chấm bằng SQL chuẩn

Trước khi chạy bất kỳ mô hình nào, toàn bộ đường ống đọc dữ liệu, ánh xạ SQLite và chấm EX được kiểm định bằng phương pháp oracle (`--method gold` — nộp chính SQL chuẩn).

- Ở **Điều kiện A** (timeout 30 giây): ViBIRD dev đạt **99,87%** (1.532/1.534 câu đúng; 2 câu SQL chuẩn chạy quá 30 giây và vẫn được giữ trong mẫu số làm mức trần thực tế của Điều kiện A).
- Ở **Điều kiện B** (`--timeout none`): ViBIRD dev đạt **100,00%** (1.534/1.534, `gold_errors = 0`).

## 4.2. Thiết lập thực nghiệm

### 4.2.1. Phần cứng và phần mềm theo hai điều kiện đo

Do thí nghiệm mô hình gốc và thí nghiệm tinh chỉnh QLoRA sử dụng hạ tầng GPU và chính sách prompt khác nhau, Bảng 4.5 liệt kê tách biệt hai điều kiện đo để người đọc đối chiếu chính xác.

**Bảng 4.5.** Thiết lập phần cứng, phần mềm và giao thức suy luận của Điều kiện A và Điều kiện B.

| Thành phần | Điều kiện A (Mô hình gốc) | Điều kiện B (SFT QLoRA và đối chứng Base) |
|---|---|---|
| Phạm vi thí nghiệm | Chọn 12 mô hình, ablation `tune`, dev L0–L4 (Qwen gốc, Gemma 4), few-shot, hint ablation, đối chứng Anh–Việt | Huấn luyện QLoRA (Modal A100), chấm `tune` chọn checkpoint, đối chứng Base vs SFT L0 và SFT L1–L4 trên dev |
| GPU huấn luyện | Không áp dụng | 1 × NVIDIA A100-SXM4-80GB (Modal; driver 620.70.06, CUDA 12.8) |
| GPU suy luận | 1 × NVIDIA L4 24 GB (Google Colab; 12 vCPU, 52 GB RAM; driver 580.82.07, CUDA 13.0) | 1 × NVIDIA Tesla T4 (Kaggle; suy luận tuần tự, `--workers 2` chống nghẽn SQL lâu) |
| Thư viện & Backend | vLLM 0.34.0 (Python 3.12), PyTorch 2.14.0 | PyTorch 2.9.1+cu128 (train) / 2.11.0+cu130 (Kaggle eval), Transformers 4.57.6, PEFT 0.17.1, bitsandbytes 0.48.2 |
| Độ chính xác / Lượng tử hóa | `bf16` nguyên bản (không lượng tử hóa) | NF4 4-bit double quantization; compute `bf16` (train A100) / `fp16` (suy luận T4) |
| Mô tả cột trong prompt | Không kèm mô tả cột | Kèm toàn bộ mô tả cột có sẵn (`metadata.jsonl`) |
| Giới hạn chạy SQL | SQLite 3.53.1 chỉ đọc, timeout **30 giây** | SQLite chỉ đọc, **không giới hạn thời gian** (`--timeout none`) |

### 4.2.2. Cấu hình sinh và khả năng tái lập

Bảng 4.6 tóm tắt các tham số sinh thống nhất giữa mọi mô hình và mọi phương pháp.

**Bảng 4.6.** Tham số sinh dùng chung cho tất cả thí nghiệm.

| Tham số | Giá trị | Ghi chú |
|---|---|---|
| Chiến lược giải mã | Tham lam (`temperature = 0`, `do_sample = False`, `num_beams = 1`, `repetition_penalty = 1.0`) | Bảo đảm khả năng tái lập và suy luận cấu hình con từ cùng nhật ký |
| Số token sinh tối đa | 1.024 token | Đủ cho mọi câu SQL (chỉ 2 câu của Gemma 4 trên ViBIRD dev chạm giới hạn; 0 câu ở Qwen và SFT) |
| Chế độ suy nghĩ (thinking) | Tắt đồng bộ | Cô lập hiệu quả của phản hồi thực thi bên ngoài; giữ chi phí hợp lý |
| Độ dài ngữ cảnh | 16.384 token *(Gemma 4 trên L4: 8.192; Gemma 2: 3.072)* | Không cắt câu nào (prompt dài nhất trên dev Điều kiện A là 3.622 token; Điều kiện B là 4.344 token khi lặp 2 vòng) |
| Trọng số mô hình | Ghim mã commit Hugging Face cố định | `Qwen2.5-Coder-7B-Instruct`: `c03e6d35…`; `Gemma 4 E4B-it`: `4ecc2ba6…` |

Riêng `Gemma 4 E4B-it` trên L4 24 GB cần nạp ở chế độ chỉ ngôn ngữ (`--language-model-only`), giới hạn 64 chuỗi đồng thời, 2.048 token/bước và cấp cố định 3 GiB KV cache để tránh bộ ước lượng bộ nhớ của vLLM chiếm hết VRAM cho phần đa phương thức; các cờ này không làm thay đổi ngữ nghĩa đầu ra (chi tiết cả 12 mô hình ở Phụ lục B).

Về tính tái lập, vLLM gom batch động trên GPU nên hai lần chạy độc lập ở Điều kiện A có thể lệch tối đa 0,3–0,4 điểm EX (chẳng hạn lần thử đầu của lượt chạy L4 lệch nhẹ so với lượt chạy zero-shot riêng). Vì vậy, các thí nghiệm so sánh vi mô như Vòng 2 gợi ý schema (mục 4.4.3) và ablation nội dung thông điệp trên dev (mục 4.6.1) được chạy trong **cùng một phiên máy** và so sánh bằng kiểm định McNemar từng câu. Ở Điều kiện B, suy luận chạy tuần tự nên 1.534/1.534 câu SQL lần thử đầu của SFT L1–L4 trùng khớp hoàn toàn với lần chạy SFT L0.

## 4.3. Chọn mô hình trên ViBIRD `tune`

Đề tài khảo sát 12 mô hình mã nguồn mở có kích thước tối đa khoảng 10 tỉ tham số, phát hành giai đoạn 2024–2026 từ 9 đơn vị nghiên cứu (Meta Llama 3.1 8B bị giới hạn quyền truy cập kho trọng số nên được thay bằng Olmo 3 7B). Tất cả 12 mô hình được đánh giá zero-shot trên tập ViBIRD `tune` (551 câu tiếng Việt, Điều kiện A). Kết quả được trình bày ở Bảng 4.7 và Hình 4.2.

**Bảng 4.7.** Kết quả EX zero-shot, tỷ lệ SQL chạy được và thời gian sinh của 12 mô hình ứng viên trên ViBIRD `tune` (551 câu tiếng Việt, sắp xếp theo EX giảm dần).

| # | Mô hình | Hãng | Năm | Tham số | EX (%) | SQL chạy được (%) | Thời gian sinh `tune` (s) | Token trả lời TB |
|---:|---|---|---:|---|---:|---:|---:|---:|
| 1 | **Qwen2.5-Coder-7B-Instruct** | Alibaba | 2024 | 7,6B | **58,80** | 92,2 | 58 | 57 |
| 2 | **Gemma 4 E4B-it** | Google | 2026 | 8,0B *(4,5B hiệu dụng)* | **54,08** | **96,2** | 57 | 77 |
| 3 | Qwen3.5-9B | Alibaba | 2026 | 9,7B | 52,81 | 93,3 | 183 | 55 |
| 4 | Qwen3-8B | Alibaba | 2025 | 8,2B | 45,01 | 89,7 | 65 | 54 |
| 5 | Seed-Coder-8B-Instruct | ByteDance | 2025 | 8,2B | 41,20 | 90,6 | 77 | 68 |
| 6 | Gemma 2 9B-it | Google | 2024 | 9,2B | 39,56 | 77,7 | 201 | 60 |
| 7 | Ministral 3 8B Instruct | Mistral AI | 2025 | 8,9B | 38,11 | 83,8 | 80 | 63 |
| 8 | Granite 4.2 8B | IBM | 2026 | 8,8B | 37,39 | 89,7 | 113 | 79 |
| 8 | Nemotron Nano 9B v2 | NVIDIA | 2025 | 8,9B | 37,39 | 80,0 | 272 | 56 |
| 10 | EXAONE 3.5 7.8B | LG AI Research | 2024 | 7,8B | 31,22 | 77,0 | 119 | 93 |
| 11 | Olmo 3 7B Instruct | AI2 | 2025 | 7,3B | 24,14 | 67,0 | 277 | 131 |
| 12 | Phi-4-mini-instruct | Microsoft | 2025 | 3,8B | 22,87 | 70,2 | 41 | 61 |

*Ghi chú: Tại thời điểm chạy chọn mô hình (17/11/2026), tập ViBIRD `tune` có 560 câu; sau khi loại thêm 9 câu có SQL chuẩn lọc sai dạng giá trị (mục 4.1.3), Bảng 4.7 tính lại EX trên đủ 551 câu cuối cùng (EX giảm 0,4–0,9 điểm ở mọi mô hình và không đổi thứ hạng top 3). Thời gian sinh là thời gian đo nguyên phiên cho 560 câu trên 1 × L4.*

![EX và tỷ lệ SQL chạy được của 12 mô hình trên ViBIRD tune](hinh/hinh-4-2-chon-mo-hinh-tune.png)

**Hình 4.2.** Độ chính xác thực thi (EX) và tỷ lệ câu SQL chạy được của 12 mô hình mở ứng viên trên ViBIRD `tune` (551 câu tiếng Việt).

Kiểm định McNemar từng cặp giữa ba mô hình dẫn đầu trên 551 câu ViBIRD `tune` cho thấy:

**Bảng 4.8.** So sánh từng cặp trong ba mô hình dẫn đầu trên ViBIRD `tune` (McNemar chính xác hai phía).

| Mô hình A | Mô hình B | Chỉ A đúng | Chỉ B đúng | $p$ |
|---|---|---:|---:|---:|
| Qwen2.5-Coder-7B | Gemma 4 E4B | 72 | 46 | **0,021** |
| Qwen2.5-Coder-7B | Qwen3.5-9B | 77 | 44 | **0,003** |
| Gemma 4 E4B | Qwen3.5-9B | 50 | 43 | 0,53 |

Từ kết quả chọn mô hình rút ra năm nhận xét:

- **Nhóm dẫn đầu tách biệt rõ rệt:** Ba mô hình đầu đạt 52,8–58,8% EX, bỏ xa vị trí thứ tư (Qwen3-8B, 45,01%) gần 8 điểm.
- **Mô hình mới hơn hay gắn nhãn chuyên mã chưa chắc tốt hơn:** Qwen3-8B (2025) thua Qwen2.5-Coder-7B (2024) tới 13,8 điểm; Seed-Coder-8B đứng thứ năm (41,20%).
- **Khả năng bổ trợ giữa các mô hình lớn:** Nếu tính đúng khi ít nhất một trong ba mô hình đầu trả lời đúng, EX hợp nhất lên tới **69,7%** trên ViBIRD `tune`, cao hơn mô hình tốt nhất 10,9 điểm.
- **Tỷ lệ SQL chạy được cao chưa bảo đảm EX cao nhất:** Gemma 4 đạt tỷ lệ chạy được cao nhất (96,2%), nhưng vẫn thua Qwen2.5-Coder (92,2%) trên `tune` ($p = 0{,}021$).
- **Phát hiện và sửa lỗi tách SQL cho Gemma 4:** Ở lần chấm đầu, Gemma 4 chỉ đạt 36,61% (trên 560 câu) vì mô hình thường bọc câu trả lời bằng khối ` ```sqlite ` trong khi regex cũ khớp `sql` trước nên để sót chuỗi `ite` ở đầu câu SQL. Sau khi sửa hàm `extract_sql` và tách lại từ câu trả lời thô đã lưu (`scripts/reextract_sql.py`), EX của Gemma 4 tăng ngay lên 54,82% (54,08% trên 551 câu); 11 mô hình còn lại không đổi.

**Lựa chọn mô hình:** Đề tài chọn **Qwen2.5-Coder-7B-Instruct** làm **mô hình chính** (EX cao nhất có ý nghĩa thống kê trên ViBIRD `tune`, tốc độ sinh nhanh) và **Gemma 4 E4B-it** làm **mô hình thứ hai** (khác hãng, khác thế hệ, tỷ lệ SQL chạy được cao nhất, tốc độ tương đương) để kiểm chứng tính tổng quát của phản hồi thực thi qua nhiều họ mô hình.

## 4.4. Thiết kế phản hồi thực thi và chọn đối chứng trên ViBIRD `tune`

Mọi thí nghiệm trong mục này chỉ thực hiện trên ViBIRD `tune` (551 câu tiếng Việt, Điều kiện A).

### 4.4.1. Vòng 1: điều kiện kích hoạt và gợi ý giá trị

Sử dụng tính chất suy ra cấu hình con từ một lần chạy rộng nhất (`always`, 5 dòng kết quả, 4 vòng sửa; mục 3.4.4), Bảng 4.9 và Hình 4.3(a) so sánh các mức kích hoạt và tác dụng của gợi ý giá trị tại giới hạn tối đa 2 vòng sửa.

**Bảng 4.9.** EX (%) trên ViBIRD `tune` (551 câu) theo điều kiện kích hoạt và gợi ý giá trị (tối đa 2 vòng). Trong ngoặc là số câu sửa đúng / sửa hỏng so với lần thử đầu của cùng lần chạy.

| Cấu hình | Qwen2.5-Coder-7B | Gemma 4 E4B | Số lần gọi / câu |
|---|---:|---:|---:|
| Không phản hồi (lần thử đầu) | 58,44 | 53,90 | 1,00 |
| `error` (chỉ khi lỗi hoặc quá hạn) | 60,44 (11 / 0) | 55,54 (9 / 0) | 1,05–1,10 |
| `empty`, không gợi ý giá trị | 60,62 (11 / 0) | 56,99 (16 / 0) | 1,18–1,21 |
| **`empty`, có gợi ý giá trị** | **60,98 (15 / 1)** | **57,89 (22 / 0)** | **1,19–1,20** |
| `always`, không gợi ý giá trị | 58,98 (15 / 13) | 56,08 (23 / 12) | 2,13–2,41 |
| `always`, có gợi ý giá trị | 59,17 (18 / 14) | 57,53 (31 / 11) | 2,15–2,43 |

*Ghi chú: Lần chạy không gợi ý có lần thử đầu lệch 0,18 điểm (Qwen 58,62%; Gemma 54,08%) do vLLM gom batch động; cặp sửa đúng/sửa hỏng tính theo lần thử đầu của chính lần chạy đó. Với `empty` có gợi ý giá trị, $p < 0{,}001$ so với lần thử đầu ở cả hai mô hình.*

Ba kết luận rõ ràng từ Vòng 1:
- Kích hoạt `error` luôn có lợi (+1,6 đến +2,0 điểm) và **không làm hỏng bất kỳ câu nào** (0 câu sửa hỏng).
- Mở rộng sang `empty` kèm **gợi ý giá trị** đạt EX cao nhất ở cả hai mô hình (60,98% và 57,89%, $p < 0{,}001$), trong khi chỉ tốn khoảng 1,19–1,20 lần gọi mỗi câu.
- Kích hoạt `always` (cho xem 5 dòng kết quả cả khi `ok`) tiêu tốn hơn gấp đôi số lần gọi (2,15–2,43 lần/câu) nhưng lại **kém hơn `empty`** ở cả hai mô hình vì làm hỏng 11–14 câu vốn đã đúng.

Đáng chú ý, khi chạy Vòng 1 trên phiên bản `tune` cũ (560 câu), gợi ý giá trị ban đầu tạo ra 9 câu "sửa hỏng" ở mỗi mô hình. Kiểm tra thủ công phát hiện **17/18 trường hợp đó rơi vào đúng 9 câu có SQL chuẩn lọc sai dạng giá trị** (ví dụ `'Little Mermaid'` thay vì `'The Little Mermaid'`): gợi ý giá trị đã giúp mô hình truy vấn đúng dữ liệu thật, nhưng EX thưởng cho kết quả rỗng của SQL chuẩn lỗi. Phát hiện này trực tiếp dẫn tới bước kiểm tra tự động `check_gold.py` ở mục 4.1.3.

### 4.4.2. Số vòng sửa tối đa

Bảng 4.10 và Hình 4.3(b) khảo sát ảnh hưởng của số vòng sửa tối đa từ 0 đến 4 với cấu hình `empty` + gợi ý giá trị trên ViBIRD `tune`.

**Bảng 4.10.** EX (%) trên ViBIRD `tune` theo số vòng sửa tối đa (`empty` + gợi ý giá trị).

| Số vòng tối đa | 0 (Zero-shot) | 1 | **2 (chọn)** | 3 | 4 |
|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | 58,44 | 60,62 | **60,98** | 61,16 | 61,16 |
| Gemma 4 E4B | 53,90 | 57,17 | **57,89** | 57,89 | 57,89 |

Phần lớn mức tăng đến ngay từ vòng sửa thứ nhất (+2,18 và +3,27 điểm); vòng thứ hai đóng góp thêm +0,36 đến +0,72 điểm; vòng thứ ba và thứ tư gần như bão hòa (nhiều nhất +0,18 điểm ở Qwen và +0,00 ở Gemma 4). Do đó, cấu hình chính chốt tối đa **2 vòng sửa**.

![Thí nghiệm ablation phản hồi thực thi trên ViBIRD tune](hinh/hinh-4-3-ablation-tune.png)

**Hình 4.3.** Kết quả thiết kế phản hồi thực thi trên ViBIRD `tune` (551 câu): (a) điều kiện kích hoạt, gợi ý giá trị (vòng 1) và gợi ý schema (vòng 2); (b) tiến triển EX theo số vòng sửa từ 0 đến 4.

### 4.4.3. Vòng 2: bổ sung gợi ý schema

Sau Vòng 1, nhóm lỗi còn sót nhiều nhất ở Qwen2.5-Coder-7B trên ViBIRD `tune` là lỗi thiếu cột (`no such column`, còn 28 câu). Trong quá trình xây dựng gợi ý schema, một lỗi regex ở phiên bản 1 khi nhận diện bảng không bí danh (`FROM a JOIN b`) cũng được sửa (tạo thành phiên bản 1.1). Để đánh giá công bằng đóng góp của gợi ý schema mà không bị ảnh hưởng bởi biến thiên giữa các phiên vLLM, phiên bản 1.1 (chỉ gợi ý giá trị) và phiên bản 2 (gợi ý giá trị + gợi ý schema) được chạy thật song song trong cùng một phiên máy (Bảng 4.11).

**Bảng 4.11.** Tác dụng của gợi ý schema trên ViBIRD `tune` (551 câu, chạy cùng phiên máy, `empty`, tối đa 2 vòng).

| Mô hình | Lần thử đầu | Phiên bản 1.1 (chỉ giá trị) | Phiên bản 2 (+ schema) | Chỉ bản 2 đúng / chỉ bản 1.1 đúng | McNemar $p$ |
|---|---:|---:|---:|---|---:|
| Qwen2.5-Coder-7B | 58,62 | 60,80 | **62,43** | **9 / 0** | **0,004** |
| Gemma 4 E4B | 53,90 | 57,89 | 57,71 | 1 / 2 | 1,00 |

Trên Qwen2.5-Coder-7B, gợi ý schema sửa thêm 9 câu đúng và không làm hỏng câu nào ($p = 0{,}004$), nâng số câu báo lỗi lần đầu được cứu từ 10 lên 19 câu mà không tăng thêm số lần gọi mô hình (giữ 1,19 gọi/câu). Trên Gemma 4, do mô hình rất ít viết nhầm tên cột nên kết quả giữ nguyên trong biên dao động. **Phiên bản 2** (`empty`, bật cả gợi ý giá trị và gợi ý schema, 0 dòng kết quả, tối đa 2 vòng) được chốt làm phương pháp phản hồi thực thi chính thức (**L4**), đạt mức tăng +3,8 điểm EX so với lần thử đầu ở cả hai mô hình trên ViBIRD `tune`.

### 4.4.4. Thang đối chứng thông tin và khảo sát few-shot trên ViBIRD `tune`

Trước khi chạy trên tập báo cáo dev, thang đối chứng L0–L4 và ba biến thể few-shot (`random-k3`, `similar-k3`, `similar-k5` rút từ tập `fit`) được kiểm tra trên ViBIRD `tune` (Bảng 4.12 và Bảng 4.13).

**Bảng 4.12.** Thang thông tin L0–L4 trên ViBIRD `tune` (551 câu): EX (%), cặp sửa đúng/làm sai so với L0 và số lần gọi/câu (`*` chỉ $p < 0{,}05$ theo McNemar so với L0).

| Mô hình | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại câu thất bại | L3 tín hiệu sai | L4 phản hồi đầy đủ |
|---|---|---|---|---|---|
| Qwen2.5-Coder-7B | 58,80 | 58,26 (11/14) · 2,20 | 59,53 (6/2) · 1,19 | 58,62 (3/4) · 1,19 | **62,43 (23/3)* · 1,19** |
| Gemma 4 E4B | 54,08 | 55,35 (15/8) · 2,26 | 55,54 (9/1)* · 1,18 | 56,62 (15/1)* · 1,22 | **57,89 (23/2)* · 1,19** |

**Bảng 4.13.** Khảo sát ba cấu hình few-shot trên ViBIRD `tune` (551 câu): EX (%) và cặp bất đồng so với zero-shot (`*` chỉ $p < 0{,}05$).

| Mô hình | Zero-shot | Ngẫu nhiên, 3 ví dụ (`random-k3`) | Gần nhất TF-IDF, 3 ví dụ (`similar-k3`) | Gần nhất TF-IDF, 5 ví dụ (`similar-k5`) |
|---|---|---|---|---|
| Qwen2.5-Coder-7B | **58,80** | 57,71 (29/35) | 54,08 (28/54)* | 54,45 (30/54)* |
| Gemma 4 E4B | 54,08 | 51,91 (20/32) | 53,18 (30/35) | **54,26** (35/34) |

Trên ViBIRD `tune`, L4 đứng cao nhất ở cả hai mô hình (vượt mọi đối chứng có ý nghĩa ở Qwen với $p \le 0{,}024$; vượt L1 và L2 có ý nghĩa ở Gemma 4 với $p \le 0{,}029$). Ngược lại, không có cấu hình few-shot nào vượt zero-shot một cách đáng kể trên ViBIRD `tune`; thậm chí chọn ví dụ gần nhất theo TF-IDF còn làm Qwen2.5-Coder giảm mạnh có ý nghĩa thống kê (−4,72 và −4,35 điểm). Cấu hình `random-k3` (3 ví dụ ngẫu nhiên) được giữ làm đại diện few-shot để chạy đối chứng trên dev cùng với L4.

Một ghi nhận kỹ thuật quan trọng từ bước này: bản thử đầu tiên đặt các ví dụ few-shot **trước** lược đồ khiến tỷ lệ tận dụng bộ nhớ đệm tiền tố (prefix cache) của vLLM tụt từ ~72% xuống 8% và tốc độ chậm hơn khoảng 4 lần. Việc đảo lại thứ tự `schema → ví dụ → câu hỏi` (commit `bc3eb4c`) khắc phục hoàn toàn nút thắt tốc độ này.

## 4.5. Kết quả chính trên ViBIRD dev

Toàn bộ kết quả trong mục này được đo trên đủ **1.534 câu hỏi tiếng Việt của ViBIRD dev** (11 cơ sở dữ liệu, không lọc câu nào, không thiếu dự đoán nào).

### 4.5.1. Zero-shot và phản hồi thực thi trên hai mô hình gốc (Điều kiện A)

Hai mô hình được chọn (`Qwen2.5-Coder-7B` và `Gemma 4 E4B`) được chạy đúng một lần trên ViBIRD dev cho zero-shot (L0) và phản hồi thực thi đầy đủ (L4) tại commit `e7d08fc` (Bảng 4.14 và Bảng 4.15).

**Bảng 4.14.** Kết quả chính trên ViBIRD dev (1.534 câu tiếng Việt, Điều kiện A).

| Mô hình | Phương pháp | Số câu đúng | EX (%) | KTC Wilson 95% | SQL chạy được (%) | Lần gọi / câu |
|---|---|---:|---:|---|---:|---:|
| Qwen2.5-Coder-7B | Zero-shot (L0) | 730 | 47,59 | [45,10 – 50,09] | 88,79 | 1,00 |
| | **+ Phản hồi thực thi (L4)** | **791** | **51,56** | **[49,06 – 54,06]** | **98,57** | **1,30** |
| Gemma 4 E4B | Zero-shot (L0) | 788 | 51,37 | [48,87 – 53,86] | 93,48 | 1,00 |
| | **+ Phản hồi thực thi (L4)** | **868** | **56,58** | **[54,09 – 59,04]** | **99,15** | **1,24** |

**Bảng 4.15.** Kiểm định McNemar từng câu trên ViBIRD dev (Điều kiện A).

| Phép so sánh | Chỉ vế sau đúng | Chỉ vế đầu đúng | Chênh lệch EX (điểm) | McNemar $p$ |
|---|---:|---:|---:|---:|
| Qwen2.5-Coder: L4 so với L0 | 66 | 5 | **+3,98** | **< 0,001** |
| Gemma 4 E4B: L4 so với L0 | 83 | 3 | **+5,22** | **< 0,001** |
| Gemma 4 so với Qwen2.5-Coder (L0) | 213 | 155 | +3,78 | **0,003** |
| Gemma 4 so với Qwen2.5-Coder (L4) | 210 | 133 | +5,02 | **< 0,001** |

*Ghi chú: Chênh lệch EX trong Bảng 4.15 tính từ $(b - c)/1534$ có thể chênh 0,01 điểm làm tròn so với hiệu hai số làm tròn ở Bảng 4.14. Số câu "chỉ L0 đúng" (5 và 3 câu) phát sinh do so hai lần chạy vLLM độc lập; trong nội bộ chính lần chạy L4, số câu bị vòng sửa làm hỏng là **0** cho cả hai mô hình (mục 4.6.1).*

Hai kết quả nổi bật:
1. **Phản hồi thực thi cải thiện mạnh và chắc chắn trên cả hai họ mô hình:** Qwen2.5-Coder tăng **+3,97 điểm** (từ 47,59% lên 51,56%) và Gemma 4 E4B tăng **+5,21 điểm** (từ 51,37% lên 56,58%), cả hai đều có $p < 0{,}001$. Tỷ lệ SQL chạy được nhảy vọt lên **98,57%** và **99,15%**. So với mức tăng +3,8 điểm trên `tune`, hiệu quả của phương pháp được giữ vững và thậm chí lớn hơn khi tổng quát sang 11 cơ sở dữ liệu mới của dev.
2. **Đảo thứ hạng giữa hai mô hình từ `tune` sang dev:** Trên `tune` (7 cơ sở dữ liệu), Qwen2.5-Coder dẫn trước Gemma 4 (+4,72 điểm), nhưng trên dev (11 cơ sở dữ liệu, 100% dịch bằng mô hình mở), Gemma 4 lại vượt Qwen2.5-Coder tới +3,78 điểm ở L0 ($p = 0{,}003$) và +5,02 điểm ở L4 ($p < 0{,}001$). Kết quả này khẳng định sự cần thiết của việc giữ cả hai mô hình khác họ trong toàn bộ thực nghiệm thay vì chỉ đánh giá một mô hình duy nhất.

### 4.5.2. So sánh với thang thông tin L0–L4 và baseline few-shot (Điều kiện A)

Bảng 4.16 và Bảng 4.17 trình bày kết quả đối chứng thang thông tin L0–L4 trên ViBIRD dev (trực quan hóa ở Hình 4.4(a)).

**Bảng 4.16.** Thang thông tin L0–L4 trên ViBIRD dev (1.534 câu tiếng Việt, Điều kiện A). Trong ngoặc là cặp sửa đúng / làm sai so với L0 riêng; `*` là $p < 0{,}05$ (McNemar so với L0).

| Mô hình | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại câu thất bại | L3 tín hiệu sai | L4 phản hồi đầy đủ |
|---|---|---|---|---|---|
| Qwen2.5-Coder-7B | 47,59 | 46,61 (23/38) · 2,25 gọi | 48,50 (18/4)* · 1,29 gọi | 49,15 (29/5)* · 1,30 gọi | **51,56 (66/5)* · 1,30 gọi** |
| Gemma 4 E4B | 51,37 | 53,46 (57/25)* · 2,28 gọi | 53,26 (33/4)* · 1,22 gọi | 54,63 (52/2)* · 1,26 gọi | **56,58 (83/3)* · 1,24 gọi** |

**Bảng 4.17.** Kiểm định McNemar từng câu giữa L4 và từng nấc đối chứng L1, L2, L3 trên ViBIRD dev (Điều kiện A).

| Mô hình | L4 so với L1 | L4 so với L2 | L4 so với L3 |
|---|---|---|---|
| Qwen2.5-Coder-7B | 90 / 14, **$p < 0{,}001$** | 58 / 11, **$p < 0{,}001$** | 48 / 11, **$p < 0{,}001$** |
| Gemma 4 E4B | 87 / 39, **$p < 0{,}001$** | 61 / 10, **$p < 0{,}001$** | 47 / 17, **$p < 0{,}001$** |

Phân rã mức tăng dọc theo thang thông tin trên ViBIRD dev cho thấy đóng góp riêng của từng bước:
- **L0 → L1 (gọi lại mọi câu không thông tin thực thi):** Không ổn định và tốn kém gấp đôi (2,25–2,28 lần gọi/câu). Với Qwen2.5-Coder, L1 làm **giảm EX 0,98 điểm** (38 câu hỏng so với 23 câu sửa đúng); mô hình giữ nguyên câu cũ ở khoảng 90% số câu và trong 10% còn lại sửa hỏng nhiều hơn sửa đúng. Với Gemma 4, L1 tăng 2,09 điểm nhưng vẫn thua L4 tới 3,12 điểm ($p < 0{,}001$) trong khi tốn gần gấp đôi chi phí. Kết quả này củng cố phát hiện của Huang et al. (2024) trên bài toán Text-to-SQL tiếng Việt.
- **L0 → L2 (chọn lọc câu lỗi/rỗng bằng thực thi):** Đóng góp +0,91 điểm ở Qwen và +1,89 điểm ở Gemma 4 với chỉ 1,22–1,29 lần gọi/câu.
- **L2 → L3 (thêm một bit tín hiệu báo sai):** Đóng góp thêm +0,65 điểm (Qwen) và +1,37 điểm (Gemma 4).
- **L3 → L4 (nội dung phản hồi cụ thể: lỗi SQLite, gợi ý giá trị và gợi ý schema):** Đóng góp lớn nhất ở Qwen (**+2,41 điểm**) và cao tương đương cả hai bước trước cộng lại ở Gemma 4 (**+1,95 điểm**), vượt L3 với $p < 0{,}001$ ở cả hai mô hình.

![Kết quả chính trên ViBIRD dev theo thang thông tin L0–L4](hinh/hinh-4-4-ket-qua-chinh-thang-thong-tin.png)

**Hình 4.4.** So sánh EX (%) cùng khoảng tin cậy Wilson 95% dọc theo thang thông tin L0–L4 trên ViBIRD dev (1.534 câu): (a) hai mô hình gốc ở Điều kiện A; (b) mô hình SFT checkpoint 1022 so với đường đối chứng Base L0 ở Điều kiện B (chi tiết ở mục 4.5.3).

Tiếp theo, Bảng 4.18 và Hình 4.5(a) đối chiếu phản hồi thực thi với baseline **few-shot** (`random-k3`) và tổ hợp **few-shot + phản hồi thực thi** trên ViBIRD dev.

**Bảng 4.18.** Đối chứng few-shot (`random-k3`) và kết hợp few-shot + phản hồi trên ViBIRD dev (1.534 câu, Điều kiện A).

| Mô hình | Zero-shot (ZS) | Few-shot (FS) | Phản hồi (L4) | FS + L4 | FS vs ZS ($p$) | L4 vs FS ($p$) | FS+L4 vs L4 ($p$) |
|---|---:|---:|---:|---:|---|---|---|
| Qwen2.5-Coder-7B | 47,59 | 44,78 | **51,56** | 50,72 | 89/132 (**0,005**) | 172/68 (**< 0,001**) | 89/102 (0,39) |
| Gemma 4 E4B | 51,37 | 48,57 | **56,58** | 55,80 | 88/131 (**0,004**) | 194/71 (**< 0,001**) | 91/103 (0,43) |

![So sánh few-shot và thí nghiệm loại bỏ thành phần gợi ý trên ViBIRD dev](hinh/hinh-4-5-fewshot-va-ablation-goi-y.png)

**Hình 4.5.** Hai thí nghiệm phân tích trên ViBIRD dev (Điều kiện A): (a) đối chứng few-shot và ghép few-shot + phản hồi thực thi; (b) loại bỏ từng thành phần thông điệp phản hồi chạy trong cùng phiên máy.

Kết quả few-shot trên ViBIRD dev nhất quán với tập `tune`:
- **Few-shot không kèm lược đồ làm giảm EX có ý nghĩa thống kê (−2,8 điểm ở cả hai mô hình, $p \le 0{,}005$).** Nguyên nhân thể hiện rõ ở số câu SQL báo lỗi tăng vọt: từ 172 lên 246 câu ở Qwen2.5-Coder và từ 100 lên 129 câu ở Gemma 4, chủ yếu do lỗi tên bảng/cột. Kiểm tra nhật ký cho thấy mô hình hiếm khi chép trực tiếp tên cột từ ví dụ (chỉ 12/119 câu lỗi mới ở Qwen và 1/57 ở Gemma 4); phần lớn là tự bịa tên cột (như viết `NSLP_Provision_Status` thay cho `` `NSLP Provision Status` ``), cho thấy các ví dụ thuộc cơ sở dữ liệu khác làm giảm độ bám lược đồ mục tiêu của mô hình cỡ nhỏ.
- **Phản hồi thực thi vượt trội few-shot mạnh (+6,78 và +8,01 điểm, $p < 0{,}001$)** trong khi tốn ít token đầu vào hơn (mục 4.6.5).
- **Ghép few-shot với phản hồi không cộng dồn** (50,72% so với 51,56% ở Qwen, $p = 0{,}39$; 55,80% so với 56,58% ở Gemma 4, $p = 0{,}43$). Phản hồi vẫn cứu được 93 câu lỗi/rỗng của few-shot ở Qwen (66 câu là lỗi thực thi) và 118 câu ở Gemma 4, kéo kết quả về sát mức L4 một mình.

### 4.5.3. Tinh chỉnh có giám sát QLoRA (SFT) và kết hợp với phản hồi thực thi (Điều kiện B)

Khác với few-shot, tinh chỉnh có giám sát QLoRA cập nhật trực tiếp adapter 40,37 triệu tham số (0,53% tổng tham số) trên gói 8.162 hội thoại tiếng Việt đã sàng lọc (mục 3.6). Toàn bộ lần huấn luyện chính thức (`run 20261124T080437815915Z-e465ccb5…`) hoàn tất trọn vẹn **2 epoch (1.022 optimizer update, 16.324 lượt mẫu)** trên 1 GPU NVIDIA A100 80 GB với **0 OOM, 0 NaN/Inf, 0 bước bị bỏ qua và 0,0% bước bị cắt gradient**, peak VRAM được cấp phát là 20,8 GiB.

#### Chọn checkpoint trên ViBIRD `tune`

Bảng 4.19 và Hình 4.6(a) tổng hợp kết quả đánh giá mô hình gốc đối chứng và hai checkpoint cuối epoch trên đủ 551 câu ViBIRD `tune` trong Điều kiện B (toàn bộ mô tả cột, NF4, `--timeout none`).

**Bảng 4.19.** Chọn checkpoint SFT QLoRA trên ViBIRD `tune` (551 câu, Điều kiện B).

| Mốc đánh giá | Loss `tune` (NLL) | Số câu đúng | EX `tune` (%) | SQL chạy được (%) | SQL lỗi | Sửa đúng / làm sai so với Base |
|---|---:|---:|---:|---:|---:|---|
| Base đối chứng (trước train) | 0,188135 | 315 | 57,17 | 92,74 | 40 | — |
| SFT Epoch 1 (step 511) | 0,118156 | 353 | 64,07 | 96,37 | 20 | 64 / 26 (+38 câu) |
| **SFT Epoch 2 (step 1022 — chọn)** | 0,128711 | **356** | **64,61** | **97,10** | **16** | **67 / 26 (+41 câu)** |

Một quan sát phương pháp luận đáng chú ý là **eval loss đạt đáy rất sớm** (`0,114994` tại step 100) rồi nhích nhẹ lên `0,118156` ở cuối epoch 1 và `0,128711` ở cuối epoch 2, nhưng **EX thực thi trên `tune` vẫn tiếp tục tăng** từ 57,17% → 64,07% → **64,61%** (+7,44 điểm so với Base), đồng thời số câu SQL lỗi giảm 60% (từ 40 xuống 16 câu). Điều này chứng minh rằng trong Text-to-SQL, không nên chọn checkpoint chỉ bằng cross-entropy teacher-forcing mà phải chọn trực tiếp bằng EX trên tập `tune`. **Checkpoint 1022** được chọn cố định (SHA-256 adapter `66ca5fea…aab4`) trước khi đánh giá trên dev.

#### Đánh giá trước và sau SFT trên ViBIRD dev (Điều kiện B)

Bảng 4.20 đối chiếu trực tiếp mô hình gốc `Qwen2.5-Coder-7B` (tắt adapter) và bản `SFT` (bật adapter checkpoint 1022) trên đủ 1.534 câu ViBIRD dev trong **cùng Điều kiện B** (cùng prompt 1.918,7 token đầu vào trung bình, cùng backend Transformers + PEFT NF4/fp16 trên Kaggle T4, cùng chính sách không timeout).

**Bảng 4.20.** So sánh đối chứng trước và sau SFT QLoRA trên ViBIRD dev (1.534 câu tiếng Việt, Điều kiện B, L0).

| Chỉ số | Qwen2.5-Coder-7B gốc (Base L0) | Qwen2.5-Coder-7B SFT (ckpt 1022, L0) | Chênh lệch (SFT − Base) |
|---|---:|---:|---:|
| Số câu đúng / 1.534 | 723 | **807** | **+84** |
| **EX (%)** | 47,13 | **52,61** | **+5,48** |
| KTC Wilson 95% (%) | [44,64 – 49,63] | **[50,11 – 55,10]** | không chồng nhau |
| Sửa đúng / Làm sai (McNemar) | — | **193 / 109** | **$p = 1{,}54 \times 10^{-6}$** |
| Tỷ lệ SQL chạy được (%) | 89,37 | **94,98** | **+5,61** |
| Tỷ lệ SQL lỗi (%) | 10,63 (163 câu) | **5,02 (77 câu)** | **−5,61** |
| Chạy được nhưng sai (%) | 42,24 | 42,37 | +0,13 |
| Token đầu vào TB / Token đầu ra TB | 1.918,69 / 55,29 | 1.918,69 / 53,24 | 0,00 / −2,05 |
| Thời gian sinh TB / Trung vị (giây/câu) | 7,62 / 7,00 | 9,89 / 9,51 | +2,27 / +2,51 |

![Hiệu quả SFT QLoRA trên tune, dev và theo độ dài prompt](hinh/hinh-4-6-sft-huan-luyen-va-dev.png)

**Hình 4.6.** Hiệu quả tinh chỉnh QLoRA trên Qwen2.5-Coder-7B (Điều kiện B): (a) tiến trình EX từ chọn checkpoint trên `tune` (551 câu) sang đối chứng dev (1.534 câu) và kết hợp phản hồi L4; (b) EX theo bốn tứ phân vị độ dài prompt trên ViBIRD dev.

Bốn phát hiện chính từ so sánh đối chứng trước/sau SFT:
1. **SFT tăng EX rõ rệt và có ý nghĩa thống kê cao:** EX tăng **+5,48 điểm** (từ 47,13% lên 52,61%, thêm 84 câu đúng ròng; McNemar trên 193 sửa đúng / 109 làm sai cho $p = 1{,}54 \times 10^{-6}$; hai khoảng tin cậy 95% tách rời hoàn toàn). Mức tăng trên dev (5,48 điểm) nhỏ hơn mức tăng trên `tune` (7,44 điểm), phản ánh đúng mức tổng quát hóa sang 11 cơ sở dữ liệu mới.
2. **Động lực tăng điểm chủ yếu đến từ việc giảm mạnh lỗi thực thi:** Tỷ lệ SQL lỗi giảm hơn một nửa (từ 10,63% xuống 5,02%, tương đương giảm 86 câu lỗi; riêng lỗi sai tên cột giảm từ 139 xuống 68 câu), trong khi tỷ lệ "chạy được nhưng sai ngữ nghĩa" gần như không đổi (42,24% → 42,37%). SFT giúp mô hình sử dụng đúng cú pháp SQLite và đọc chuẩn tên cột/mô tả cột tốt hơn hẳn, nhưng vẫn chưa giải quyết triệt để lỗi hiểu sai ngữ nghĩa phức tạp.
3. **Hiệu quả phân hóa rõ theo độ dài prompt và độ khó:** Như Hình 4.6(b) thể hiện, SFT tăng mạnh nhất ở hai nhóm prompt ngắn và trung bình (`1.372–1.962` token: **+10,70 điểm**, từ 47,52% lên 58,22%; `526–1.372` token: **+5,99 điểm**), còn ở hai nhóm prompt dài hơn (`1.962–2.472` và `2.472–3.913` token) mức tăng khiêm tốn hơn (+1,56 và +3,66 điểm). Theo độ khó, SFT tăng mạnh ở `moderate` (+9,70 điểm) và `simple` (+5,62 điểm), nhưng lại **giảm 8,97 điểm ở nhóm `challenging`** (145 câu, còn 28,97%). Theo cơ sở dữ liệu, `thrombosis_prediction` và `debit_card_specializing` tăng khoảng 20 điểm, trong khi `formula_1`, `toxicology` và `european_football_2` giảm 3–4 điểm.
4. **Hao tổn tốc độ suy luận do adapter chưa gộp:** Trên cùng GPU T4, SFT sinh chậm hơn bản gốc khoảng 2,3 giây/câu (tốc độ trung vị giảm từ 7,56 xuống 5,64 token/giây) vì các phép nhân ma trận của adapter LoRA được cộng thêm ở từng bước giải mã trên trọng số gốc NF4.

#### Kết hợp SFT với thang phản hồi thực thi L0–L4 trên ViBIRD dev (Điều kiện B)

Để trả lời câu hỏi nghiên cứu **RQ4**, toàn bộ thang thông tin L1–L4 được chạy trực tiếp trên mô hình SFT checkpoint 1022 trong đúng Điều kiện B (lần thử đầu tiên của cả 1.534 câu trùng khớp hoàn toàn với kết quả SFT L0 = 52,61%). Kết quả chi tiết nằm ở Bảng 4.21 và Hình 4.4(b).

**Bảng 4.21.** Thang thông tin L0–L4 áp dụng trên mô hình `Qwen2.5-Coder-7B SFT` (checkpoint 1022, 1.534 câu ViBIRD dev, Điều kiện B).

| Cấu hình | EX (%) | KTC 95% (%) | Sửa đúng / Làm sai (so với SFT L0) | McNemar $p$ | SQL chạy được (%) | Lần gọi / câu | Tổng token / câu |
|---|---:|---|---:|---:|---:|---:|---:|
| L0 · SFT zero-shot | 52,61 | [50,11 – 55,10] | 0 / 0 | — | 94,98 | 1,00 | 1.971,9 |
| L1 · Tự xem lại mọi câu | 51,76 | [49,26 – 54,25] | 8 / **21** | **0,024** *(giảm)* | 94,72 | 2,10 | 4.329,7 |
| L2 · Tự xem lại câu thất bại | 52,80 | [50,30 – 55,29] | 3 / 0 | 0,25 | — *(suy ra)* | 1,19 | 2.385,8 |
| L3 · Chỉ báo tín hiệu sai | 52,80 | [50,30 – 55,29] | 3 / 0 | 0,25 | 95,18 | 1,19 | 2.374,6 |
| **L4 · SFT + Phản hồi đầy đủ** | **56,13** | **[53,63 – 58,59]** | **54 / 0** | **$1{,}1 \times 10^{-16}$** | **98,96** | **1,21** | **2.437,3** |

Kết quả này đem lại ba bằng chứng thuyết phục:
- **SFT và phản hồi thực thi L4 cộng dồn rất tốt:** Dù SFT đã giảm một nửa số lỗi SQL so với mô hình gốc, vòng phản hồi đầy đủ L4 vẫn cộng thêm **+3,52 điểm EX** (đạt **56,13%**, tức tăng tổng cộng **+9,00 điểm** so với Base đối chứng 47,13% cùng Điều kiện B), sửa đúng thêm **54 câu** và **không làm hỏng bất kỳ câu nào** ($p = 1{,}1 \times 10^{-16}$). Tỷ lệ SQL chạy được nâng tiếp từ 94,98% lên **98,96%**.
- **Trên mô hình đã SFT, nội dung phản hồi cụ thể càng mang tính quyết định:** L2 và L3 gần như bất lực trên mô hình SFT (chỉ sửa được 3 câu, +0,19 điểm, $p = 0{,}25$ không có ý nghĩa), còn L1 thậm chí làm hỏng có ý nghĩa thống kê (−0,85 điểm, $p = 0{,}024$: mô hình đổi câu SQL ở 138 câu, trong đó phá hỏng 21 câu vốn đã đúng trong khi chỉ cứu được 8 câu). Như vậy, **gần như toàn bộ mức tăng trên SFT (51 trong 54 câu sửa đúng) đến từ nội dung chi tiết của L4** (thông báo lỗi SQLite + gợi ý giá trị + gợi ý schema).
- **Hội tụ nhanh trong 2 vòng:** 51/54 câu sửa đúng của SFT + L4 hoàn thành ngay ở vòng 1 (55,93% EX, 1,17 lần gọi/câu) và vòng 2 thêm 3 câu (56,13%, 1,21 lần gọi/câu). Số câu dừng ở trạng thái `accepted` đạt 1.408/1.534, `unchanged` 113, `repeated` 6 và `max_rounds` 7.

#### Tổng hợp toàn cảnh trên ViBIRD dev

Bảng 4.22 và Hình 4.4 đặt song song cả ba hàng kết quả trên ViBIRD dev để nhìn rõ tính nhất quán của thang thông tin L0–L4, đồng thời tách rạch ròi Điều kiện A và Điều kiện B.

**Bảng 4.22.** Bảng tổng hợp EX (%) trên ViBIRD dev (1.534 câu tiếng Việt) theo năm mức phản hồi L0–L4.

| Mô hình | Điều kiện đo | L0 | L1 | L2 | L3 | **L4** | $\Delta$ (L4 − L0) |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B (gốc) | A *(vLLM bf16, L4, không mô tả cột, ≤30s)* | 47,59 | 46,61 | 48,50 | 49,15 | **51,56** | **+3,97** |
| Gemma 4 E4B (gốc) | A *(vLLM bf16, L4, không mô tả cột, ≤30s)* | 51,37 | 53,46 | 53,26 | 54,63 | **56,58** | **+5,21** |
| Qwen2.5-Coder-7B (Base đối chứng) | B *(NF4/PEFT, T4, có mô tả cột, không timeout)* | 47,13 | — | — | — | — | — |
| Qwen2.5-Coder-7B SFT (ckpt 1022) | B *(NF4/PEFT, T4, có mô tả cột, không timeout)* | 52,61 | 51,76 | 52,80 | 52,80 | **56,13** | **+3,52** *(+9,00 vs Base B)* |

*Cảnh báo so sánh: Các hàng thuộc Điều kiện A không được so chéo trực tiếp với các hàng thuộc Điều kiện B do khác nhau về mô tả cột, lượng tử hóa NF4/bf16 và giới hạn thời gian SQL. Mọi so sánh trong cùng hàng và giữa Base đối chứng với SFT trong Điều kiện B đều hoàn toàn đồng nhất. Xem trực quan hóa tổng hợp cả hai điều kiện trên Hình 4.4.*

## 4.6. Phân tích chuyên sâu trên ViBIRD dev

### 4.6.1. Phản hồi thực thi giúp ở đâu và đóng góp của từng loại gợi ý

**Phân tích theo trạng thái lần thử đầu tiên.** Bảng 4.23 và Hình 4.7(b) theo dõi kết quả sửa lỗi trong chính nhật ký lượt chạy L4 của cả ba mô hình.

**Bảng 4.23.** Số câu sai lúc đầu, số câu sửa đúng, số câu sửa hỏng và tỷ lệ cứu được của L4 theo trạng thái lần thử đầu trên ViBIRD dev.

| Mô hình | Trạng thái lần đầu | Sai lúc đầu | Sửa đúng | Sửa hỏng | Tỷ lệ cứu (%) |
|---|---|---:|---:|---:|---:|
| Qwen2.5-Coder-7B (A) | SQL lỗi / Quá hạn | 172 *(171 + 1)* | 36 | 0 | 20,9 |
| | Trả về rỗng (`empty`) | 135 | 19 | 0 | 14,1 |
| | Toàn `NULL` (`null`) | 45 | 4 | 0 | 8,9 |
| | Có dữ liệu (`ok`, không phản hồi) | 450 | 0 | 0 | 0,0 |
| Gemma 4 E4B (A) | SQL lỗi / Quá hạn | 98 *(96 + 2)* | 33 | 0 | **33,7** |
| | Trả về rỗng (`empty`) | 141 | 44 | 0 | **31,2** |
| | Toàn `NULL` (`null`) | 32 | 7 | 0 | **21,9** |
| | Có dữ liệu (`ok`, không phản hồi) | 479 | 0 | 0 | 0,0 |
| Qwen2.5-Coder-7B SFT (B) | SQL lỗi | 77 | 19 | 0 | 24,7 |
| | Trả về rỗng (`empty`) | 136 | 30 | 0 | 22,1 |
| | Toàn `NULL` (`null`) | 46 | 5 | 0 | 10,9 |
| | Có dữ liệu (`ok`, không phản hồi) | 468 | 0 | 0 | 0,0 |

Ba điểm nhất quán trên cả ba hàng:
- **Không làm hỏng bất kỳ câu đúng nào (0 sửa hỏng) và chạm đúng mức trần oracle:** EX nộp cuối bằng đúng EX trần (tỷ lệ câu có ít nhất một lần thử đúng trong trace): 51,56% ở Qwen gốc, 56,58% ở Gemma 4 và 56,13% ở Qwen SFT. Quy tắc chọn câu nộp ở Thuật toán 3.1 không bỏ lỡ một lần sửa đúng nào trên ViBIRD dev.
- **SFT cải thiện năng lực tự tiếp thu phản hồi của chính Qwen2.5-Coder:** Tỷ lệ cứu nhóm `SQL lỗi` tăng từ 20,9% (Qwen gốc) lên 24,7% (SFT) và tỷ lệ cứu nhóm `Trả về rỗng` tăng từ 14,1% lên 22,1% (dù có thêm khác biệt mô tả cột ở Điều kiện B).
- **Cả hai nhánh `error` và `empty` đều đóng góp đáng kể:** Suy ra từ nhật ký L4, riêng kích hoạt `error` (2 vòng) mang lại +2,35 điểm cho Qwen gốc (47,72 → 50,07%, 36 câu), +2,08 điểm cho Gemma 4 (51,11 → 53,19%, 32 câu) và +1,24 điểm cho SFT (52,61 → 53,85%, 19 câu); mở rộng sang `empty`/`null` với gợi ý giá trị cộng thêm tương ứng +1,49, +3,39 và +2,28 điểm nữa.

**Thí nghiệm loại bỏ thành phần thông điệp trên ViBIRD dev (Điều kiện A).** Để cô lập đóng góp của thông báo lỗi thuần, gợi ý giá trị và gợi ý schema, bốn biến thể của L4 được chạy lại trong **cùng một phiên máy** (Bảng 4.24 và Hình 4.5(b)).

**Bảng 4.24.** Ablation nội dung thông điệp phản hồi trên ViBIRD dev (chạy cùng phiên máy, Điều kiện A). Các cột McNemar ghi `chỉ biến thể sau đúng / chỉ biến thể trước đúng` và giá trị $p$.

| Mô hình | Zero-shot | Không gợi ý | + Schema | + Giá trị | **Cả hai** | Không gợi ý vs ZS | + Giá trị vs Không gợi ý | Cả hai vs + Giá trị |
|---|---:|---:|---:|---:|---:|---|---|---|
| Qwen2.5-Coder | 47,59 | 50,33 | 50,78 | 51,37 | **51,89** | 47/5 (**<0,001**) | 20/4 (**0,002**) | 12/4 (0,077) |
| Gemma 4 E4B | 51,37 | 55,22 | 55,67 | 56,39 | **56,91** | 62/3 (**<0,001**) | 26/8 (**0,003**) | 11/3 (0,057) |

*Ghi chú: Do vLLM không hoàn toàn tất định giữa các phiên, bản "Cả hai" chạy lại trong phiên ablation này cao hơn 0,33 điểm so với Bảng 4.14 (51,89 vs 51,56 và 56,91 vs 56,58); mọi so sánh McNemar trong bảng đều so trong cùng phiên.*

Phân rã cho thấy trật tự đóng góp rất rõ trên ViBIRD dev:
1. **Thông báo lỗi/rỗng thuần (không gợi ý)** đã đem lại phần lớn mức tăng (+2,74 điểm ở Qwen và +3,85 điểm ở Gemma 4, $p < 0{,}001$).
2. **Gợi ý giá trị** là thành phần bổ sung hiệu quả nhất, cộng thêm chắc chắn **+1,04 điểm (Qwen, $p = 0{,}002$)** và **+1,17 điểm (Gemma 4, $p = 0{,}003$)**, và tiếp tục giữ nguyên hiệu lực có ý nghĩa khi thêm vào bản đã có gợi ý schema (20/3, $p = 0{,}001$ ở Qwen; 25/6, $p = 0{,}001$ ở Gemma 4). Phân tích gán gợi ý (`hint_attribution`) trên ViBIRD dev giải thích cơ chế này: ở nhóm lần đầu trả về rỗng/NULL, khi thông điệp **có gợi ý giá trị**, tỷ lệ sửa đúng đạt **18,8%** ở Qwen (19/101), **36,7%** ở Gemma 4 (40/109) và **28,6%** ở SFT (34/119); còn khi **không có gợi ý**, tỷ lệ sửa đúng tụt xuống chỉ còn **5,3%** (4/76), **17,5%** (11/63) và **3,1%** (2/64).
3. **Gợi ý schema** đóng góp đều đặn thêm **+0,52 điểm** trên cả hai mô hình khi cộng vào bản đã có gợi ý giá trị (12/4, $p = 0{,}077$ ở Qwen; 11/3, $p = 0{,}057$ ở Gemma 4 — sát ngưỡng ý nghĩa 0,05 vì số câu lỗi tên cột trên dev ít hơn trên tổng tập).

### 4.6.2. Phân tích theo độ khó và loại câu SQL

Bảng 4.25 và Hình 4.7(a) so sánh hiệu quả của phản hồi thực thi L4 theo ba mức độ khó chính thức của BIRD (`simple`, `moderate`, `challenging`).

**Bảng 4.25.** EX (%) theo độ khó trên ViBIRD dev (L0 và L4 cho cả ba hàng).

| Mô hình | Điều kiện | Phương pháp | Dễ (`simple`, 925) | Trung bình (`moderate`, 464) | Khó (`challenging`, 145) |
|---|---|---|---:|---:|---:|
| Qwen2.5-Coder-7B | A | Zero-shot (L0) | 55,14 | 37,28 | 32,41 |
| | | + Phản hồi (L4) | 59,03 | 40,52 | 39,31 |
| | | $\Delta$ (L4 − L0) | +3,89 | +3,24 | **+6,90** |
| Gemma 4 E4B | A | Zero-shot (L0) | 57,30 | 44,61 | 35,17 |
| | | + Phản hồi (L4) | 62,05 | 49,78 | 43,45 |
| | | $\Delta$ (L4 − L0) | +4,75 | +5,17 | **+8,28** |
| Qwen2.5-Coder-7B SFT | B | SFT L0 | 59,46 | 46,34 | 28,97 |
| | | SFT + L4 | **62,16** | **50,86** | 34,48 |
| | | $\Delta$ (L4 − L0) | +2,70 | +4,53 | **+5,52** |

![Phân tích theo độ khó và tỷ lệ cứu lỗi theo trạng thái lần đầu](hinh/hinh-4-7-do-kho-va-loi-thuc-thi.png)

**Hình 4.7.** (a) EX theo ba mức độ khó của BIRD trên ViBIRD dev; (b) Tỷ lệ L4 cứu thành công các câu thất bại ở lần thử đầu theo trạng thái `SQL lỗi`, `Trả về rỗng` và `Toàn NULL`.

Một kết quả rất đồng nhất trên cả ba hàng là **phản hồi thực thi giúp mạnh nhất ở nhóm câu hỏi khó (`challenging`)**: +6,90 điểm ở Qwen gốc, +8,28 điểm ở Gemma 4 và +5,52 điểm ở Qwen SFT (gần gấp đôi mức tăng ở nhóm dễ). Câu hỏi khó thường có truy vấn dài, nhiều phép `JOIN` và nhiều điều kiện lọc chuỗi, nên dễ dính lỗi tên cột hoặc sai dạng giá trị — đúng hai điểm mạnh của gợi ý schema và gợi ý giá trị. Đặc biệt, trên mô hình SFT, nơi nhóm `challenging` bị giảm so với Base ở L0 (còn 28,97%), phản hồi L4 kéo ngược nhóm này tăng thêm +5,52 điểm lên 34,48%, đồng thời đưa hai nhóm `simple` (62,16%) và `moderate` (50,86%) lên mức cao nhất trong toàn bảng.

Theo loại câu SQL (`sql_class`, bảng đầy đủ ở Phụ lục C), nhóm `JOIN` chiếm tỷ trọng lớn nhất (843/1.534 câu) ghi nhận mức tăng rõ rệt nhất ở cả ba hàng: Qwen gốc 49,11% → 53,38% (+4,27), Gemma 4 52,19% → 57,30% (+5,11) và SFT L0 54,33% (458/843) → SFT L4 **58,36%** (492/843, +4,03). Nhóm `JOIN_ORDER` (160 câu) ở Gemma 4 tăng tới +10,00 điểm (45,62% → 55,62%).

### 4.6.3. Phân tích lỗi thực thi tự động

Bảng 4.26 thống kê chi tiết toàn bộ các câu SQL nộp cuối không thực thi được trên SQLite ở L0 và L4 trên ViBIRD dev.

**Bảng 4.26.** Phân rã số câu SQL nộp cuối báo lỗi thực thi trên ViBIRD dev (1.534 câu).

| Loại lỗi SQLite | Qwen gốc (L0 → L4) | Gemma 4 gốc (L0 → L4) | Qwen SFT (L0 → L4) |
|---|---:|---:|---:|
| `no such column` (sai tên cột) | 146 → 18 | 78 → 9 | *(68 ở L0)* → phần lớn trong 16 lỗi |
| `no such table` (sai tên bảng) | 8 → 2 | 3 → 0 | — |
| `ambiguous column` (cột mơ hồ) | 7 → 0 | 2 → 0 | — |
| `misuse of aggregate` (sai hàm gộp) | 5 → 1 | 2 → 1 | — |
| `no such function` (hàm không tồn tại) | 4 → 0 | 4 → 0 | — |
| `syntax error` / `incomplete input` | 1 → 0 | 8 → 2 | — |
| `timeout` / lỗi khác | 1 → 1 | 3 → 1 | 0 *(không timeout)* |
| **Tổng câu SQL không chạy được** | **172 → 22 (−87,2%)** | **100 → 13 (−87,0%)** | **77 → 16 (−79,2%)** |

Ở zero-shot (Điều kiện A), lỗi `no such column` chiếm áp đảo: **84,9%** (146/172) tổng lỗi thực thi của Qwen2.5-Coder và **78,0%** (78/100) của Gemma 4. Sau khi áp dụng phản hồi L4, tổng số câu SQL không chạy được giảm **79–87%** trên cả ba mô hình, chỉ còn 13–22 câu trên toàn bộ 1.534 câu dev (tỷ lệ lỗi xuống 0,85–1,43%). Riêng trên mô hình SFT (Điều kiện B), bước tinh chỉnh đã tự cắt giảm hơn một nửa số lỗi SQL so với Base đối chứng (163 → 77 câu), và L4 tiếp tục cắt tiếp gần 80% số lỗi còn lại (77 → 16 câu).

Tuy nhiên, phân tích trạng thái lần thử đầu cũng chỉ rõ **giới hạn cấu trúc của phản hồi thực thi lúc suy luận**: phần lớn câu còn sai sau L4 là những câu có lần thử đầu chạy thành công và trả về dữ liệu (`ok`) nên không bao giờ kích hoạt vòng sửa:
- Qwen2.5-Coder-7B gốc (A): **450 / 743** câu còn sai (**60,6%**);
- Gemma 4 E4B gốc (A): **479 / 666** câu còn sai (**71,9%**);
- Qwen2.5-Coder-7B SFT (B): **468 / 673** câu còn sai (**69,5%**).

Đây là các lỗi về mặt ngữ nghĩa (chọn sai cột có thật, hiểu sai điều kiện lọc hoặc phép đếm/gộp nhóm) mà chỉ kiểm tra khả năng thực thi SQLite không thể phát hiện nếu thiếu đáp án chuẩn.

### 4.6.4. Khoảng cách ngôn ngữ tiếng Việt – tiếng Anh

Để lượng hóa riêng ảnh hưởng của tiếng Việt so với tiếng Anh gốc của BIRD (RQ1), hai mô hình gốc ở Điều kiện A được chạy đối chứng bằng câu hỏi và kiến thức ngoài tiếng Anh gốc trên đúng 1.534 câu và 11 cơ sở dữ liệu ViBIRD dev (Bảng 4.27 và Hình 4.8(a)).

**Bảng 4.27.** So sánh EX (%) giữa câu hỏi tiếng Việt (ViBIRD) và câu hỏi tiếng Anh gốc (BIRD) trên cùng 1.534 câu dev (Điều kiện A, McNemar hai phía).

| Mô hình | Phương pháp | EX tiếng Việt (%) | EX tiếng Anh (%) | Khoảng cách (Anh − Việt) | McNemar $p$ |
|---|---|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | Zero-shot (L0) | 47,59 | 52,80 | +5,22 | **< 0,001** |
| | Phản hồi thực thi (L4) | 51,56 | 57,30 | +5,74 | **< 0,001** |
| Gemma 4 E4B | Zero-shot (L0) | 51,37 | 54,56 | +3,19 | **0,001** |
| | Phản hồi thực thi (L4) | **56,58** | **59,52** | +2,93 | **0,003** |

Ba nhận xét chính từ đối chứng ngôn ngữ:
1. **Khoảng cách ngôn ngữ có ý nghĩa thống kê ở cả bốn tổ hợp:** Câu hỏi tiếng Việt thua câu hỏi tiếng Anh **5,2–5,7 điểm EX** ở Qwen2.5-Coder-7B và **2,9–3,2 điểm EX** ở Gemma 4 E4B ($p \le 0{,}003$). Gemma 4 xử lý câu hỏi tiếng Việt cân bằng hơn so với Qwen2.5-Coder (khoảng cách hẹp hơn khoảng 2–2,8 điểm).
2. **Phản hồi thực thi mang lại mức tăng tương đương cho cả hai ngôn ngữ:** Ở tiếng Việt là +3,97 và +5,21 điểm; ở tiếng Anh là +4,50 và +4,96 điểm. Vì vậy, phản hồi thực thi không tự xóa khoảng cách ngôn ngữ (vì lỗi nối ngữ nghĩa tiếng Việt – tên cột tiếng Anh chủ yếu rơi vào nhóm chạy ra dữ liệu nhưng sai), nhưng **giúp bù lại toàn bộ hoặc phần lớn khoảng cách so với mốc zero-shot tiếng Anh**: Gemma 4 tiếng Việt + L4 đạt **56,58%**, vượt mức zero-shot tiếng Anh của chính nó (54,56%); Qwen2.5-Coder tiếng Việt + L4 đạt 51,56%, áp sát zero-shot tiếng Anh (52,80%).
3. **Liên hệ với kiểm tra EDA tự động:** Kiểm tra hình thức tự động bản dịch ở mục 4.1.3 chỉ đánh dấu 1,30% (20/1.534, KTC 95%: 0,85–2,01%) câu ViBIRD dev có lỗi bề mặt (chữ Hán, đoạn SQL, mất giá trị lọc trong evidence). Mặc dù kiểm tra hình thức không bắt được mọi lỗi dịch nghĩa tinh vi, tỷ lệ nhỏ này cho thấy khoảng cách 2,9–5,7 điểm EX bắt nguồn chủ yếu từ khả năng liên kết ngôn ngữ chéo của mô hình cỡ nhỏ khi câu hỏi tiếng Việt phải ánh xạ sang tên bảng/cột và giá trị tiếng Anh.

### 4.6.5. Phân tích chi phí suy luận và chi phí huấn luyện

Bảng 4.28 tổng hợp đầy đủ chi phí suy luận trên ViBIRD dev cho cả thang L0–L4 và few-shot, đặt cạnh hiệu quả thu được trên Hình 4.8(b).

**Bảng 4.28.** Chi phí suy luận trung bình cho một câu hỏi trên ViBIRD dev (1.534 câu).

| Mô hình (Điều kiện) | Cấu hình | EX (%) | Lần gọi / câu | Token vào / câu | Token ra / câu | Tổng token / câu | Token / câu sửa đúng ròng | Thời gian chờ TB (s/câu) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5-Coder (A) | L0 zero-shot | 47,59 | 1,00 | 961,4 | 56,4 | 1.017,8 | — | 6,55 |
| | Few-shot (`random-k3`) | 44,78 | 1,00 | 1.323,0 | 57,0 | 1.380,0 | *(âm)* | — |
| | L1 tự xem mọi câu | 46,61 | 2,25 | 2.393,7 | 230,0 | 2.623,7 | *(âm)* | 23,33 |
| | L2 tự xem chọn lọc | 48,50 | 1,29 | 1.306,7 | 103,6 | 1.410,3 | 166.417 | 10,55 |
| | L3 tín hiệu sai | 49,15 | 1,30 | 1.297,4 | 77,3 | 1.374,7 | 91.683 | 8,65 |
| | **L4 phản hồi đầy đủ** | **51,56** | **1,30** | **1.319,2** | **78,9** | **1.398,1** | **36.351** | **9,22** |
| Gemma 4 E4B (A) | L0 zero-shot | 51,37 | 1,00 | 1.094,4 | 76,5 | 1.170,9 | — | 5,28 |
| | Few-shot (`random-k3`) | 48,57 | 1,00 | 1.478,1 | 72,1 | 1.550,2 | *(âm)* | — |
| | L1 tự xem mọi câu | 53,46 | 2,28 | 2.752,7 | 181,1 | 2.933,8 | 132.364 | 13,82 |
| | L2 tự xem chọn lọc | 53,26 | 1,22 | 1.390,2 | 98,7 | 1.488,9 | 73.674 | 7,53 |
| | L3 tín hiệu sai | 54,63 | 1,26 | 1.434,8 | 102,2 | 1.537,0 | 47.157 | 7,18 |
| | **L4 phản hồi đầy đủ** | **56,58** | **1,24** | **1.423,3** | **98,5** | **1.521,8** | **27.792** | **7,20** |
| Qwen2.5-Coder (B) | Base đối chứng L0 | 47,13 | 1,00 | 1.918,7 | 55,3 | 1.974,0 | — | 7,62 *(1 luồng)* |
| Qwen2.5-Coder SFT (B) | SFT L0 | 52,61 | 1,00 | 1.918,7 | 53,2 | 1.971,9 | — | 19,15 *(2 luồng chờ)* |
| | SFT L1 | 51,76 | 2,10 | 4.217,1 | 112,6 | 4.329,7 | *(âm)* | 42,88 |
| | SFT L2 | 52,80 | 1,19 | 2.321,1 | 64,7 | 2.385,8 | 1.219.938 | 24,25 |
| | SFT L3 | 52,80 | 1,19 | 2.310,2 | 64,4 | 2.374,6 | 1.214.215 | 22,33 |
| | **SFT + L4** | **56,13** | **1,21** | **2.371,4** | **65,9** | **2.437,3** | **69.238** | **23,47** |

*Ghi chú: Token đếm theo tokenizer riêng của từng mô hình. Thời gian chờ TB gồm thời gian xếp hàng (64 luồng trên vLLM L4 ở Điều kiện A; 2 luồng gọi máy chủ tuần tự T4 ở Điều kiện B nên cao hơn gấp đôi thời gian sinh thuần 9,89 s/câu ở Bảng 4.20); dùng tổng token/câu để so chi phí tính toán.*

![Khoảng cách ngôn ngữ Việt–Anh và đánh đổi EX theo chi phí token](hinh/hinh-4-8-viet-anh-va-chi-phi.png)

**Hình 4.8.** (a) So sánh EX tiếng Việt và tiếng Anh gốc trên ViBIRD dev (Điều kiện A); (b) Đường đánh đổi Độ chính xác (EX) theo tổng token trung bình mỗi câu dọc theo thang L0–L4 cho cả ba mô hình.

Bốn điểm nổi bật về hiệu quả chi phí:
- **L4 tối ưu nhất về biên hiệu quả chi phí (Pareto) trên mọi mô hình:** So với L0, L4 chỉ tăng tổng token thêm **+37,4%** (Qwen gốc), **+30,0%** (Gemma 4) và **+23,6%** (Qwen SFT), nhưng đạt hiệu suất mỗi câu sửa đúng ròng tốt hơn hẳn L2 và L3 (27.792–69.238 token/câu sửa đúng ròng so với 47.157–1.219.938 ở L2/L3).
- **L4 rẻ hơn cả few-shot trên ViBIRD dev:** Few-shot `random-k3` tăng token đầu vào trên **mọi** câu hỏi (+361,6 token ở Qwen và +383,7 token ở Gemma 4), làm tổng token gần bằng hoặc vượt L4 (1.380 và 1.550 token/câu) nhưng lại giảm EX 2,8 điểm.
- **L1 lãng phí nặng nhất:** Gọi lại mọi câu đẩy tổng token tăng gấp 2,2–2,6 lần (2.624–4.330 token/câu) mà làm giảm EX ở Qwen gốc và SFT.
- **Chi phí huấn luyện SFT QLoRA một lần ở mức chấp nhận được:** Bảng 4.29 tóm tắt tài nguyên thực đo của toàn bộ phiên huấn luyện QLoRA trên 1 × NVIDIA A100 80 GB (Modal).

**Bảng 4.29.** Tài nguyên thực đo của phiên huấn luyện SFT QLoRA (`Qwen2.5-Coder-7B-Instruct`, 2 epoch, 8.162 mẫu).

| Chỉ số vận hành | Giá trị thực đo |
|---|---|
| GPU & tham số huấn luyện | 1 × NVIDIA A100-SXM4-80GB (Modal); 40.370.176 tham số LoRA (0,53%) |
| Tổng token đã xử lý / token tính loss | 37.606.420 token vào / 933.590 token SQL+EOS (2,5%) |
| Thời gian train (1.022 step) / tốc độ TB | 5,81 giờ (forward + backward 5,76 giờ; nạp dữ liệu 2,6 phút) / 1.847 token/giây |
| Thời gian đánh giá & sao lưu trong phiên | Đo tune loss 13 lần: 23,0 phút; chấm EX tune: 98,2 phút; checkpoint + backup: 11,3 phút |
| Tổng thời gian phiên chạy (mở → đóng) | 8,67 giờ |
| Bộ nhớ & công suất GPU | Peak VRAM allocated 20,8 GiB; mức dùng GPU TB 95% (103 lần đo); công suất TB 352 W |

## 4.7. So sánh với các công trình đã công bố

Bảng 4.30 đặt kết quả của đề tài trong bối cảnh các công trình tiêu biểu đã công bố trên bộ chuẩn **BIRD dev** (1.534 câu, cùng định nghĩa EX theo tập dòng kết quả). Do chưa có nhiều công trình công bố bảng điểm đầy đủ trên bản tiếng Việt **ViBIRD dev** với mô hình mở ≤10B (nghiên cứu gần nhất của Dinh & Tran, 2026 chủ yếu tập trung vào chiến lược chọn ví dụ few-shot ViR²), bảng so sánh đồng thời đưa cả hai mốc tiếng Anh đối chứng và tiếng Việt của đề tài để đối chiếu khách quan.

**Bảng 4.30.** Đối chiếu kết quả EX (%) trên BIRD dev / ViBIRD dev (1.534 câu) với các công trình đã công bố.

| Công trình / Hệ thống | Ngôn ngữ câu hỏi | Mô hình nền (kích thước) | Phương pháp chính | EX dev (%) |
|---|---|---|---|---:|
| BIRD vanilla (Li et al., 2023) | Tiếng Anh | GPT-4 (thương mại) | Zero-shot + evidence | 46,35 |
| DIN-SQL (Pourreza & Rafiei, 2023) | Tiếng Anh | GPT-4 (thương mại) | Phân rã 4 bước + tự sửa theo luật | 50,72 |
| DAIL-SQL (Gao et al., 2024) | Tiếng Anh | GPT-4 (thương mại) | Chọn ví dụ few-shot theo cấu trúc SQL | 54,76 |
| CodeS-7B SFT (Li et al., 2024) | Tiếng Anh | CodeS-7B (mở, 7B) | Tiền huấn luyện SQL + lọc schema + SFT | 57,00 |
| SQL-R1 (Ma et al., 2025) | Tiếng Anh | Qwen2.5-Coder-7B (mở, 7B) | Học tăng cường RL + suy luận dài | 67,10 |
| Arctic-Text2SQL-R1 (Yao et al., 2025) | Tiếng Anh | Mô hình mở 32B | GRPO phần thưởng thực thi + suy luận dài | 70,47 |
| **Đề tài này — đối chứng tiếng Anh (A)** | **Tiếng Anh** | **Qwen2.5-Coder-7B (7,6B)** | **Zero-shot + Phản hồi thực thi L4 (tắt thinking)** | **57,30** |
| **Đề tài này — đối chứng tiếng Anh (A)** | **Tiếng Anh** | **Gemma 4 E4B (4,5B hiệu dụng)** | **Zero-shot + Phản hồi thực thi L4 (tắt thinking)** | **59,52** |
| **Đề tài này — tiếng Việt (Điều kiện A)** | **Tiếng Việt** | **Qwen2.5-Coder-7B (7,6B)** | **Zero-shot + Phản hồi thực thi L4 (tắt thinking)** | **51,56** |
| **Đề tài này — tiếng Việt (Điều kiện A)** | **Tiếng Việt** | **Gemma 4 E4B (4,5B hiệu dụng)** | **Zero-shot + Phản hồi thực thi L4 (tắt thinking)** | **56,58** |
| **Đề tài này — tiếng Việt (Điều kiện B)** | **Tiếng Việt** | **Qwen2.5-Coder-7B SFT (7,6B NF4)** | **QLoRA SFT + mô tả cột + Phản hồi L4** | **56,13** |

*Lưu ý khi đối chiếu:* Các công trình trên khác nhau đáng kể về ngôn ngữ câu hỏi (tiếng Anh vs tiếng Việt), kích thước mô hình (4,5B–7,6B chạy trên 1 GPU so với GPT-4 hay 32B), chế độ sinh (tắt thinking so với chuỗi suy luận dài tốn nhiều nghìn token/câu ở SQL-R1 và Arctic-Text2SQL-R1) và kỹ thuật lọc lược đồ đầu vào. Dù vậy, bảng đối chiếu cho thấy hai nhận định có giá trị thực tiễn:

1. Ở cùng bài toán tiếng Anh, chỉ với mô hình mở gọn nhẹ (4,5B–7,6B hiệu dụng, tắt chế độ suy nghĩ) và vòng phản hồi thực thi gọn nhẹ trung bình 1,21–1,24 lần gọi/câu, hệ thống đạt **57,30–59,52% EX**, vượt các hệ thống prompt đa bước trên GPT-4 đời đầu (DIN-SQL 50,72%, DAIL-SQL 54,76%) và tương đương CodeS-7B SFT (57,00%).
2. Ở bài toán khó hơn là **Text-to-SQL tiếng Việt (ViBIRD)**, tổ hợp QLoRA SFT + phản hồi L4 (**56,13%**) và Gemma 4 E4B + phản hồi L4 (**56,58%**) thu hẹp mạnh khoảng cách với các mốc chuẩn tiếng Anh và vẫn giữ khoảng trống rõ rệt so với nhóm học tăng cường có suy luận dài (67–70% tiếng Anh), gợi mở trực tiếp hướng phát triển ở Chương Kết luận.

---

# Chương 5. Ứng dụng minh họa ViSQL

Để kiểm chứng khả năng tích hợp cơ chế phản hồi thực thi vào một quy trình tra cứu dữ liệu thực tế cho người dùng cuối, chúng tôi xây dựng ứng dụng web cục bộ **ViSQL** trong thư mục `demo/` của kho mã nguồn. Ứng dụng cho phép người dùng nhập câu hỏi tiếng Việt tự do trên cơ sở dữ liệu SQLite, quan sát song song truy vấn khởi tạo (không phản hồi) với truy vấn sau khi sửa bằng phản hồi thực thi, và theo dõi toàn bộ nhật ký từng vòng thực thi theo thời gian thực.

## 5.1. Kiến trúc hệ thống và cơ chế an toàn

ViSQL được thiết kế theo kiến trúc gọn nhẹ hai tầng chạy cục bộ, ưu tiên tái sử dụng trực tiếp toàn bộ thành phần lõi của hệ thống thực nghiệm thay vì viết lại logic tách rời:

- **Tầng máy chủ ứng dụng (`demo/__main__.py`, `demo/service.py`):** sử dụng máy chủ HTTP đa luồng tích hợp sẵn của Python (`ThreadingHTTPServer`) lắng nghe trên địa chỉ loopback `127.0.0.1:8765`. Các yêu cầu gửi tới mô hình được tuần tự hóa qua một khóa đồng bộ (`threading.Lock`) để phù hợp với suy luận cục bộ trên một máy cá nhân. Backend gọi trực tiếp `vitext2sql.prompts.SYSTEM`, `vitext2sql.feedback.FeedbackConfig`, hai hàm phương pháp `vitext2sql.methods.zero_shot` và `vitext2sql.methods.exec_feedback`, cùng bộ thực thi `vitext2sql.executor.execute`. Nhờ vậy, thông điệp phản hồi, gợi ý giá trị và gợi ý schema trong ứng dụng trùng khớp hoàn toàn với cấu hình L4 đã đánh giá ở Chương 4.
- **Tầng giao diện người dùng (`demo/static/index.html`, `app.js`, `style.css`):** xây dựng bằng HTML, CSS và JavaScript thuần không phụ thuộc thư viện bên thứ ba, giao tiếp với backend qua API JSON. Mọi giá trị ô kết quả đều được định dạng an toàn trước khi hiển thị (giới hạn chuỗi dài tối đa 800 ký tự, hiển thị kích thước cho dữ liệu nhị phân `BLOB`, định dạng số theo chuẩn tiếng Việt `vi-VN`).
- **Tầng phục vụ mô hình ngôn ngữ lớn:** ứng dụng hỗ trợ hai chế độ kết nối linh hoạt thông qua giao thức tương thích OpenAI API:
  1. *Chế độ cục bộ mặc định trên Apple Silicon:* tự khởi chạy tiến trình `mlx_lm.server` trên loopback và nạp bản trọng số `Qwen/Qwen2.5-Coder-3B-Instruct` (revision cố định `488639f1ff808d1d3d0ba301aef8c11461451ec5`, định dạng BF16) từ bộ nhớ đệm nội bộ. Khi dừng ứng dụng bằng `Ctrl+C`, máy chủ tự đóng tiến trình MLX đi kèm.
  2. *Chế độ kết nối endpoint bên ngoài:* khi đặt biến môi trường `VISQL_MODEL_URL` (cùng tùy chọn `VISQL_MODEL`, `VISQL_MODEL_API_KEY` và `VISQL_MODEL_LABEL`), backend chuyển hướng trực tiếp tới máy chủ vLLM hoặc endpoint bất kỳ đang phục vụ mô hình 7B–8B hay mô hình đã tinh chỉnh SFT.

Về an toàn thực thi, mọi câu SQL do mô hình sinh ra trong `QuerySession.run_sql` phải đi qua hai lớp bảo vệ trước khi trả kết quả lên giao diện: lớp thứ nhất kiểm tra biểu thức chính quy bắt buộc truy vấn phải mở đầu bằng `SELECT` hoặc `WITH` (nếu vi phạm sẽ trả lỗi từ chối thực thi ngay mà không gửi xuống SQLite); lớp thứ hai thực thi qua `vitext2sql.executor.execute` với cờ `select_only=True`, mở kết nối SQLite ở chế độ chỉ đọc (`mode=ro`), khóa thời gian tối đa 5 giây và cắt số dòng trả về tối đa 100 dòng.

**Bảng 5.1.** Các tham số vận hành mặc định của ứng dụng minh họa ViSQL.

| Thành phần | Giá trị mặc định | Ghi chú cài đặt |
|---|---|---|
| Địa chỉ máy chủ | `127.0.0.1:8765` | Chạy cục bộ trên loopback (`ThreadingHTTPServer`) |
| Mô hình cục bộ mặc định | `Qwen/Qwen2.5-Coder-3B-Instruct` (BF16) | Revision `488639f1…`, tự khởi chạy qua `mlx_lm.server` |
| Endpoint tùy chọn | `VISQL_MODEL_URL` + `VISQL_MODEL` | Giao thức tương thích OpenAI (`/v1`), timeout gọi API 90 s |
| Giải mã sinh SQL | `temperature = 0`, `max_tokens = 512` | Giải mã tham lam, không chèn dòng mẫu (`sample_rows = 0`) |
| Phản hồi thực thi | `FeedbackConfig()` (L4, tối đa 2 vòng sửa) | Kích hoạt trên lỗi, quá giờ, rỗng, toàn `NULL`; bật đủ hai gợi ý |
| Giới hạn thực thi SQL | `select_only=True`, timeout 5,0 s, tối đa 100 dòng | Giới hạn độ dài câu hỏi đầu vào 1.500 ký tự |

## 5.2. Giao diện và luồng sử dụng minh họa

Giao diện của ViSQL (`ViSQL — Tra cứu dữ liệu`) được tổ chức theo bố cục hai cột nhằm giúp người dùng vừa quan sát trực tiếp cấu trúc dữ liệu, vừa đối chiếu quá trình tự sửa của mô hình:

- **Thanh bên (cột phải):** cung cấp bộ chọn **Cơ sở dữ liệu**, khu vực mở rộng **Metadata schema** (liệt kê từng bảng cùng tên cột, kiểu dữ liệu, ràng buộc `NOT NULL`, khóa chính và khóa ngoại đọc động từ `PRAGMA table_info` và `PRAGMA foreign_key_list`) và danh sách **Câu hỏi mẫu** cho phép bấm điền nhanh. Ứng dụng cấu hình sẵn hai cơ sở dữ liệu lấy từ tập ViBIRD train:
  1. **Đoàn tàu (`trains`):** lưu thông tin các đoàn tàu, hướng chạy và các toa tàu, kèm ba câu hỏi mẫu: *"Có bao nhiêu đoàn tàu?"*, *"Có bao nhiêu đoàn tàu chạy theo hướng đông?"*, và *"Có bao nhiêu toa trên đoàn tàu số 1?"*.
  2. **Cửa hàng bán lẻ (`retail_world`):** lưu sản phẩm, nhà cung cấp, khách hàng và đơn hàng, kèm hai câu hỏi mẫu: *"Có bao nhiêu sản phẩm?"* và *"Liệt kê tên các sản phẩm có nhà cung cấp ở Nhật Bản."*.
- **Vùng làm việc chính (cột trái):** gồm ô nhập câu hỏi tiếng Việt, công tắc bật/tắt **Tự sửa SQL** (`repair`), nút **Chạy truy vấn**, và vùng kết quả chia thành ba tab:
  1. **Kết quả:** hiển thị câu SQL cuối cùng được chọn nộp, nhãn trạng thái thực thi (`Đã thực thi`, `0 dòng`, `Kết quả chỉ có NULL`, `SQL gặp lỗi`, hoặc `Hết thời gian`), thời gian chạy và bảng dữ liệu trả về từ SQLite.
  2. **So sánh SQL:** đặt câu SQL ở lần sinh đầu tiên (tương ứng nhánh đối chứng zero-shot L0) cạnh câu SQL cuối cùng sau các vòng phản hồi thực thi, kèm bảng kết quả của từng nhánh để người dùng thấy ngay sự khác biệt do vòng sửa mang lại.
  3. **Nhật ký thực thi:** ghi lại trọn vẹn tiến trình từng lần thử (`attempts`) và từng lời gọi mô hình (`calls`), bao gồm câu SQL sinh ra, thông báo phản hồi SQLite, nội dung gợi ý giá trị hoặc gợi ý schema đã gửi ngược cho mô hình, cũng như lý do dừng vòng lặp (`Hoàn tất thực thi`, `Mô hình trả lại cùng SQL`, `Mô hình quay lại SQL đã thử`, hoặc `Đã dùng số vòng sửa cho phép`).

Một kịch bản minh họa điển hình cho tác dụng của phản hồi thực thi trên tiếng Việt là chọn cơ sở dữ liệu **Đoàn tàu (`trains`)**, bật **Tự sửa SQL**, và chạy câu hỏi mẫu *"Có bao nhiêu đoàn tàu chạy theo hướng đông?"*. Trong cơ sở dữ liệu gốc tiếng Anh, cột `direction` lưu các chuỗi `'east'` và `'west'`. Nếu ở lần sinh đầu mô hình viết điều kiện lọc bằng tiếng Việt (chẳng hạn `direction = 'đông'`) hoặc sai định dạng chữ hoa/thường, câu truy vấn vẫn hợp lệ về mặt cú pháp nhưng không khớp bản ghi nào (hoặc trả về kết quả rỗng khi lọc danh sách). Với các câu lọc trả về 0 dòng, bộ gợi ý giá trị tự động dò cột `direction` trên SQLite, gửi lại các giá trị lưu trữ thực tế (`'east'`, `'west'`) cho mô hình ở vòng tiếp theo để sửa truy vấn, và toàn bộ bước đối chiếu này hiển thị rõ trên hai tab **So sánh SQL** và **Nhật ký thực thi**.

Một điểm thiết kế quan trọng của giao diện là phân tách rạch ròi giữa *khả năng thực thi* và *độ đúng ngữ nghĩa*. Như đã lưu ý trong tài liệu vận hành `demo/README.md`, thẻ trạng thái **Đã thực thi** (`ok`) chỉ xác nhận câu SQL không gặp lỗi cú pháp và trả về dữ liệu hợp lệ trên SQLite. Do hệ thống không có SQL chuẩn tại thời điểm sử dụng thực tế, người dùng vẫn cần đối chiếu bảng kết quả và truy vấn hiển thị để xác nhận câu trả lời đúng với ý định hỏi.

## 5.3. Giới hạn của ứng dụng minh họa

Với vai trò là bản nguyên mẫu kiểm chứng luồng phản hồi thực thi, ViSQL còn bốn giới hạn kỹ thuật cần lưu ý:

1. **Chênh lệch năng lực mô hình cục bộ:** chế độ chạy mặc định trên máy cá nhân dùng `Qwen2.5-Coder-3B-Instruct` (3B tham số) để đảm bảo khởi động nhanh và vừa bộ nhớ laptop, nhỏ hơn đáng kể so với hai mô hình 7B–8B (`Qwen2.5-Coder-7B-Instruct`, `Gemma 4 E4B-it`) và bản SFT đã đánh giá trong Chương 4. Để đạt chất lượng tương đương thực nghiệm, cần trỏ `VISQL_MODEL_URL` sang máy chủ phục vụ mô hình 7B hoặc mô hình đã tinh chỉnh QLoRA.
2. **Phạm vi hệ quản trị cơ sở dữ liệu và dữ liệu mẫu:** ứng dụng hiện chỉ làm việc với tệp SQLite cục bộ và gắn cố định danh sách hai cơ sở dữ liệu minh họa trong mã nguồn (`trains`, `retail_world`), chưa có giao diện tải lên cơ sở dữ liệu tùy ý hoặc kết nối tới các hệ quản trị máy chủ như PostgreSQL hay MySQL.
3. **Tương tác một lượt và không có tri thức ngoài tự động:** mỗi câu hỏi được xử lý độc lập không lưu lịch sử hội thoại nhiều lượt để người dùng hỏi nối tiếp hoặc đính chính; trường kiến thức ngoài (`evidence`) mặc định để trống trong phiên hỏi đáp tự do.
4. **Giới hạn vốn có của phản hồi không có đáp án:** tương tự phát hiện ở Chương 4, với các câu hỏi dạng đếm trả về `0` (như `SELECT COUNT(*) ...` cho một dòng hợp lệ mang giá trị `0`) hoặc các câu SQL chạy ra dữ liệu hợp lệ nhưng sai phép ghép bảng hay sai cột tính toán, vòng lặp hiện tại không kích hoạt sửa tự động và cần người dùng kiểm tra lại qua tab **Kết quả** và **So sánh SQL**.

---

# Kết luận và hướng phát triển

## 1. Kết quả đạt được

Đề tài đã xây dựng một quy trình thực nghiệm khép kín, chặt chẽ về mặt phương pháp và có thể tái lập hoàn toàn cho bài toán Text-to-SQL tiếng Việt trên bộ dữ liệu **ViBIRD** (9.428 câu train trên 69 cơ sở dữ liệu; 1.534 câu dev trên 11 cơ sở dữ liệu), kết hợp đánh giá hai hướng cải thiện độc lập nhưng bổ trợ cho nhau: **phản hồi thực thi có định hướng lúc suy luận** và **tinh chỉnh có giám sát bằng QLoRA (SFT)**. Bốn câu hỏi nghiên cứu đặt ra ở phần Mở đầu được trả lời trực tiếp dựa trên bằng chứng thực nghiệm ở Chương 4:

1. **Trả lời RQ1 (Năng lực zero-shot của LLM ≤ 10B và khoảng cách ngôn ngữ tiếng Việt – tiếng Anh):**
   - Trong bước sàng lọc 12 mô hình chỉ dẫn mã nguồn mở cỡ 3,8B–9,7B trên tập `tune` gồm 551 câu (7 cơ sở dữ liệu tách biệt hoàn toàn với `fit`, Điều kiện A), độ chính xác thực thi (EX) phân hóa mạnh từ **22,87%** (`Phi-4-mini`, 3,8B) đến **58,80%** (`Qwen2.5-Coder-7B`, 7,6B) và **54,08%** (`Gemma 4 E4B`, 8,0B tổng / 4,5B hiệu dụng). Mô hình chuyên về mã như `Qwen2.5-Coder-7B` và mô hình đa phương thức mới như `Gemma 4 E4B` dẫn đầu rõ rệt, trong khi phiên bản mới hơn cùng họ (`Qwen3-8B`: 45,01%) hay các mô hình chuyên mã khác (`Seed-Coder-8B`: 41,20%) không mặc nhiên vượt trội.
   - Trên toàn bộ 1.534 câu ViBIRD dev (Điều kiện A), khoảng cách ngôn ngữ giữa câu hỏi tiếng Việt và câu hỏi tiếng Anh gốc (BIRD) có ý nghĩa thống kê ở mọi tổ hợp: tiếng Việt thấp hơn tiếng Anh **5,22 điểm EX** trên `Qwen2.5-Coder-7B` L0 (52,80% xuống 47,59%, $p < 0{,}001$) và **3,19 điểm** trên `Gemma 4 E4B` L0 (54,56% xuống 51,37%, $p = 0{,}001$). Ngay cả sau phản hồi L4, khoảng cách vẫn giữ nguyên mức **5,74 điểm** ở Qwen và **2,93 điểm** ở Gemma 4 ($p \le 0{,}003$) vì bản tiếng Anh cũng hưởng lợi tương đương (+4,50 đến +4,96 điểm). Phân tích EDA tự động chỉ đánh dấu 1,30% (20/1.534) câu dev có lỗi dịch bề mặt, nhưng ghi nhận tới **94/656 cột khó đọc** ảnh hưởng trực tiếp 300 câu hỏi, cho thấy rào cản chủ yếu nằm ở năng lực liên kết lược đồ chéo ngôn ngữ.

2. **Trả lời RQ2 (Hiệu quả và cơ chế của phản hồi thực thi lúc suy luận qua thang thông tin L0–L4 và few-shot):**
   - Phản hồi thực thi đầy đủ **L4** (kích hoạt khi SQL lỗi, quá thời gian, trả về 0 dòng hoặc toàn `NULL`; tối đa 2 vòng sửa; kèm gợi ý giá trị lưu trữ và gợi ý schema rút ra hoàn toàn tự động từ SQLite) cải thiện EX rõ rệt và có ý nghĩa thống kê trên cả hai mô hình gốc ở Điều kiện A: `Qwen2.5-Coder-7B` tăng từ **47,59%** lên **51,56%** (**+3,97 điểm**, sửa đúng 66 / làm hỏng 5, $p < 0{,}001$, SQL chạy được 88,79% → 98,57%) và `Gemma 4 E4B` tăng từ **51,37%** lên **56,58%** (**+5,21 điểm**, sửa đúng 83 / làm hỏng 3, $p < 0{,}001$, SQL chạy được 93,48% → 99,15%).
   - Thang thông tin năm nấc L0–L4 phân tách rõ nguyên nhân của mức tăng: **tự xem lại mọi câu không chạy SQL (L1)** tốn hơn gấp đôi số lượt gọi (2,10–2,33 lượt/câu) và làm giảm EX trên `Qwen2.5-Coder-7B` (−0,98 điểm); **tự xem lại câu thất bại (L2)** và **chỉ tín hiệu sai nhị phân (L3)** chỉ tạo cải thiện nhỏ; bước nhảy quyết định thuộc về **nội dung phản hồi chi tiết ở L4** (vượt L3 với $p < 0{,}001$ trên cả hai mô hình). Thí nghiệm loại bỏ thành phần trên dev cho thấy **gợi ý giá trị** đóng góp lớn nhất (+2,09 đến +2,22 điểm so với chỉ báo lỗi SQLite, $p < 0{,}001$), còn gợi ý schema bổ trợ khắc phục lỗi tên bảng/tên cột. Tỷ lệ cứu thành công của L4 đạt **38,8%–47,4%** ở nhóm lỗi thực thi và **27,3%–36,1%** ở nhóm trả về 0 dòng.
   - Đối chứng **few-shot** (`random-k3`, lấy 3 ví dụ từ cơ sở dữ liệu khác trong tập `fit`) làm giảm EX có ý nghĩa thống kê ở cả hai mô hình gốc (−2,80 điểm, $p = 0{,}005$ ở Qwen; −2,80 điểm, $p = 0{,}004$ ở Gemma 4), và ngay cả khi ghép thêm L4 vẫn thấp hơn L4 zero-shot.

3. **Trả lời RQ3 (Hiệu quả của tinh chỉnh có giám sát QLoRA trên gói dữ liệu tiếng Việt đã sàng lọc):**
   - Từ tập `fit` (8.270 câu sau khi loại 607 câu SQL chuẩn lỗi/timeout/nhiễu ở bước chia tập), quy trình sàng lọc bổ sung loại 108 câu cần xác minh (`fit_exclusions.jsonl`), chốt gói **8.162 mẫu SFT tiếng Việt** trên 62 cơ sở dữ liệu. Phiên huấn luyện QLoRA 2 epoch (1.022 bước tối ưu, 40,37 triệu tham số huấn luyện — 0,53% tổng tham số) hoàn tất trong 5,81 giờ huấn luyện thuần trên 1 × A100-SXM4-80GB (đỉnh VRAM 20,8 GiB, không lỗi OOM hay NaN).
   - Trên tập `tune` (551 câu, Điều kiện B), checkpoint 1022 được chọn trước theo EX (64,61% so với 57,17% của mô hình gốc và 64,07% của checkpoint 511). Khi đánh giá đối chứng công bằng trên toàn bộ 1.534 câu ViBIRD dev (Điều kiện B: cùng prompt đầy đủ mô tả cột, cùng Transformers + PEFT NF4/fp16 trên Kaggle T4), SFT nâng EX L0 của `Qwen2.5-Coder-7B` từ **47,13%** lên **52,61%** (**+5,48 điểm**, 193 sửa đúng / 109 làm sai, $p = 1{,}54 \times 10^{-6}$) và giảm hơn một nửa số câu SQL lỗi thực thi (163 xuống 77 câu; lỗi `no such column` giảm từ 139 xuống 68 câu).

4. **Trả lời RQ4 (Khả năng cộng dồn giữa SFT với phản hồi thực thi và đánh đổi chi phí):**
   - Áp dụng trọn vẹn thang L0–L4 lên mô hình `Qwen2.5-Coder-7B SFT` (Điều kiện B) khẳng định **hiệu quả cộng dồn rõ rệt**: L4 nâng EX từ **52,61%** lên **56,13%** (**+3,52 điểm** so với SFT L0 và **+9,00 điểm** so với Base Điều kiện B), với tỷ lệ sửa an toàn tuyệt đối (**54 câu sửa đúng / 0 câu làm hỏng**, $p = 1{,}1 \times 10^{-16}$) và nâng tỷ lệ SQL chạy được lên **98,96%** (chỉ còn 16 lỗi trên 1.534 câu). Quy luật thang thông tin lặp lại nhất quán trên mô hình SFT: L1 làm giảm EX có ý nghĩa thống kê (−0,85 điểm, 8/21, $p = 0{,}024$, tốn 2,10 lượt gọi và 4.329,7 token/câu), L2 và L3 hầu như không thay đổi (52,80%, 3/0, $p = 0{,}25$), còn L4 bứt phá nhờ gợi ý giá trị và gợi ý schema.
   - Đánh đổi chi phí của L4 rất kinh tế trên cả ba mô hình: chỉ tiêu tốn trung bình **1,21–1,30 lượt gọi/câu**, tăng tổng token đầu vào + đầu ra khoảng **24%–32%** so với L0 (từ 1.971,9 lên 2.437,3 token/câu ở SFT Điều kiện B; từ 1.116,9–1.201,1 lên 1.398,1–1.521,8 token/câu ở Điều kiện A), thấp hơn rất nhiều so với L1 nhưng đem lại độ chính xác cao nhất. Hai kỹ thuật bổ trợ trực tiếp cho nhau — SFT giảm lỗi cú pháp/tên cột ngay ở lần sinh đầu, L4 xử lý nốt lỗi lệch giá trị lưu trữ — song khoảng **60,6%–71,9%** câu sai còn lại sau L4 là truy vấn chạy ra dữ liệu hợp lệ nhưng sai ngữ nghĩa, nằm ngoài vùng kích hoạt của bộ kiểm tra thực thi không có đáp án. Bên cạnh thực nghiệm, công trình đã đóng gói ứng dụng web cục bộ **ViSQL** tái sử dụng trực tiếp lõi prompt, vòng lặp L4 và thực thi chỉ đọc `select_only=True`.

## 2. Hạn chế của nghiên cứu

Bên cạnh các kết quả đạt được, nghiên cứu còn sáu hạn chế cần ghi nhận thẳng thắn:

1. **Khác biệt điều kiện thực nghiệm giữa hai nhánh đánh giá (Điều kiện A và Điều kiện B):** do ràng buộc hạ tầng phần cứng và thời điểm phát triển, nhánh đánh giá mô hình gốc (Điều kiện A: vLLM bf16 trên L4, không kèm mô tả cột, giới hạn 30 s) và nhánh tinh chỉnh SFT (Điều kiện B: Transformers + PEFT NF4/fp16 trên T4, có đầy đủ mô tả cột từ `metadata.jsonl`, không giới hạn thời gian SQL) chưa chạy trên cùng một cấu hình prompt và động cơ phục vụ. Vì vậy, báo cáo chỉ so sánh chặt chẽ trong nội bộ từng điều kiện và tránh đối chiếu chéo trực tiếp số EX tuyệt đối giữa hai điều kiện.
2. **Phạm vi tinh chỉnh còn giới hạn ở một mô hình và phương pháp SFT đơn thuần:** nhánh SFT QLoRA mới được huấn luyện và đánh giá trên `Qwen2.5-Coder-7B-Instruct`, chưa mở rộng sang `Gemma 4 E4B` để kiểm chứng tính phổ quát sau tinh chỉnh. Hướng lấy mẫu có lọc kết hợp tín hiệu thực thi (rejection sampling / STaR) tuy có tiềm năng cải thiện thêm nhưng chưa được triển khai thực nghiệm trong phạm vi ngân sách GPU của đồ án.
3. **Điểm mù ngữ nghĩa của bộ kích hoạt thực thi:** phản hồi thực thi chỉ dựa vào kết quả chạy của SQLite (lỗi, quá giờ, rỗng, toàn `NULL`), không có bộ kiểm định ngữ nghĩa cho trường hợp SQL chạy ra dữ liệu hợp lệ nhưng sai ý câu hỏi — kể cả trường hợp phổ biến là hàm `COUNT(*)` trả về giá trị `0` (được phân loại là `ok` thay vì `empty`).
4. **Suy giảm cục bộ ở nhóm câu khó và tăng độ trễ sau SFT:** trên Điều kiện B, SFT cải thiện mạnh ở nhóm `simple` (+5,62 điểm) và `moderate` (+9,70 điểm) nhưng giảm **8,97 điểm** ở nhóm `challenging` (145 câu) và giảm 3–4 điểm trên ba cơ sở dữ liệu (`formula_1`, `toxicology`, `european_football_2`); đồng thời thời gian sinh trung bình tăng thêm 2,27 s/câu (7,62 s lên 9,89 s trên T4) do chạy suy luận với adapter PEFT chưa gộp vào trọng số gốc. Nguyên nhân sâu xa của hiện tượng giảm điểm ở nhóm `challenging` chưa được giải phẫu định lượng ở cấp truy vấn.
5. **Tính không hoàn toàn tất định của động cơ suy luận và quy mô phần cứng:** ngay cả ở `temperature = 0`, vLLM trên GPU vẫn có thể dao động nhỏ giữa các phiên chạy (quan sát lệch ≤ 0,3–0,4 điểm phần trăm giữa lần chạy chính và lần chạy ablation trên dev). Toàn bộ nghiên cứu giới hạn ở các mô hình mã nguồn mở ≤ 10B trên một GPU đơn (L4/T4/A100), và chế độ suy nghĩ (thinking mode) bị tắt đồng loạt để đảm bảo công bằng.
6. **Giới hạn của bộ dữ liệu ViBIRD:** ViBIRD không công bố tập test độc lập nên toàn bộ đánh giá cuối phải thực hiện trên 1.534 câu dev (dù được khóa nghiêm ngặt chỉ chạy một lần cho mỗi cấu hình). Kiểm tra tự động trên dev cũng ghi nhận 7 câu hỏi có SQL chuẩn không tất định khi đảo thứ tự quét (`PRAGMA reverse_unordered_selects`), 3 câu dùng `LIMIT` không kèm `ORDER BY`, và 20 câu (1,30%) có cờ lỗi dịch bề mặt.

## 3. Hướng phát triển

Từ các phát hiện và hạn chế nêu trên, sáu hướng phát triển kế tiếp có tính khả thi cao được đề xuất:

1. **Đồng nhất Điều kiện A và B bằng cách gộp trọng số LoRA:** hợp nhất adapter SFT checkpoint 1022 vào trọng số gốc `Qwen2.5-Coder-7B-Instruct` ở dạng bf16 và phục vụ qua vLLM trên cùng hệ thống prompt (cả phiên bản không mô tả cột và có mô tả cột) để vừa đo chính xác tốc độ suy luận thực tế (triệt tiêu độ trễ phụ thêm của PEFT), vừa so sánh trực tiếp toàn bộ mô hình gốc và mô hình SFT trên cùng một mặt bằng.
2. **Mở rộng tinh chỉnh sang `Gemma 4 E4B` và khai thác tín hiệu thực thi trong huấn luyện:** áp dụng quy trình QLoRA trên gói SFT 8.162 mẫu cho `Gemma 4 E4B` (mô hình có nền zero-shot L0 đạt 51,37% và L4 đạt 56,58% ngay cả khi chưa tinh chỉnh), đồng thời thử nghiệm quy trình lấy mẫu có lọc (rejection sampling) sinh nhiều chuỗi suy luận hoặc truy vấn ứng viên trên `fit` và giữ lại các lời giải khớp kết quả thực thi chuẩn.
3. **Tăng cường kích hoạt cho lỗi ngữ nghĩa nhẹ và chọn lọc đa ứng viên:** bổ sung quy tắc kích hoạt phản hồi khi truy vấn đếm (`COUNT`) trả về `0`, đồng thời kết hợp phản hồi thực thi với phương pháp sinh đa ứng viên và bỏ phiếu theo tập kết quả thực thi (execution-guided self-consistency / MBR-Exec) nhằm giảm nhóm lỗi "chạy được nhưng sai nghĩa" mà vòng sửa đơn truy vấn không nhìn thấy.
4. **Học tăng cường với phần thưởng thực thi (Execution-Reward RL):** ứng dụng các thuật toán học tăng cường hậu huấn luyện như GRPO với hàm thưởng dựa trực tiếp trên kết quả thực thi SQL (theo hướng của SQL-R1 và Arctic-Text2SQL-R1), giúp mô hình tự học chiến lược suy luận chuỗi nhiều bước và tránh hiện tượng suy giảm hiệu năng ở nhóm câu `challenging`.
5. **Khảo sát chế độ suy nghĩ (thinking mode) có kiểm soát ngân sách token:** đánh giá ảnh hưởng của việc bật suy luận nội tại trên các mô hình thế hệ mới (`Qwen3-8B`, `Qwen3.5-9B`, `Gemma 4 E4B`) với giới hạn ngân sách token rõ ràng, và so sánh hiệu quả chi phí–độ chính xác giữa "suy nghĩ dài trước khi viết SQL" với "viết nhanh rồi sửa bằng phản hồi thực thi".
6. **Mở rộng ứng dụng ViSQL sang môi trường thực tế:** nâng cấp ứng dụng minh họa hỗ trợ kết nối các hệ quản trị cơ sở dữ liệu sản xuất (PostgreSQL, MySQL), bổ sung quản lý ngữ cảnh hội thoại nhiều lượt để người dùng có thể làm rõ ý định truy vấn, tích hợp trực tiếp mô hình SFT đã gộp trọng số, và xây dựng bộ kiểm tra ngữ nghĩa có sự tham gia của người dùng cuối.

---

# Tài liệu tham khảo

Các tài liệu dưới đây được sắp xếp theo thứ tự bảng chữ cái theo họ tác giả đầu tiên và đã được đối chiếu thông tin xuất bản với bản gốc.

[1] Chen, X., Lin, M., Schärli, N., & Zhou, D. (2024). Teaching large language models to self-debug. *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*, 8746–8825. arXiv:2304.05128.

[2] Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). QLoRA: Efficient finetuning of quantized LLMs. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 10088–10115.

[3] Dinh, M. H., & Tran, T. K. (2026). ViR²: Beam-guided semantic and syntactic example selection for prompting Vietnamese Text-to-SQL. *Vietnam Journal of Science, Technology and Engineering*. DOI: 10.31276/VJSTE.2025.0089. (Kèm bộ dữ liệu ViBIRD công bố tại `https://huggingface.co/datasets/hoadm/vibird`).

[4] Gao, D., Wang, H., Li, Y., Sun, X., Qian, Y., Ding, B., & Zhou, J. (2024). Text-to-SQL empowered by large language models: A benchmark evaluation. *Proceedings of the VLDB Endowment (PVLDB)*, 17(5), 1132–1145.

[5] Gemma Team. (2026). Gemma 4 Technical Report. *Google DeepMind*, arXiv:2607.02770.

[6] Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2022). LoRA: Low-rank adaptation of large language models. *Proceedings of the Tenth International Conference on Learning Representations (ICLR 2022)*. arXiv:2106.09685.

[7] Huang, J., Chen, X., Mishra, S., Zheng, H. S., Yu, A. W., Song, X., & Zhou, D. (2024). Large language models cannot self-correct reasoning yet. *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*. arXiv:2310.01798.

[8] Hui, B., Yang, J., Cui, Z., Yang, J., Liu, D., Zhang, L., Liu, T., Zhang, J., Yu, B., Lu, K., Dang, K., Fan, Y., Zhang, Y., Yang, A., Men, R., Huang, F., Zheng, B., Miao, Y., Quan, S., Feng, Y., Ren, X., Ren, X., Zhou, J., & Lin, J. (2024). Qwen2.5-Coder Technical Report. *Qwen Team, Alibaba*, arXiv:2409.12186.

[9] Kwon, W., Li, Z., Zhuang, S., Sheng, Y., Zheng, L., Yu, C. H., Gonzalez, J., Zhang, H., & Stoica, I. (2023). Efficient memory management for large language model serving with PagedAttention. *Proceedings of the 29th Symposium on Operating Systems Principles (SOSP '23)*, 611–626.

[10] Li, J., Hui, B., Qu, G., Yang, J., Li, B., Li, B., Wang, B., Qin, B., Geng, R., Huo, N., Zhou, X., Ma, C., Li, G., Chang, K. C. C., Huang, F., Cheng, R., & Li, Y. (2023). Can LLM already serve as a database interface? A big bench for large-scale database grounded Text-to-SQLs. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 42330–42357.

[11] Li, H., Zhang, J., Liu, H., Fan, J., Zhang, X., Zhu, J., Wei, R., Pan, H., Li, C., & Chen, H. (2024). CodeS: Towards building open-source language models for Text-to-SQL. *Proceedings of the ACM on Management of Data (SIGMOD 2024)*, 2(3), Article 127. arXiv:2402.16347.

[12] Ma, P., Zhuang, X., Xu, C., Jiang, X., Chen, R., & Guo, J. (2025). SQL-R1: Training natural language to SQL reasoning model by reinforcement learning. *Advances in Neural Information Processing Systems (NeurIPS 2025)*. arXiv:2504.08600.

[13] McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or percentages. *Psychometrika*, 12(2), 153–157.

[14] Nguyen, A. T., Dao, M. H., & Nguyen, D. Q. (2020). A pilot study of Text-to-SQL semantic parsing for Vietnamese. *Findings of the Association for Computational Linguistics: EMNLP 2020*, 4079–4085.

[15] Pourreza, M., & Rafiei, D. (2023). DIN-SQL: Decomposed in-context learning of Text-to-SQL with self-correction. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 36339–36348.

[16] Shi, F., Fried, D., Ghazvininejad, M., Zettlemoyer, L., & Wang, S. I. (2022). Natural language to code translation with execution. *Proceedings of the 2022 Conference on Empirical Methods in Natural Language Processing (EMNLP 2022)*, 3533–3546.

[17] Wang, C., Tatwawadi, K., Brockschmidt, M., Huang, P.-S., Mao, Y., Polozov, O., & Singh, R. (2018). Robust Text-to-SQL generation with execution-guided decoding. arXiv:1807.03100.

[18] Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*, 22(158), 209–212.

[19] Yao, Z., Sun, G., Borchmann, Ł., Shen, Z., Deng, M., Zhai, B., Zhang, H., Li, A., & He, Y. (2025). Arctic-Text2SQL-R1: Simple rewards, strong reasoning in Text-to-SQL. *Snowflake AI Research*, arXiv:2505.20315.

[20] Yu, T., Zhang, R., Yang, K., Yasunaga, M., Wang, D., Li, Z., Ma, J., Li, I., Yao, Q., Roman, S., Zhang, Z., & Radev, D. (2018). Spider: A large-scale human-labeled dataset for complex and cross-domain semantic parsing and Text-to-SQL task. *Proceedings of the 2018 Conference on Empirical Methods in Natural Language Processing (EMNLP 2018)*, 3911–3921.

[21] Zelikman, E., Wu, Y., Mu, J., & Goodman, N. (2022). STaR: Bootstrapping reasoning with reasoning. *Advances in Neural Information Processing Systems (NeurIPS 2022)*, 35, 15476–15488.

[22] Zhong, R., Yu, T., & Klein, D. (2020). Semantic evaluation for Text-to-SQL with distilled test suites. *Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP 2020)*, 396–411.

---

# Phụ lục

## Phụ lục A. Prompt đầy đủ và ví dụ vết phản hồi trên ViBIRD dev

### A.1. Prompt hệ thống và prompt người dùng (Điều kiện A)

Prompt zero-shot trong Điều kiện A (`src/vitext2sql/prompts.py`) gồm một tin nhắn hệ thống (`system`) và một tin nhắn người dùng (`user`). Toàn bộ câu trả lời của mô hình được trích xuất bằng biểu thức chính quy ưu tiên khối ```` ```sqlite ```` / ```` ```sql ```` cuối cùng, sau đó lấy câu lệnh đầu tiên trước dấu chấm phẩy.

**Tin nhắn hệ thống (`SYSTEM` — Điều kiện A):**

```text
You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. The question may be in Vietnamese; table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.
```

**Mẫu tin nhắn người dùng zero-shot (Điều kiện A):**

```text
Database schema:
<DDL các bảng và khóa ngoại đọc từ sqlite_master>

External knowledge: <kiến thức ngoài tiếng Việt (bỏ qua dòng này nếu rỗng)>

Question: <câu hỏi tiếng Việt>
```

**Mẫu tin nhắn người dùng few-shot (`random-k3`, Điều kiện A):** lược đồ được đặt lên đầu để tận dụng bộ nhớ đệm tiền tố (prefix caching) của vLLM, tiếp theo là 3 ví dụ từ các cơ sở dữ liệu khác trong tập `fit`, sau đó mới đến câu hỏi cần giải:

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

### A.2. Prompt người dùng bổ sung mô tả cột (Điều kiện B — SFT và đối chứng)

Trong Điều kiện B (`src/vitext2sql/prompts.py` và `column_descriptions.py` trên nhánh SFT), tin nhắn hệ thống được chuẩn hóa gọn (bỏ câu *"The question may be in Vietnamese;"*) và tin nhắn người dùng chèn thêm khối `Column descriptions:` chứa toàn bộ mô tả cột đã đối chiếu với SQLite cùng dòng `External knowledge:` tường minh (khi thiếu sẽ ghi `Not provided.` hoặc `Không có thông tin.`):

```text
Database schema:
<DDL các bảng và khóa ngoại đọc từ sqlite_master>

Column descriptions:
<mô tả tiếng Anh cho từng bảng.cột đã xác thực từ metadata.jsonl>

External knowledge: <kiến thức ngoài hoặc "Not provided." / "Không có thông tin.">

Question: <câu hỏi tiếng Việt>
```

### A.3. Các mẫu thông điệp phản hồi thực thi (L1–L4)

Mọi thông điệp phản hồi trong `src/vitext2sql/feedback.py` đều hoàn toàn tất định, không dùng mô hình ngôn ngữ và không bao giờ truy cập SQL chuẩn:

- **L1 (tự xem lại mọi câu) và L2 (tự xem lại câu thất bại) — dùng chung `REVIEW_MESSAGE`:** L1 gọi lại trên mọi câu hỏi và không dùng quy tắc fallback thực thi; L2 chỉ gọi lại khi lần thử rơi vào `error`, `timeout`, `empty`, hoặc `null`.

```text
Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.
```

- **L3 — Chỉ tín hiệu sai nhị phân (`SIGNAL_MESSAGE`):** chỉ gọi lại khi lần thử rơi vào `error`, `timeout`, `empty`, hoặc `null`, thông báo đã chạy SQL và kết quả có dấu hiệu sai nhưng không cung cấp chi tiết lỗi hay gợi ý.

```text
I executed your query on the database, and the outcome suggests that it does not answer the question. Check the query and fix it so that it answers the question. If you are sure it is correct, return the same query unchanged. Return only the SQL query inside a ```sql code block.
```

- **L4 — Thông điệp phản hồi đầy đủ (`build_feedback`):**
  - Khi lỗi SQLite (`error`): *"I executed your query on the database and it failed: `<res.error>`"*, kèm khối `About the names in the error, from the database schema:` nếu mô-đun `schema_hints` phát hiện lỗi tên cột/tên bảng/mơ hồ, kết thúc bằng *"Fix the query so that it answers the question. Return only the SQL query inside a ```sql code block."*
  - Khi quá thời gian (`timeout`): *"I executed your query on the database and it did not finish within 30 seconds. Write a more efficient query."*
  - Khi trả về 0 dòng (`empty`) hoặc toàn `NULL` (`null`): *"I executed your query on the database. It ran but returned 0 rows."* (hoặc *"returned only NULL"*), kèm khối `Literals in your query that do not match the stored values:` từ mô-đun `value_hints`, kết thúc bằng *"Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block."*

### A.4. Hai ví dụ vết phản hồi đầy đủ trên ViBIRD dev

Hai ví dụ dưới đây được trích trực tiếp từ tệp `predictions.jsonl` của cấu hình `Qwen2.5-Coder-7B` L4 trên ViBIRD dev (Điều kiện A), minh họa lần lượt tác dụng của **gợi ý giá trị** và **gợi ý schema**.

**Ví dụ 1 — Sửa lệch giá trị lưu trữ bằng gợi ý giá trị (`bird-dev-00011`, cơ sở dữ liệu `california_schools`, mức `simple`):**
- *Câu hỏi tiếng Việt:* "Đối với trường có điểm trung bình cao nhất trong bài kiểm tra SAT ở môn Reading, số lượng FRPM cho học sinh từ 5 đến 17 tuổi là bao nhiêu?" (không có kiến thức ngoài).
- *Lần thử 0 (trạng thái `empty`, 0 dòng, 5 ms):*
  ```sql
  SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
  INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
  WHERE T2.rtype = 'Reading' ORDER BY T2.AvgScrRead DESC LIMIT 1
  ```
- *Thông điệp phản hồi L4 gửi lại mô hình:*
  ```text
  I executed your query on the database. It ran but returned 0 rows.

  Literals in your query that do not match the stored values:
  - satscores.rtype has no value 'Reading'. Stored values include: 'D', 'S'.

  Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
  ```
- *Lần thử 1 (trạng thái `ok`, 1 dòng, 2 ms — **khớp chính xác SQL chuẩn**):*
  ```sql
  SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
  INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
  WHERE T2.rtype = 'S' ORDER BY T2.AvgScrRead DESC LIMIT 1
  ```

**Ví dụ 2 — Sửa tên cột không tồn tại bằng gợi ý schema (`bird-dev-00012`, cơ sở dữ liệu `california_schools`, mức `simple`):**
- *Câu hỏi tiếng Việt:* "Vui lòng liệt kê các mã trường có tổng số học sinh vượt quá 500."
- *Kiến thức ngoài:* "Tổng số học sinh có thể được biểu diễn bởi `` `Enrollment (K-12)` + `Enrollment (Ages 5-17)` ``".
- *Lần thử 0 (trạng thái `error`, 0 ms — mô hình tự thay khoảng trắng và dấu ngoặc thành dấu gạch dưới):*
  ```sql
  SELECT CDSCode FROM frpm
  WHERE Enrollment_K_12 + Enrollment_Ages_5_17 > 500
  ```
- *Thông điệp phản hồi L4 gửi lại mô hình:*
  ```text
  I executed your query on the database and it failed:
  OperationalError: no such column: Enrollment_K_12

  About the names in the error, from the database schema:
  - No table has a column named Enrollment_K_12. Similar names: Enrollment (K-12) (frpm); enroll12 (satscores).

  Fix the query so that it answers the question. Return only the SQL query inside a ```sql code block.
  ```
- *Lần thử 1 (trạng thái `ok`, 7.806 dòng, 75 ms — **khớp chính xác SQL chuẩn**):*
  ```sql
  SELECT CDSCode FROM frpm
  WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500
  ```

---

## Phụ lục B. Cấu hình chi tiết 12 mô hình ứng viên

Toàn bộ 12 mô hình được cố định mã revision trong `configs/models.yaml` và chạy cùng chế độ giải mã tham lam (`temperature = 0,0`, `max_tokens = 1.024`) trên 1 × NVIDIA L4 24 GB bằng vLLM 0.34.0 (bf16). Do tài khoản Hugging Face không có quyền tải kho gated `Llama-3.1-8B-Instruct` của Meta, nhóm đã thay thế bằng `Olmo-3-7B-Instruct` (AI2). Chế độ suy nghĩ (thinking mode) được tắt ở toàn bộ mô hình có hỗ trợ.

**Bảng B.1.** Cấu hình phục vụ vLLM và điều chỉnh kỹ thuật cho 12 mô hình ứng viên trong bước chọn mô hình trên ViBIRD `tune`.

| Tên mô hình | Hugging Face ID | Revision (10 ký tự đầu) | Ngữ cảnh tối đa | Cờ vLLM / tham số request riêng | Ghi chú điều chỉnh kỹ thuật |
|---|---|---|---|---|---|
| `qwen2.5-coder-7b` | `Qwen/Qwen2.5-Coder-7B-Instruct` | `c03e6d3582` | 16.384 | Mặc định | Chạy trực tiếp, không cần điều chỉnh |
| `gemma-4-e4b` | `google/gemma-4-E4B-it` | `4ecc2ba63b` | 8.192 | `--language-model-only`, `--max-num-seqs 64`, `--max-num-batched-tokens 2048`, `--kv-cache-memory-bytes 3221225472`; `enable_thinking: false` | Cấp cố định 3 GiB KV cache để tránh profiler giữ 5,2 GB; sửa regex `extract_sql` khớp ```` ```sqlite ```` trước ```` ```sql ```` |
| `qwen3.5-9b` | `Qwen/Qwen3.5-9B` | `c202236235` | 16.384 | `--reasoning-parser qwen3`, `--language-model-only`, `--max-num-seqs 64`; `enable_thinking: false` | Kiến trúc lai linear-attention giới hạn số chuỗi đồng thời trên 24 GB |
| `qwen3-8b` | `Qwen/Qwen3-8B` | `b968826d9c` | 16.384 | `enable_thinking: false` | Tắt suy nghĩ qua `chat_template_kwargs` |
| `seed-coder-8b` | `ByteDance-Seed/Seed-Coder-8B-Instruct` | `1c5af72afa` | 16.384 | Mặc định | Chạy trực tiếp, không cần điều chỉnh |
| `gemma-2-9b` | `google/gemma-2-9b-it` | `11c9b309ab` | 3.072 | `gpu_memory_utilization: 0.97`, `--max-num-seqs 64`, `--max-num-batched-tokens 2048`; `merge_system: true` | 9,2B bf16 còn ít VRAM cho KV cache; template không nhận vai `system` nên ghép vào đầu `user` |
| `ministral-3-8b` | `mistralai/Ministral-3-8B-Instruct-2512-BF16` | `f6fae97957` | 16.384 | `--language-model-only` | Phục vụ chỉ nhánh ngôn ngữ của bản đa phương thức |
| `granite-4.2-8b` | `ibm-granite/granite-4.2-8b` | `a704214412` | 16.384 | `gpu_memory_utilization: 0.95`; `enable_thinking: false` | Tăng tỷ lệ VRAM lên 0,95 để đủ 2,5 GB KV cache cho ngữ cảnh 16k |
| `nemotron-nano-9b-v2` | `nvidia/NVIDIA-Nemotron-Nano-9B-v2` | `6533e8de2c` | 16.384 | `--trust-remote-code`, `--mamba-ssm-cache-dtype float32`, `--max-num-seqs 64`; `system_suffix: " /no_think"` | Template bỏ qua `enable_thinking`, cần gắn thẻ `/no_think` vào cuối tin nhắn hệ thống |
| `exaone-3.5-7.8b` | `LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct` | `553ea250b9` | 16.384 | `--trust-remote-code` | Cần cho phép mã kiến trúc tùy biến của LG AI Research |
| `olmo-3-7b` | `allenai/Olmo-3-7B-Instruct` | `6e5971d9eb` | 16.384 | Mặc định | Thay thế Llama 3.1 8B (repo gated); ghi nhận 3 câu bị cắt ở 1.024 token |
| `phi-4-mini` | `microsoft/Phi-4-mini-instruct` | `cfbefacb99` | 16.384 | Mặc định | Mô hình nhỏ nhất (3,8B), tốc độ sinh cao nhất trên L4 |

---

## Phụ lục C. Bảng kết quả chi tiết trên ViBIRD dev

Các bảng dưới đây cung cấp phân rã đầy đủ độ chính xác thực thi (EX, %) trên toàn bộ 1.534 câu ViBIRD dev theo loại câu SQL (`sql_class`), theo 11 cơ sở dữ liệu (`db_id`) và theo mức độ khó (`difficulty`). Xin lưu ý giữ nguyên nguyên tắc tách biệt hai điều kiện thực nghiệm: tám cột đầu thuộc **Điều kiện A** (vLLM bf16, không mô tả cột, timeout 30 s), cột cuối `Qwen SFT L4 (vi)` thuộc **Điều kiện B** (Transformers + PEFT NF4/fp16, có đầy đủ mô tả cột, không giới hạn thời gian).

**Bảng C.1.** EX (%) theo 9 loại câu SQL (`sql_class`) trên ViBIRD dev (1.534 câu).

| Loại câu SQL | Số câu | Qwen vi L0 | Qwen vi L4 | Qwen en L0 | Qwen en L4 | Gemma 4 vi L0 | Gemma 4 vi L4 | Gemma 4 en L0 | Gemma 4 en L4 | Qwen SFT vi L4 (ĐK B) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `JOIN` | 843 | 49,11 | 53,38 | 54,80 | 60,38 | 52,19 | 57,30 | 57,89 | 63,23 | 58,36 |
| `JOIN_ORDER` | 160 | 40,62 | 45,62 | 48,75 | 53,12 | 45,62 | 55,62 | 41,88 | 49,38 | 55,00 |
| `AGG_ONLY` | 150 | 64,00 | 66,00 | 66,67 | 70,00 | 61,33 | 63,33 | 66,67 | 67,33 | 63,33 |
| `NESTED` | 123 | 34,96 | 36,59 | 38,21 | 38,21 | 38,21 | 43,90 | 37,40 | 42,28 | 43,09 |
| `SELECT_WHERE` | 119 | 51,26 | 57,14 | 53,78 | 61,34 | 59,66 | 66,39 | 62,18 | 68,91 | 61,34 |
| `GROUP_BY` | 76 | 32,89 | 35,53 | 36,84 | 36,84 | 43,42 | 46,05 | 42,11 | 44,74 | 38,16 |
| `ORDER_LIMIT` | 49 | 44,90 | 48,98 | 51,02 | 53,06 | 55,10 | 57,14 | 48,98 | 53,06 | 55,10 |
| `GROUP_HAVING` | 11 | 27,27 | 36,36 | 45,45 | 45,45 | 36,36 | 36,36 | 45,45 | 45,45 | 36,36 |
| `SET_OP` | 3 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 33,33 | 0,00 |
| **Tổng** | **1.534** | **47,59** | **51,56** | **52,80** | **57,30** | **51,37** | **56,58** | **54,56** | **59,52** | **56,13** |

**Bảng C.2.** EX (%) theo 11 cơ sở dữ liệu (`db_id`) trên ViBIRD dev (1.534 câu).

| Cơ sở dữ liệu (`db_id`) | Số câu | Qwen vi L0 | Qwen vi L4 | Qwen en L0 | Qwen en L4 | Gemma 4 vi L0 | Gemma 4 vi L4 | Gemma 4 en L0 | Gemma 4 en L4 | Qwen SFT vi L4 (ĐK B) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `california_schools` | 89 | 24,72 | 30,34 | 34,83 | 38,20 | 25,84 | 32,58 | 25,84 | 33,71 | 34,83 |
| `card_games` | 191 | 43,46 | 47,64 | 50,26 | 56,02 | 44,50 | 50,26 | 50,26 | 57,07 | 59,16 |
| `codebase_community` | 186 | 54,84 | 58,06 | 57,53 | 61,29 | 53,76 | 60,22 | 60,22 | 66,67 | 55,91 |
| `debit_card_specializing` | 64 | 34,38 | 39,06 | 46,88 | 50,00 | 57,81 | 62,50 | 56,25 | 62,50 | 56,25 |
| `european_football_2` | 129 | 57,36 | 61,24 | 66,67 | 67,44 | 62,02 | 65,89 | 62,02 | 64,34 | 60,47 |
| `financial` | 106 | 38,68 | 42,45 | 38,68 | 43,40 | 42,45 | 53,77 | 40,57 | 47,17 | 52,83 |
| `formula_1` | 174 | 40,80 | 45,98 | 44,25 | 50,57 | 45,40 | 48,85 | 45,98 | 50,57 | 41,95 |
| `student_club` | 158 | 66,46 | 68,99 | 70,89 | 74,68 | 63,29 | 65,82 | 68,35 | 70,25 | 72,15 |
| `superhero` | 129 | 79,07 | 85,27 | 78,29 | 85,27 | 76,74 | 84,50 | 80,62 | 86,82 | 87,60 |
| `thrombosis_prediction` | 163 | 34,36 | 38,65 | 42,94 | 47,85 | 47,85 | 52,15 | 57,67 | 60,12 | 53,37 |
| `toxicology` | 145 | 35,86 | 37,24 | 40,69 | 44,83 | 42,76 | 45,52 | 42,07 | 46,90 | 38,62 |

**Bảng C.3.** EX (%) theo 3 mức độ khó chính thức của BIRD trên ViBIRD dev (tiếng Việt và tiếng Anh gốc).

| Mức độ khó | Số câu | Qwen vi L0 | Qwen vi L4 | Qwen en L0 | Qwen en L4 | Gemma 4 vi L0 | Gemma 4 vi L4 | Gemma 4 en L0 | Gemma 4 en L4 | Qwen SFT vi L4 (ĐK B) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `simple` | 925 | 55,14 | 59,03 | 60,76 | 65,30 | 57,30 | 62,05 | 59,68 | 64,11 | 62,16 |
| `moderate` | 464 | 37,28 | 40,52 | 42,67 | 46,34 | 44,61 | 49,78 | 46,98 | 53,02 | 50,86 |
| `challenging` | 145 | 32,41 | 39,31 | 34,48 | 41,38 | 35,17 | 43,45 | 46,21 | 51,03 | 34,48 |

---

## Phụ lục D. Tóm tắt các câu bị loại khỏi ViBIRD train và gói SFT

Mọi bước loại mẫu đều chỉ áp dụng trên tập ViBIRD train (9.428 câu) để đảm bảo chất lượng thiết kế (`tune`) và huấn luyện (`fit`). Tập ViBIRD dev (1.534 câu) được giữ nguyên vẹn 100% không lọc bất kỳ câu nào. Danh sách định danh từng câu và lý do chi tiết được lưu đầy đủ trong kho mã nguồn tại `splits/vibird_train.json` và `fit_exclusions.jsonl` (trên nhánh SFT `research/huy-final-v01`).

**Bảng D.1.** Tóm tắt 607 câu bị loại khi chia ViBIRD train gốc (9.428 câu) thành `tune` (551 câu) và `fit` (8.270 câu) theo `splits/vibird_train.json`.

| Nhóm lý do loại | Số câu | Tỷ lệ trên train gốc (%) | Đặc điểm chính |
|---|---:|---:|---|
| SQL chuẩn báo lỗi thực thi SQLite (`OperationalError`) | 350 | 3,71 | Tập trung 330 câu tại `retail_world` (sai tên bảng `Order Details`, `EmployeeTerritories` hoặc sai tên cột `CompanyName`, `Salary`) |
| SQL chuẩn vượt quá thời gian 30 giây (`timeout`) | 125 | 1,33 | Truy vấn ghép bảng lớn hoặc thiếu chỉ mục làm mất ổn định đánh giá |
| Giá trị lọc trong SQL chuẩn lệch định dạng lưu trữ | 103 | 1,09 | Chênh chữ hoa/thường (`'Russell'` vs `'RUSSELL'`), thiếu hậu tố `.0` ở mốc thời gian, hoặc thiếu dấu `\` trong đường dẫn |
| SQL chuẩn đọc bảng không có dòng dữ liệu nào | 25 | 0,27 | Chủ yếu bảng `mountain` (22 câu) và `Customer` (3 câu) rỗng |
| Chạy lại SQL chuẩn không ổn định (timeout lần hai) | 4 | 0,04 | Không đảm bảo kết quả tham chiếu tái lập |
| **Tổng số câu bị loại bước chia tập** | **607** | **6,44** | **Còn lại 8.821 câu hợp lệ (551 `tune` + 8.270 `fit`)** |

**Bảng D.2.** Tóm tắt 108 câu bị loại thêm khỏi tập `fit` chính thức (8.270 câu) để tạo gói huấn luyện SFT tiếng Việt (8.162 mẫu) theo `fit_exclusions.jsonl`.

| Giai đoạn kiểm tra | Lý do loại | Số câu |
|---|---|---:|
| Sàng lọc SQL nguồn | Câu hỏi và SQL có điểm cần xác minh ngữ nghĩa/cấu trúc | 66 |
| Sàng lọc SQL nguồn | Giá trị hằng trong SQL chưa có căn cứ từ câu hỏi hoặc kiến thức ngoài | 18 |
| Sàng lọc SQL nguồn | Kiến thức ngoài (evidence) tiếng Anh không hợp lệ | 12 |
| Sàng lọc SQL nguồn | Trùng hoàn toàn cả đầu vào và SQL chuẩn | 4 |
| Sàng lọc SQL nguồn | Cùng đầu vào tiếng Anh nhưng gán SQL chuẩn khác nhau | 2 |
| Sàng lọc SQL nguồn | Chưa xác nhận lại được SQL chuẩn khi chạy lại (kết quả rỗng) | 1 |
| Sàng lọc SQL nguồn | Chưa xác nhận lại được SQL chuẩn khi chạy lại (lệch tập kết quả) | 1 |
| Kiểm tra bản tiếng Việt | Cùng đầu vào tiếng Việt nhưng gán SQL chuẩn khác nhau | 4 |
| **Tổng số câu bị loại bước đóng gói SFT** | **8 lý do tự động kiểm chứng** | **108** |

Ngoài 8.162 mẫu đưa vào huấn luyện SFT trên 62 cơ sở dữ liệu của `fit`, quá trình đóng gói ghi nhận 106 câu đạt chuẩn sạch nhưng nằm ngoài danh sách `fit` chính thức (thuộc nhóm cơ sở dữ liệu tách riêng) và cố ý không đưa vào tập huấn luyện nhằm ngăn rò rỉ dữ liệu sang `tune`. Tập `tune` (551 câu) được giữ nguyên đủ số lượng để chọn checkpoint công bằng.
