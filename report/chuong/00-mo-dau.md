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
