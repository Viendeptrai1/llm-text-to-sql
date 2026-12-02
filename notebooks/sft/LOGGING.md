# Log, checkpoint và kết quả cần giữ khi SFT

**Bản đã tải về ngày 02/12/2026:** xem [ARTIFACTS.md](ARTIFACTS.md) để mở trực tiếp CSV train/tune của hai run hoàn tất, cấu hình, log gốc và kết quả EX. Mỗi model đã xác minh đủ 1.022 update và 13 mốc tune. Các gói EX cuối đã được upload riêng lên volume backup; log train gốc vẫn có sẵn trong thư mục attempts của volume đó.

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

Theo dõi bằng `notebooks\sft\gemma\watch_ex.cmd` hoặc `notebooks\sft\qwen\watch_ex.cmd`; dùng script chung `watch_ex.py` không truyền model để xem cả hai. Mặc định đọc file local mỗi 2 giây, chỉ in khi có thay đổi. Cột SQL đã sinh đếm ID prediction duy nhất; cột đã chấm đếm `results.jsonl`. Runner hiện ghi results/metrics sau lượt thực thi nên cột đã chấm có thể cập nhật theo đợt. Chỉ hiện EX hoàn tất khi đủ 551 prediction, 551 kết quả và metrics không thiếu prediction; không hiển thị 0% chỉ vì chưa chạy. Trạng thái `serve` nghĩa là chuẩn bị adapter/image/endpoint, `select` gồm chờ endpoint và chạy đánh giá, `failed` cần đọc `orchestration.log` để khôi phục. `Ctrl+C` chỉ đóng monitor.

Sau `run_sft.cmd result`, bản kết quả trả về của training được lưu thêm vào:

`outputs/training/notebook_sessions/<model>/training_result.json`

`session.json` bên cạnh giữ snapshot, call ID, run ID và trạng thái. Khi `select` hoàn tất, `selection.json` giữ EX của các checkpoint và checkpoint được chọn. Lựa chọn dùng **EX trên tune**, không dùng tune loss thấp nhất trong `summary.json`.

Các câu SQL sinh ra, kết quả chấm từng câu và metric EX được runner lưu tại:

`outputs/vibird-train.tune-vi/<model>/zero_shot-sft-bf16-<run_id>-<step>-with-descriptions/`

Runtime inference được app ghi vào `vits-adapters/.runtime/vits-<model>-sft.json`. Khi cần ghi báo cáo, tải kèm artifact đó để đối chiếu phiên bản server thực tế và lệnh khởi động.

## Tải log về máy

### Theo dõi GPU trực tiếp

```cmd
notebooks\sft\gemma\watch_gpu.cmd
notebooks\sft\qwen\watch_gpu.cmd
```

Mỗi model dùng một terminal riêng. Monitor đọc `nvidia-smi` trực tiếp trong container train đang tồn tại, hiển thị GPU utilization (% thời gian GPU bận), VRAM dùng/tổng và tỷ lệ, công suất W, nhiệt độ C. Đây là số đo phần cứng hiện tại, không phải log loss. Mặc định nghỉ 2 giây giữa các lần đọc, cộng thêm thời gian API; đổi bằng `--interval 5` hoặc xem một lần bằng `--once`. `Ctrl+C` chỉ dừng monitor; lệnh đo từ xa là lệnh một lần và không có vòng lặp bị bỏ lại trên GPU.

Script tự lọc đúng app/workspace theo model; nếu có nhiều container trong app, cần chọn `--container-id`. Khi container kết thúc, mở lại monitor cho container mới nếu có. Không tạo container/job GPU, không redeploy hay dừng train. Bản Modal 1.6.4 trên Windows chưa chuyển stdout của non-PTY exec ra console; script dùng adapter thu PIPE output phía local của cùng exec transport. Không sửa module hay process train từ xa, và yêu cầu đúng phiên bản Modal đã pin.

### Theo dõi trong terminal khi đang train

```cmd
cd /d D:\llm-text-to-sql
notebooks\sft\gemma\watch_sft.cmd
```

Thư mục Qwen có cùng lệnh `notebooks\sft\qwen\watch_sft.cmd`. Công cụ tự tìm run của session hiện tại theo model, commit đã prepare và snapshot; không chọn run lỗi cũ đã lưu trong lịch sử session. Khi session đã có run ID thì dùng đúng run đó. Có thể ghim bằng `--run-id RUN_ID`.

Mặc định kiểm tra lại sau mỗi lượt đọc khoảng 1 giây. Lần đầu in snapshot; sau đó chỉ in step, tune loss hoặc sự kiện mới. Nếu nhiều step cùng được đồng bộ, in đủ từng step mới. File không đổi được giữ trong cache theo kích thước và thời gian sửa để giảm lượng tải. Dùng `--interval 2` để đổi chu kỳ, `--once` để in một lần rồi thoát; `--dashboard` hiện snapshot đầy đủ khi dữ liệu thay đổi. `Ctrl+C` chỉ đóng monitor. Script không submit, deploy, chấm điểm, hoặc dừng job train.

