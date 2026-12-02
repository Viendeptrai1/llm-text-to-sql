# Chạy SFT Gemma 4 E4B

Mô hình `gemma-4-e4b`. Notebook thao tác là [finetune_gemma.ipynb](finetune_gemma.ipynb). Workspace `ayaka-cursor4`, environment `main`. Thứ tự thí nghiệm là Gemma trước, Qwen sau. Recipe và siêu tham số được kế thừa từ [plan chung](../PLAN.md).

Luồng CMD đã được lưu trong [run_sft.cmd](run_sft.cmd). Làm theo [hướng dẫn train và chọn checkpoint](../RUN_TRAIN_AND_SELECT.md), lần lượt `prepare`, `train`, `result`, `serve`, `select`. Session được dùng chung với notebook để truy lại tiến trình.

## Trạng thái

Notebook chưa thực thi; quy trình CMD đã chạy trên workspace `ayaka-cursor4`, environment `main`. Snapshot và CPU preflight đã hoàn tất. Run đầu dừng tại update 50 khi validator checkpoint không hỗ trợ định dạng tokenizer Transformers 5. Log đã tải về local; không có checkpoint hợp lệ để resume. Run thứ hai dùng bản sửa đang train, đã quan sát update 300/1.022. Tune EX và dev chưa chạy. Dùng [watch_sft.cmd](watch_sft.cmd) để đọc trạng thái mới nhất.

| Thông tin | Giá trị |
|---|---|
| Model key | `gemma-4-e4b` |
| Profile / environment | `ayaka-cursor4` / `main` |
| Snapshot | `867e5303a18397c9a3eb239a111e48f2d0e59eb4dfbe711ffcb6329167e5fda2` đã upload |
| Smoke call ID / run ID | Chưa có |
| Full call ID / run ID đầu | `fc-01M8SS7Z6A0MZH87ZDSKQTDSX9` / `20261201T215147549191Z-c4d0b879e8194f26a8869772f8ac741e` — failed tại step 50 |
| Full call ID / run ID hiện tại | `fc-01M8T1QJFDN6SXBG9KNCFAH24E` / `20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c` — đang train |
| Checkpoint đã chọn | Chưa chọn |
| Endpoint inference | Chưa deploy |
| Train / inference GPU | A100-80GB / L40S |
| Session local | `outputs/training/notebook_sessions/gemma-4-e4b/session.json` |
| Quyết định checkpoint local | `outputs/training/notebook_sessions/gemma-4-e4b/selection.json` |
| Output volume | `vits-sft-runs` → `training/vibird-vi/gemma-4-e4b/<run_id>` |
| Backup volume | `vits-sft-backups` → `<run_id>/checkpoints` |
| Volume adapter inference | `vits-adapters` → `gemma-4-e4b/<run_id>/checkpoint-<step>` |

## Dữ liệu và token

Dùng 8.162 train, 551 tune và 1.534 dev, cùng ID với mô hình còn lại. Kiểm tra đọc trên RAM ở lượt trước đã xác nhận train/tune hợp lệ, mask và SQL giải mã khớp, không vượt context. Mẫu train dài nhất sau padding của Gemma 4 E4B là 14,592 token so với giới hạn 16.384. Bộ audit chính thức phải được tạo/kiểm tra trước upload snapshot.

## Trình tự chạy

- [ ] Mở notebook, đọc revision và lịch 511 cập nhật/epoch, 1.022 tổng.
- [ ] Xác nhận profile thực sự trỏ tới workspace `ayaka-cursor4`, environment `main`.
- [ ] Tạo/kiểm tra audit Qwen và Gemma bằng dependency group riêng, giữ nguyên train/tune.
- [ ] Kiểm tra masking, padding, SHA-256 SQLite, prompt và ngân sách context.
- [ ] Tạo volume và upload snapshot đã xác minh vào workspace mới.
- [ ] Rà soát, commit source, deploy và lấy CPU preflight receipt.
- [ ] GPU smoke trên A100, xác nhận mẫu dài nhất, VRAM, loss hữu hạn và đúng tham số LoRA.
- [ ] Kiểm tra save/resume bằng checkpoint smoke, ghi bằng chứng artifact.
- [ ] Chuẩn bị secret inference, volume adapter và nạp adapter smoke trên L40S.
- [ ] Thử chấm tập nhỏ, kiểm tra revision/hash adapter, context, dtype và môi trường inference.
- [ ] Full train hai epoch, lưu call ID và run ID.
- [ ] Chấm checkpoint 511/1.022 trên đủ tune, chọn EX cao nhất, hòa chọn sớm hơn.
- [ ] Kiểm tra context dev, chấm base và checkpoint đã chọn trên đủ dev.
- [ ] Ghi bảng EX, số câu đúng, mức tăng điểm phần trăm, image/dependency và đóng app inference.

## Cách vận hành notebook

Mỗi cell thao tác có `execute=False` để hiện lệnh xem trước. Khi muốn thực thi, đổi riêng bước đang làm thành `True`. Mở notebook mặc định chỉ đọc cấu hình và hiển thị lệnh. CPU inspection/audit có thể ghi artifact local khi thực thi. Các bước Modal kiểm tra workspace trước thao tác remote và có thể tạo chi phí khi được bật.

Call ID được ghi sau khi submit thành công. Lệnh lấy kết quả có thể chờ job kết thúc. Khi mở lại notebook, session được đọc để tiếp tục theo dõi hoặc resume checkpoint đã xác minh. Key truy cập endpoint được giữ trong biến môi trường hoặc `.env`, session chỉ lưu URL và ID.

## Các mục còn chờ

Bộ audit Gemma chính thức đã được tạo bằng prepare trên CPU. Run đầu đi qua 800 record, loss update 50 là 0,169528, peak allocated VRAM 24,55 GiB; không OOM hoặc loss không hữu hạn. Validator đã sửa để hỗ trợ special token trong `tokenizer_config.json` và regex LoRA giới hạn decoder văn bản. Kiểm chứng CPU bằng tokenizer Gemma thật đạt; toàn bộ suite đạt 601 test, skip 121. Chạy lại dùng snapshot đã upload, giữ nguyên siêu tham số. Checklist đối chiếu hai mô hình nằm tại [CHECKLIST chung](../CHECKLIST.md).

## Phạm vi chạy trực tiếp đã chốt

Lần chạy sắp tới gồm full SFT và chọn checkpoint theo EX tune. GPU smoke, thử adapter trước train và test trước train được bỏ qua. Dev để đợt sau. Trong notebook, đi qua các bước chuẩn bị 1–5 rồi tới bước 8 và 9. Bước 8 không phụ thuộc smoke call ID hoặc smoke run ID. Tài nguyên/secret inference được chuẩn bị ở bước 7 khi cần chấm tune sau train.

Code điều phối yêu cầu bộ audit trên đĩa, snapshot đúng, source đã commit và receipt CPU preflight. Bản sửa cần prepare lại bằng `--reuse-snapshot` để lấy receipt cho commit mới. Run lỗi được giữ riêng trong lịch sử session; run mới phải train lại từ đầu do chưa có checkpoint hợp lệ.
