# Kết quả

Mọi con số trong file này là EX (%) trên **ViBIRD dev, câu hỏi tiếng Việt, đủ 1.534 câu**. Dev chỉ được chạy sau khi đã chốt cấu hình; không dùng dev để chọn mô hình, prompt hay checkpoint.

## Bảng cuối (đầu vào D)

Prompt có toàn bộ mô tả cột, vLLM 0.34 bf16 trên L40S, SQL giới hạn 30 giây (29/11/2026). EX / Soft F1; trong ngoặc là số câu sửa đúng / làm sai so với lần thử đầu của cùng lượt chạy.

| Cấu hình | Qwen2.5-Coder-7B | Gemma 4 E4B | Lần gọi / câu |
|---|---:|---:|---:|
| Zero-shot (lần thử đầu của lượt PHTT) | 46,22 / 49,32 | 54,17 / 56,80 | 1,00 |
| + Báo lỗi/rỗng | 48,63 / 52,17 (34/0) | 57,82 / 60,94 (56/0) | 1,23–1,29 |
| + Gợi ý giá trị | 49,80 / 53,66 (57/0) | 59,26 / 62,60 (79/0) | 1,21–1,30 |
| + Gợi ý lược đồ (PHTT cơ bản) | 50,52 / 54,51 (71/0) | 58,87 / 62,25 (73/0) | 1,21–1,30 |
| + Kết quả đáng ngờ | 52,09 / 56,02 (89/0) | 61,28 / 64,75 (104/0) | 1,26–1,36 |
| **PHTT** (+ Chẩn đoán) | **52,22 / 56,13 (92/0)** | **61,47 / 65,01 (112/0)** | 1,27–1,36 |
| Tự xem lại | 45,31 / 48,34 (16/29) | 55,74 / 58,29 (45/21) | 2,22–2,25 |

Few-shot (3 ví dụ ngẫu nhiên): Qwen 46,61, Gemma 51,30; few-shot + PHTT cơ bản (Qwen) 52,28. Câu hỏi tiếng Anh với PHTT cơ bản: Qwen 57,69, Gemma 61,15. Phân rã câu sai còn lại: `outputs/error_breakdown/final_dev.json`. Số liệu gốc ở `outputs/vibird-dev-{vi,en}/*/…-with-descriptions/`.

## Bảng cũ (Điều kiện A, thang L0–L4)

| Mô hình | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại có chọn lọc | L3 chỉ tín hiệu | L4 phản hồi đầy đủ |
|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | 47,59 | 46,61 | 48,50 | 49,15 | 51,56 |
| Gemma 4 E4B | 51,37 | 53,46 | 53,26 | 54,63 | **56,58** |
| Qwen2.5-Coder-7B SFT (ckpt 1022)† | 52,61 | 51,76 | 52,80 | 52,80 | **56,13** |

† Hàng SFT đo trong điều kiện khác hai hàng trên: prompt có toàn bộ mô tả cột, Transformers + PEFT NF4/fp16 trên Kaggle T4, SQL không giới hạn thời gian (25–26/11/2026). Hai hàng trên: prompt không có mô tả cột, vLLM 0.34 bf16 trên L4, SQL giới hạn 30 giây (19/11/2026). So sánh trong từng hàng là hợp lệ; không so chéo giữa hàng SFT và hai hàng trên.

## Phản hồi thực thi

- Với đầu vào D, PHTT tăng +6,00 (Qwen) và +7,30 điểm (Gemma) so với zero-shot, không làm sai câu nào (p < 10⁻²⁷). Báo lỗi/rỗng và kiểm tra kết quả đáng ngờ đóng góp nhiều nhất; chẩn đoán gần như không đổi EX; tự xem lại không giúp.
- Ở Điều kiện A: L4 hơn mọi đối chứng một cách có ý nghĩa (McNemar, p < 0,001) ở cả hai mô hình: Qwen +3,97 và Gemma +5,21 điểm so với zero-shot.
- Riêng nội dung phản hồi (từ L3 lên L4) đóng góp +2,4 điểm (Qwen) và +2,0 điểm (Gemma). Tự xem lại mà không có thông tin (L1) thì tùy mô hình: Qwen giảm, Gemma tăng nhưng tốn gấp đôi số lần gọi.
- Đối chứng câu hỏi tiếng Anh (cùng database và gold) nằm trong [nhật ký lịch sử](ket-qua-dev-test.md). Số liệu gốc ở `outputs/vibird-dev-{vi,en}/` và `outputs/final/report.json`, `outputs/controls/report.json`.

