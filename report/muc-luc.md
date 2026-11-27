# Mục lục báo cáo

Báo cáo hoàn chỉnh cho đề tài **"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"** theo quy chuẩn trình bày **Mẫu 5 — Khoa Công nghệ Thông tin, Trường Đại học Sư phạm Kỹ thuật TP.HCM**, tập trung trên bộ dữ liệu **ViBIRD** (`hoadm/vibird`), gồm bản chia từng chương trong `chuong/`, bản ghép đầy đủ [bao-cao-hoan-chinh.md](bao-cao-hoan-chinh.md), và cuốn báo cáo xuất Word hoàn chỉnh [bao-cao-hoan-chinh.docx](bao-cao-hoan-chinh.docx).

## [Phần đầu sách (theo Mẫu 5 Khoa CNTT — HCMUTE)](chuong/00a-phan-dau.md)
- [x] Bìa chính và Bìa phụ (khung viền chuẩn + logo HCMUTE, Bộ môn Trí tuệ Nhân tạo, SV Phan Quốc Viễn – 23110362 & Nghiêm Quang Huy – 23110222, GVHD TS. Phan Thị Huyền Trang, Khóa 2023–2027)
- [x] Phiếu nhận xét của Giáo viên hướng dẫn và Giáo viên phản biện
- [x] Lời cảm ơn
- [x] Tóm tắt
- [x] Mục lục, Danh mục hình vẽ (10 hình), Danh mục bảng biểu (44 bảng), Danh mục ký hiệu và chữ viết tắt (A–Z)

## [Mở đầu](chuong/00-mo-dau.md)
- [x] 1. Lý do chọn đề tài
- [x] 2. Mục tiêu và câu hỏi nghiên cứu (RQ1–RQ4)
- [x] 3. Đối tượng và phạm vi nghiên cứu
- [x] 4. Phương pháp nghiên cứu
- [x] 5. Các đóng góp chính
- [x] 6. Bố cục báo cáo

## [Chương 1. Tổng quan](chuong/01-tong-quan.md)
- [x] 1.1. Bài toán Text-to-SQL
- [x] 1.2. Các bộ dữ liệu Text-to-SQL (Spider, BIRD, ViText2SQL, ViBIRD)
- [x] 1.3. Mô hình ngôn ngữ lớn cho Text-to-SQL
- [x] 1.4. Phản hồi thực thi trong các nghiên cứu trước
- [x] 1.5. Text-to-SQL tiếng Việt và khoảng trống nghiên cứu

## [Chương 2. Cơ sở lý thuyết](chuong/02-co-so-ly-thuyet.md)
- [x] 2.1. Mô hình ngôn ngữ lớn và mô hình chỉ dẫn
- [x] 2.2. Giải mã tham lam và động cơ phục vụ vLLM
- [x] 2.3. Kỹ thuật prompt cho Text-to-SQL
- [x] 2.4. Tinh chỉnh hiệu quả tham số: LoRA và QLoRA
- [x] 2.5. Độ đo Execution Accuracy (EX)
- [x] 2.6. Kiểm định thống kê (khoảng tin cậy Wilson, kiểm định McNemar)

## [Chương 3. Phương pháp](chuong/03-phuong-phap.md)
- [x] 3.1. Tổng quan hệ thống (Hình 3.1)
- [x] 3.2. Thực thi SQL an toàn
- [x] 3.3. Baseline zero-shot
- [x] 3.4. Phản hồi thực thi lúc suy luận
  - [x] 3.4.1. Phân loại kết quả thực thi
  - [x] 3.4.2. Các trục thiết kế và cấu tạo thông điệp
  - [x] 3.4.3. Vòng lặp sửa và quy tắc chọn câu nộp (Thuật toán 3.1, Hình 3.2)
  - [x] 3.4.4. Quy trình phát triển trên tập `tune` và tính chất suy ra cấu hình
