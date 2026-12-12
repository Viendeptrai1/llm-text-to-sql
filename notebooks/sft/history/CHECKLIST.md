# Tiến trình SFT Qwen và Gemma

Nhật ký các mốc thực thi của hai run đã hoàn tất. Xem [hướng dẫn vận hành](../docs/RUNBOOK.md) cho lần chạy sau và [bảng EX dev](../SFT_BENCHMARK_SUMMARY.md) cho kết quả tổng hợp.

**Audit input Gemma ngày 02/12/2026:** xem [GEMMA_SFT_AUDIT.md](../gemma/GEMMA_SFT_AUDIT.md). Đã đối chiếu 8.713 prompt đóng băng và tái hiện sai khác một dấu cách cuối system trên 551 prompt tune bằng CPU trong image inference. Đã sửa code phục vụ để cố định `--chat-template-content-format string`; kết quả GPU cũ và checkpoint được chọn giữ nguyên. Chưa đo ảnh hưởng bản sửa bằng lượt sinh GPU mới.

- [x] Sau sửa, đối chiếu bằng vLLM renderer trong đúng image inference trên CPU: 551/551 prompt tune khớp toàn bộ token ID SFT; 27 test cấu hình/điều phối đạt.
- [x] Điều tra sâu lỗi Gemma: phân loại đủ 689 câu sai đang lưu, xác minh bảy trường hợp trên SQLite chỉ đọc; kiểm tra loader vLLM trên CPU nạp 258/258 module ở cả hai checkpoint. [Bằng chứng và giới hạn](../gemma/GEMMA_ERROR_INVESTIGATION.md).
- [x] Backup bằng chứng điều tra lên `ayaka-cursor4/main`, volume `vits-sft-backups`, tại `/<run_id>/audits/gemma_error_investigation.zip`; receipt ở `outputs/training/gemma_error_investigation/backup_receipt.json`. Không khởi chạy GPU.
- [ ] Đối chứng sinh mới để phân biệt tác động dấu cách, khác backend và chất lượng checkpoint. Chưa chạy GPU cho việc này; chưa đổi recipe hoặc chọn lại checkpoint bằng dev.

**Bảng EX dev hiện tại** đã chốt cho cả hai mô hình. Xem [SFT_BENCHMARK_SUMMARY.md](../SFT_BENCHMARK_SUMMARY.md) để biết điểm và giao thức chấm từng lượt.

**Giai đoạn dev đã hoàn tất ngày 02/12/2026:** chấm đủ 1.534 câu cho base và checkpoint đã chọn của mỗi model. Qwen **47,59% → 53,59%**, Gemma **54,43% → 55,08%**. Xem [DEV_RESULTS.md](DEV_RESULTS.md), gồm xử lý hai gold SQL chậm và giới hạn output/SQL thực tế. Hai app dev đã dừng, không cần chuyển account. Các ghi chú "không chạy dev" bên dưới nói về đợt SFT/tune trước khi người dùng cho phép giai đoạn này.

- [x] Audit dev CPU: 1.534 ID, 11 SQLite, đủ mô tả cột, không giao dữ liệu train; prompt tối đa Qwen 3.913, Gemma 4.403 token, không truncation.
- [x] Cố định checkpoint theo tune: Qwen 511, Gemma 1.022; kiểm tra hash adapter và provenance khi resume.
- [x] Deploy hai app dev, đang khởi động endpoint. Không gửi job train/GPU smoke.
- [x] Sinh đủ 1.534 SQL cho base và SFT của từng model; dừng GPU sau sinh.
- [x] Chấm SQLite tuần tự, giữ prediction timeout 30 giây; tính riêng hai gold reference chậm không deadline và lưu audit. Không dùng SQL reference viết lại.
- [x] Lưu EX cuối, đủ prediction/score, gold_errors 0; backup cả hai gói dev trên `huynghiem/main`.

