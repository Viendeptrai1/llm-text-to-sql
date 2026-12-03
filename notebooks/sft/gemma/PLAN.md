# Chạy SFT Gemma 4 E4B

Tài liệu riêng của Gemma gồm [audit SFT](GEMMA_SFT_AUDIT.md), [phân tích lỗi](GEMMA_ERROR_INVESTIGATION.md) và [kết quả chạy lại base trên dev](BASE_DEV_RECHECK.md).

**Đã hoàn tất SFT và EX tune (02/12/2026):** checkpoint 511 đạt 312/551 (56,62%); checkpoint 1.022 đạt 325/551 (58,98%), chọn **1.022**. App inference đã dừng; dev chưa chạy. Xem [kết quả cuối](../history/EX_TUNE_RESULTS.md). Các mốc bên dưới là lịch sử.

Cập nhật theo quan sát **15:08 ngày 02/12/2026, UTC+7**. Recipe trong [PLAN chung](../PLAN.md); tiến trình đầy đủ trong [CHECKLIST](../history/CHECKLIST.md). Gemma và Qwen đang chạy song song trên hai account.

## Định danh run

| Nội dung | Giá trị |
|---|---|
| Model | `google/gemma-4-E4B-it` |
| Revision | `4ecc2ba63bcac23ba4a767fc87025b1450f84c9c` |
| Profile/workspace, environment | `ayaka-cursor4/main` |
| App | `vits-sft-vi-gemma` |
| Nguồn đã gửi | `0c6f0457b9813f4bf6072ee5c61eacc704d3b4c6` |
| Call ID | `fc-01M8T1QJFDN6SXBG9KNCFAH24E` |
| Run ID | `20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c` |
| Snapshot | `867e5303a18397c9a3eb239a111e48f2d0e59eb4dfbe711ffcb6329167e5fda2` |
| Mốc quan sát | Step 937/1.022, epoch 2/2; train loss 0,048943 |
| Tune loss gần nhất | 0,193029 tại step 900 |
| Backup đã xác minh | 19 bản, gần nhất step 900, có checkpoint 511 |
| EX tune / dev | Chưa chấm EX tune; dev không chạy |

## Cách huấn luyện

LoRA BF16 trên A100-80GB: rank 16, alpha 32, dropout 0,05; AdamW LR 1e-4, cosine, warmup 31; microbatch 1, accumulation 16, seed 42. Train 8.162 mẫu qua hai epoch; context 16.384, max train sau padding 14.592. Loss là NLL theo token đáp án, prompt/pad được mask. Gemma dùng turn-end `<turn|>` và chỉ gắn LoRA vào decoder văn bản.

Đã tạo audit Gemma trên CPU, deploy và CPU preflight đạt. Môi trường gồm Torch 2.9.1, Transformers 5.24.1, Tokenizers 0.23.3, PEFT 0.22.0, Accelerate 1.16.0. Notebook [finetune_gemma.ipynb](finetune_gemma.ipynb) chưa chạy; job thật được gửi bằng script.

## Đã làm và phần còn chờ

- [x] Xác minh account, snapshot, masking, padding và giới hạn context; không truncation.
- [x] Gửi full train, lưu call ID; checkpoint và backup hoạt động trên run hiện tại.
- [x] Bật lại controller local để chờ cùng job sau khi laptop mở lại; không train lại.
- [x] Theo dõi bằng [watch_sft.cmd](watch_sft.cmd) và [watch_gpu.cmd](watch_gpu.cmd).
- [ ] Hoàn thành 1.022 step; xác minh checkpoint 1.022.
- [ ] Lấy `result`, chuẩn bị L40S BF16, chấm EX trên 551 tune cho checkpoint 511/1.022 và chọn EX cao nhất.
- [ ] Thu runtime inference, prediction/metric và `selection.json`; dừng endpoint inference.

GPU smoke và thử adapter trước train được bỏ qua. Không chạy dev trong đợt này.

## Artifact và thao tác

Session local: `outputs/training/notebook_sessions/gemma-4-e4b/session.json`; controller/status/log ở cùng thư mục. Run ID trong session chỉ được cập nhật khi lấy `result` thành công; monitor có thể tìm run hiện tại từ metadata trước mốc đó.

Volume chính: `vits-sft-runs/training/vibird-vi/gemma-4-e4b/<run_id>/`. Backup: `vits-sft-backups/<run_id>/`. Adapter weights nằm trong `checkpoints/checkpoint-<step>/adapter_model.safetensors`; resume còn cần optimizer/scheduler/RNG/trainer state và metadata. Xem [ARTIFACTS.md](../docs/ARTIFACTS.md).

Để tiếp tục job đã gửi, dùng `run_sft.cmd result`, sau khi hoàn tất dùng `serve` rồi `select --endpoint URL/v1`. Không chạy lại `prepare/train` cho run đang hoạt động. Controller local cần laptop hoạt động để tự nối bước chấm EX tune; SFT cloud tiếp tục khi laptop tắt.

## Run lỗi đã giữ lại

Run `20261201T215147549191Z-c4d0b879e8194f26a8869772f8ac741e`, call `fc-01M8SS7Z6A0MZH87ZDSKQTDSX9`, dừng tại step 50 vì validator tokenizer Transformers 5/LoRA scope. Không có checkpoint hợp lệ; đã train lại từ đầu bằng run hiện tại sau khi sửa và kiểm chứng CPU. Log run lỗi đã tải về local. Chưa có thử nghiệm resume GPU hoặc chuyển account cho run hiện tại.
