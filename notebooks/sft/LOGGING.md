# Log, checkpoint và kết quả cần giữ khi SFT

Áp dụng chung cho Gemma và Qwen. Các script train tự ghi thông tin dưới đây; không cần bật thêm cờ logging. Dữ liệu ghi từ lần train thực tế, không điền số giả cho các mục chưa quan sát được.

## Thông tin được lưu

| Nhóm | Nội dung | File |
|---|---|---|
| Cấu hình và nguồn | Model ID/revision, LoRA, optimizer, scheduler, learning rate, batch/accumulation, epoch, seed, giới hạn context, masking, lịch bước, hash dữ liệu và code/commit | `run.json` |
| Môi trường thực tế | Python, Torch, Transformers, Tokenizers, PEFT, Accelerate, CUDA build/driver, tên GPU/VRAM, dtype và số tham số trainable, danh sách LoRA | `attempts/<attempt_id>/attempt.json`, sự kiện `loaded_environment` trong `events.jsonl` |
| Train mỗi optimizer step | Step/epoch, ID record trong batch, tổng NLL, số token đáp án, loss trung bình theo token, learning rate dùng cho update và learning rate tiếp theo, norm gradient trước clip, có clip hay không | `steps.jsonl` |
| Token và tốc độ | Số mẫu/microbatch, token input/đáp án/padding, tỷ lệ padding, chiều dài lớn nhất, tổng mẫu/token đã đi qua, thời gian chuẩn bị/forward-backward/optimizer, token/giây | `steps.jsonl` |
| Tài nguyên | VRAM allocated/reserved/peak mỗi update; RAM, dung lượng đĩa và GPU utilization/power ở bước 1 và mỗi 10 update, kèm lý do nếu không đọc được | `steps.jsonl` |
| Tune loss | NLL trước train, mỗi 100 update và cuối mỗi epoch; tổng NLL, số token đáp án, số record, thời gian và bộ nhớ | `eval_loss.jsonl` |
| Sự kiện | Load model, checkpoint, backup, resume, hoàn tất/gián đoạn/lỗi, loại lỗi và cờ OOM/NaN/Inf | `events.jsonl` |
| Biểu đồ theo dõi | Scalar train ở bước 1 và mỗi 10 update; scalar tune mỗi lượt đánh giá | `tensorboard/` |
| File dễ dùng cho báo cáo | Mọi trường train/tune đã ghi, CSV UTF-8; tổng kết trạng thái, NLL theo token, tổng token/thời gian, NLL theo epoch trong attempt và tune loss thấp nhất | `train_metrics.csv`, `tune_loss.csv`, `summary.json` |
| Checkpoint để resume | LoRA weights/config, tokenizer/chat template, optimizer, scheduler, RNG Python/NumPy/Torch/CUDA, vị trí sampler, bộ đếm và manifest/hash | `checkpoints/checkpoint-<step>/` |
| Lịch sử checkpoint | Checkpoint đã lưu, ghim cuối epoch, backup đã xác minh, checkpoint được dọn khỏi volume chính | `inventory/checkpoints.jsonl` |

`train_loss = loss_sum / supervised_tokens`. Token đề bài và padding không nằm trong mẫu số này. Khi tổng hợp nhiều update, lấy tổng NLL chia tổng token đáp án. `summary.json` thực hiện phép tính đó, không lấy trung bình đều các loss của những batch có độ dài khác nhau.

CSV và summary được tạo khi attempt đóng bình thường hoặc qua xử lý lỗi của Python, rồi backup cùng JSONL. Nếu container bị kill đột ngột, phần log đã được commit lên volume vẫn còn; CSV/summary có thể chưa được tạo. JSONL là nguồn gốc để dựng lại báo cáo. Mỗi lần resume tạo một attempt riêng: summary chỉ tổng hợp các update của attempt đó, tránh cộng trùng các bước chạy lại. NLL train được đo khi trọng số thay đổi qua từng update, nên đây là thống kê quá trình train của epoch/attempt, không phải một lượt đánh giá lại toàn bộ train tại checkpoint cuối.

