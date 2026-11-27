# LỜI CẢM ƠN

Để hoàn thành tiểu luận chuyên ngành với đề tài *"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"*, nhóm chúng em xin bày tỏ lòng biết ơn chân thành và sâu sắc đến tất cả quý thầy cô, bạn bè và gia đình đã luôn đồng hành, hỗ trợ trong suốt quá trình thực hiện.

Trước hết, nhóm xin gửi lời cảm ơn trân trọng nhất đến **TS. Phan Thị Huyền Trang** — giảng viên hướng dẫn trực tiếp của đề tài. Cô đã tận tình định hướng nghiên cứu, góp ý sắc bén về phương pháp thực nghiệm, kiểm định thống kê cũng như cấu trúc trình bày khoa học, giúp nhóm hoàn thiện công trình một cách chặt chẽ và trung thực nhất.

Nhóm xin chân thành cảm ơn quý thầy cô **Bộ môn Trí tuệ Nhân tạo**, **Khoa Công nghệ Thông tin** và **Trường Đại học Sư phạm Kỹ thuật TP. Hồ Chí Minh** đã truyền đạt nền tảng kiến thức vững chắc về khoa học máy tính, học sâu và xử lý ngôn ngữ tự nhiên trong suốt quá trình học tập tại trường.

Nhóm cũng xin cảm ơn các tác giả của bộ dữ liệu BIRD, ViBIRD cùng cộng đồng nghiên cứu mã nguồn mở đã công bố dữ liệu, mô hình trọng số mở và các công cụ huấn luyện, suy luận giúp thực nghiệm có thể tái lập minh bạch.

Cuối cùng, nhóm xin gửi lời cảm ơn đến gia đình và bạn bè đã luôn động viên, tạo điều kiện thuận lợi để nhóm hoàn thành tốt tiểu luận chuyên ngành này. Dù đã nỗ lực tối đa trong quá trình nghiên cứu và kiểm chứng, báo cáo khó tránh khỏi những thiếu sót nhất định; nhóm rất mong nhận được những ý kiến đóng góp quý báu từ quý thầy cô trong hội đồng để hoàn thiện hơn trong các nghiên cứu tiếp theo.

*TP. Hồ Chí Minh, tháng 11 năm 2026*

**Nhóm sinh viên thực hiện**

Phan Quốc Viễn – Nghiêm Quang Huy

---

# TÓM TẮT

Bài toán chuyển đổi ngôn ngữ tự nhiên sang câu truy vấn SQL (Text-to-SQL) cho phép người dùng cuối khai thác cơ sở dữ liệu quan hệ mà không cần thành thạo ngôn ngữ truy vấn. Khi áp dụng cho tiếng Việt với các mô hình ngôn ngữ lớn (LLM) mã nguồn mở cỡ nhỏ (≤ 10 tỉ tham số) nhằm đảm bảo triển khai nội bộ và chi phí hợp lý, hệ thống phải đối mặt đồng thời hai thách thức: độ chênh lệch ngôn ngữ chéo giữa câu hỏi tiếng Việt với lược đồ tiếng Anh, và tỷ lệ cao các truy vấn sai tên cột, sai tên bảng hoặc lọc sai định dạng giá trị lưu trữ ở chế độ zero-shot.

Tiểu luận chuyên ngành này nghiên cứu, thiết kế và đánh giá có hệ thống hai hướng cải thiện độc lập nhưng bổ trợ cho nhau trên bộ dữ liệu **ViBIRD** (`hoadm/vibird`, gồm 9.428 câu train trên 69 cơ sở dữ liệu và 1.534 câu dev trên 11 cơ sở dữ liệu): (1) **vòng lặp phản hồi thực thi lúc suy luận** hoàn toàn tất định, chỉ đọc và không sử dụng SQL chuẩn, kết hợp tự động trích xuất *gợi ý giá trị lưu trữ* và *gợi ý lược đồ* từ SQLite; và (2) **tinh chỉnh có giám sát bằng QLoRA (SFT)** trên gói dữ liệu tiếng Việt đã qua sàng lọc hai tầng (8.162 mẫu từ 62 cơ sở dữ liệu tách biệt hoàn toàn với tập phát triển `tune` và tập báo cáo `dev`).