**Cập nhật sau chấm EX ngày 02/12/2026:** đã hoàn tất SFT và chọn checkpoint cho cả hai model. Xem [EX_TUNE_RESULTS.md](EX_TUNE_RESULTS.md) để lấy kết quả cuối và lịch sử xử lý lỗi chấm. Các bảng/mục chờ ở mốc 15:08 bên dưới là lịch sử.

- [x] Hai run hoàn tất 1.022 update; đã lấy `training_result.json`.
- [x] Chấm đủ 551 câu cho checkpoint 511/1.022 của cả hai model; không thiếu dự đoán, lỗi SQL chuẩn hoặc prediction timeout sau chấm lại tuần tự.
- [x] Qwen chọn 511: EX 64,25%; checkpoint 1.022: EX 64,07%.
- [x] Gemma chọn 1.022: EX 58,98%; checkpoint 511: EX 56,62%.
- [x] Lưu selection/session và runtime inference, giữ kết quả chấm ban đầu cùng audit chấm lại.
- [x] Xác nhận hai app inference đã dừng, không còn task. Không chạy dev.
- [x] Sao lưu kết quả EX tune của từng run lên `vits-sft-backups:/<run_id>/evaluation/ex_tune_artifacts.zip` trên đúng account; đường dẫn và hash trong EX_TUNE_RESULTS.

Cấu hình và giới hạn tái lập giữa GPU: [INFERENCE_REVIEW.md](INFERENCE_REVIEW.md).

