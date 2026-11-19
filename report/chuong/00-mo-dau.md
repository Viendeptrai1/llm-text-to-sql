# Mở đầu

## 1. Lý do chọn đề tài

<!-- Ý chính:
- Text-to-SQL giúp người không biết SQL hỏi dữ liệu bằng ngôn ngữ tự nhiên.
- LLM làm tốt trên tiếng Anh, nhưng câu hỏi tiếng Việt kém hơn: đã đo được khoảng cách Việt–Anh (docs/ket-qua-dev-test.md mục 6).
- Tên bảng, tên cột, giá trị trong database vẫn là tiếng Anh: mô hình phải nối câu hỏi tiếng Việt với schema tiếng Anh.
- Mô hình nhỏ (≤10B) chạy được trên 1 GPU, phù hợp triển khai nội bộ, nhưng dễ sai hơn.
- SQL chạy được ngay, kết quả chạy là tín hiệu miễn phí để mô hình tự sửa và để lọc dữ liệu huấn luyện. -->

## 2. Mục tiêu và câu hỏi nghiên cứu

<!-- Đề xuất bốn câu hỏi nghiên cứu (sửa khi có kết quả fine-tune):
- RQ1: Mô hình mở ≤10B làm Text-to-SQL tiếng Việt zero-shot tốt tới đâu? Kém tiếng Anh bao nhiêu?
- RQ2: Phản hồi thực thi lúc suy luận cải thiện bao nhiêu? Thành phần nào đóng góp? Có phải nhờ thông tin thực thi, hay chỉ nhờ được làm thêm một lần (đối chứng self-review)?
- RQ3: Fine-tune trên dữ liệu lọc bằng thực thi tốt hơn fine-tune trên SQL chuẩn không?
- RQ4: Fine-tune và phản hồi thực thi có cộng dồn không? -->

## 3. Đối tượng và phạm vi

<!--
- Đối tượng: mô hình ngôn ngữ mã nguồn mở ≤10B tham số, phát hành 2024–2026.
- Dữ liệu: ViSpider (dev, test), ViBIRD (dev); database SQLite gốc của Spider và BIRD.
- Phần cứng: 1 GPU 24 GB (NVIDIA L4).
- Ngoài phạm vi: mô hình thương mại, cơ sở dữ liệu khác SQLite, hội thoại nhiều lượt. -->

## 4. Phương pháp nghiên cứu

<!--
- Thực nghiệm định lượng: EX, khoảng tin cậy, kiểm định McNemar trên từng câu.
- Tách tập phát triển (`tune`, `fit` từ train) với tập báo cáo (dev/test chạy một lần).
- Ablation từng thành phần.
- Phân tích lỗi định tính. -->

## 5. Đóng góp

<!-- Viết sau khi có kết quả fine-tune. Ứng viên:
- Phương pháp phản hồi thực thi có gợi ý giá trị và gợi ý schema, cho kết quả tốt hơn có ý nghĩa thống kê trên cả 3 tập báo cáo, với cả 2 mô hình.
- So sánh có hệ thống 12 mô hình mở trên Text-to-SQL tiếng Việt.
- Quy trình đánh giá: chia tập theo database, loại SQL chuẩn lỗi, phân tích ảnh hưởng của SQL chuẩn lỗi.
- Ứng dụng minh họa. -->

## 6. Bố cục báo cáo

<!-- Viết cuối cùng: một câu cho mỗi chương. -->