Quy trình thực nghiệm tách biệt nghiêm ngặt tập `tune` (551 câu, 7 cơ sở dữ liệu) cho chọn mô hình, thiết kế loại bỏ thành phần và chọn checkpoint, giữ nguyên vẹn 1.534 câu `dev` cho báo cáo cuối cùng kèm khoảng tin cậy Wilson 95% và kiểm định McNemar chính xác hai phía. Kết quả chính đạt được gồm:

- **Sàng lọc 12 mô hình mở ≤ 10B và đo khoảng cách ngôn ngữ:** Trên ViBIRD `tune`, `Qwen2.5-Coder-7B-Instruct` (58,80% EX) và `Gemma 4 E4B-it` (54,08% EX) dẫn đầu nhóm 12 ứng viên. Trên ViBIRD `dev` (Điều kiện A — vLLM bf16, không mô tả cột), câu hỏi tiếng Việt thấp hơn tiếng Anh gốc từ 3,19 đến 5,22 điểm EX ở chế độ zero-shot ($p \le 0{,}001$).
- **Hiệu quả và cơ chế của phản hồi thực thi (thang L0–L4):** Phản hồi đầy đủ L4 nâng EX trên ViBIRD `dev` của `Qwen2.5-Coder-7B` từ 47,59% lên **51,56%** (+3,97 điểm, $p < 0{,}001$) và `Gemma 4 E4B` từ 51,37% lên **56,58%** (+5,21 điểm, $p < 0{,}001$), đưa tỷ lệ SQL chạy được lên 98,57%–99,15% với chỉ 1,24–1,30 lượt gọi/câu. Thang đối chứng L0–L4 chứng minh tự xem lại không chạy SQL (L1) làm giảm EX trên Qwen và tốn gấp đôi chi phí; đối chứng few-shot (`random-k3`) làm giảm 2,80 điểm EX ở cả hai mô hình; còn gợi ý giá trị và gợi ý lược đồ trong L4 tạo ra mức tăng vượt trội có ý nghĩa thống kê ($p < 0{,}001$ so với mọi nấc L0–L3).
- **Tinh chỉnh QLoRA và cộng dồn với phản hồi thực thi:** Trên Điều kiện B đối chứng đồng nhất (Transformers + PEFT NF4/fp16 kèm đầy đủ mô tả cột), SFT nâng EX zero-shot của `Qwen2.5-Coder-7B` từ 47,13% lên **52,61%** (+5,48 điểm, $p = 1{,}54 \times 10^{-6}$) và giảm hơn một nửa số câu SQL lỗi. Khi kết hợp SFT với phản hồi L4, EX đạt **56,13%** (+3,52 điểm so với SFT L0, +9,00 điểm so với mốc gốc đối chứng, 54 câu sửa đúng / 0 câu làm hỏng, $p = 1{,}1 \times 10^{-16}$).
- **Ứng dụng minh họa ViSQL:** Xây dựng ứng dụng web cục bộ tái sử dụng trực tiếp lõi prompt, vòng lặp L4 và thực thi chỉ đọc `select_only=True` để trực quan hóa quá trình tự sửa SQL tiếng Việt.

---

# DANH MỤC KÝ HIỆU VÀ CHỮ VIẾT TẮT

