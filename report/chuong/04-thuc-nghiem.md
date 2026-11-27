# Chương 4. Thực nghiệm và đánh giá

## 4.1. Dữ liệu

### 4.1.1. ViBIRD và database gốc

<!-- Nguồn: README.md "Dữ liệu". ViBIRD train 9.428 / dev 1.534.
Câu hỏi tiếng Việt; schema và giá trị tiếng Anh. BIRD không công bố test nên ViBIRD dev đóng vai tập kiểm tra. -->

### 4.1.2. Chia train thành `tune` và `fit`

<!-- Nguồn: splits/vibird_train.json, scripts/make_splits.py.
Chia theo database (không database nào xuất hiện ở cả hai phần). Chọn seed trong 200 seed để phân bố loại SQL gần với toàn bộ train.
ViBIRD: tune 551 câu (7 database), fit 8.270, loại 607. Gói SFT tiếng Việt đã chuẩn bị lấy 8.162 mẫu train thuộc fit và giữ đủ 551 tune; 108 fit bị loại và 106 clean ngoài fit có danh sách provenance riêng. -->

### 4.1.3. Loại câu có SQL chuẩn lỗi

<!-- Nguồn: scripts/check_gold.py, outputs/gold_check/.
Loại khỏi train: SQL chuẩn lỗi hoặc quá thời gian; đọc bảng rỗng; lọc theo giá trị lưu ở dạng khác (hoa/thường, khoảng trắng, dấu...).
Không lọc dev; hai câu gold quá thời gian được tính vào mẫu số. -->

### 4.1.4. Kiểm tra bộ chấm bằng SQL chuẩn

<!-- Chạy SQL chuẩn như một "mô hình": 99,87% ViBIRD dev (2 câu quá 30 giây). -->

## 4.2. Thiết lập thực nghiệm

<!-- Nguồn: configs/models.yaml, run_config.json trong outputs/, docs/ket-qua-dev-test.md đầu file.
Bảng phần cứng: 1 × NVIDIA L4 24 GB (Colab), bf16, vLLM 0.34.0, Python 3.12, 64 request song song. THIẾU: CPU, RAM, driver, CUDA, PyTorch.
Bảng cấu hình LLM: greedy, max_tokens 1024, tắt thinking, ngữ cảnh 16k (Gemma 4: 8k, không câu nào bị cắt đầu vào), revision cố định.
Cấu hình phản hồi: kích hoạt khi lỗi/rỗng, gợi ý giá trị + schema, 0 dòng, tối đa 2 vòng. -->

## 4.3. Chọn mô hình

<!-- Nguồn: docs/chon-mo-hinh.md, outputs/model_selection/runs.jsonl.
12 mô hình ≤10B, zero-shot trên `tune`. Theo thứ tự chọn lịch sử dựa trên hai bộ, EX ViBIRD của Qwen2.5-Coder-7B là 59,46; Gemma 4 E4B 54,82; Qwen3.5-9B 53,21.
Chọn Qwen2.5-Coder-7B (chính), Gemma 4 E4B (thứ hai). Không trình bày quyết định lịch sử như một lần chọn chỉ dựa trên ViBIRD. McNemar giữa ba mô hình đầu. Tốc độ. -->

## 4.4. Thiết kế phản hồi thực thi trên `tune` (ablation)

<!-- Nguồn: docs/phuong-phap.md vòng 1, vòng 2; outputs/model_selection/feedback*.jsonl.
Bảng ablation theo từng trục. Phiên bản 2 trên ViBIRD tune: Qwen +3,8; Gemma +3,8 điểm EX so với lần thử đầu.
Đối chứng self-review đã có số liệu trên tune và dev. -->

## 4.5. Kết quả trên ViBIRD dev

### 4.5.1. Zero-shot và phản hồi thực thi

<!-- Nguồn: docs/ket-qua-dev-test.md mục 1, outputs/final/report.json.
Bảng chính (tiếng Việt), kèm khoảng tin cậy Wilson; McNemar cho hai mô hình trên ViBIRD dev: p < 0,001. -->

### 4.5.2. So với các phương pháp đối chứng

<!-- Self-review: docs/phuong-phap.md mục đối chứng. Kết quả inference lịch sử, không phải baseline matched của SFT. -->

### 4.5.3. SFT trực tiếp tiếng Việt

Qwen2.5-Coder-7B SFT (checkpoint 1022, chốt trên tune) được đánh giá trên đủ
1.534 câu ViBIRD dev với cả năm mức L0–L4: 52,61 / 51,76 / 52,80 / 52,80 /
56,13% EX. Hàng này dùng prompt có toàn bộ mô tả cột, backend NF4/fp16 trên
T4 và không giới hạn thời gian SQL, khác điều kiện của mục 4.5.1, nên chỉ so
sánh trong cùng hàng. Phản hồi đầy đủ (L4) tăng 3,52 điểm so với L0, sửa đúng
54 câu và không làm hỏng câu nào; tự xem lại mọi câu (L1) làm giảm điểm. Nguồn
bảng và kết quả từng câu ở [báo cáo kết quả](../../docs/ket-qua.md).

## 4.6. Phân tích

### 4.6.1. Sửa đúng, sửa hỏng và ảnh hưởng của SQL chuẩn lỗi

<!-- Nguồn: docs/ket-qua-dev-test.md mục 3. check_gold không phát hiện câu ViBIRD dev nào lọc theo giá trị lưu ở dạng khác; hai câu gold quá thời gian vẫn trong mẫu số. -->

### 4.6.2. Theo độ khó

<!-- Nguồn: docs/ket-qua-dev-test.md mục 5. ViBIRD dev có nhãn độ khó của BIRD. -->

### 4.6.3. Loại lỗi

<!-- Tự động: docs/ket-qua-dev-test.md mục 4.
CẦN LÀM: phân tích thủ công ~100 câu sai; nhóm lỗi: chọn sai bảng/cột, sai giá trị, sai JOIN/GROUP BY, hiểu sai câu tiếng Việt, SQL chuẩn sai. -->

### 4.6.4. Khoảng cách tiếng Việt – tiếng Anh

<!-- Nguồn: docs/ket-qua-dev-test.md mục 6. Phản hồi thực thi thu hẹp khoảng cách tới đâu. -->

### 4.6.5. Chi phí

<!-- Nguồn: docs/ket-qua-dev-test.md mục 2. 1,24–1,30 lần gọi mỗi câu trên ViBIRD dev; token; thời gian sinh. -->

## 4.7. So sánh với các công trình đã công bố

<!-- CẦN TÀI LIỆU. Ghi rõ khác biệt về cách chấm EX, mô hình, tập dữ liệu. -->
