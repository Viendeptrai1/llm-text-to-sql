# Kết quả EX tune sau SFT — 02/12/2026

Đã hoàn tất SFT 1.022 update và chấm đủ 551 câu tune cho hai checkpoint của mỗi model. Không chạy dev.

| Model | Checkpoint | Số câu đúng / 551 | EX | Chọn |
|---|---:|---:|---:|---|
| Qwen2.5-Coder-7B | 511 | 354 | 64,25% | Có |
| Qwen2.5-Coder-7B | 1.022 | 353 | 64,07% | |
| Gemma 4 E4B | 511 | 312 | 56,62% | |
| Gemma 4 E4B | 1.022 | 325 | 58,98% | Có |

Chọn số câu đúng trên tune cao nhất, hòa chọn checkpoint sớm hơn. Qwen chênh một câu; đây không phải kiểm định khác biệt có ý nghĩa thống kê. Các điểm này không phải EX dev hoặc mức tăng so với base; lượt này không chấm base.

## Run và môi trường

- Qwen: `huynghiem/main`, run `20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e`, chọn `checkpoint-511`.
- Gemma: `ayaka-cursor4/main`, run `20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c`, chọn `checkpoint-1022`.
- Inference: L40S, BF16, context 16.384, temperature 0, max_tokens 1.024, repetition_penalty 1.0, seed server 42. Gemma tắt thinking. Base/tokenizer revision được log runtime xác nhận khớp registry; adapter được kiểm tra config/hash trước upload, endpoint model cards xác nhận đúng đường dẫn checkpoint.
- Runtime quan sát: vLLM 0.34.0, Torch 2.14.0, Transformers 5.22.2, Tokenizers 0.23.3, cùng image digest đã pin. Xem `inference_runtime.json` và `inference_startup.log` trong session từng model.
- Cả bốn lượt có đủ 551 ID, không trùng/thiếu prediction, không SQL rỗng, tất cả call kết thúc `stop`, không `length`. Sau chấm lại: `gold_errors=0`, `timeouts=0`, `missing_predictions=0`.
- Đã xác nhận hai app inference `stopped`, `tasks=0`: Gemma `ap-NeJMCKspIvpahTdpUTlzKR`, Qwen `ap-CuplQVVGlqwCAbP7BlIdDe`.

## Sự cố và xử lý

Image phát hành có `python3`, thiếu executable `python` mà Modal cần. Đã tạo symlink dùng interpreter có sẵn; không cài lại Torch/vLLM. Sau deploy, `/v1/models` có thể trả 503 khi vLLM chưa khởi động xong. Đã thêm chờ có giới hạn 20 phút cho lỗi tạm thời; không retry lỗi xác thực.

Lần chấm CPU đồng thời khiến SQL chuẩn `bird-train-03743` vượt timeout 30 giây ở một số lượt, trong khi chạy được ở lượt khác. Selector từ chối kết quả có lỗi SQL chuẩn. Đã giữ nguyên toàn bộ prediction và chấm lại cả bốn tập 551 câu **lần lượt, một scoring worker**, cùng SQLite và timeout 30 giây. Không gọi lại GPU, không bỏ mẫu, không thay SQL, không tăng timeout. Bảng trên là kết quả sau chấm lại; các số sơ bộ 56,44% và 63,88% đã được thay thế.

Kết quả cũ giữ tại `scoring_attempts/<timestamp>/` trong từng thư mục đánh giá. `scoring_audit.json` ghi hash prediction, cấu hình chấm lại và đường dẫn kết quả cũ. Các lần chạy SFT mới dùng `--workers 16 --eval-workers 1`: 16 request sinh SQL song song, một worker SQLite chấm. Khi chạy nhiều model cùng lúc, cần tránh chồng các lượt chấm CPU nặng.

## Artifact

Tại `outputs/training/notebook_sessions/<model>/`: `session.json`, `training_result.json`, `selection.json`, `orchestration.json`, `inference_runtime.json`, `inference_startup.log`.

Tại `outputs/vibird-train.tune-vi/<model>/zero_shot-sft-bf16-<run_id>-<step>-with-descriptions/`: `predictions.jsonl`, `results.jsonl`, `metrics.json`, `run_config.json`, `scoring_audit.json` và kết quả trước chấm lại.

Kiểm tra code sau sửa: 115 test liên quan CLI, timeout, pipeline, inference và chọn checkpoint đạt; Ruff đạt. Không chạy GPU smoke hoặc dev.

## Sao lưu trên Modal

Đã upload gói `ex_tune_artifacts.zip` lên volume `vits-sft-backups` trong environment `main` của từng account, tại `/<run_id>/evaluation/ex_tune_artifacts.zip`. Gói gồm prediction, score cuối, score ban đầu, audit, run config, selection, training result và log/runtime inference. Không chứa token/API key hoặc trọng số; checkpoint vẫn nằm ở thư mục backup train riêng.

| Model / profile | SHA-256 của gói ZIP |
|---|---|
| Qwen / `huynghiem` | `e8131faf9d4125c46631a81c4041b7999e7ff2c4f8d8d9c090365c962d074e7c` |
| Gemma / `ayaka-cursor4` | `8d4c17f51b90e9bb327a4dc9d2db8675605d67921fd7ea391a1f3347912cce4b` |

Bản ZIP local nằm tại `outputs/training/notebook_sessions/<model>/<run_id>/ex_tune_artifacts.zip`. Đã kiểm tra CRC gói local; CLI Modal xác nhận upload thành công. Phần tài liệu trong ZIP là bản trước khi bổ sung đoạn xác nhận sao lưu này.
