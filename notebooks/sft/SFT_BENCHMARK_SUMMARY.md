# Cấu hình SFT và benchmark EX

## 1. Cấu hình SFT

- Mô hình dùng chung recipe: Qwen2.5-Coder-7B-Instruct và Gemma 4 E4B Instruct.
- Dữ liệu: ViBIRD tiếng Việt, **8.162 mẫu train (fit)** cập nhật trọng số, **551 mẫu tune** đo loss và chọn checkpoint.
- Phần cứng: 1 GPU Modal A100-80GB, BF16, không lượng tử hóa.
- Batch: microbatch train **1**, tích lũy gradient **16**, batch hiệu dụng **16 mẫu**. Batch đo tune loss: 1.
- Lịch train: 2 epoch, 511 bước cập nhật/epoch, tổng 1.022 bước. Batch cuối mỗi epoch có 2 mẫu.
- LoRA: rank 16, alpha 32, dropout 0,05, bias `none`. Module: `q/k/v/o_proj`, `gate/up/down_proj`.
- AdamW: LR `1e-4`, betas `(0,9; 0,999)`, epsilon `1e-8`, weight decay `0,01`, gradient clipping `1,0`.
- Scheduler: cosine 0,5 cycle, warmup 3% (31 bước). Seed train và seed dữ liệu: 42.
- Chuỗi tối đa: 16.384 token, padding động bên phải theo bội số 8, tắt packing. Loss: NLL trên token đáp án.
- Lưu checkpoint mỗi 50 bước và cuối epoch. Chọn theo EX tune: Qwen **511**, Gemma **1.022**.

### Log và dữ liệu vẽ biểu đồ

| Mô hình | Train CSV (1.022 bước) | Tune CSV (13 mốc) | Tham số lần chạy | Log gốc và môi trường |
|---|---|---|---|---|
| Qwen2.5-Coder-7B | [train_metrics.csv](../../outputs/training/notebook_sessions/qwen2.5-coder-7b/20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e/attempts/20261202T032616747401Z-d67d9e2aed8a4dd683865328164248a3/train_metrics.csv) | [tune_loss.csv](../../outputs/training/notebook_sessions/qwen2.5-coder-7b/20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e/attempts/20261202T032616747401Z-d67d9e2aed8a4dd683865328164248a3/tune_loss.csv) | [run.json](../../outputs/training/notebook_sessions/qwen2.5-coder-7b/20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e/run.json) | [Thư mục attempt](../../outputs/training/notebook_sessions/qwen2.5-coder-7b/20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e/attempts/20261202T032616747401Z-d67d9e2aed8a4dd683865328164248a3/) |
| Gemma 4 E4B | [train_metrics.csv](../../outputs/training/notebook_sessions/gemma-4-e4b/20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c/attempts/20261202T001935085640Z-4d77d9517d8c4fc1802d42e16afd1d30/train_metrics.csv) | [tune_loss.csv](../../outputs/training/notebook_sessions/gemma-4-e4b/20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c/attempts/20261202T001935085640Z-4d77d9517d8c4fc1802d42e16afd1d30/tune_loss.csv) | [run.json](../../outputs/training/notebook_sessions/gemma-4-e4b/20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c/run.json) | [Thư mục attempt](../../outputs/training/notebook_sessions/gemma-4-e4b/20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c/attempts/20261202T001935085640Z-4d77d9517d8c4fc1802d42e16afd1d30/) |

