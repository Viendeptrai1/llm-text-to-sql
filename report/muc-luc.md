# Mục lục và tiến độ

Đánh dấu `[x]` khi mục đã có bản nháp. Nhãn sau mỗi mục cho biết nội dung đã sẵn sàng chưa:

- **có số liệu**: số liệu, thiết kế đã có trong `docs/` hoặc `outputs/`, chỉ còn viết;
- **cần chạy**: phải chạy thêm thực nghiệm;
- **cần tài liệu**: phải đọc và trích dẫn tài liệu;
- **chỉ viết**: không cần thêm gì.

Ghi chú nguồn cho từng mục nằm trong file chương tương ứng.

## Phần đầu (làm cuối cùng)

- [ ] Trang bìa, nhận xét của giảng viên — theo mẫu của khoa
- [ ] Lời cảm ơn — chỉ viết
- [ ] Tóm tắt — chỉ viết (sau khi xong các chương)
- [ ] Mục lục, danh mục bảng, danh mục hình, danh mục từ viết tắt — tự sinh khi chuyển sang mẫu

## [Mở đầu](chuong/00-mo-dau.md)

- [ ] 1. Lý do chọn đề tài — cần tài liệu
- [ ] 2. Mục tiêu và câu hỏi nghiên cứu — chỉ viết
- [ ] 3. Đối tượng và phạm vi — chỉ viết
- [ ] 4. Phương pháp nghiên cứu — chỉ viết
- [ ] 5. Đóng góp — chỉ viết (sau khi có kết quả fine-tune)
- [ ] 6. Bố cục báo cáo — chỉ viết

## [Chương 1. Tổng quan](chuong/01-tong-quan.md)

- [ ] 1.1. Bài toán Text-to-SQL — cần tài liệu
- [ ] 1.2. Các bộ dữ liệu: BIRD, ViBIRD — cần tài liệu
- [ ] 1.3. Mô hình ngôn ngữ lớn cho Text-to-SQL — cần tài liệu
- [ ] 1.4. Phản hồi thực thi trong các nghiên cứu trước — cần tài liệu
- [ ] 1.5. Text-to-SQL tiếng Việt và khoảng trống nghiên cứu — cần tài liệu

## [Chương 2. Cơ sở lý thuyết](chuong/02-co-so-ly-thuyet.md)

- [ ] 2.1. Mô hình ngôn ngữ lớn và mô hình chỉ dẫn (instruct) — cần tài liệu
- [ ] 2.2. Sinh văn bản: giải mã tham lam và lấy mẫu — chỉ viết
- [ ] 2.3. Kỹ thuật prompt cho Text-to-SQL — cần tài liệu
- [ ] 2.4. Fine-tune hiệu quả tham số (LoRA) — cần tài liệu
- [ ] 2.5. Độ đo Execution Accuracy — có số liệu
- [ ] 2.6. Kiểm định thống kê: khoảng tin cậy Wilson, kiểm định McNemar — chỉ viết

## [Chương 3. Phương pháp](chuong/03-phuong-phap.md)

- [ ] 3.1. Tổng quan hệ thống — có số liệu
- [ ] 3.2. Thực thi SQL an toàn — có số liệu
- [ ] 3.3. Baseline zero-shot — có số liệu
- [ ] 3.4. Phản hồi thực thi lúc suy luận — có số liệu
  - [ ] 3.4.1. Phân loại kết quả thực thi
  - [ ] 3.4.2. Các trục thiết kế
  - [ ] 3.4.3. Vòng lặp sửa
  - [ ] 3.4.4. Quy trình phát triển trên tập `tune`
- [ ] 3.5. Phương pháp đối chứng: tự sửa không chạy SQL (self-review) — có số liệu lịch sử
- [ ] 3.6. SFT trực tiếp tiếng Việt trên gold SQL — đã có full run và số liệu; cần viết
  - [ ] 3.6.1. Gói ViBIRD tiếng Việt: 8.162 train và 551 tune
  - [ ] 3.6.2. Prompt toàn bộ mô tả và loss trên đáp án SQL
  - [ ] 3.6.3. QLoRA Qwen2.5-Coder-7B: cấu hình A100 thực tế và chọn checkpoint

## [Chương 4. Thực nghiệm và đánh giá](chuong/04-thuc-nghiem.md)

- [ ] 4.1. Dữ liệu — có số liệu
  - [ ] 4.1.1. ViBIRD và database gốc
  - [ ] 4.1.2. Chia train thành `tune` và `fit`
  - [ ] 4.1.3. Loại câu có SQL chuẩn lỗi
  - [ ] 4.1.4. Kiểm tra bộ chấm bằng SQL chuẩn
- [ ] 4.2. Thiết lập thực nghiệm — có số liệu (thiếu CPU, RAM, CUDA)
- [ ] 4.3. Chọn mô hình — có số liệu; lần chọn lịch sử dựa trên hai bộ
- [ ] 4.4. Thiết kế phản hồi thực thi trên `tune` (ablation) — có số liệu, kể cả đối chứng self-review
- [ ] 4.5. Kết quả trên ViBIRD dev
  - [ ] 4.5.1. Zero-shot và phản hồi thực thi — có số liệu
  - [ ] 4.5.2. So với self-review — có số liệu lịch sử
  - [ ] 4.5.3. Base và SFT trực tiếp tiếng Việt — có số liệu dev, cần viết; xem docs/ket-qua.md
- [ ] 4.6. Phân tích
  - [ ] 4.6.1. Sửa đúng, sửa hỏng và ảnh hưởng của SQL chuẩn lỗi — có số liệu
  - [ ] 4.6.2. Theo độ khó — có số liệu
  - [ ] 4.6.3. Loại lỗi: tự động (có số liệu) và thủ công (cần chạy)
  - [ ] 4.6.4. Khoảng cách tiếng Việt – tiếng Anh — có số liệu
  - [ ] 4.6.5. Chi phí: số lần gọi, token, thời gian — có số liệu
- [ ] 4.7. So sánh với các công trình đã công bố — cần tài liệu

## [Chương 5. Ứng dụng minh họa](chuong/05-ung-dung.md)

- [ ] 5.1. Kiến trúc — đang làm (`demo/`)
- [ ] 5.2. Giao diện và cách dùng — đang làm
- [ ] 5.3. Giới hạn — chỉ viết

## [Kết luận và hướng phát triển](chuong/06-ket-luan.md)

- [ ] Kết quả đạt được (trả lời từng câu hỏi nghiên cứu)
- [ ] Hạn chế
- [ ] Hướng phát triển

## [Tài liệu tham khảo](tai-lieu-tham-khao.md)

## [Phụ lục](chuong/phu-luc.md)

- [ ] A. Prompt đầy đủ — có số liệu
- [ ] B. Cấu hình 12 mô hình ứng viên — có số liệu
- [ ] C. Bảng kết quả đầy đủ — có số liệu
- [ ] D. Danh sách câu bị loại khỏi `tune` / `fit` — có số liệu
