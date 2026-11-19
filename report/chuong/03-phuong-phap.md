# Chương 3. Phương pháp

## 3.1. Tổng quan hệ thống

<!-- Nguồn: CLAUDE.md "Architecture", src/vitext2sql/run.py.
Hình: load_examples → phương pháp (zero-shot / phản hồi / ...) → predictions.jsonl → chấm → metrics.json.
Mô hình được phục vụ bằng vLLM qua API kiểu OpenAI; cấu hình mô hình trong configs/models.yaml. -->

## 3.2. Thực thi SQL an toàn

<!-- Nguồn: src/vitext2sql/executor.py.
Mở database chỉ đọc; giới hạn thời gian bằng progress handler; không ném lỗi mà trả về ExecResult (lỗi, dòng, cột, thời gian).
Cùng một hàm cho chấm điểm và cho phản hồi. -->

## 3.3. Baseline zero-shot

<!-- Nguồn: src/vitext2sql/prompts.py.
Prompt system + user (schema CREATE TABLE, evidence, câu hỏi). Trích SQL: khối ```sql cuối cùng, giữ câu lệnh đầu tiên. -->

## 3.4. Phản hồi thực thi lúc suy luận

<!-- Nguồn chính: docs/phan-hoi-thuc-thi.md (đã viết theo dàn ý chương này). -->

### 3.4.1. Phân loại kết quả thực thi

<!-- error / timeout / empty / null / ok. Nguồn: docs/phan-hoi-thuc-thi.md "Phân loại kết quả thực thi", src/vitext2sql/feedback.py. -->

### 3.4.2. Các trục thiết kế

<!-- Điều kiện kích hoạt, gợi ý giá trị, gợi ý schema, số dòng kết quả, số vòng.
Nguồn: docs/phan-hoi-thuc-thi.md "Năm trục thiết kế". Cấu hình chốt: empty-hints-schema-rows0-r2. -->

### 3.4.3. Vòng lặp sửa

<!-- Hình vòng lặp. Nguồn: docs/phan-hoi-thuc-thi.md "Vòng lặp", src/vitext2sql/methods/__init__.py. -->

### 3.4.4. Quy trình phát triển trên tập `tune`

<!-- Chỉ dùng train (`tune`), không dùng dev. Vòng 1 → phát hiện lỗi → vòng 2 thêm gợi ý schema.
Nguồn: docs/phan-hoi-thuc-thi.md "Vòng 1", "Vòng 2". -->

## 3.5. Các phương pháp đối chứng

### 3.5.1. Tự sửa không chạy SQL (self-review)

<!-- CẦN CHẠY. Mô hình xem lại SQL của mình, không có kết quả thực thi. Cùng số vòng tối đa với phản hồi thực thi. -->

### 3.5.2. Few-shot

<!-- CẦN CHẠY. Ví dụ lấy từ `fit` (không trùng database với tune/dev/test). -->

## 3.6. Fine-tune với tín hiệu thực thi

### 3.6.1. SFT trên SQL chuẩn

<!-- CẦN CHẠY. Dữ liệu: `fit`; prompt huấn luyện giống prompt suy luận. -->

### 3.6.2. Sinh dữ liệu và lọc bằng thực thi

<!-- CẦN CHẠY. Sinh nhiều SQL cho mỗi câu trong `fit`, giữ câu có kết quả trùng SQL chuẩn. Báo cáo kích thước dữ liệu sau lọc. -->

### 3.6.3. Cấu hình huấn luyện

<!-- CẦN CHẠY. Siêu tham số LoRA cố định trước, giống nhau cho hai mô hình; chọn checkpoint trên `tune`. -->