Khi model đang khởi tạo, file `steps.jsonl` hoặc `eval_loss.jsonl` có thể chưa tồn tại. Monitor hiển thị trạng thái chờ/load model và chưa có số liệu, thay vì báo lỗi file. Nếu cập nhật script trong khi monitor đang mở, dừng bằng `Ctrl+C` rồi mở lại để nạp bản sửa.

Màn hình ghi rõ epoch đang xử lý, số epoch đã hoàn tất, optimizer step toàn lịch, batch cập nhật trong epoch (511), microbatch đã xong trong epoch (8.162), tổng mẫu đã đi qua, train loss, LR, gradient norm, VRAM và tám update gần nhất. Với microbatch size 1, một microbatch tương ứng một record; thông thường 16 microbatch tạo một optimizer update, update cuối epoch chỉ có hai record.

**Độ trễ:** job đang chạy commit log theo lịch đã chốt, thường mỗi 10 update, ngoài các lượt eval/save. Monitor hiển thị update đã hoàn tất và thời gian của bản ghi. Chu kỳ kiểm tra 1 giây là khoảng chờ giữa các lượt đọc, không phải cam kết một bản log mới mỗi giây; còn phụ thuộc thời gian API và đồng bộ volume. Log có thể trễ vài phút hoặc lâu hơn trong eval/save. Tune loss giữ nguyên lần đánh giá gần nhất và ghi rõ step của lần đó.

### Tải bản lưu để làm báo cáo

Thay `RUN_ID` bằng run ID được lưu trong session. Các lệnh này chỉ tải dữ liệu từ volume. Thư mục đích phải riêng cho từng model/run để giữ lịch sử; `--force` cập nhật bản tải của đúng run đó.

```cmd
cd /d D:\llm-text-to-sql
uv run --locked --group modal modal volume get vits-sft-backups /RUN_ID/attempts outputs/training/notebook_sessions/gemma-4-e4b/RUN_ID/attempts --force --profile ayaka-cursor4 --env main
uv run --locked --group modal modal volume get vits-sft-backups /RUN_ID/run.json outputs/training/notebook_sessions/gemma-4-e4b/RUN_ID/run.json --force --profile ayaka-cursor4 --env main
uv run --locked --group modal modal volume get vits-sft-backups /RUN_ID/inventory outputs/training/notebook_sessions/gemma-4-e4b/RUN_ID/inventory --force --profile ayaka-cursor4 --env main
```

Đối với Qwen, thay `gemma-4-e4b` trong đường dẫn local bằng `qwen2.5-coder-7b`, dùng run ID Qwen và đổi `--profile ayaka-cursor4` thành `--profile huynghiem`. Muốn tải cả checkpoint để resume ở nơi khác, dùng remote path `/RUN_ID` với thư mục local riêng. Bản đầy đủ lớn hơn bản log vì có optimizer và các adapter checkpoint.

Để dựng lại CSV/summary từ một attempt đã tải về:

```cmd
uv run --locked python -c "from pathlib import Path; from vitext2sql.training.reporting import export_attempt_metrics; export_attempt_metrics(Path('outputs/training/notebook_sessions/gemma-4-e4b/RUN_ID/attempts/ATTEMPT_ID'))"
```

Các file log lọc thông tin nhạy cảm và chỉ ghi loại lỗi thay vì nguyên thông báo exception có thể chứa key/URL riêng. Giữ đầy đủ `run.json`, attempts, checkpoint manifest và `selection.json` khi chia sẻ kết quả thí nghiệm.

## Resume khi hết quota hoặc cần đổi account

Checkpoint lưu mỗi 50 update và cuối epoch. Nếu job dừng sau checkpoint gần nhất, resume phải quay về mốc đã lưu và chạy lại các update sau mốc đó; log loss mới hơn không thay cho trọng số đã lưu. Không tự ghi một checkpoint thành mốc mới hơn chỉ vì monitor đã thấy step đó.

Để resume thật cần adapter, tokenizer, optimizer, scheduler, RNG, trainer state, manifest, `run.json`/audit metadata, cùng dữ liệu và nguồn code/recipe/revision tương thích. Chuyển account còn cần sao chép dữ liệu và cả run vào đúng volume đích, kiểm chứng hash và binding trước khi gửi resume; chỉ đổi profile hoặc chỉ mang adapter không đủ. Chưa thực hiện migration hay resume GPU cho hai run hiện tại. Các backup đã xác minh nằm ở account sở hữu run, không phụ thuộc laptop.

EX tune, prediction và `selection.json` được ghi local, không tự backup bởi job train. Hai run ngày 02/12 đã được sao lưu riêng sau chấm tại `vits-sft-backups:/<run_id>/evaluation/ex_tune_artifacts.zip`; xem đường dẫn/hash trong [EX_TUNE_RESULTS.md](EX_TUNE_RESULTS.md). CSV/summary của attempt được tạo khi attempt đóng; các file của hai run hoàn tất đã tải về và kiểm tra đủ, không suy ra điều đó cho job vẫn đang chạy.
