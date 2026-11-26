# Kết quả

Mọi con số trong file này là EX (%) trên **ViBIRD dev, câu hỏi tiếng Việt, đủ 1.534 câu**. Dev chỉ được chạy sau khi đã chốt cấu hình; không dùng dev để chọn mô hình, prompt hay checkpoint.

Hai thí nghiệm được đo trong **hai môi trường khác nhau**, nên không ghép số của bảng này với bảng kia:

| | Phản hồi thực thi (19/11/2026) | SFT (25/11/2026) |
|---|---|---|
| Backend | vLLM 0.34, bf16, Colab L4 | Transformers + PEFT, NF4/fp16, Kaggle T4 |
| Giới hạn thời gian SQL | 30 giây | không giới hạn |
| Baseline Qwen2.5-Coder-7B zero-shot | 47,59 | 47,13 (matched) |

## Phản hồi thực thi

| Mô hình | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại có chọn lọc | L3 chỉ tín hiệu | L4 phản hồi đầy đủ |
|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | 47,59 | 46,61 | 48,50 | 49,15 | **51,56** |
| Gemma 4 E4B | 51,37 | 53,46 | 53,26 | 54,63 | **56,58** |
| Lần gọi / câu | 1,0 | 2,1–2,3 | 1,1–1,3 | 1,1–1,3 | 1,1–1,3 |

- L4 hơn mọi đối chứng một cách có ý nghĩa (McNemar, p < 0,001) ở cả hai mô hình: Qwen +3,97 và Gemma +5,21 điểm so với zero-shot.
- Riêng nội dung phản hồi (từ L3 lên L4) đóng góp +2,4 điểm (Qwen) và +2,0 điểm (Gemma). Tự xem lại mà không có thông tin (L1) thì tùy mô hình: Qwen giảm, Gemma tăng nhưng tốn gấp đôi số lần gọi.
- Đối chứng câu hỏi tiếng Anh (cùng database và gold) và lần thử Qwen2.5-14B AWQ nằm trong [nhật ký lịch sử](ket-qua-dev-test.md). Số liệu gốc ở `outputs/vibird-dev-{vi,en}/` và `outputs/final/report.json`, `outputs/controls/report.json`.

## SFT QLoRA (Qwen2.5-Coder-7B)

Full run `20261124T080437815915Z-e465ccb5…`: 2 epoch, 1.022 update trên Modal A100 80 GB. Checkpoint **1022** được chọn theo EX trên tune: base 57,17 → epoch 1 64,07 → epoch 2 **64,61**. Adapter SHA-256: `66ca5fea…aab4`.

| Chỉ số trên dev | Base matched | SFT ckpt 1022 | Chênh lệch |
|---|---:|---:|---:|
| EX (%) | 47,13 | **52,61** | +5,48 |
| Số câu đúng | 723 | 807 | +84 |
| SQL chạy được (%) | 89,37 | 94,98 | +5,61 |
| SQL lỗi | 163 | 77 | −86 |
| Thời gian sinh trung bình (giây/câu) | 7,62 | 9,89 | +2,27 |

- So từng câu: 193 câu chuyển từ sai sang đúng, 109 câu từ đúng sang sai; McNemar p ≈ 1,5 × 10⁻⁶. Khoảng tin cậy Wilson 95%: base 44,64–49,63, SFT 50,11–55,10.
- Theo độ khó: simple +5,62, moderate +9,70, nhưng **challenging −8,97** (145 câu). Chưa rõ nguyên nhân.
- Phần lớn mức tăng đến từ việc giảm SQL lỗi; số câu chạy được nhưng sai kết quả gần như không đổi (648 → 650).

## Nhận xét chung

Cả hai hướng đều tăng khoảng 4–5,5 điểm so với baseline 7B trong môi trường đo tương ứng. Phản hồi thực thi chủ yếu sửa câu lỗi hoặc rỗng với khoảng 1,1–1,3 lần gọi mỗi câu; SFT giảm một nửa số SQL lỗi nhưng đổi lại chậm hơn và giảm điểm ở nhóm challenging. Chưa chạy tổ hợp SFT + phản hồi thực thi.

## Artifact

Artifact lớn không đưa vào git:

- **Full run:** `D:/vits-training-archive/20261124T080437815915Z-e465ccb5726243e3bbbea63fc0bf7d5f/`.
- **Benchmark dev:** `D:/vits-training-archive/vibird-dev-benchmark-2026/completed/vibird-dev-benchmark/`.
- **Source release của run:** `D:/vits-envs/vits-sft-release/`, commit `ea560a2d…`.

Notebook đọc kết quả, đều chỉ đọc archive: [đánh giá trước/sau fine-tuning trên dev](../notebooks/results/danh_gia_truoc_sau_finetuning.ipynb) (EX, khoảng tin cậy, McNemar, theo độ khó, loại SQL, database, loại lỗi, thời gian) và [nhật ký huấn luyện](../notebooks/results/ket_qua_fine_tuning.ipynb), đường dẫn đặt qua `VITS_ARTIFACTS_DIR`. Notebook benchmark Kaggle nằm ở [notebooks/evaluation/](../notebooks/evaluation/kaggle_vibird_dev_benchmark.ipynb).
