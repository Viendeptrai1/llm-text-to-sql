# Tiến trình SFT Qwen và Gemma

Cập nhật ngày 02/12/2026. Đánh dấu hoàn tất khi có artifact hoặc kết quả kiểm tra tương ứng. Cấu hình thí nghiệm nằm trong [PLAN.md](PLAN.md).

- [x] Tách routing: Gemma `ayaka-cursor4/main`, Qwen `huynghiem/main`; xác minh profile thật và marker snapshot Qwen. Recipe/tài nguyên giữ chung. Suite đạt 606 test/121 skip; 58 test routing/pipeline/job đạt sau khi bổ sung kiểm tra lấy kết quả đúng account. Chưa gửi job Qwen trong lượt setup account.

- [x] Chốt [danh mục log SFT](LOGGING.md), CSV/summary theo attempt, backup và lưu `training_result.json` khi lấy kết quả.
- [x] Kiểm tra sau bổ sung logging: 597 test đạt, 121 skip; Ruff và lock đạt. Có test loss tổng hợp theo token, resume tách attempt và backup log gốc khi xuất báo cáo lỗi.
- [ ] Sau train: tải log/metadata của đúng run về máy, kiểm tra đủ step/epoch và bản backup trước khi tổng hợp báo cáo.

## Phạm vi lần chạy sắp tới

Người dùng chốt chạy Gemma full SFT trực tiếp rồi chọn checkpoint theo EX tune. Bỏ qua GPU smoke, thử adapter trước train và các lượt test trước train. Dev để đợt sau. Các mục smoke bên dưới được giữ làm lựa chọn, không chặn lệnh `full`. Chuẩn bị audit token, snapshot, source đã commit và receipt CPU preflight vẫn là đầu vào của pipeline hiện có.

- [x] Lưu [hướng dẫn CMD](RUN_TRAIN_AND_SELECT.md), [CMD Gemma](gemma/run_sft.cmd), [CMD Qwen](qwen/run_sft.cmd) và script dùng chung `run_sft.py`.
- [x] Script lưu session/call ID/run ID/selection theo mô hình dưới `outputs/training/notebook_sessions`, dùng lại vào ngày hôm sau.
- [x] Rà soát source và tạo commit local để publisher lấy đúng release, tham chiếu bằng Git log của nhánh.
- [ ] Thực thi các action theo hướng dẫn khi bắt đầu chạy. Lượt soạn script này chưa thực thi action hoặc test.

## Setup notebook theo mô hình

- [x] Soạn [notebook Gemma](gemma/finetune_gemma.ipynb) và [plan Gemma](gemma/PLAN.md), ưu tiên chạy trước.
- [x] Soạn [notebook Qwen](qwen/finetune_qwen.ipynb) và [plan Qwen](qwen/PLAN.md), dùng cùng recipe.
- [x] Đổi profile cấu hình chung sang `ayaka-cursor4`, giữ environment `main`. Uploader lấy mặc định từ cấu hình chung.
- [x] Thêm mã điều phối dùng chung, xem trước lệnh theo từng bước, xác minh workspace trước thao tác remote và lưu ID phiên chạy khi thực thi.
- [x] Đưa các bước audit, upload, preflight, smoke, train/resume, inference, chọn checkpoint và dev vào notebook.
- [x] Kiểm tra định dạng và cú pháp các notebook bằng đọc JSON/AST local.
- [ ] Chạy các cell mặc định của notebook sau khi người dùng xem.
- [x] Kiểm tra local/mô phỏng script và cấu hình workspace mới, chạy CMD preview cho cả hai mô hình.
- [x] Đọc metadata xác nhận profile thực sự trỏ tới workspace `ayaka-cursor4`, environment `main`. Script tiếp tục kiểm tra lại khi chạy action remote.

Lượt setup này chỉ chỉnh file theo yêu cầu. Notebook, audit, test và lệnh Modal chưa được chạy. Kết quả test cũ trong phần bằng chứng bên dưới thuộc những lượt trước.

## Code và cấu hình local

- [x] Chốt hai model ID và revision.
- [x] Chốt A100-80GB train LoRA BF16 và L40S inference vLLM BF16.
- [x] Gom siêu tham số vào một recipe `configs/shared_sft_lora_bf16.yaml`.
- [x] Chọn mô hình qua `--model`, tách output, app và receipt theo model.
- [x] Hỗ trợ tokenizer, token kết thúc lượt và LoRA decoder văn bản của Gemma.
- [x] Khóa dependency theo môi trường Qwen/Gemma và giữ dependency sqlglot của main.
- [x] Giữ loss theo tổng token đáp án, lịch batch và seed giống nhau.
- [x] Cài đặt luồng chấm EX BF16 qua vLLM sau train, cùng timeout SQL 30 giây.
- [x] Tổng hợp checkpoint theo model/run ID, yêu cầu đủ kết quả tune.
- [x] Cập nhật hai link Kaggle và hướng dẫn bổ sung SQLite.
- [x] Hoàn tất lượt kiểm tra local cuối và ghi kết quả bên dưới.
- [x] Rà soát và commit mã nguồn cho lượt chuẩn bị, commit cụ thể ghi trong Git log.

