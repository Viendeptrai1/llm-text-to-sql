# Chấm dev base và checkpoint được chọn trên tune

**Chính sách mới theo yêu cầu người dùng:** SQL model và SQL chuẩn đều không có deadline (`sql_timeout_s: null`). Không dùng thời gian chạy làm tiêu chí EX. Recipe chung, lệnh tune và controller dev đã đổi sang chính sách này. Prediction được giữ nguyên; khi đổi chính sách chỉ chạy lại những ID từng bị deadline (cùng ID cho mọi cấu hình), giữ các kết quả đã thực thi xong và lưu lịch sử trong `scoring_policy_history/`, audit trong `unlimited_scoring_audit.json`. `run_config.json` của lượt sinh cũ được giữ nguyên để không sửa lịch sử; chính sách chấm hiện tại nằm trong `metrics.json` và audit.

Chạy `uv run --locked --group modal python notebooks/sft/rescore_unlimited.py` để áp dụng cho các artifact tune/dev đã hoàn tất. Không deploy hoặc gọi LLM/GPU. Lỗi cú pháp, tên bảng/cột hoặc kết quả khác gold vẫn tính sai; SQL chậm được chờ chạy xong thay vì tự tính sai sau 30 giây. Các mô tả 30 giây bên dưới là lịch sử của lượt đầu.

`finalize_unlimited.py` có thể chạy song song để chờ đủ artifact, kiểm tra hash, tổng hợp và backup mà không thực thi lại SQL. Sau hoàn tất nó cập nhật [UNLIMITED_RESULTS.md](UNLIMITED_RESULTS.md) và `unlimited_backup_receipt.json`. Không chạy thêm một bản `rescore_unlimited.py` trong lúc bản cũ đang giữ khóa chấm.

**Lượt 02/12 đã hoàn tất:** [DEV_RESULTS.md](DEV_RESULTS.md). Không chạy lại để xem điểm; đọc `dev_results.json` hoặc dùng monitor. Hai GPU đã dừng, không dùng fallback account.

Người dùng đã cho phép chạy dev ngày 02/12/2026, bao gồm chuyển Gemma từ account `ayaka-cursor4` sang `huynghiem` nếu quota/dịch vụ chặn inference. Đây là giai đoạn sau chọn checkpoint; không train, không chọn lại checkpoint dựa trên dev.

| Model | Base | Checkpoint sau SFT | Account ban đầu | Dự phòng |
|---|---|---:|---|---|
| Qwen2.5-Coder-7B | Revision đã pin | 511 | `huynghiem/main` | Chưa chỉ định account thứ ba |
| Gemma 4 E4B | Revision đã pin | 1.022 | `ayaka-cursor4/main` | `huynghiem/main` |

Mỗi cấu hình chạy đủ 1.534 câu dev, tiếng Việt, 11 database và mô tả cột. Cùng L40S, image vLLM, BF16, context 16.384, temperature 0, output tối đa 1.024, repetition_penalty 1.0; seed server 42. Gemma tắt thinking. Không dùng SQL chuẩn trong prompt. Prompt audit CPU ghi hash dữ liệu/SQLite và tokenizer revision; dài nhất Qwen 3.913, Gemma 4.403 token, không truncation.

## Chạy / tiếp tục

```cmd
cd /d D:\llm-text-to-sql
notebooks\sft\gemma\run_dev.cmd
notebooks\sft\qwen\run_dev.cmd
```

Mỗi model chỉ mở một controller. Script đọc `selection.json` và hash adapter của chính run đã hoàn tất, giữ nguyên account của session train. App inference riêng mang hậu tố `-dev`, không ghi đè app SFT hoặc gửi job train.

Theo dõi cả hai model bằng `notebooks\sft\watch_dev.cmd` (đọc local, không tạo job). Có thể thêm `--once` hoặc `--model gemma-4-e4b`. EX chỉ hiển thị khi đủ 1.534 prediction/score và không có lỗi SQL chuẩn; khi đang chấm, file score có thể chỉ xuất hiện sau khi chấm xong cả lượt.

SQL đã sinh được append/flush/fsync từng câu. Chạy lại sẽ bỏ qua ID đã lưu; không trộn dữ liệu, prompt, decoding hoặc trọng số khác. `run_config.json` và từng dòng prediction ghi account; lịch sử invocations lưu endpoint/runtime để nhận diện các lượt nối tiếp.