- Trục bước: `global_step`. Loss: `train_loss` hoặc `eval_loss`. Các cột train khác: `learning_rate_used`, `grad_norm_pre_clip`, `step_time_s`, `gpu_peak_allocated_bytes`, `supervised_tokens`, `padding_ratio`, `tokens_per_s`.
- Log gốc: `steps.jsonl`, `eval_loss.jsonl`, `events.jsonl`, `tensorboard/`. GPU, dtype và phiên bản thư viện thực tế: `attempt.json`.
- Qwen, `huynghiem/main`: [Job train](https://modal.com/id/fc-01M8TCD333T05121NQ5CR1G3TK) · [Volume `vits-sft-backups`](https://modal.com/id/vo-jA7Ukvw6Z55CztD4OPLmM0) · Thư mục `/20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e/attempts/20261202T032616747401Z-d67d9e2aed8a4dd683865328164248a3/`.
- Gemma, `ayaka-cursor4/main`: [Job train](https://modal.com/id/fc-01M8T1QJFDN6SXBG9KNCFAH24E) · [Volume `vits-sft-backups`](https://modal.com/id/vo-JCLBWSGD4iO0P4JGQiSXx9) · Thư mục `/20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c/attempts/20261202T001935085640Z-4d77d9517d8c4fc1802d42e16afd1d30/`.
- [Lệnh tải bản sao từ Modal](docs/ARTIFACTS.md#tải-log-và-khôi-phục-checkpoint).

## 2. Cấu hình inference trên dev

- Modal L40S, vLLM 0.34.0, BF16. Seed 42, greedy (`temperature=0`), repetition penalty 1,0.
- Context tối đa 16.384 token, sinh tối đa 1.024 token. Gemma tắt thinking.
- Prompt zero-shot: schema SQLite, mô tả cột, evidence và câu hỏi tiếng Việt. Một SQL mỗi câu.
- Base dùng model instruct gốc. SFT dùng LoRA rank 16 với alpha 32 hoặc 16 khi inference.
- Qwen base và SFT alpha 32: API tối đa 16 yêu cầu đồng thời, deadline 30 giây cho SQL dự đoán.
- Qwen SFT alpha 16 và ba dòng Gemma: batch 32, không đặt deadline SQL. Gemma base có 1 câu dừng thủ công và tính sai.

### Tải adapter để chạy inference

Cả hai adapter đều **công khai trên Hugging Face**. Trọng số và `adapter_config.json` đã được đối chiếu SHA-256 với bản dùng để benchmark.

| Adapter trên Hugging Face | Dung lượng | Base model và revision |
|---|---:|---|
| [Qwen 511, alpha 32](https://huggingface.co/huyicpc/vibird-qwen-cp511-alpha32/tree/ac2bcc41311c8426b616f67e3ecabdf2fe3a3d1b) | 161,5 MB | `Qwen/Qwen2.5-Coder-7B-Instruct` @ `c03e6d358207e414f1eca0bb1891e29f1db0e242` |
| [Gemma 1.022, alpha 16](https://huggingface.co/huyicpc/vibird-gemma-cp1022-alpha16/tree/03a0a36fd82f7072cba1694b44b4eb854eb5e055) | 139,6 MB | `google/gemma-4-E4B-it` @ `4ecc2ba63bcac23ba4a767fc87025b1450f84c9c` |

```cmd
hf download huyicpc/vibird-qwen-cp511-alpha32 --revision ac2bcc41311c8426b616f67e3ecabdf2fe3a3d1b --local-dir adapters/qwen-cp511-alpha32
hf download huyicpc/vibird-gemma-cp1022-alpha16 --revision 03a0a36fd82f7072cba1694b44b4eb854eb5e055 --local-dir adapters/gemma-cp1022-alpha16
```

- **Inference:** tải base model và tokenizer đúng revision, rồi nạp adapter bằng PEFT hoặc vLLM LoRA.
- **Train tiếp:** dùng [checkpoint đầy đủ trên Modal](docs/ARTIFACTS.md#tải-log-và-khôi-phục-checkpoint).

## 3. Benchmark EX trên ViBIRD dev tiếng Việt (1.534 câu)

<!-- BEGIN DEV EX TABLE -->
| Mô hình | Cấu hình | Câu đúng | EX |
|---|---|---:|---:|
| Qwen2.5-Coder-7B | Base | 730 | 47,59% |
| Qwen2.5-Coder-7B | SFT, alpha 32 | 822 | 53,59% |
| Qwen2.5-Coder-7B | SFT, alpha 16 | 795 | 51,83% |
| Gemma 4 E4B | Base | 834 | 54,37% |
| Gemma 4 E4B | SFT, alpha 32 | 838 | 54,63% |
| Gemma 4 E4B | SFT, alpha 16 | 877 | 57,17% |
<!-- END DEV EX TABLE -->