- [x] Xóa toàn bộ cấu hình QLoRA/SSH lịch sử, gỡ đường dẫn mặc định và liên kết tới các file đã xóa.
- [x] Rà soát trước SFT và đặt rõ `repetition_penalty=1.0` trong request của cả Qwen/Gemma, khớp recipe. Qwen có giá trị 1.1 trong generation config nguồn.
- [x] Cố định image inference vLLM 0.34.0 theo digest linux/amd64, giữ cùng bộ dependency cho hai mô hình.
- [x] Thêm ghi phiên bản package/lệnh server khi container inference khởi động, dùng lại cache HF từ train.
- [ ] Thu runtime artifact và GPU/driver thực tế khi bắt đầu chấm tune.

## Dữ liệu và audit

- [x] Xác nhận metadata Kaggle ghi 8.162 train, 551 tune và 1.534 dev.
- [ ] Xác minh SHA-256 gói tải về và toàn bộ SQLite cho lượt chạy mới.
- [ ] Tái kiểm tra audit Qwen với tokenizer/revision đã chốt.
- [ ] Tạo đủ ba file audit/độ dài token Gemma trên cùng train/tune.
- [ ] Kiểm tra token masking, token kết thúc lượt, mẫu dài nhất và giới hạn context cho cả hai.
- [x] Lượt đọc trên RAM trước setup đã tokenize đủ train/tune cho cả hai và xác nhận mask/SQL/padding hợp lệ. Max sau padding Qwen 13.440/3.392, Gemma 14.592/3.856 tương ứng train/tune. Bộ audit Gemma trên đĩa còn chờ xuất.
- [ ] Chuẩn bị snapshot dùng chung có đủ audit của cả hai tokenizer.

## Các điểm cần xác nhận trước full SFT và đánh giá

- [ ] Audit Gemma dùng đúng revision đã chốt, đủ 8.162 train và 551 tune, cùng ID/thứ tự record với Qwen.
- [ ] Xác nhận mask prompt/padding và token kết thúc đáp án trên cả hai tokenizer, lưu ví dụ audit đầy đủ.
- [ ] Ghi độ dài lớn nhất theo từng tokenizer. Audit Qwen hiện có là 13.435 token cho một record train. Kiểm tra không cắt chuỗi và đủ ngân sách sinh trên tune.
- [ ] Khi chạy GPU smoke, kiểm tra riêng mẫu dài nhất trên A100-80GB, ghi peak VRAM, loss hữu hạn và gradient LoRA.
- [ ] Quan sát số tham số trainable, dtype base/adapter và tổng token đáp án của từng mô hình từ artifact GPU.
- [ ] Kiểm tra save/resume giữ đúng optimizer, scheduler, RNG và vị trí batch.
- [ ] Xác nhận app inference thực tế chạy L40S, BF16, context 16.384 và có `SFT_COMPARISON=1`. Gemma mặc định 8.192 khi thiếu cờ này.
- [ ] Xác minh revision và SHA-256 adapter đang phục vụ, sinh SQL bằng adapter smoke trên vLLM.
- [ ] Lưu image định danh và dependency thực tế của inference, dùng cùng môi trường khi chấm base và adapter.
- [ ] Trước chấm dev, kiểm tra prompt dev cộng ngân sách sinh bằng tokenizer từng mô hình, đủ 1.534 ID.
- [ ] Khi chấm tune/dev, xác nhận request thực tế có temperature 0, max_tokens 1.024, repetition_penalty 1.0 và Gemma tắt thinking.

## Giai đoạn Modal