Nếu cả base và SFT đã đủ prediction và provenance còn khớp, chạy lại controller chỉ chấm/backup bằng CPU, không deploy hoặc mở GPU nữa.

Khi inference bị quota hoặc lỗi dịch vụ, controller ngừng gửi thêm request, dừng app account hiện tại và thử account dự phòng đã cho phép. Lỗi xác thực hoặc dữ liệu/adapter không đúng sẽ dừng để xử lý, không tự chuyển account. Chỉ còn tối đa 16 request đang xử lý; request chưa ghi thành công vào prediction sẽ được thử lại. Không có API kiểm tra số dư Billing trực tiếp trong controller: việc chuyển dựa trên lỗi thực thi, không phải theo dõi chính xác số USD còn lại.

Account Qwen chưa có base Gemma trong cache lúc setup. Nếu thực sự chuyển, script sẽ tải snapshot Gemma đúng revision từ volume account nguồn rồi upload sang account đích, cùng adapter đã xác minh. Bước này không cần GPU/HF token; có thể truyền khoảng 15 GB qua laptop nên không nhanh như nối tiếp cùng account. Chưa thử một lượt migration thực tế; không chuyển cache trước khi có nhu cầu.

Sau khi sinh đủ base và SFT, dừng GPU ngay. Chấm SQLite trên laptop bằng một worker, timeout 30 giây như tune. Hai controller dùng khóa chung để không chấm CPU đồng thời. Nếu SQL chuẩn vẫn lỗi/timeout, kết quả mang trạng thái `completed_with_gold_errors`; không coi đó là EX đã kiểm chứng không lỗi. Không loại mẫu hoặc âm thầm tăng timeout.

Lượt thực tế ngày 02/12 có hai SQL chuẩn chạy chậm (`bird-dev-00519`, `bird-dev-00702`). Sau khi cả bốn tập prediction đã đóng băng, chạy `uv run --locked --group modal python notebooks/sft/repair_dev_gold.py` để tính riêng reference của các gold timeout **không deadline trên CPU**. Cùng reference đó được dùng cho cả bốn cấu hình, model SQL vẫn có deadline 30 giây. Không thay prediction, mẫu số, dữ liệu hoặc checkpoint. `gold_reference_audit.json` ghi thay đổi chính sách gold và hash prediction; kết quả đầu giữ trong `gold_reference_recovery/`. Đây là xử lý reference đã được giải thích trong phiên chạy, không phải thay điều kiện inference. SQL chuẩn lỗi cú pháp/dữ liệu vẫn chặn công bố kết quả, không được sửa tự động.

## Artifact và trạng thái

Trong `outputs/training/notebook_sessions/<model>/`:

- `dev_prompt_audit.json`: audit CPU trước chạy.
- `dev_status.json`, `dev_orchestration.log`: trạng thái và log điều phối.
- `dev_runtime_<profile>.json`: metadata server thực tế.
- `dev_results.json`: EX base, EX SFT và mức tăng (điểm phần trăm), cùng số lỗi gold.

Prediction và score: `outputs/vibird-dev-vi/<model>/zero_shot-sft-bf16-<run_id>-<step>-with-descriptions/`; step `0` là base. Có `run_config.json`, `predictions.jsonl`, `results.jsonl`, `metrics.json`.

Sau chấm, ZIP được lưu tại session `<run_id>/dev_artifacts.zip` và upload vào `vits-sft-backups:/<run_id>/evaluation/dev_artifacts.zip`. Gemma backup sang account dự phòng `huynghiem`, Qwen backup cùng account. Không chứa API key.

Controller và chấm SQLite nằm trên laptop. Giữ laptop hoạt động cho tới khi hoàn tất; nếu bị ngắt, SQL đã ghi vẫn còn để tiếp tục. Chỉ khi cần dừng khẩn cấp, dùng `modal app stop vits-<model>-dev --yes --profile <profile> --env main`.

Kiểm tra setup: 55 test CPU liên quan resume/provenance, account routing, endpoint, selector và timeout đạt; không chạy GPU smoke. Chạy thật được theo dõi qua `dev_status.json`.
