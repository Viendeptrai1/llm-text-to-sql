# Nơi lấy minh chứng và dữ liệu vẽ SFT

Bảng EX dev hiện tại và giao thức chấm của từng lượt nằm trong [SFT_BENCHMARK_SUMMARY.md](../SFT_BENCHMARK_SUMMARY.md).

Đã tải về local log của **hai run hoàn tất ngày 02/12/2026**, không phải run Gemma lỗi ở step 50. Mỗi model đã kiểm tra đủ 1.022 dòng train (step 1–1.022), 13 mốc tune (0, 100, 200, 300, 400, 500, 511, 600, 700, 800, 900, 1.000, 1.022); mỗi mốc tune có 551 mẫu. JSONL là log gốc, CSV là bản xuất để phân tích/vẽ.

## Mở CSV và kết quả trực tiếp

| Model | Train loss | Tune loss | EX và checkpoint đã chọn |
|---|---|---|---|
| Qwen2.5-Coder-7B | [train_metrics.csv](../../../outputs/training/notebook_sessions/qwen2.5-coder-7b/20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e/attempts/20261202T032616747401Z-d67d9e2aed8a4dd683865328164248a3/train_metrics.csv) | [tune_loss.csv](../../../outputs/training/notebook_sessions/qwen2.5-coder-7b/20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e/attempts/20261202T032616747401Z-d67d9e2aed8a4dd683865328164248a3/tune_loss.csv) | [selection.json](../../../outputs/training/notebook_sessions/qwen2.5-coder-7b/selection.json) |
| Gemma 4 E4B | [train_metrics.csv](../../../outputs/training/notebook_sessions/gemma-4-e4b/20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c/attempts/20261202T001935085640Z-4d77d9517d8c4fc1802d42e16afd1d30/train_metrics.csv) | [tune_loss.csv](../../../outputs/training/notebook_sessions/gemma-4-e4b/20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c/attempts/20261202T001935085640Z-4d77d9517d8c4fc1802d42e16afd1d30/tune_loss.csv) | [selection.json](../../../outputs/training/notebook_sessions/gemma-4-e4b/selection.json) |

## Dùng file/cột nào?

| Cần trình bày | File | Cột chính |
|---|---|---|
| Loss train theo bước | `train_metrics.csv` | `global_step`, `train_loss` |
| Loss tune theo bước | `tune_loss.csv` | `global_step`, `eval_loss`, `n`, `reason` |
| Learning rate | `train_metrics.csv` | `global_step`, `learning_rate_used` |
| Gradient norm | `train_metrics.csv` | `global_step`, `grad_norm_pre_clip`, `clipped` |
| Thời gian mỗi update | `train_metrics.csv` | `global_step`, `step_time_s` |
| VRAM | `train_metrics.csv` | `gpu_peak_allocated_bytes`, `gpu_reserved_bytes` (chia 1024**3 để ra GiB) |
| Số token/tốc độ | `train_metrics.csv` | `supervised_tokens`, `input_tokens`, `padding_ratio`, `tokens_per_s` |
| EX theo checkpoint | `selection.json` | `rows`: `step`, `correct`, `n`, `ex`; `selected_step` |

Train loss và tune loss là NLL theo token đáp án, không phải EX. Loss train được ghi khi model đang cập nhật và dropout đang hoạt động; không phải lượt đánh giá lại train ở checkpoint cuối. Không diễn giải trực tiếp train loss thấp hơn tune loss thành bằng chứng duy nhất về overfitting. Khi gộp loss của nhiều update, tính tổng `loss_sum` chia tổng `supervised_tokens` để trọng số theo token đúng như lúc train.

## Giữ gì để làm minh chứng?