- [x] 3.5. Các phương pháp đối chứng
  - [x] 3.5.1. Thang thông tin: tự xem lại và tín hiệu sai (L0–L4)
  - [x] 3.5.2. Đối chứng few-shot
- [x] 3.6. Tinh chỉnh có giám sát bằng QLoRA (SFT)
  - [x] 3.6.1. Đóng gói và sàng lọc dữ liệu SFT tiếng Việt
  - [x] 3.6.2. Cấu hình huấn luyện QLoRA và che nhãn mất mát
  - [x] 3.6.3. Chọn checkpoint và tách biệt điều kiện đánh giá (Điều kiện A và Điều kiện B)

## [Chương 4. Thực nghiệm và đánh giá](chuong/04-thuc-nghiem.md)
- [x] 4.1. Dữ liệu ViBIRD và phân tích khám phá tự động
  - [x] 4.1.1. Tổng quan ViBIRD và cơ sở dữ liệu gốc BIRD
  - [x] 4.1.2. Chia tập train thành `tune` và `fit` (Hình 4.1)
  - [x] 4.1.3. Loại SQL chuẩn lỗi và phân tích chất lượng dữ liệu tự động
  - [x] 4.1.4. Kiểm tra bộ chấm bằng SQL chuẩn
- [x] 4.2. Thiết lập thực nghiệm (Điều kiện A và Điều kiện B)
- [x] 4.3. Chọn mô hình trên ViBIRD `tune` (Hình 4.2)
- [x] 4.4. Thiết kế phản hồi thực thi trên ViBIRD `tune` — ablation và đối chứng (Hình 4.3)
- [x] 4.5. Kết quả chính trên ViBIRD dev
  - [x] 4.5.1. Zero-shot và phản hồi thực thi đầy đủ L4 (Điều kiện A)
  - [x] 4.5.2. So sánh với thang thông tin L0–L4 và baseline few-shot (Điều kiện A, Hình 4.5)
  - [x] 4.5.3. Tinh chỉnh có giám sát QLoRA (SFT) và kết hợp với phản hồi thực thi (Điều kiện B, Hình 4.4, Hình 4.6)
- [x] 4.6. Phân tích chuyên sâu trên ViBIRD dev
  - [x] 4.6.1. Phản hồi thực thi giúp ở đâu và đóng góp của từng loại gợi ý
  - [x] 4.6.2. Phân tích theo độ khó và loại câu SQL (Hình 4.7)
  - [x] 4.6.3. Phân tích lỗi thực thi tự động
  - [x] 4.6.4. Khoảng cách ngôn ngữ tiếng Việt – tiếng Anh (Hình 4.8a)
  - [x] 4.6.5. Phân tích chi phí suy luận và chi phí huấn luyện (Hình 4.8b)
- [x] 4.7. So sánh với các công trình đã công bố

## [Chương 5. Ứng dụng minh họa ViSQL](chuong/05-ung-dung.md)
- [x] 5.1. Kiến trúc hệ thống và cơ chế an toàn
- [x] 5.2. Giao diện và luồng sử dụng minh họa
- [x] 5.3. Giới hạn của ứng dụng minh họa

## [Kết luận và hướng phát triển](chuong/06-ket-luan.md)
- [x] 1. Kết quả đạt được (trả lời RQ1–RQ4)
- [x] 2. Hạn chế của nghiên cứu
- [x] 3. Hướng phát triển

## [Tài liệu tham khảo](tai-lieu-tham-khao.md)
- [x] 22 tài liệu đã đối chiếu và chuẩn hóa

## [Phụ lục](chuong/phu-luc.md)
- [x] Phụ lục A. Prompt đầy đủ và ví dụ vết phản hồi trên ViBIRD dev
- [x] Phụ lục B. Cấu hình chi tiết 12 mô hình ứng viên
- [x] Phụ lục C. Bảng kết quả chi tiết trên ViBIRD dev
- [x] Phụ lục D. Tóm tắt các câu bị loại khỏi ViBIRD train và gói SFT
