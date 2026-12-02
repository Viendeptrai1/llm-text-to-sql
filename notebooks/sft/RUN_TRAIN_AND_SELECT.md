# Chạy SFT và chọn checkpoint bằng CMD

Gemma chạy trên `ayaka-cursor4/main`, Qwen trên `huynghiem/main`, cùng recipe và có thể chạy song song. Quy trình gồm chuẩn bị dữ liệu bằng CPU, full SFT trên A100-80GB và chấm EX tune trên L40S để chọn checkpoint. GPU smoke và dev được bỏ qua.

Các file điều khiển là [script Python chung](run_sft.py), [CMD Gemma](gemma/run_sft.cmd) và [CMD Qwen](qwen/run_sft.cmd). Để xem cấu hình và session, chạy CMD của mô hình với action `preview`, hoặc bỏ trống action.

## Job đã gửi: tiếp tục sau khi mở laptop

Hai run hiện tại đã có call ID và tiếp tục train trên Modal khi laptop tắt. Không dùng `prepare/train` để tiếp tục các job này. Kiểm tra [CHECKLIST](CHECKLIST.md) và session trước khi thao tác. Lấy kết quả của đúng call đã ghi bằng:

```cmd
notebooks\sft\gemma\run_sft.cmd result
notebooks\sft\qwen\run_sft.cmd result
```

Mỗi lệnh có thể chờ training xong; dùng terminal riêng nếu cần. Sau `result` xác nhận hoàn tất, chạy `serve` và `select` theo phần bên dưới. Các controller `auto_train_and_select.py` trong `outputs/training/notebook_sessions/<model>/` đã được bật lại để chờ job cũ và tự nối các bước đó; controller hiện chỉ cho phép result/serve/select/stop. Không mở thêm controller trùng model khi một bản đang chờ.

Nếu laptop tắt lần nữa, train cloud vẫn tiếp tục nhưng controller và chấm EX tune local dừng. Khi mở lại, khởi động lại phần tiếp tục; không train lại. Kết quả từng ID đã lưu hỗ trợ tiếp tục lượt chấm. Giữ laptop hoạt động để tự động chấm xong; chưa chuyển điều phối EX lên cloud.

Các phần `prepare/train` phía dưới là hướng dẫn cho run mới, không phải yêu cầu chạy lại cho các run hiện tại.

## Trước lần chạy đầu

1. Bản đã rà soát được lưu bằng commit local trên nhánh `SFT-qwen-gemma`. Publisher yêu cầu working tree sạch khi chuẩn bị release và gửi job train. Kiểm tra bằng `git status`. Nếu sửa thêm code/config sau đó, rà soát và commit rồi chạy lại `prepare`.
2. Dữ liệu local cần đủ train/tune, file index/metadata, dữ liệu ViBIRD gốc và SQLite theo manifest. Gói train/tune trên Kaggle và SQLite được liên kết trong [README](README.md). Có thể đặt `VITS_DATA_DIR` nếu dữ liệu ở ngoài repository.
3. Hai profile `ayaka-cursor4` và `huynghiem` đã được xác minh trỏ đúng workspace, environment `main`. Script chọn theo model và đối chiếu trước các action thực thi.

Script đã được kiểm tra local/mô phỏng; audit Qwen/Gemma đã được xuất trên CPU, không vượt 16.384 token trên train/tune. Deploy, CPU preflight và gửi full train đã thực thi cho cả hai model. EX tune còn chờ training hoàn tất; theo dõi mốc xác minh tại CHECKLIST.

## Gemma hôm nay

Mở CMD tại gốc dự án.

```cmd
cd /d D:\llm-text-to-sql
notebooks\sft\gemma\run_sft.cmd preview
notebooks\sft\gemma\run_sft.cmd prepare
```

`prepare` xác nhận source đã commit, tạo các bộ audit tokenizer còn thiếu cho Qwen/Gemma, kiểm tra hash/phiên bản audit và dataset plan local, tạo volume, upload snapshot, deploy app Gemma và chạy CPU preflight. Bước này dùng CPU và truyền dữ liệu. Snapshot hiện tại khoảng 32,53 GB, phần lớn là SQLite. Receipt preflight là đầu vào của pipeline train hiện tại.

Hash nguồn được đối chiếu bằng blob Git của release để tránh lệch LF/CRLF khi chạy từ Windows. Split và các file review JSON đã đóng băng được Git giữ nguyên byte theo `.gitattributes` để khớp manifest trên Modal.

Nếu upload báo snapshot đã tồn tại, lệnh uploader giữ nguyên snapshot đó. Chạy lại `prepare --reuse-snapshot` chỉ khi muốn dùng snapshot đã upload, CPU preflight sẽ xác minh nội dung và từ chối nếu thiếu file hoặc không khớp. Snapshot dùng chung cần đủ audit Qwen/Gemma để chạy cả hai mô hình.

Sau khi `prepare` thành công, bắt đầu train.

```cmd
notebooks\sft\gemma\run_sft.cmd train
```

**`train` khởi chạy A100-80GB có chi phí.** Run đầy đủ có hai epoch, 511 cập nhật/epoch, tổng 1.022. Script lưu call ID ngay khi submit thành công rồi trả lại terminal. Chạy lệnh sau để chờ/lấy kết quả và lưu run ID.

```cmd
notebooks\sft\gemma\run_sft.cmd result
```

Lệnh `result` có thể chờ job kết thúc. Đóng terminal local sau khi đã lưu call ID vẫn có thể lấy kết quả bằng cách chạy lại `result`. Một session đã có call ID sẽ được script giữ để theo dõi, tránh vô tình gửi thêm run mới. Nếu job bị gián đoạn và cần resume checkpoint, dùng các bước resume trong notebook của mô hình cùng run ID và checkpoint đã xác minh.