## SFT QLoRA (Qwen2.5-Coder-7B)

Full run `20261124T080437815915Z-e465ccb5…`: 2 epoch, 1.022 update trên Modal A100 80 GB. Checkpoint **1022** được chọn theo EX trên tune: base 57,17 → epoch 1 64,07 → epoch 2 **64,61**. Adapter SHA-256: `66ca5fea…aab4`.

| Chỉ số trên dev (L0) | SFT ckpt 1022 |
|---|---:|
| EX (%) | **52,61** (KTC 95%: 50,11–55,10) |
| Số câu đúng | 807 / 1.534 |
| SQL chạy được (%) | 94,98 |
| SQL lỗi | 77 |
| Thời gian sinh trung bình (giây/câu) | 9,89 |

- Theo độ khó: simple 59,46, moderate 46,34, challenging 28,97 (145 câu).

Phản hồi thực thi trên mô hình SFT (cùng điều kiện với L0 ở trên; câu SQL đầu tiên của cả 1.534 câu trùng với lần đo L0):

| Mức | EX (%) | Sửa đúng / làm sai so với L0 | McNemar p | Lần gọi / câu |
|---|---:|---:|---:|---:|
| L1 tự xem lại mọi câu | 51,76 | 8 / 21 | 0,024 | 2,10 |
| L2 tự xem lại có chọn lọc | 52,80 | 3 / 0 | 0,25 | 1,19 |
| L3 chỉ tín hiệu | 52,80 | 3 / 0 | 0,25 | 1,19 |
| L4 phản hồi đầy đủ | **56,13** | 54 / 0 | 1,1 × 10⁻¹⁶ | 1,21 |

Tự xem lại mọi câu (L1) làm hỏng nhiều câu đúng hơn số câu sửa được: mô hình đổi SQL ở 138 câu, trong đó 60 câu vốn đã đúng. Chỉ phản hồi đầy đủ (L4) tăng rõ, không làm hỏng câu nào. Số liệu gốc ở `outputs/vibird-dev-vi/qwen2.5-coder-7b/exec_feedback-*-sft1022-with-descriptions/`; chi phí và biểu đồ ở [notebook chi phí của lượt cũ](https://github.com/Viendeptrai1/llm-text-to-sql/blob/a32a131dbf4e1d7a257833309dcfd1ab044a29b5/notebooks/results/13_chi_phi_va_phan_tich.ipynb).

## Nhận xét chung

Phản hồi thực thi đầy đủ (L4) tăng EX ở cả ba hàng: Qwen2.5-Coder-7B +3,97, Gemma 4 +5,21 và mô hình SFT +3,52 điểm, với khoảng 1,1–1,3 lần gọi mỗi câu. Các đối chứng không có nội dung thực thi (L1–L3) tăng ít hoặc làm giảm điểm, nên phần cải thiện đến từ nội dung phản hồi chứ không phải từ việc gọi mô hình thêm lần nữa. Tổ hợp SFT + L4 đạt 56,13, cao nhất trong điều kiện đo của hàng SFT.

## Artifact

Artifact lớn không đưa vào git:

- **Full run:** `D:/vits-training-archive/20261124T080437815915Z-e465ccb5726243e3bbbea63fc0bf7d5f/`.
- **Benchmark dev:** `D:/vits-training-archive/vibird-dev-benchmark-2026/completed/vibird-dev-benchmark/`.
- **Source release của run:** `D:/vits-envs/vits-sft-release/`, commit `ea560a2d…`.

Notebook đọc kết quả, đều chỉ đọc archive: [đánh giá trước/sau fine-tuning trên dev](https://github.com/Viendeptrai1/llm-text-to-sql/blob/a32a131dbf4e1d7a257833309dcfd1ab044a29b5/notebooks/results/12_danh_gia_truoc_sau_finetuning.ipynb) (EX, khoảng tin cậy, McNemar, theo độ khó, loại SQL, database, loại lỗi, thời gian) và [nhật ký huấn luyện](https://github.com/Viendeptrai1/llm-text-to-sql/blob/a32a131dbf4e1d7a257833309dcfd1ab044a29b5/notebooks/results/11_ket_qua_fine_tuning.ipynb), đường dẫn đặt qua `VITS_ARTIFACTS_DIR`. Notebook benchmark Kaggle nằm ở [notebooks/evaluation/](https://github.com/Viendeptrai1/llm-text-to-sql/blob/4b77870425af192d670b06b998692619d90837f9/notebooks/evaluation/09_kaggle_benchmark_dev.ipynb).
