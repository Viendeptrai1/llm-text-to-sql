# Mục lục và tiến độ

Đánh dấu `[x]` khi mục đã có bản nháp. Nhãn sau mỗi mục cho biết nội dung đã sẵn sàng chưa:

- **có số liệu**: số liệu, thiết kế đã có trong `docs/` hoặc `outputs/`, chỉ còn viết;
- **cần chạy**: phải chạy thêm thực nghiệm;
- **cần tài liệu**: phải đọc và trích dẫn tài liệu;
- **chỉ viết**: không cần thêm gì.

Ghi chú nguồn cho từng mục nằm trong file chương tương ứng. Số bảng và số hình trong bản nháp là tạm (có chỗ dùng hậu tố a, b khi chèn bảng mới); đánh số lại khi chuyển sang mẫu của khoa.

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
- [ ] 1.2. Các bộ dữ liệu: Spider, BIRD, ViSpider, ViBIRD — cần tài liệu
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

- [x] 3.1. Tổng quan hệ thống — bản nháp 1, chờ duyệt
- [x] 3.2. Thực thi SQL an toàn — bản nháp 1, chờ duyệt
- [x] 3.3. Baseline zero-shot — bản nháp 1, chờ duyệt
- [x] 3.4. Phản hồi thực thi lúc suy luận — bản nháp 1, chờ duyệt
  - [x] 3.4.1. Phân loại kết quả thực thi
  - [x] 3.4.2. Các trục thiết kế (kèm 2 ví dụ thật)
  - [x] 3.4.3. Vòng lặp sửa (Thuật toán 3.1)
  - [x] 3.4.4. Quy trình phát triển trên tập `tune`
- [x] 3.5. Các phương pháp đối chứng
  - [x] 3.5.1. Thang thông tin: tự xem lại và tín hiệu sai — bản nháp 1, chờ duyệt
  - [x] 3.5.2. Few-shot — bản nháp 1, chờ duyệt
- [ ] 3.6. Fine-tune với tín hiệu thực thi — cần chạy
  - [ ] 3.6.1. SFT trên SQL chuẩn
  - [ ] 3.6.2. Sinh dữ liệu và lọc bằng thực thi
  - [ ] 3.6.3. Cấu hình huấn luyện

## [Chương 4. Thực nghiệm và đánh giá](chuong/04-thuc-nghiem.md)

- [x] 4.1. Dữ liệu — bản nháp 1, chờ duyệt
  - [x] 4.1.1. ViSpider, ViBIRD và database gốc
  - [x] 4.1.2. Chia train thành `tune` và `fit`
  - [x] 4.1.3. Loại câu có SQL chuẩn lỗi
  - [x] 4.1.4. Kiểm tra bộ chấm bằng SQL chuẩn
- [x] 4.2. Thiết lập thực nghiệm — bản nháp 1, chờ duyệt
- [x] 4.3. Chọn mô hình — bản nháp 1, chờ duyệt
- [x] 4.4. Thiết kế phản hồi thực thi trên `tune` (ablation) — bản nháp 1, chờ duyệt (kể cả 4.4.5 đối chứng, 4.4.6 few-shot)
- [ ] 4.5. Kết quả trên dev/test
  - [x] 4.5.1. Zero-shot và phản hồi thực thi — bản nháp 1, chờ duyệt
  - [x] 4.5.2. So với các phương pháp đối chứng — thang thông tin và few-shot: bản nháp 1, chờ duyệt
  - [ ] 4.5.3. Fine-tune và kết hợp với phản hồi thực thi — cần chạy
- [x] 4.6. Phân tích — bản nháp 1, chờ duyệt
  - [x] 4.6.1. Phản hồi thực thi giúp ở đâu (kể cả ảnh hưởng của SQL chuẩn lỗi, ablation nội dung thông điệp trên dev/test)
  - [x] 4.6.2. Theo độ khó
  - [x] 4.6.3. Loại lỗi — bản nháp 1; phân tích 100 câu: nhãn lượt đầu của Claude, chờ tác giả rà
  - [x] 4.6.4. Khoảng cách tiếng Việt – tiếng Anh — bản nháp 1; chất lượng bản dịch: nhãn lượt đầu, chờ rà
  - [x] 4.6.5. Chi phí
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