Nếu terminal bị ngắt đúng lúc gửi job và chưa nhận/lưu được call ID, script giữ `submission_pending=true` để ngăn submit lần hai. Lấy call ID đúng job Gemma từ dashboard rồi chạy `run_sft.cmd result --call-id CALL_ID_THAT`. Script kiểm tra model/run và số bước trước khi ghi kết quả. Chỉ xóa cờ pending trong session để gửi lại sau khi đã xác nhận job chưa được tạo trên Modal. Nếu có file khóa `.metadata.lock` còn sót sau khi process bị kill, xác nhận process cũ đã dừng trước khi xóa file khóa đó.

## Chọn checkpoint sau train

Chạy sau khi `result` xác nhận training hoàn tất.

```cmd
notebooks\sft\gemma\run_sft.cmd serve
```

`serve` chuẩn bị volume adapter và secret `vits-vllm`, tải và kiểm tra hai adapter 511/1.022 trước upload, ghi hash vào session rồi deploy L40S với BF16 và context 16.384. Image vLLM 0.34.0 được cố định theo digest và dùng lại cache Hugging Face từ train. L40S tạo chi phí khi phục vụ model. API key được đọc từ `LLM_API_KEY` trong môi trường hoặc `.env`, nếu thiếu thì script hỏi qua ô nhập ẩn. Key được giữ trong môi trường của subprocess và secret Modal, session chỉ lưu URL/ID/hash. Nếu secret đã tồn tại, dùng đúng key hiện có vì bước này không ghi đè secret.

Lấy URL deployment được Modal in ra, thêm `/v1` và chạy.

```cmd
notebooks\sft\gemma\run_sft.cmd select --endpoint https://URL_MODAL_CUA_BAN/v1
```

`select` kiểm tra model cards từ endpoint trước, yêu cầu đúng base, context và đường dẫn hai checkpoint của run hiện tại. Sau đó chấm checkpoint 511 và checkpoint 1.022 trên **551 câu tune**. EX baseline trên tune là tùy chọn để đối chiếu. Chọn checkpoint sau SFT có EX cao nhất, hòa chọn checkpoint sớm hơn. Cùng endpoint, image, prompt và request được dùng cho hai lượt. Kết quả được lưu vào `selection.json`, rồi app inference được dừng tự động sau khi chọn thành công. Lần khởi động endpoint lạnh có thể cần chờ tối đa khoảng 20 phút theo timeout app để nạp trọng số.

Nếu phiên chấm bị lỗi hoặc bạn muốn dừng inference sớm, dùng action sau.

```cmd
notebooks\sft\gemma\run_sft.cmd stop
```

Lượt `select` bị ngắt có thể tiếp tục theo các ID đã lưu bởi runner. Nếu đã dừng app inference, deploy lại bằng `serve` rồi chạy lại `select` với URL tương ứng. Các lệnh trong tài liệu này chỉ chấm tập tune.

## Qwen trên workspace huynghiem

Giữ nguyên dữ liệu và recipe. Với run mới, rà soát/commit source trước prepare. Workspace `huynghiem` có snapshot cùng manifest và audit Qwen; `prepare --reuse-snapshot` xác minh lại nội dung bằng CPU. Không truy cập volume Gemma ở account khác. Qwen hiện đã được gửi chạy, nên không thực thi lại khối `train` này cho run đang hoạt động.

```cmd
cd /d D:\llm-text-to-sql
notebooks\sft\qwen\run_sft.cmd preview
notebooks\sft\qwen\run_sft.cmd prepare --reuse-snapshot
notebooks\sft\qwen\run_sft.cmd train
notebooks\sft\qwen\run_sft.cmd result
notebooks\sft\qwen\run_sft.cmd serve
notebooks\sft\qwen\run_sft.cmd select --endpoint https://URL_MODAL_QWEN/v1
```

Mỗi dòng là một action để chạy lần lượt sau khi bước trước thành công. `result` đợi train xong trước `serve`. Các action Qwen có cùng ý nghĩa và tài nguyên như Gemma, với app, session và adapter riêng theo model key.

## Nơi lưu tiến trình

| Nội dung | Đường dẫn |
|---|---|
| Session Gemma | `outputs/training/notebook_sessions/gemma-4-e4b/session.json` |
| Session Qwen | `outputs/training/notebook_sessions/qwen2.5-coder-7b/session.json` |
| Checkpoint được chọn | `selection.json` cạnh session của mỗi mô hình |
| Kết quả EX tune | `outputs/vibird-train.tune-vi/<model>/zero_shot-sft-bf16-<run_id>-<step>-with-descriptions/` |
| Run trên output volume | `vits-sft-runs/training/vibird-vi/<model>/<run_id>/` |
| Backup checkpoint | `vits-sft-backups/<run_id>/checkpoints/` |

Session lưu snapshot, call ID, run ID, endpoint và bước được chọn. Các thư mục output được giữ riêng theo model và run ID để đọc lại vào ngày hôm sau.

## Log và tham số trong quá trình train

Train tự lưu loss từng update, tune loss, learning rate, gradient norm, token/padding, tốc độ, RAM/VRAM, cấu hình/phiên bản môi trường và trạng thái resume. Khi đóng attempt, xuất thêm `train_metrics.csv`, `tune_loss.csv`, `summary.json` rồi backup. `result` lưu nguyên kết quả training vào `training_result.json` cạnh session. Xem [LOGGING.md](LOGGING.md) để tra toàn bộ artifact và tải log từ volume về máy.
