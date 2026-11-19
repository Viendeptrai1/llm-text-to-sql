# Chương 4. Thực nghiệm và đánh giá

## 4.1. Dữ liệu

### 4.1.1. ViSpider, ViBIRD và database gốc

<!-- Nguồn: README.md "Dữ liệu". ViSpider train 8.659 / dev 1.034 / test 2.147; ViBIRD train 9.428 / dev 1.534.
Câu hỏi tiếng Việt; schema và giá trị tiếng Anh. BIRD không công bố test nên ViBIRD dev đóng vai tập kiểm tra. -->

### 4.1.2. Chia train thành `tune` và `fit`

<!-- Nguồn: splits/*.json, scripts/make_splits.py, hình hinh/data-split.html.
Chia theo database (không database nào xuất hiện ở cả hai phần). Chọn seed trong 200 seed để phân bố loại SQL gần với toàn bộ train.
ViSpider: tune 545 câu (9 database), fit 6.603, loại 1.511.
ViBIRD: tune 551 câu (7 database), fit 8.270, loại 607. -->

### 4.1.3. Loại câu có SQL chuẩn lỗi

<!-- Nguồn: scripts/check_gold.py, outputs/gold_check/.
Loại khỏi train: SQL chuẩn lỗi hoặc quá thời gian; đọc bảng rỗng; lọc theo giá trị lưu ở dạng khác (hoa/thường, khoảng trắng, dấu...).
Không lọc dev/test: báo cáo ảnh hưởng riêng ở 4.6.1. -->

### 4.1.4. Kiểm tra bộ chấm bằng SQL chuẩn

<!-- Chạy SQL chuẩn như một "mô hình": 100% ViSpider dev, 100% ViSpider test, 99,87% ViBIRD dev (2 câu quá 30 giây). -->

## 4.2. Thiết lập thực nghiệm

<!-- Nguồn: configs/models.yaml, run_config.json trong outputs/, docs/ket-qua-dev-test.md đầu file.
Bảng phần cứng: 1 × NVIDIA L4 24 GB (Colab), bf16, vLLM 0.34.0, Python 3.12, 64 request song song. THIẾU: CPU, RAM, driver, CUDA, PyTorch.
Bảng cấu hình LLM: greedy, max_tokens 1024, tắt thinking, ngữ cảnh 16k (Gemma 4: 8k, không câu nào bị cắt đầu vào), revision cố định.
Cấu hình phản hồi: kích hoạt khi lỗi/rỗng, gợi ý giá trị + schema, 0 dòng, tối đa 2 vòng. -->

## 4.3. Chọn mô hình

<!-- Nguồn: docs/chon-mo-hinh.md, outputs/model_selection/runs.jsonl.
12 mô hình ≤10B, zero-shot trên `tune`. Ba mô hình đầu: Qwen2.5-Coder-7B (75,96 / 59,46), Gemma 4 E4B (77,80 / 54,82), Qwen3.5-9B (73,21 / 53,21).
Chọn Qwen2.5-Coder-7B (chính), Gemma 4 E4B (thứ hai). McNemar giữa ba mô hình đầu. Tốc độ. -->

## 4.4. Thiết kế phản hồi thực thi trên `tune` (ablation)

<!-- Nguồn: docs/phan-hoi-thuc-thi.md vòng 1, vòng 2; outputs/model_selection/feedback*.jsonl.
Bảng ablation theo từng trục. Phiên bản 2 trên tune: Qwen +5,0 / +3,8; Gemma +2,0 / +3,8 điểm EX.
CẦN CHẠY: đối chứng self-review trên tune. -->

## 4.5. Kết quả trên dev/test

### 4.5.1. Zero-shot và phản hồi thực thi

<!-- Nguồn: docs/ket-qua-dev-test.md mục 1, outputs/final/report.json.
Bảng chính (tiếng Việt), kèm khoảng tin cậy Wilson; McNemar: cả 6 so sánh p < 0,05. -->

### 4.5.2. So với các phương pháp đối chứng

<!-- CẦN CHẠY: self-review, few-shot, few-shot + phản hồi; (tùy) chọn SQL bằng thực thi. -->

### 4.5.3. Fine-tune và kết hợp với phản hồi thực thi

<!-- CẦN CHẠY: bảng 2×2 cho mỗi mô hình. -->

## 4.6. Phân tích

### 4.6.1. Sửa đúng, sửa hỏng và ảnh hưởng của SQL chuẩn lỗi

<!-- Nguồn: docs/ket-qua-dev-test.md mục 3. Trên ViSpider dev, cả 13 câu "sửa hỏng" của Qwen đều do SQL chuẩn có vấn đề. -->

### 4.6.2. Theo độ khó

<!-- Nguồn: docs/ket-qua-dev-test.md mục 5. ViBIRD có nhãn độ khó; ViSpider dùng độ khó xấp xỉ (ghi rõ). -->

### 4.6.3. Loại lỗi

<!-- Tự động: docs/ket-qua-dev-test.md mục 4.
CẦN LÀM: phân tích thủ công ~100 câu sai; nhóm lỗi: chọn sai bảng/cột, sai giá trị, sai JOIN/GROUP BY, hiểu sai câu tiếng Việt, SQL chuẩn sai. -->

### 4.6.4. Khoảng cách tiếng Việt – tiếng Anh

<!-- Nguồn: docs/ket-qua-dev-test.md mục 6. Phản hồi thực thi thu hẹp khoảng cách tới đâu. -->

### 4.6.5. Chi phí

<!-- Nguồn: docs/ket-qua-dev-test.md mục 2. 1,09–1,30 lần gọi mỗi câu; token; thời gian sinh; CU. -->

## 4.7. So sánh với các công trình đã công bố

<!-- CẦN TÀI LIỆU. Ghi rõ khác biệt về cách chấm EX, mô hình, tập dữ liệu. -->