## Đường dẫn lưu trên Modal

- Volume chính `vits-sft-runs`: `training/vibird-vi/<model>/<run_id>/`.
- Volume backup riêng `vits-sft-backups`: `<run_id>/`, có metadata, attempts, TensorBoard, inventory và các checkpoint đã backup.
- Lưu checkpoint mỗi 50 update và cuối epoch. Volume chính giữ hai checkpoint gần nhất cùng checkpoint cuối epoch 511/1.022. Backup giữ các checkpoint đã xác minh trước khi dọn bản trên volume chính.
- Log JSONL được flush/fsync sau từng bản ghi; backup metadata và commit volume ở bước 1, mỗi 10 update, mỗi lượt tune loss, checkpoint và khi đóng attempt. Tại thời điểm bị kill đột ngột vẫn có thể mất phần chưa được commit lên Modal.

## Kết quả chọn checkpoint trên tune

Sau `run_sft.cmd result`, bản kết quả trả về của training được lưu thêm vào:

`outputs/training/notebook_sessions/<model>/training_result.json`

`session.json` bên cạnh giữ snapshot, call ID, run ID và trạng thái. Khi `select` hoàn tất, `selection.json` giữ EX của các checkpoint và checkpoint được chọn. Lựa chọn dùng **EX trên tune**, không dùng tune loss thấp nhất trong `summary.json`.

Các câu SQL sinh ra, kết quả chấm từng câu và metric EX được runner lưu tại:

`outputs/vibird-train.tune-vi/<model>/zero_shot-sft-bf16-<run_id>-<step>-with-descriptions/`

Runtime inference được app ghi vào `vits-adapters/.runtime/vits-<model>-sft.json`. Khi cần ghi báo cáo, tải kèm artifact đó để đối chiếu phiên bản server thực tế và lệnh khởi động.

## Tải log về máy

Thay `RUN_ID` bằng run ID được lưu trong session. Các lệnh này chỉ tải dữ liệu từ volume. Thư mục đích phải riêng cho từng model/run để giữ lịch sử; `--force` cập nhật bản tải của đúng run đó.

```cmd
cd /d D:\llm-text-to-sql
uv run --locked --group modal modal volume get vits-sft-backups /RUN_ID/attempts outputs/training/notebook_sessions/gemma-4-e4b/RUN_ID/attempts --force --profile ayaka-cursor4 --env main
uv run --locked --group modal modal volume get vits-sft-backups /RUN_ID/run.json outputs/training/notebook_sessions/gemma-4-e4b/RUN_ID/run.json --force --profile ayaka-cursor4 --env main
uv run --locked --group modal modal volume get vits-sft-backups /RUN_ID/inventory outputs/training/notebook_sessions/gemma-4-e4b/RUN_ID/inventory --force --profile ayaka-cursor4 --env main
```

Đối với Qwen, thay `gemma-4-e4b` trong đường dẫn local bằng `qwen2.5-coder-7b` và dùng run ID của Qwen. Muốn tải cả checkpoint để resume ở nơi khác, dùng remote path `/RUN_ID` với thư mục local riêng. Bản đầy đủ lớn hơn bản log vì có optimizer và các adapter checkpoint.

Để dựng lại CSV/summary từ một attempt đã tải về:

```cmd
uv run --locked python -c "from pathlib import Path; from vitext2sql.training.reporting import export_attempt_metrics; export_attempt_metrics(Path('outputs/training/notebook_sessions/gemma-4-e4b/RUN_ID/attempts/ATTEMPT_ID'))"
```

Các file log lọc thông tin nhạy cảm và chỉ ghi loại lỗi thay vì nguyên thông báo exception có thể chứa key/URL riêng. Giữ đầy đủ `run.json`, attempts, checkpoint manifest và `selection.json` khi chia sẻ kết quả thí nghiệm.
