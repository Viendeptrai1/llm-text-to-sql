# Mở đầu

## 1. Lý do chọn đề tài

<!-- Ý chính:
- Text-to-SQL giúp người không biết SQL hỏi dữ liệu bằng ngôn ngữ tự nhiên.
- LLM làm tốt trên tiếng Anh, nhưng câu hỏi tiếng Việt kém hơn: đã đo được khoảng cách Việt–Anh (docs/ket-qua-dev-test.md mục 6).
- Tên bảng, tên cột, giá trị trong database vẫn là tiếng Anh: mô hình phải nối câu hỏi tiếng Việt với schema tiếng Anh.
- Mô hình nhỏ (≤10B) chạy được trên 1 GPU, phù hợp triển khai nội bộ, nhưng dễ sai hơn.
- SQL chạy được ngay, kết quả chạy là tín hiệu để mô hình tự sửa lúc suy luận và để kiểm tra chất lượng SQL nguồn. -->

## 2. Mục tiêu và câu hỏi nghiên cứu

<!-- Câu hỏi nghiên cứu:
- RQ1: Mô hình mở ≤10B làm Text-to-SQL tiếng Việt zero-shot tốt tới đâu? Kém tiếng Anh bao nhiêu trong các thí nghiệm lịch sử?
- RQ2: Phản hồi thực thi lúc suy luận cải thiện bao nhiêu? Thành phần nào đóng góp? Có phải nhờ thông tin thực thi, hay chỉ nhờ được làm thêm một lần (đối chứng self-review)?
- RQ3: SFT trực tiếp trên câu hỏi/evidence tiếng Việt và gold SQL cải thiện Qwen2.5-Coder-7B bao nhiêu so với base matched?
Hướng huấn luyện hiện tại không sinh SQL tổng hợp, không tạo trajectory sửa SQL và không yêu cầu kết hợp SFT với phản hồi thực thi. -->

## 3. Đối tượng và phạm vi

<!--
- Đối tượng chính: mô hình ngôn ngữ mã nguồn mở ≤10B tham số, phát hành 2024–2026; thử bổ sung Qwen 14B AWQ được báo riêng.
- Dữ liệu SFT: gói ViBIRD tiếng Việt 8.162 train, 551 tune; schema và toàn bộ mô tả cột có sẵn giữ tiếng Anh. ViBIRD dev dùng cho báo cáo cuối; SQLite gốc của BIRD.
- Phần cứng inference lịch sử: NVIDIA L4 24 GB; Qwen 14B AWQ là thử bổ sung trên T4 sau khi đã xem dev. QLoRA trên Colab L4 24 GB là đề xuất SFT, chưa đo VRAM huấn luyện.
- Ngoài phạm vi hiện tại: SFT tiếng Anh, dữ liệu SQL tự sinh, trajectory phản hồi, mô hình thương mại, cơ sở dữ liệu khác SQLite và hội thoại nhiều lượt. -->

## 4. Phương pháp nghiên cứu

<!--
- Thực nghiệm định lượng: EX, khoảng tin cậy, kiểm định McNemar trên từng câu.
- Tách tập phát triển (`tune`, `fit` từ train) với tập báo cáo (ViBIRD dev chạy một lần cho mỗi cấu hình cuối).
- Ablation từng thành phần.
- Phân tích lỗi định tính. -->

## 5. Đóng góp

<!-- Viết sau khi có kết quả fine-tune. Ứng viên:
- Phương pháp phản hồi thực thi có gợi ý giá trị và gợi ý schema, cho kết quả tốt hơn có ý nghĩa thống kê trên ViBIRD dev với cả 2 mô hình.
- So sánh 12 mô hình mở trong lần chọn lịch sử trên hai bộ; trình bày riêng kết quả ViBIRD.
- Quy trình đánh giá: chia tập theo database, loại SQL chuẩn lỗi, phân tích ảnh hưởng của SQL chuẩn lỗi.
- Ứng dụng minh họa. -->

## 6. Bố cục báo cáo

<!-- Viết cuối cùng: một câu cho mỗi chương. -->