| Chữ viết tắt / Ký hiệu | Tiếng Anh / Diễn giải gốc | Ý nghĩa tiếng Việt |
|---|---|---|
| API | Application Programming Interface | Giao diện lập trình ứng dụng |
| BF16 | Brain Floating Point 16-bit | Định dạng dấu phẩy động 16-bit |
| BIRD | Big Bench for Large-Scale Database Grounded Text-to-SQL | Bộ chuẩn đánh giá Text-to-SQL quy mô lớn |
| CJK | Chinese, Japanese, Korean | Ký tự chữ Hán, Nhật, Hàn |
| CNTT | Công nghệ Thông tin | Khoa Công nghệ Thông tin |
| CPU | Central Processing Unit | Bộ xử lý trung tâm |
| CU | Compute Unit | Đơn vị tính toán đám mây (Google Colab) |
| DB | Database | Cơ sở dữ liệu |
| DDL | Data Definition Language | Ngôn ngữ định nghĩa dữ liệu (`CREATE TABLE`, khóa ngoại) |
| EDA | Exploratory Data Analysis | Phân tích khám phá dữ liệu |
| EOS | End-of-Sequence | Token kết thúc chuỗi sinh |
| EX | Execution Accuracy | Độ chính xác thực thi (so tập hợp dòng theo chuẩn BIRD) |
| FP16 | Half-Precision Floating Point 16-bit | Dấu phẩy động độ chính xác bán phần 16-bit |
| GPU | Graphics Processing Unit | Bộ xử lý đồ họa |
| GRPO | Group Relative Policy Optimization | Thuật toán tối ưu chính sách tương đối theo nhóm |
| GVHD | Giáo viên hướng dẫn | Giảng viên hướng dẫn tiểu luận |
| GVPB | Giáo viên phản biện | Giảng viên phản biện tiểu luận |
| JSON / JSONL | JavaScript Object Notation / JSON Lines | Định dạng lưu trữ dữ liệu có cấu trúc theo dòng |
| KTC 95% | 95% Confidence Interval | Khoảng tin cậy 95% (theo công thức Wilson) |
| KV cache | Key–Value Cache | Bộ nhớ đệm khóa–giá trị trong suy luận Transformer |
| L0–L4 | Information Ladder Levels 0 to 4 | Thang thông tin phản hồi năm nấc đối chứng |
| LLM | Large Language Model | Mô hình ngôn ngữ lớn |
| LoRA | Low-Rank Adaptation | Thích ứng hạng thấp cho tinh chỉnh hiệu quả tham số |
| LR | Learning Rate | Tốc độ học khi huấn luyện |
| MBR-Exec | Minimum Bayes Risk Execution | Chọn ứng viên theo sự đồng thuận kết quả thực thi |
| MLX | Apple Machine Learning Framework | Thư viện suy luận mô hình trên Apple Silicon |
| MSSV | Mã số sinh viên | Mã số định danh sinh viên |
| NF4 | 4-bit NormalFloat | Định dạng lượng tử hóa 4-bit trong QLoRA |
| NLL | Negative Log-Likelihood | Hàm mất mát âm log-hợp lý |
| OOM | Out of Memory | Lỗi tràn bộ nhớ GPU |
| PEFT | Parameter-Efficient Fine-Tuning | Tinh chỉnh hiệu quả tham số |
| QLoRA | Quantized Low-Rank Adaptation | Tinh chỉnh LoRA trên mô hình lượng tử hóa 4-bit |
| RAM / VRAM | Random Access Memory / Video RAM | Bộ nhớ hệ thống / Bộ nhớ đồ họa GPU |
| RL | Reinforcement Learning | Học tăng cường |
| RQ1–RQ4 | Research Questions 1 to 4 | Bốn câu hỏi nghiên cứu của đề tài |
| SFT | Supervised Fine-Tuning | Tinh chỉnh có giám sát |
| SQL | Structured Query Language | Ngôn ngữ truy vấn có cấu trúc |
| STaR | Self-Taught Reasoner | Phương pháp tự huấn luyện suy luận có lọc |
| TF-IDF | Term Frequency – Inverse Document Frequency | Trọng số tần suất từ – nghịch đảo tần suất văn bản |
| TLCN | Tiểu luận chuyên ngành | Học phần Tiểu luận chuyên ngành |
| ViBIRD | Vietnamese BIRD | Phiên bản tiếng Việt của bộ dữ liệu BIRD (`hoadm/vibird`) |
| vLLM | Virtual Large Language Model | Động cơ phục vụ suy luận LLM hiệu năng cao (PagedAttention) |
| $d_{TV}$ | Total Variation Distance | Khoảng cách biến thiên toàn phần giữa hai phân bố |
| $p$ | p-value | Giá trị $p$ của kiểm định thống kê McNemar hai phía |