Gốc local: `D:\llm-text-to-sql\outputs\training\notebook_sessions\<model>\`.

- `session.json`: run/call ID, account, hash adapter và checkpoint được chọn.
- `training_result.json`: kết quả hoàn tất 1.022 update, lịch train và dấu nguồn/dữ liệu.
- `<run_id>/run.json`: cấu hình và provenance của chính lượt train đã chạy; ưu tiên file này khi viết báo cáo thay vì chỉ đọc config hiện tại có thể đã được sửa.
- `<run_id>/attempts/<attempt_id>/steps.jsonl`: log gốc mỗi optimizer update; `eval_loss.jsonl`: log gốc tune loss.
- Trong cùng attempt: `attempt.json`, `events.jsonl`, `summary.json`, hai CSV và `tensorboard/`. Các số GPU utilization/power trong `resources` được lấy ở step 1 và mỗi 10 update, không phải đo liên tục; không thay giá trị thiếu bằng 0.
- `<run_id>/inventory/checkpoints.jsonl`: lịch sử lưu/backup/dọn checkpoint; trọng số vẫn nằm trên volume Modal, chưa tải toàn bộ về máy trong lượt tải log này.
- `inference_runtime.json`, `inference_startup.log`: môi trường sinh SQL thực tế.
- `training_artifact_index.json`: danh sách file log đã tải, kích thước và SHA-256, kèm run/attempt/account; dùng để nhận diện đúng artifact.

EX từng câu nằm riêng trong `outputs/vibird-train.tune-vi/<model>/zero_shot-sft-bf16-<run_id>-<step>-with-descriptions/`: `predictions.jsonl`, `results.jsonl`, `metrics.json`, `run_config.json`, `scoring_audit.json`. Dùng score cuối; kết quả chấm CPU đồng thời ban đầu giữ trong `scoring_attempts/` để đối chiếu, không dùng làm số báo cáo cuối. Xem [kết quả cuối](../history/EX_TUNE_RESULTS.md).

## Bản trên Modal

| Model | Profile/workspace | Environment |
|---|---|---|
| Qwen2.5-Coder-7B | `huynghiem` | `main` |
| Gemma 4 E4B | `ayaka-cursor4` | `main` |

- Log/checkpoint chính: volume `vits-sft-runs`, đường dẫn `/training/vibird-vi/<model>/<run_id>/`.
- Backup log gốc, CSV, TensorBoard, cấu hình và checkpoint: volume `vits-sft-backups`, đường dẫn `/<run_id>/`.
- Gói EX tune đã upload: cùng volume backup, `/<run_id>/evaluation/ex_tune_artifacts.zip`. Gói này chứa kết quả inference/chấm EX và metadata; không chứa toàn bộ loss log train vừa tải về local, vốn đã có sẵn trong `/<run_id>/attempts/` trên volume backup.

Checkpoint lưu mỗi 50 update và cuối epoch. Volume chính giữ hai checkpoint gần nhất cùng mốc 511 và 1.022. Log JSONL được ghi mỗi update và commit theo lịch, thường mỗi 10 update. CSV và `summary.json` được xuất khi attempt đóng. Nếu container dừng đột ngột, dùng JSONL đã commit để dựng lại CSV. Mỗi lần resume tạo attempt riêng.

## Tải log và khôi phục checkpoint

Thay `RUN_ID` bằng ID thật trong `session.json`.

```cmd
uv run --locked --group modal modal volume get vits-sft-backups /RUN_ID/attempts outputs/training/notebook_sessions/gemma-4-e4b/RUN_ID/attempts --force --profile ayaka-cursor4 --env main
uv run --locked --group modal modal volume get vits-sft-backups /RUN_ID/run.json outputs/training/notebook_sessions/gemma-4-e4b/RUN_ID/run.json --force --profile ayaka-cursor4 --env main
```

Với Qwen, dùng run ID Qwen, đường dẫn `qwen2.5-coder-7b` và profile `huynghiem`. Tải cả thư mục remote `/RUN_ID` nếu cần bản backup đầy đủ. Dùng `vitext2sql.training.reporting.export_attempt_metrics` trên thư mục attempt đã tải để dựng lại CSV từ JSONL.

Resume từ mốc checkpoint có adapter, tokenizer, optimizer, scheduler, RNG, trainer state và manifest đã xác minh. Lượt resume cần đúng dữ liệu và source theo `run.json`. Khi chuyển account, sao chép cả run và dữ liệu sang volume đích rồi kiểm tra hash trước khi gửi resume. Monitor `watch_sft.cmd` hiển thị step đã hoàn tất, có thể đi trước mốc checkpoint đã lưu.

## Kết quả dev

Nguồn của sáu dòng trong [bảng EX hiện tại](../SFT_BENCHMARK_SUMMARY.md):

| Dòng benchmark | Dữ liệu từng câu |
|---|---|
| Qwen base và SFT alpha 32 | `outputs/vibird-dev-vi/qwen2.5-coder-7b/`, các lượt của run `20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e` ở bước 0 và 511 |
| Qwen SFT alpha 16 | `outputs/training/qwen_alpha_dev/`, `inference.jsonl` và `scores.jsonl` |
| Gemma base | `outputs/training/gemma_base_dev_recheck/`, `inference.jsonl`, `scores.jsonl` và `user_cancellation.json` |
| Gemma SFT alpha 32 và alpha 16 | `outputs/training/gemma_runtime_diagnostic/`, `dev-strength-v1-sweep.jsonl` và `dev-strength-v1-scores.jsonl` với biến thể `cp1022` và `cp1022-half` |

Hai thư mục Gemma của lượt dev ban đầu ở `outputs/vibird-dev-vi/gemma-4-e4b/` là nguồn đối chiếu SQL đã tái sử dụng. Điểm trong hai thư mục đó thuộc lượt cũ. Các lượt tune của hai run hiện tại và log train được giữ để truy lại lựa chọn checkpoint và vẽ biểu đồ.

Kết quả ViSpider, few-shot, phản hồi thực thi, kiểm tra cũ và bản trùng đã chuyển sang `data/archives/outputs-before-dev-cleanup-20261203-082937/`. `cleanup_manifest.json` trong kho ghi từng đường dẫn đã chuyển. Các notebook lịch sử đọc output cũ cần khôi phục dữ liệu tương ứng từ kho này.

- `outputs/training/notebook_sessions/<model>/` chứa `dev_prompt_audit.json`, `dev_status.json`, log điều phối, metadata runtime và `dev_results.json` của lượt ban đầu.
- `outputs/vibird-dev-vi/<model>/zero_shot-sft-bf16-<run_id>-<step>-with-descriptions/` chứa prediction và kết quả chấm của lượt ban đầu. Step `0` là base.
- Các đối chứng sau nằm trong `outputs/training/qwen_alpha_dev/`, `outputs/training/gemma_runtime_diagnostic/` và `outputs/training/gemma_base_dev_recheck/`. Dùng bảng EX dev để tra đúng kết quả theo giao thức từng lượt.
- ZIP lượt dev ban đầu nằm trên `huynghiem/main` tại `vits-sft-backups:/<run_id>/evaluation/dev_artifacts.zip`. Chi tiết trong [nhật ký dev](../history/DEV_RESULTS.md).

## Đọc CSV trong notebook

```python
from pathlib import Path
import json
import pandas as pd

repo = Path(r"D:\llm-text-to-sql")
model = "qwen2.5-coder-7b"  # hoặc "gemma-4-e4b"
session_dir = repo / "outputs/training/notebook_sessions" / model
session = json.loads((session_dir / "session.json").read_text(encoding="utf-8"))
attempts = session_dir / session["run_id"] / "attempts"
train_csv = next(attempts.glob("*/train_metrics.csv"))
train = pd.read_csv(train_csv)
tune = pd.read_csv(train_csv.with_name("tune_loss.csv"))
selection = json.loads((session_dir / "selection.json").read_text(encoding="utf-8"))

# Vẽ: train["global_step"] với train["train_loss"];
#      tune["global_step"] với tune["eval_loss"].
```
