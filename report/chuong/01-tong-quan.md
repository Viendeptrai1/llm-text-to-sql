# Chương 1. Tổng quan

<!-- Toàn bộ chương này cần đọc tài liệu; danh sách đọc ở ../tai-lieu-tham-khao.md. -->

## 1.1. Bài toán Text-to-SQL

<!-- Định nghĩa: đầu vào là câu hỏi + schema (+ kiến thức ngoài ở BIRD), đầu ra là câu SQL.
Ví dụ minh họa lấy một câu tiếng Việt trong ViSpider dev, kèm schema rút gọn và SQL chuẩn. -->

## 1.2. Các bộ dữ liệu

<!-- Spider (cross-domain, 200 database), BIRD (database lớn, giá trị bẩn, có evidence).
ViSpider, ViBIRD: bản dịch tiếng Việt trên Hugging Face (hoadm/vispider, hoadm/vibird): tìm bài báo gốc.
ViText2SQL (Nguyen et al., 2020): bộ Text-to-SQL tiếng Việt trước đó.
Bảng: số câu, số database, có/không evidence, có/không nhãn độ khó. -->

## 1.3. Mô hình ngôn ngữ lớn cho Text-to-SQL

<!-- Các hướng: prompting (zero-shot, few-shot, phân rã bài toán), fine-tune mô hình mở.
Nêu ngắn vài công trình tiêu biểu mỗi hướng. -->

## 1.4. Phản hồi thực thi trong các nghiên cứu trước

<!-- Lúc suy luận:
- giải mã có hướng dẫn bằng thực thi (execution-guided decoding);
- sinh nhiều mẫu rồi chọn theo kết quả thực thi;
- tự sửa lỗi dựa trên thông báo lỗi (self-debugging).
Lúc huấn luyện:
- lọc dữ liệu tự sinh bằng thực thi (rejection sampling);
- học tăng cường với phần thưởng là kết quả thực thi.
Đặt phương pháp của đề tài vào bức tranh này: khác ở gợi ý giá trị và gợi ý schema. -->

## 1.5. Text-to-SQL tiếng Việt và khoảng trống nghiên cứu

<!-- Ít công trình dùng LLM cho Text-to-SQL tiếng Việt; chưa có công trình nào đánh giá phản hồi thực thi trên ViSpider/ViBIRD (cần kiểm tra lại khi đọc tài liệu). -->
