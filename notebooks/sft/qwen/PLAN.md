# Chạy SFT Qwen2.5-Coder-7B

Mô hình `qwen2.5-coder-7b`. Notebook thao tác là [finetune_qwen.ipynb](finetune_qwen.ipynb). Workspace `huynghiem`, environment `main`. Thứ tự thí nghiệm là Gemma trước, Qwen sau. Recipe và siêu tham số được kế thừa từ [plan chung](../PLAN.md).

Luồng CMD đã được lưu trong [run_sft.cmd](run_sft.cmd). Làm theo [hướng dẫn train và chọn checkpoint](../RUN_TRAIN_AND_SELECT.md). Sau khi Gemma đã upload snapshot chung, bắt đầu Qwen bằng `prepare --reuse-snapshot`, rồi `train`, `result`, `serve`, `select`. Session được dùng chung với notebook để truy lại tiến trình.

## Trạng thái

Notebook đã được soạn, chưa thực thi. Người dùng đã thông báo đăng nhập profile mới. Kết nối workspace sẽ được xác nhận khi chủ động chạy bước kiểm tra tài khoản trong notebook.

| Thông tin | Giá trị |
|---|---|
| Model key | `qwen2.5-coder-7b` |
| Profile / environment | `huynghiem` / `main` |
| Snapshot | Chưa upload vào workspace mới |
| Smoke call ID / run ID | Chưa có |
| Full call ID / run ID | Chưa có |
| Checkpoint đã chọn | Chưa chọn |
| Endpoint inference | Chưa deploy |
| Train / inference GPU | A100-80GB / L40S |
| Session local | `outputs/training/notebook_sessions/qwen2.5-coder-7b/session.json` |
| Quyết định checkpoint local | `outputs/training/notebook_sessions/qwen2.5-coder-7b/selection.json` |
| Output volume | `vits-sft-runs` → `training/vibird-vi/qwen2.5-coder-7b/<run_id>` |
| Backup volume | `vits-sft-backups` → `<run_id>/checkpoints` |
| Volume adapter inference | `vits-adapters` → `qwen2.5-coder-7b/<run_id>/checkpoint-<step>` |

## Dữ liệu và token

Dùng 8.162 train, 551 tune và 1.534 dev, cùng ID với mô hình còn lại. Kiểm tra đọc trên RAM ở lượt trước đã xác nhận train/tune hợp lệ, mask và SQL giải mã khớp, không vượt context. Mẫu train dài nhất sau padding của Qwen2.5-Coder-7B là 13,440 token so với giới hạn 16.384. Bộ audit chính thức phải được tạo/kiểm tra trước upload snapshot.

## Trình tự chạy

- [ ] Mở notebook, đọc revision và lịch 511 cập nhật/epoch, 1.022 tổng.
- [ ] Xác nhận profile thực sự trỏ tới workspace `huynghiem`, environment `main`.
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

Bộ audit Gemma chính thức sẽ do prepare tạo trên CPU. Đã có kiểm tra local/mô phỏng script và CMD preview, chưa chạy notebook, deploy, CPU preflight trên Modal hoặc full SFT. Image inference vLLM 0.34.0 đã cố định theo digest. Runtime artifact thực tế sẽ được thu khi chạy inference. Checklist đối chiếu hai mô hình nằm tại [CHECKLIST chung](../CHECKLIST.md).

## Phạm vi chạy trực tiếp đã chốt

Lần chạy sắp tới gồm full SFT và chọn checkpoint theo EX tune. GPU smoke, thử adapter trước train và test trước train được bỏ qua. Dev để đợt sau. Trong notebook, đi qua các bước chuẩn bị 1–5 rồi tới bước 8 và 9. Bước 8 không phụ thuộc smoke call ID hoặc smoke run ID. Tài nguyên/secret inference được chuẩn bị ở bước 7 khi cần chấm tune sau train.

Code điều phối yêu cầu bộ audit trên đĩa, snapshot đúng, source đã commit và receipt CPU preflight. Bộ audit được tạo trên CPU, CPU preflight chạy trên Modal. Lần setup này chưa thực thi các bước đó.

## Workspace ri?ng cho Qwen

Profile `huynghiem` ?? ???c ki?m tra tr? ??ng workspace `huynghiem`, environment `main`. Snapshot c? marker READY cho manifest `867e5303a18397c9a3eb239a111e48f2d0e59eb4dfbe711ffcb6329167e5fda2` v? audit Qwen; prepare ph?i x?c minh l?i byte tr?n CPU tr??c train. Ch?a g?i job Qwen trong l??t t?ch account. D?ng `run_sft.cmd prepare --reuse-snapshot`, sau ?? `train`, `result`, `serve`, `select`; monitor b?ng `watch_sft.cmd`.
