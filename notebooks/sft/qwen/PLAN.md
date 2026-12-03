# Chạy SFT Qwen2.5-Coder-7B

Kết quả [đối chứng LoRA alpha 32 và 16](ALPHA_COMPARISON.md) nằm cùng notebook và lệnh chạy Qwen.

**Đã hoàn tất SFT và EX tune (02/12/2026):** checkpoint 511 đạt 354/551 (64,25%); checkpoint 1.022 đạt 353/551 (64,07%), chọn **511**. App inference đã dừng; dev chưa chạy. Xem [kết quả cuối](../history/EX_TUNE_RESULTS.md). Các mốc bên dưới là lịch sử.

Cập nhật theo quan sát **15:08 ngày 02/12/2026, UTC+7**. Recipe trong [PLAN chung](../PLAN.md); tiến trình đầy đủ trong [CHECKLIST](../history/CHECKLIST.md). Qwen đang chạy song song với Gemma trên account riêng.

## Định danh run

| Nội dung | Giá trị |
|---|---|
| Model | `Qwen/Qwen2.5-Coder-7B-Instruct` |
| Revision | `c03e6d358207e414f1eca0bb1891e29f1db0e242` |
| Profile/workspace, environment | `huynghiem/main` |
| App | `vits-sft-vi` |
| Nguồn đã gửi | `ef9f8979b0c20dd0fdec6be9f6f41dcb0dee54ec` |
| Call ID | `fc-01M8TCD333T05121NQ5CR1G3TK` |
| Run ID | `20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e` |
| Snapshot | `867e5303a18397c9a3eb239a111e48f2d0e59eb4dfbe711ffcb6329167e5fda2` |
| Mốc quan sát | Step 904/1.022, epoch 2/2; train loss 0,103332 |
| Tune loss gần nhất | 0,126226 tại step 900 |
| Backup đã xác minh | 19 bản, gần nhất step 900, có checkpoint 511 |
| EX tune / dev | Chưa chấm EX tune; dev không chạy |

## Cách huấn luyện

LoRA BF16 trên A100-80GB: rank 16, alpha 32, dropout 0,05; AdamW LR 1e-4, cosine, warmup 31; microbatch 1, accumulation 16, seed 42. Train 8.162 mẫu qua hai epoch; context 16.384, max train sau padding 13.440. Loss là NLL theo token đáp án, prompt/pad được mask. Không dùng lượng tử hóa, dù package bitsandbytes có cài trong stack Qwen.

Đã dùng lại snapshot có audit Qwen trên `huynghiem`, deploy và CPU preflight đạt. Audit Gemma có trên local và snapshot `ayaka-cursor4`; không coi hai workspace là cùng volume. Môi trường Qwen gồm Torch 2.9.1, Transformers 4.57.6, Tokenizers 0.22.2, PEFT 0.17.1, Accelerate 1.11.0. Notebook [finetune_qwen.ipynb](finetune_qwen.ipynb) chưa chạy; job thật được gửi bằng script.

## Đã làm và phần còn chờ

- [x] Xác minh profile `huynghiem`, environment `main`; prepare bằng `--reuse-snapshot`, kiểm chứng nội dung trên CPU.
- [x] Giữ recipe/dữ liệu/tài nguyên chung với Gemma; account, app, volume và session được tách.
- [x] Gửi full train, lưu call ID; checkpoint và backup hoạt động.
- [x] Bật lại controller local để chờ cùng job sau khi laptop mở lại; không gửi train mới.
- [x] Theo dõi bằng [watch_sft.cmd](watch_sft.cmd) và [watch_gpu.cmd](watch_gpu.cmd).
- [ ] Hoàn thành 1.022 step; xác minh checkpoint 1.022.
- [ ] Lấy `result`, chuẩn bị L40S BF16, chấm EX trên 551 tune cho checkpoint 511/1.022 và chọn EX cao nhất.
- [ ] Thu runtime inference, prediction/metric và `selection.json`; dừng endpoint inference.

GPU smoke và thử adapter trước train được bỏ qua. Không chạy dev trong đợt này.

## Artifact và thao tác

Session local: `outputs/training/notebook_sessions/qwen2.5-coder-7b/session.json`; controller/status/log ở cùng thư mục. Run ID trong session chỉ được cập nhật khi lấy `result` thành công; monitor có thể tìm run hiện tại từ metadata trước mốc đó.

Volume chính: `vits-sft-runs/training/vibird-vi/qwen2.5-coder-7b/<run_id>/`. Backup: `vits-sft-backups/<run_id>/`. Adapter weights nằm trong `checkpoints/checkpoint-<step>/adapter_model.safetensors`; resume còn cần optimizer/scheduler/RNG/trainer state và metadata. Xem [ARTIFACTS.md](../docs/ARTIFACTS.md).

Để tiếp tục job đã gửi, dùng `run_sft.cmd result`, sau khi hoàn tất dùng `serve` rồi `select --endpoint URL/v1`. Không chạy lại `prepare/train` cho run đang hoạt động. Controller local cần laptop hoạt động để tự nối bước chấm EX tune; SFT cloud tiếp tục khi laptop tắt. Chưa thử resume GPU hoặc chuyển account của run này.
