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
| Column descriptions | mô tả cột | dùng trong đầu vào D và dữ liệu SFT (`metadata.jsonl`) |
| Evidence (BIRD) | kiến thức ngoài | |
| Zero-shot / few-shot | zero-shot / few-shot | giữ nguyên |
| Prompt | prompt | giữ nguyên |
| Greedy decoding | giải mã tham lam | `temperature = 0` |
| Fine-tuning | tinh chỉnh (fine-tune) | |
| Supervised fine-tuning (SFT) | tinh chỉnh có giám sát (SFT) | |
| LoRA | LoRA | Low-Rank Adaptation; đề tài dùng LoRA trên trọng số gốc bf16 |
| QLoRA | QLoRA | LoRA trên trọng số lượng tử hóa 4 bit; chỉ nhắc ở Chương 1–2, đề tài không dùng |
| Rejection sampling | lấy mẫu có lọc | lọc câu sinh bằng thực thi |
| Ablation | thí nghiệm loại bỏ thành phần (ablation) | |
| Trigger | điều kiện kích hoạt | |
| Value hints | gợi ý giá trị | dò giá trị lưu trữ thực tế trong SQLite |
| Schema hints | gợi ý lược đồ | dò bảng/cột tương tự trong SQLite |
| Repair round | vòng sửa | |
| Self-review | tự xem lại (không chạy SQL) | nấc đối chứng L1 (mọi câu) và L2 (câu thất bại) |
| Binary error signal | tín hiệu sai nhị phân | nấc đối chứng L3 |
| Information ladder (L0–L4) | thang thông tin (L0–L4) | năm mức thông tin thực thi tăng dần |
| ViBIRD train | phần train của ViBIRD | 9.428 câu, chỉ nhắc ở mục 3.2; trong mã nguồn: `train` |
| Training set | tập huấn luyện | 8.270 câu tách từ phần train; kho ví dụ few-shot; trong mã nguồn: `fit` |
| SFT data | dữ liệu SFT | 8.162 mẫu lấy từ tập huấn luyện để tinh chỉnh; trong mã nguồn: gói `vibird_sft_vi` |
| Validation set | tập kiểm định | 551 câu tách từ phần train; chọn mô hình, cấu hình, checkpoint và hệ số α; trong mã nguồn: `tune` |
| Test set | tập kiểm tra | phần dev của ViBIRD (1.534 câu), chỉ dùng để báo cáo; trong thân bài chỉ gọi “tập kiểm tra”; trong mã nguồn: `dev` |
| First attempt | lần thử đầu | câu SQL đầu tiên trong một lượt chạy; không dùng "lần sinh đầu" |
| Model short names | Qwen, Gemma, Qwen-SFT, Gemma-SFT | Qwen2.5-Coder-7B-Instruct, Gemma 4 E4B-it và hai mô hình sau tinh chỉnh LoRA |
| Condition A / input D | Điều kiện A / đầu vào D | prompt không có mô tả cột (chỉ dùng sàng lọc) / prompt có toàn bộ mô tả cột (mọi kết quả chính) |
| Timeout | quá thời gian (timeout) | 30 s khi chạy và trong vòng sửa; khi chấm tập kiểm tra: SQL của mô hình 300 s, SQL chuẩn không giới hạn |
| Instruct model | mô hình chỉ dẫn | |
| Thinking mode | chế độ suy nghĩ | tắt đồng loạt trong thực nghiệm chính |
