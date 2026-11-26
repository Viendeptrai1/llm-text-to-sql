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

<!-- Nguồn chính: docs/phuong-phap.md (đã viết theo dàn ý chương này). -->

### 3.4.1. Phân loại kết quả thực thi

<!-- error / timeout / empty / null / ok. Nguồn: docs/phuong-phap.md "Phân loại kết quả thực thi", src/vitext2sql/feedback.py. -->

### 3.4.2. Các trục thiết kế

<!-- Điều kiện kích hoạt, gợi ý giá trị, gợi ý schema, số dòng kết quả, số vòng.
Nguồn: docs/phuong-phap.md "Năm trục thiết kế". Cấu hình chốt: empty-hints-schema-rows0-r2. -->

### 3.4.3. Vòng lặp sửa

<!-- Hình vòng lặp. Nguồn: docs/phuong-phap.md "Vòng lặp", src/vitext2sql/methods/__init__.py. -->

### 3.4.4. Quy trình phát triển trên tập `tune`

<!-- Chỉ dùng train (`tune`), không dùng dev. Vòng 1 → phát hiện lỗi → vòng 2 thêm gợi ý schema.
Nguồn: docs/phuong-phap.md "Vòng 1", "Vòng 2". -->

## 3.5. Phương pháp đối chứng: tự sửa không chạy SQL (self-review)

<!-- Đã có đối chứng L1 trên tune và dev; mô hình xem lại SQL của mình, không có kết quả thực thi. L2 được suy ra từ L1, không phải lần chạy độc lập. Tối đa hai vòng. Nguồn: docs/phuong-phap.md. Đây là thí nghiệm inference lịch sử riêng. -->

## 3.6. SFT trực tiếp tiếng Việt trên gold SQL

### 3.6.1. Gói ViBIRD tiếng Việt

<!-- Đã chuẩn bị: data/processed/vibird_sft_vi/train.jsonl (8.162), tune.jsonl (551), metadata.jsonl.
Train thuộc fit chính thức; 106 clean ngoài fit và 108 fit bị loại được lưu provenance, không đưa lại vào train. Không dùng tune hoặc dev để cập nhật trọng số.
Nguồn: README.md, notebooks/EDA/02_xu_ly/05_chuan_bi_sft_tieng_viet.ipynb và manifest của gói. -->

### 3.6.2. Prompt và mục tiêu huấn luyện

<!-- Schema toàn database và toàn bộ mô tả cột có sẵn giữ tiếng Anh; câu hỏi/evidence tiếng Việt; thiếu evidence ghi Không có thông tin.; đáp án là gold SQL.
Prompt train/inference đồng nhất. Chỉ tính loss trên đáp án assistant; mask system, user, padding và kiểm tra EOS.
Không tạo trajectory sửa SQL hoặc sinh SQL rồi lọc bằng thực thi. SQL qua sàng lọc không được coi là hoàn hảo về ngữ nghĩa. -->

### 3.6.3. Cấu hình huấn luyện và chọn checkpoint

Đã huấn luyện `Qwen/Qwen2.5-Coder-7B-Instruct` bằng QLoRA trên Modal A100 80 GB:
8.162 mẫu, hai epoch, 1.022 optimizer update. Chọn checkpoint 1022 theo EX trên
551 tune, không dùng dev. Train dùng NF4/bf16; benchmark matched base/SFT trên
T4 dùng NF4/fp16. Cấu hình, nguồn artifact và giới hạn ở
[kết quả SFT](../../docs/ket-qua.md), nhật ký triển khai ở
[checklist](../../notebooks/training/checklist.md).
