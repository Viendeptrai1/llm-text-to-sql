# Bảng thuật ngữ và từ viết tắt

Các thuật ngữ dưới đây được sử dụng thống nhất xuyên suốt toàn bộ báo cáo. Khi xuất hiện lần đầu, báo cáo ghi thuật ngữ tiếng Việt kèm thuật ngữ tiếng Anh trong ngoặc đơn; các lần sau sử dụng thống nhất một dạng.

| Tiếng Anh | Dùng trong báo cáo | Ghi chú |
|---|---|---|
| Large language model (LLM) | mô hình ngôn ngữ lớn (LLM) | |
| Text-to-SQL | Text-to-SQL | giữ nguyên |
| Execution feedback | phản hồi thực thi | |
| Execution Accuracy (EX) | độ chính xác thực thi (EX) | so tập hợp dòng theo chuẩn BIRD |
| Gold SQL | SQL chuẩn | trong mã nguồn gọi là `gold` |
| Noisy gold | SQL chuẩn có lỗi | |
| Schema | lược đồ (schema) | sau lần đầu có thể viết `schema` |
| Schema linking | liên kết lược đồ | |
| Column descriptions | mô tả cột | dùng trong Điều kiện B (`metadata.jsonl`) |
| Evidence (BIRD) | kiến thức ngoài | |
| Zero-shot / few-shot | zero-shot / few-shot | giữ nguyên |
| Prompt | prompt | giữ nguyên |
| Greedy decoding | giải mã tham lam | `temperature = 0` |
| Fine-tuning | tinh chỉnh (fine-tune) | |
| Supervised fine-tuning (SFT) | tinh chỉnh có giám sát (SFT) | |
| LoRA / QLoRA | LoRA / QLoRA | Low-Rank Adaptation / Quantized LoRA |
| NF4 (4-bit NormalFloat) | NF4 | kiểu lượng tử hóa 4-bit dùng trong QLoRA |
| Rejection sampling | lấy mẫu có lọc | lọc câu sinh bằng thực thi |
| Ablation | thí nghiệm loại bỏ thành phần (ablation) | |
| Trigger | điều kiện kích hoạt | |
| Value hints | gợi ý giá trị | dò giá trị lưu trữ thực tế trong SQLite |
| Schema hints | gợi ý lược đồ | dò bảng/cột tương tự trong SQLite |
| Repair round | vòng sửa | |
| Self-review | tự xem lại (không chạy SQL) | nấc đối chứng L1 (mọi câu) và L2 (câu thất bại) |
| Binary error signal | tín hiệu sai nhị phân | nấc đối chứng L3 |
| Information ladder (L0–L4) | thang thông tin (L0–L4) | năm mức thông tin thực thi tăng dần |
| ViBIRD train | tập nguồn ViBIRD-train | 9.428 câu; trong mã nguồn: `train` |
| Training set | tập huấn luyện | 8.270 câu tách từ tập nguồn; kho ví dụ few-shot; trong mã nguồn: `fit` |
| SFT data | dữ liệu SFT | 8.162 mẫu lấy từ tập huấn luyện để tinh chỉnh; trong mã nguồn: gói `vibird_sft_vi` |
| Validation set | tập kiểm định | 551 câu tách từ tập nguồn; chọn mô hình, cấu hình và checkpoint; trong mã nguồn: `tune` |
| Test set | tập kiểm tra | tập dev của ViBIRD (1.534 câu), chỉ dùng để báo cáo; trong mã nguồn: `dev` |
| First attempt | lần thử đầu | câu SQL đầu tiên trong một lượt chạy; không dùng "lần sinh đầu" |
| Model short names | Qwen, Gemma, Qwen-SFT | Qwen2.5-Coder-7B-Instruct, Gemma 4 E4B-it và Qwen sau tinh chỉnh QLoRA |
| Condition A / Condition B | Điều kiện A / Điều kiện B | tách biệt vLLM bf16 (không mô tả cột) với PEFT NF4 (có mô tả cột) |
| Timeout | quá thời gian (timeout) | 30 s ở Điều kiện A; không giới hạn ở Điều kiện B |
| Instruct model | mô hình chỉ dẫn | |
| Thinking mode | chế độ suy nghĩ | tắt đồng loạt trong thực nghiệm chính |