Cập nhật từ log/volume Modal lúc **15:08 ngày 02/12/2026 (UTC+7)**. Đây là mốc quan sát, không phải trạng thái tự cập nhật. Xem tiến trình mới bằng các script monitor. Recipe nằm trong [PLAN.md](../PLAN.md), thao tác trong [RUNBOOK.md](../docs/RUNBOOK.md#sft-và-ex-tune), nơi lưu dữ liệu trong [ARTIFACTS.md](../docs/ARTIFACTS.md).

## Phạm vi đã chốt

- SFT trên 8.162 record train, hai epoch, 511 update/epoch, tổng 1.022 update.
- Đánh giá NLL/tune loss trên 551 record trước train, mỗi 100 update và cuối epoch. Không cập nhật trọng số trên tune.
- Sau train, sinh SQL và chấm EX trên tune cho checkpoint 511 và 1.022. Chọn EX cao nhất; hòa chọn checkpoint sớm hơn.
- Bỏ qua GPU smoke và lượt thử adapter trước full train theo yêu cầu người dùng.
- **Không chạy inference hoặc chấm EX trên dev trong đợt này.** Dev trong notebook chỉ là chức năng để dùng khi được yêu cầu ở đợt sau.

## Trạng thái hai run hiện tại

| Nội dung | Gemma 4 E4B | Qwen2.5-Coder-7B |
|---|---|---|
| Profile/workspace, environment | `ayaka-cursor4/main` | `huynghiem/main` |
| App train | `vits-sft-vi-gemma` | `vits-sft-vi` |
| Commit nguồn đã gửi | `0c6f0457b9813f4bf6072ee5c61eacc704d3b4c6` | `ef9f8979b0c20dd0fdec6be9f6f41dcb0dee54ec` |
| Call ID | `fc-01M8T1QJFDN6SXBG9KNCFAH24E` | `fc-01M8TCD333T05121NQ5CR1G3TK` |
| Run ID | `20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c` | `20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e` |
| Step quan sát | 937/1.022, epoch 2/2 | 904/1.022, epoch 2/2 |
| Train loss tại step trên | 0,048943 | 0,103332 |
| Tune loss gần nhất | 0,193029 tại step 900 | 0,126226 tại step 900 |
| Backup đã xác nhận | 19 checkpoint, gần nhất 900 | 19 checkpoint, gần nhất 900 |
| EX tune / chọn checkpoint | Chưa chạy / chưa chọn | Chưa chạy / chưa chọn |
| Dev | Không chạy | Không chạy |

Các checkpoint backup hiện có của mỗi run: `50, 100, 150, 200, 250, 300, 350, 400, 450, 500, 511, 550, 600, 650, 700, 750, 800, 850, 900`. Khi train hoàn tất bình thường sẽ có thêm 950, 1.000 và 1.022, tổng 22 bản. Không nhầm số backup với hai checkpoint sẽ chấm EX tune.

## Đã hoàn tất

- [x] Tạo notebook, PLAN và CMD riêng trong [gemma](../gemma/PLAN.md) và [qwen](../qwen/PLAN.md). Notebook vẫn chưa thực thi; các run thật được gửi qua CMD/script.
- [x] Gom cấu hình vào `configs/`, app vào `modal_apps/`; bỏ cấu hình QLoRA/SSH lịch sử đã thống nhất loại.
- [x] Chốt model/revision, một recipe LoRA BF16 chung: rank 16, alpha 32, dropout 0,05, LR 1e-4, microbatch 1, accumulation 16, seed 42, context 16.384, không quantization.
- [x] Pin bộ thư viện theo từng kiến trúc; giữ Torch 2.9.1 cho cả hai. Ghi rõ khác biệt Transformers/Tokenizers/PEFT/Accelerate.
- [x] Rà soát loss NLL theo token đáp án, masking prompt/pad, teacher forcing, shuffle theo seed, lịch 511/1.022 và warmup 31.
- [x] Sửa publisher Windows LF/CRLF, bảo toàn byte các JSON đóng băng và build image từ archive nguồn đã commit.
- [x] Tạo đủ audit tokenizer Qwen/Gemma trên local; xác minh cùng dữ liệu và không truncation. Max train sau padding: Qwen 13.440, Gemma 14.592.
- [x] Xác minh manifest, prompt, SQLite; snapshot `867e5303a18397c9a3eb239a111e48f2d0e59eb4dfbe711ffcb6329167e5fda2` được CPU preflight kiểm chứng trước hai run.
- [x] Snapshot `ayaka-cursor4` có audit cả hai tokenizer. Snapshot đã có trên `huynghiem` có audit Qwen, được dùng lại cho Qwen; volume nằm riêng theo account.
- [x] Xác minh profile đúng workspace; định tuyến model xuyên suốt upload/deploy/train/result/inference/monitor, không thay active profile toàn máy.
- [x] Deploy và CPU preflight đạt cho cả hai run hiện tại. Gửi full train bằng `.spawn()` vào app đã deploy, lưu call ID; hai job tiếp tục khi laptop tắt.
- [x] Quan sát GPU thực tế của cả hai là NVIDIA A100-SXM4-80GB; ghi môi trường thực tế vào artifact.
- [x] Sửa lỗi lưu checkpoint Gemma tại step 50; kiểm chứng tokenizer Gemma thật trên CPU và regex LoRA decoder văn bản trước khi chạy lại từ đầu.
- [x] Xác minh checkpoint các run hiện tại lưu/backup thành công, có adapter, tokenizer, optimizer, scheduler, RNG, trainer state và manifest.
- [x] Log mỗi update, tune loss, LR, gradient norm, token/padding, thời gian, RAM/VRAM, sự kiện và TensorBoard. CSV/summary được xuất khi attempt đóng.
- [x] Viết monitor SFT dạng dòng mới, chỉ in khi dữ liệu thay đổi, cache file không đổi, xử lý log chưa tồn tại. Đã thử trực tiếp nhận các step mới.
- [x] Viết monitor GPU trực tiếp bằng `nvidia-smi` trên container đang train; không tạo thêm GPU, không dừng train. Đã thử cả hai account trên Windows.
- [x] Sau khi người dùng mở laptop, bật lại bộ điều phối local để lấy kết quả job cũ rồi tự chạy EX tune. Controller tiếp tục chỉ có `result/serve/select/stop`, không gửi lại train.
- [x] Giải thích tách train trên cloud với điều phối/chấm EX tune local; tắt máy không hủy SFT nhưng dừng điều phối local.

## Còn chờ

- [ ] Hai run hoàn tất đủ 1.022 update; chưa đánh dấu full train thành công chỉ vì đã gửi job.
- [ ] Xác minh checkpoint 1.022; giữ checkpoint 511/1.022 và metadata đầy đủ.
- [ ] Lấy `result`, lưu run ID/training result vào session; tải log của hai run hiện tại về local để làm báo cáo.
- [ ] Khi bắt đầu EX tune, kiểm tra ngân sách account còn lại và ghi chi phí quan sát. Ước tính chi phí trước đây không phải số dư Billing đã xác minh.
- [ ] Chuẩn bị adapter, secret và endpoint L40S BF16; xác minh base revision, adapter hash, context 16.384, request greedy và runtime image thực tế.
- [ ] Chấm đủ 551 ID cho mỗi checkpoint; giữ prediction, kết quả từng câu và metric EX.
- [ ] Lưu `selection.json`, checkpoint được chọn và số câu đúng/EX; dừng app inference sau khi chọn xong.
- [ ] Sao lưu kết quả EX tune/selection từ laptop; hiện phần này không tự backup vào volume train.
- [ ] Tổng hợp loss, EX và mức tăng trong báo cáo. NLL thấp nhất không thay thế tiêu chí chọn checkpoint bằng EX.
- [ ] Resume thật từ checkpoint hoặc chuyển account nếu phát sinh nhu cầu. Chưa thử resume GPU của hai run hiện tại; chưa chuyển run sang account khác.

## Các thao tác cố ý không chạy

- GPU smoke, thử adapter và EX trước full train: bỏ qua theo yêu cầu, không phải mục đang chặn tiến trình.
- Chấm dev: ngoài phạm vi hiện tại, chưa được thực thi.
- Gộp LoRA vào model đầy đủ: chưa xuất; inference dùng base đúng revision cộng adapter.

## Sự cố và lịch sử cần giữ

Gemma run đầu `20261201T215147549191Z-c4d0b879e8194f26a8869772f8ac741e`, call `fc-01M8SS7Z6A0MZH87ZDSKQTDSX9`, nguồn `aad5be4`, failed khi lưu checkpoint 50. Transformers 5 không xuất `special_tokens_map.json`; validator cũ còn chỉ nhận danh sách LoRA thay vì regex decoder Gemma. Chưa có checkpoint hợp lệ để resume. Log đã tải vào `outputs/training/notebook_sessions/gemma-4-e4b/<run_id>/`; bản sửa `0c6f045` được dùng cho run Gemma hiện tại.

Hai controller local đã được khôi phục sau lần tắt laptop, theo đúng call ID. Lần quan sát 15:08 cả hai ở stage `result`: đang chờ SFT hoàn tất, chưa có endpoint inference hay selection.

## Bằng chứng kiểm tra code

- Sau sửa checkpoint: 601 test đạt, 121 skip; kiểm tra CPU dùng tokenizer Gemma thật đạt.
- Khi tách workspace: suite 606 test đạt, 121 skip; sau bổ sung bảo vệ lấy result đúng account, 58 test routing/pipeline/job đạt. Không coi các test bị skip là đã kiểm chứng trên GPU.
- Monitor: 4 test liên quan log khởi tạo, dòng cập nhật, cache và retry đạt; thử trực tiếp với log đang chạy. Ruff đạt.
- GPU monitor: thử trực tiếp `nvidia-smi` cả Gemma/Qwen; kiểm tra đơn vị VRAM và từ chối tự chọn khi app có nhiều container. Ruff đạt.
- Commit triển khai/tài liệu theo lịch sử Git: `7985620` setup, `02eb0cd` đóng gói Windows, `aad5be4` logging, `0c6f045` checkpoint Gemma, `ef9f897` hai account, `271a0b4` log khởi tạo, `fba73b5` live monitor, `859b9ea` GPU monitor.

Thông tin truy cập bí mật giữ trong `.env` hoặc Modal Secret; không chép key/token vào checklist hoặc Git.
