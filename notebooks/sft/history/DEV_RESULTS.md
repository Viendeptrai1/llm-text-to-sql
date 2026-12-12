# Kết quả dev base và sau SFT — 02/12/2026

Đây là kết quả lượt dev ban đầu với deadline 30 giây cho SQL dự đoán. Xem [bảng EX dev tổng hợp](../SFT_BENCHMARK_SUMMARY.md) để đối chiếu với các lượt chạy sau.

Đã sinh và chấm đủ **1.534 câu dev** cho từng cấu hình. Checkpoint được cố định theo EX tune trước khi mở dev; không chọn lại checkpoint bằng kết quả dev.

| Model | Cấu hình | Đúng / 1.534 | EX |
|---|---|---:|---:|
| Qwen2.5-Coder-7B | Base | 730 | 47,59% |
| Qwen2.5-Coder-7B | SFT, checkpoint 511 | 822 | 53,59% |
| Gemma 4 E4B | Base | 835 | 54,43% |
| Gemma 4 E4B | SFT, checkpoint 1.022 | 845 | 55,08% |

Qwen tăng **92 câu, 6,00 điểm phần trăm**. Gemma tăng **10 câu, 0,65 điểm phần trăm**. Đây là mức chênh quan sát trên tập dev, chưa thực hiện kiểm định thống kê. Các số base lịch sử 45,89%/54,11% là kết quả lượt khác; không ghép với điểm SFT của lượt này để tính mức tăng.

## Điều kiện chạy và chất lượng dữ liệu

- Cùng 1.534 ID, 11 SQLite và mô tả cột, tiếng Việt, zero-shot, sample_rows 0. Dataset/description/SQLite được hash trong `dev_prompt_audit.json`; không giao ID/database với train. Không đưa gold SQL vào prompt.
- Cùng L40S, BF16, image vLLM 0.34.0 đã pin, Torch 2.14.0, Transformers 5.22.2, Tokenizers 0.23.3, base/tokenizer revision theo registry. Inference dùng base và một adapter đã chọn trong cùng endpoint.
- Context 16.384, output tối đa 1.024, temperature 0, repetition_penalty 1.0, seed server 42. Gemma tắt thinking. Prompt dài nhất Qwen 3.913, Gemma 4.403 token; không truncation đầu vào.
- Cả bốn lượt đủ 1.534 prediction/score, không trùng/thiếu ID và không SQL rỗng. Mỗi cấu hình Qwen có một call kết thúc `length`; cả hai Gemma đều có 1.534 call `stop`. Giữ nguyên ngân sách output, không gọi lại các câu bị cắt với điều kiện khác.
- Model SQL có timeout 30 giây trên CPU, một scoring worker; khóa chung ngăn hai lượt chấm đồng thời. Gemma base có **3 prediction timeout**, ba cấu hình còn lại có 0. Các prediction timeout được tính sai trong mẫu số 1.534.

## Hai reference chậm

Lượt đầu có gold timeout ở `bird-dev-00519` (`card_games`) và `bird-dev-00702` (`codebase_community`). Hai SQL chuẩn gốc được chạy riêng không deadline trên CPU, lần lượt mất khoảng **55,234 giây** và **408,953 giây**, trả về 546 dòng và 1 dòng. Reference được dùng chung để chấm lại cùng hai ID trên cả bốn cấu hình; prediction SQL vẫn có timeout 30 giây. Không bỏ mẫu hoặc thay prediction. Sau xử lý, cả bốn lượt có `gold_errors=0`.

Đã kiểm tra một phương án materialization để chẩn đoán query plan của câu 00702, nhưng **không dùng SQL viết lại để tính điểm cuối**: tiến trình SQL gốc đã hoàn tất trước đó. SHA của hai SQL gốc được ghi trong `gold_reference_audit.json`. File ViBIRD và SQLite không bị sửa.

Kết quả lượt đầu giữ trong `gold_reference_recovery/<timestamp>/`; audit ghi hash prediction không đổi và thay đổi budget chỉ cho reference. Vì vậy các số EX trong bảng phải được trình bày kèm chính sách **prediction 30 giây; hai gold reference chậm được tính không deadline**, thay vì ghi rằng mọi gold SQL hoàn tất trong 30 giây. SQLite local dùng phiên bản 3.53.1.

## Account, tài nguyên và artifact

Gemma hoàn tất inference trên `ayaka-cursor4/main`; Qwen trên `huynghiem/main`. **Không cần chuyển account**, không truyền cache Gemma dự phòng. Phần fallback đã được setup nhưng chưa thử migration thật.

Đã xác nhận app Gemma `ap-VnTIDtSdXSJzolHB3QJfIo` và Qwen `ap-SYkrTO2ExCEYQweJWX5UP1` đều `stopped`, task 0. GPU được dừng trước chấm CPU; không train lại hay chạy GPU smoke.

Các file `dev_results.json`, `dev_status.json`, `dev_runtime_<profile>.json`, `dev_prompt_audit.json` và `dev_orchestration.log` nằm trong `outputs/training/notebook_sessions/<model>/`.

Prediction/score từng câu: `outputs/vibird-dev-vi/<model>/zero_shot-sft-bf16-<run_id>-<step>-with-descriptions/`; step 0 là base, step SFT là 511 Qwen hoặc 1.022 Gemma. Giữ `run_config.json`, `predictions.jsonl`, `results.jsonl`, `metrics.json`, `gold_reference_audit.json`.

Gói cuối `dev_artifacts.zip` của **cả hai model** đã upload lên volume `vits-sft-backups`, account `huynghiem`, environment `main`:

| Model | Đường dẫn trên volume | SHA-256 gói ZIP local |
|---|---|---|
| Qwen | `/20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e/evaluation/dev_artifacts.zip` | `cd94c408ed3ed7f73bfd203a30148f5292cad8ae2e6010ae99db86998f213665` |
| Gemma | `/20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c/evaluation/dev_artifacts.zip` | `be16124cd07d90601dc25e562eb439883dbbf991eefe05bcd673a59892d558ad` |

Đã kiểm tra CRC ZIP local, đối chiếu metrics trong ZIP với file cuối, kiểm tra hash prediction với audit và số câu đúng với EX. CLI xác nhận upload. Xem [hướng dẫn chấm dev](../docs/RUNBOOK.md#chấm-dev) và [dữ liệu train để vẽ](../docs/ARTIFACTS.md).

## Lịch sử chính sách chấm

Sau lượt này, recipe SFT chuyển sang `sql_timeout_s: null`. Các lượt mới và chính sách của từng dòng được ghi trong [bảng EX dev](../SFT_BENCHMARK_SUMMARY.md).

Các script một lần `repair_dev_gold.py`, `rescore_unlimited.py` và `finalize_unlimited.py` nằm trong kho lưu trữ đã ghi tại [ARTIFACTS.md](../docs/ARTIFACTS.md#kết-quả-dev), dưới `training/sft_retired_scripts/`. Lượt chạy lại Gemma base được ghi riêng trong [BASE_DEV_RECHECK.md](../gemma/BASE_DEV_RECHECK.md).