| Bước | Qwen | Gemma | Artifact cần ghi |
|---|---|---|---|
| Deploy từ commit đã chốt | Chưa chạy | Đã chạy bản đầu; cần deploy bản sửa checkpoint | Commit, app, image lock |
| CPU preflight | Chưa chạy | Đạt bản đầu; cần receipt cho commit sửa | Receipt, snapshot hash |
| GPU smoke, mẫu dài và loss hữu hạn | Chưa chạy | Chưa chạy | Run ID, log, memory |
| Kiểm tra save/resume | Chưa chạy | Chưa chạy | Checkpoint, state |
| Nạp adapter trên L40S và thử EX | Chưa chạy | Chưa chạy | Adapter hash, endpoint, kết quả |
| Full train hai epoch | Chưa chạy | Run đầu failed ở 50; run thứ hai đã quan sát 300/1.022, đang train | Run ID, log loss, checkpoint 511/1.022 |
| Tune hai checkpoint | Chưa chạy | Chưa chạy | 551 ID mỗi lượt, EX, prompt hash |
| Chọn checkpoint | Chưa chọn | Chưa chọn | EX cao nhất, hòa chọn bước sớm |
| Dev base và checkpoint đã chọn | Chưa chạy | Chưa chạy | 1.534 ID mỗi lượt, EX |

Ngày 02/12: snapshot và audit của cả hai tokenizer đã upload. Gemma run `20261201T215147549191Z-c4d0b879e8194f26a8869772f8ac741e` dừng tại step 50; log tải về `outputs/training/notebook_sessions/gemma-4-e4b/<run_id>/`. Sửa validator tokenizer Transformers 5 và LoRA regex decoder; kiểm tra CPU với tokenizer Gemma thật đạt, 601 test đạt/121 skip. Không có checkpoint hợp lệ của run đầu; cần run mới, giữ siêu tham số và snapshot. GPU smoke và dev vẫn được bỏ qua theo yêu cầu.
| Bảng kết quả và mức tăng EX | Chưa có | Chưa có | Số câu đúng, EX, chênh lệch điểm % |

## Bằng chứng kiểm tra local

- `uv run --locked pytest -q` đạt 563 test, skip 121 test theo điều kiện môi trường. Lượt này chạy trước khi thêm sáu test chọn checkpoint.
- Sáu test mới trong `tests/test_select_sft_checkpoint.py` đạt. Kiểm tra hòa EX, thiếu lượt chấm, trộn model, shard, ID trùng và lệnh dev cho Gemma.
- Ruff trên code SFT, app, điều phối và các test thay đổi đạt.
- `uv lock --check` đạt. Export dependency Gemma xác nhận Torch 2.9.1, Transformers 5.24.1, PEFT 0.22.0 và Accelerate 1.16.0.
- Hai lệnh `modal_train_job.py plan --model ...` chạy local, in `compute_started=false`. Mã nguồn đang có thay đổi chưa commit.
- GPU smoke, full train, deploy và EX trên Modal vẫn ở trạng thái chờ trong bảng tiến trình.
- Sau lượt refactor tên file hoàn chỉnh, toàn bộ test local đạt 569, skip 121. Ruff trên các file Python liên quan đạt. Liên kết tài liệu SFT hợp lệ, lock hợp lệ và kế hoạch của cả hai mô hình đều in `compute_started=false`.
- Sau khi xóa cấu hình lịch sử, 107 test liên quan đến recipe, mô hình, đồng bộ source, chọn checkpoint và điều phối Modal đạt. Công cụ lịch sử nhận cấu hình ngoài qua `--config`.
- Sau kiểm tra tham số train/inference, 75 test recipe, mô hình và điều phối/chọn checkpoint đạt, Ruff đạt. Đã xác nhận lịch 511 bước/epoch, tổng 1.022, warmup 31 và request inference đồng nhất về temperature, max tokens, repetition penalty.
- Lượt rà soát script mới đạt 586 test local, skip 121 theo điều kiện môi trường. Các test mới mô phỏng prepare/full/result/serve/select, từ chối submit trùng, khôi phục call ID, kiểm tra adapter và endpoint, xác nhận luồng CMD không gọi smoke/dev. Chưa chạy job Modal/GPU.
- Lượt kiểm tra cuối sau sửa LF/CRLF và tối giản chấm tune đạt 590 test local, skip 121. Ruff, lock, cú pháp notebook, trạng thái chưa thực thi và liên kết tài liệu SFT đều đạt. CMD chọn checkpoint mặc định chấm 511/1.022, EX baseline trên tune là tùy chọn.
- Lượt kiểm tra sau sửa publisher/deploy từ archive đạt 592 test local, skip 121. Test Git thật xác nhận cấu hình LF và JSON đóng băng CRLF cùng được xuất đúng byte. Test deploy mô phỏng xác nhận image dùng source archive thay cho byte checkout local.
- Đã xác nhận metadata workspace/environment thật, app list trống. Chưa tạo volume SFT, deploy hoặc gửi job trong lượt rà soát.
- Dataset plan local đạt READY, khoảng 32,53 GB, audit trên đĩa hiện có Qwen. Dựng lại đủ 8.713 prompt train/tune bằng code hiện tại khớp dữ liệu đã đóng băng. Hai CMD preview chạy local thành công.
