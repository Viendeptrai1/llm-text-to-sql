# Checklist fine-tuning Text-to-SQL tiếng Việt

**Hướng duy nhất:** ViBIRD, câu hỏi/evidence tiếng Việt → gold SQL, model
**Qwen2.5-Coder-7B-Instruct**. Schema và mô tả cột nguồn giữ nguyên. Chỉ SFT trực
tiếp; không tạo trajectory phản hồi thực thi. Xem [kế hoạch](ke-hoach-fine-tuning.md).

## Trạng thái đã xác minh

- [x] Full QLoRA SFT tiếng Việt hoàn tất trên Modal `A100-SXM4-80GB`: 2 epoch, 1.022/1.022 optimizer step; run `20261124T080437815915Z-e465ccb5726243e3bbbea63fc0bf7d5f`, call `fc-01M8694WNYTPHW6S9VA6GYX7VZ`, source commit `ea560a2dc24d99a296cc36d0bb2c17e86266ba03`.
- [x] Qwen2.5-Coder-7B và checkpoint 511, 1022 đã sinh SQL/chấm đủ 551 mẫu tune; không dùng dev. EX lần lượt: base **315/551 (57,17%)**, step 511 **353/551 (64,07%)**, step 1022 **356/551 (64,61%)**. Step 1022 là checkpoint có EX tune cao nhất trong các checkpoint đã chấm.
- [x] Eval loss trên tune: **0,188135** trước train → **0,118156** tại step 511 → **0,128711** tại step 1022. Loss cuối cao hơn step 511, nhưng EX step 1022 cao hơn 3 mẫu; chọn checkpoint theo EX, không theo loss riêng.
- [x] Checkpoint, logs, metadata, predictions/results/metrics đã tải về `D:/vits-training-archive/20261124T080437815915Z-e465ccb5726243e3bbbea63fc0bf7d5f/`; gồm các checkpoint train và đánh giá base/511/1022.
- [x] Đã lưu `selection.json`, chọn checkpoint 1022 theo EX tune; không dùng dev để chọn.
- [x] Benchmark Kaggle dev hoàn tất ngày 25/11/2026: base 723/1.534, SFT 807/1.534; không thiếu dự đoán. Xem [kết quả SFT](../../docs/ket-qua.md).
- [x] Notebook [kết quả và logs](../../notebooks/results/11_ket_qua_fine_tuning.ipynb) đọc artifact đã tải, không gọi model hay chạy lại SQL.
- Các đoạn checklist phía dưới giữ lịch sử triển khai/thiết kế tại thời điểm ghi. Ô chưa đánh dấu trong lịch sử không phủ định trạng thái đã xác minh ở đầu trang.

SQL timeout được tắt (`sql_timeout_s: null`); `timeout_rate: null` là không áp dụng, không phải 0%. Adapter LoRA đã lưu; chưa merge thành model đầy đủ. Merge là tùy chọn, không phải điều kiện để đánh giá adapter.

## Đã chốt và chuẩn bị


- [x] Model `Qwen/Qwen2.5-Coder-7B-Instruct`, revision `c03e6d358207e414f1eca0bb1891e29f1db0e242`.
- [x] Chốt QLoRA NF4 4-bit trên một Modal A100 80 GB theo ưu tiên của người dùng; run thật xác nhận GPU `NVIDIA A100-SXM4-80GB`.
- [x] Gói Việt: **8.162 train**, **551 tune**, database-disjoint; dev giữ riêng.
- [x] Mọi record nhận schema và toàn bộ mô tả cột có sẵn của database; không chọn bằng gold SQL.
- [x] Dịch evidence gốc của 5 mẫu thiếu bản Việt; thiếu evidence dùng được thì ghi `Không có thông tin.`.
- [x] Có manifest/index, metadata, token audit và danh sách ID fit bị loại; 106 mẫu QA ngoài fit đã được giữ riêng, không thêm vào train.
- [x] Đã tải bản sao gói về máy cá nhân và đối chiếu SHA-256 từng file với cloud ở lần sao lưu.
- [x] Audit đúng gói Việt: train dài nhất 13.435 token, tune dài nhất 3.388; không mẫu nào vượt 16.384.
- [x] Lập kế hoạch hyperparameter, logging/checkpoint, metrics, chart và failure modes.

Trạng thái dữ liệu được xác minh ngày 23/11/2026; kết quả run thực tế được ghi
ở đầu checklist. Trước run mới phải kiểm tra lại preflight nếu mã, dữ liệu,
template hoặc môi trường thay đổi.

## Đường dẫn gói đang dùng

Máy cá nhân:

```text
D:\llm-text-to-sql\data\processed\vibird_sft_vi\
```

Cloud:

```text
/data/huynq/data/vibird-prep.TW5eQvNT/data/processed/vibird_sft_vi/
```

- [train.jsonl](../../data/processed/vibird_sft_vi/train.jsonl): dữ liệu huấn luyện.
- [tune.jsonl](../../data/processed/vibird_sft_vi/tune.jsonl): validation/chọn checkpoint, không cập nhật trọng số.
- [train_index.jsonl](../../data/processed/vibird_sft_vi/train_index.jsonl): ID/database/provenance cùng thứ tự record.
- [manifest.json](../../data/processed/vibird_sft_vi/manifest.json): hash nguồn/code/SQLite/đầu ra và counts authoritative.
- [token_audit_qwen.json](../../data/processed/vibird_sft_vi/token_audit_qwen.json): tokenizer và độ dài theo đúng manifest.
- [README của gói](../../data/processed/vibird_sft_vi/README.md): hướng dẫn sử dụng.

Mỗi dòng train là một hội thoại `system,user,assistant`; dòng cùng vị trí trong
index cho biết ID và database. `data/` không được Git theo dõi; bản sao gói không
kèm toàn bộ SQLite/nguồn để tái tạo hoặc chấm EX. Giữ thêm bản sao ngoài runtime
train và ngoài máy cá nhân nếu cần chống mất ổ đĩa.

## Thư mục cloud sau dọn

- [x] Chuyển 73 mục cũ (log, script thử nghiệm, thư mục job và hai backup gói Việt) ra ngoài thư mục dự án; không xóa các bản backup.
- [x] Xóa cache cài đặt/kiểm thử `.uv-cache`, `.pytest_cache`, `.ruff_cache`; giữ source, notebook, outputs, SQLite, dữ liệu nguồn và gói Việt đang dùng.
- [x] Giữ `.venv`, `.token-venv`, interpreter `.uv-python`, tokenizer cache `.hf-token-cache` và công cụ trong `bin/`; không tắt Jupyter kernel đang mở.
- [x] Bổ sung `notebooks/sft/configs/model_registry.yaml` và `.gitignore` còn thiếu từ bản máy cá nhân; đồng bộ hai file regression test với mặc định tiếng Việt đã sửa, lưu bản trước đồng bộ trong kho lưu.
- [x] Sau dọn: **207 tests pass**, hash đầu ra/nguồn/code của gói khớp manifest; kiểm tra lại prompt Việt trên record thật.
- [x] Tại thời điểm dọn ngày 23/11, tokenizer offline xác nhận mẫu dài nhất `bird-train-07078` có **13.345 token prompt / 13.435 token toàn record**, đúng prefix và có EOS; mask trainer được audit sau đó ở preflight/full run.

Kho lưu ngoài dự án:

```text
/data/huynq/data/vibird-prep-archive/cleanup-20261123T121706995530Z/
```

Kho này giữ `cleanup_manifest.json`, các mục đã chuyển và log kiểm tra.
`data/processed/vibird_sft_en/` chỉ giữ làm nguồn QA/provenance, không dùng làm
nhánh train tiếng Anh. Ghi chú `.venv` chưa có dependency train/chưa chạy GPU
là trạng thái tại ngày 23/11 trước khi thiết lập Modal; hiện đã có run full
hoàn tất được ghi ở đầu checklist. Không đồng nghĩa GPU hay storage cloud còn chạy.

## Kiểm tra hạ tầng đã hoàn tất

- [x] Xác minh sâu gói trên CPU cloud; ID, hội thoại và SQL đáp án giữ nguyên, bản máy cá nhân khớp cloud.
- [x] Kiểm tra đủ 8.162/551 ID, không giao database; đối chiếu prompt Việt train/inference, target và evidence provenance bằng validator và smoke trên record thật.
- [x] Có công cụ đồng bộ một chiều theo commit (`scripts/sync_code.py`), pin khóa SSH, manifest và chuyển release nguyên tử.
- [x] Smoke đồng bộ qua SSH bằng repo độc lập: phiên cũ giữ nguyên code; từ chối local dirty, sửa tay trên SSH và sai fingerprint; dữ liệu/outputs dùng chung không đổi.
- [x] Hỗ trợ `--timeout none` và kế thừa policy khi re-score; smoke CLI trên SQLite tạm xác nhận không deadline, lỗi SQL vẫn báo đúng và resume không trộn policy.
- [x] Tái tạo provenance bằng công cụ hiện có sau thay đổi executor; cả 14 file local/cloud khớp, chỉ 3 file metadata đổi, payload train/tune/ID/SQL/token lengths giữ nguyên.

### Metadata/preflight CPU đã triển khai

Lệnh `vits-prepare-run` và recipe
recipe QLoRA của lần chạy trước (đã gỡ cấu hình khỏi repository)
đã có. Smoke inspection ngày 23/11/2026 đã audit **8.162 train / 551 tune**:
62/7 database, 20 target decode, 0 lỗi prefix/EOS/mask rỗng/context/truncate.
Mẫu dài nhất 13.435 token, sau padding batch 1 là **13.440**; supervised
tokens sau causal shift: **466.795 train / 32.579 tune**.

Artifact xem tay:
[`run.json`](../../outputs/training/vibird-vi/qwen2.5-coder-7b/20261123T163111278582Z-2a52b6ef95554c469f5c2dad8a3209fd/run.json),
[`mask_examples.json`](../../outputs/training/vibird-vi/qwen2.5-coder-7b/20261123T163111278582Z-2a52b6ef95554c469f5c2dad8a3209fd/mask_examples.json).
Đây là inspection lịch sử của code lúc chưa release. Sau đó data/SQLite được deep
audit và xác minh lại bằng CPU preflight cùng GPU smoke/full run bên dưới.

**Lệch QA local trước đây đã xử lý ngày 24/11/2026:** lấy đầy đủ 14 file QA v4
từ SSH có host-key pin, kiểm tra report/output SHA-256 rồi thay cả thư mục.
Bản cũ giữ nguyên tại `data/archives/vibird_sft_en-before-v4-20261124T023436Z/`.
Không sửa manifest hoặc train/tune Việt. Data plan hiện `READY`, đủ 88 file,
32.526.510.122 byte, không còn lỗi provenance. Đây vẫn là SFT tiếng Việt.

Regression toàn bộ: **356 passed, 62 skipped**; sau sửa importer console CLI,
nhóm metadata/audit chạy lại **93 passed, 3 skipped** và CLI thật đã hoàn tất.
Lượt metadata trên chưa load base/adapter; không phải nghiệm thu GPU. Phần này
đã được nghiệm thu riêng bằng GPU smoke và full QLoRA bên dưới.

### Trainer đã triển khai và smoke CPU

- [x] Có `vits-train train|evaluate`, nhóm dependency `train` và lock; PyTorch + PEFT trực tiếp để chuẩn hóa NLL trên toàn accumulation window, không cài TRL/Datasets không dùng.
- [x] Chạy model Qwen2 nhỏ khởi tạo cục bộ + LoRA thật trên CPU: 66 update, 260 lượt mẫu qua hai epoch; loss tune từ 2,585287 xuống 1,969079 và 14 tensor LoRA thay đổi.
- [x] Ngắt ở update 7, thoát process, nạp adapter/optimizer/scheduler/RNG/data cursor trong process mới rồi chạy tới 66; tham số và state khớp bit với run liên tục trên fixture CPU này.
- [x] Sinh SQL và chấm đúng 2/2 truy vấn trên SQLite fixture, không deadline; regression còn xóa run fixture rồi khôi phục từ external backup, gồm metadata/logs/state.
- [x] Test riêng trainer/artifacts/evaluation: **54 passed**. Full suite trong env train CPU: **342 passed, 82 skipped** (Linux/symlink và dependency EDA chưa cài); lint các file thay đổi đạt.
- [x] Kiểm tra selection-only trên gói Việt thật: 160 mẫu, phủ 62 DB, có `bird-train-07078` 13.435 token; schedule dự kiến 20 update, warmup 2. Không train những mẫu này.

Xem [summary CPU](../../outputs/training/diagnostics/cpu-engine-20261123/summary.json)
và [step logs](../../outputs/training/diagnostics/cpu-engine-20261123/steps.jsonl).
fixture tạm. Đây **không phải kết quả Qwen 7B/ViBIRD** và không chứng minh NF4/
bf16 hoặc mẫu 13k vừa VRAM. Sau đó release sạch đã được deploy và full Qwen 7B
được train trên A100; dev vẫn chưa chạy.

### Modal — setup ngày 24/11/2026

- [x] CLI xác minh đúng profile/workspace `huynghiem`, environment `main`; không đổi active profile toàn máy hoặc chép token vào image.
- [x] Đã tạo 4 Volume v2: `vits-sft-data`, `vits-sft-runs`, `vits-sft-backups`, `vits-sft-hf-cache`.
- [x] Có app definition `notebooks/sft/modal_apps/train_sft.py`, cấu hình `notebooks/sft/configs/modal_training_runtime.json`, dispatcher `scripts/modal_train_job.py` và uploader `scripts/modal_train_data.py`; tại bước kiểm tra này mới import SDK, chưa deploy/spawn.
- [x] Tách CPU preflight và batch GPU A100 80 GB; gọi deployed function qua `spawn`, max 1 container/function, single-use, retries 0. Backup/output volume commit phải thành công trước retention.
- [x] Deploy app `vits-sft-vi` từ release riêng; image build thành công. CPU preflight và GPU smoke/full được thực hiện ở các mục cập nhật sau.
- [x] Preflight container đầu tiên phát hiện mount Volume v2 là symlink; đã sửa canonicalization chỉ tại mount anchor cố định, vẫn chặn symlink/hardlink descendants và giữ SSH strict mặc định. Receipt v2 dùng đường dẫn tương đối, không fallback v1.
- [x] Sau đổi GPU sang `A100-80GB`: Ruff đạt, **26 test dispatcher đạt**, `plan` và import app thật nhận cấu hình A100 80 GB. Guard từ chối L4/A100 40 GB/fallback list; lúc đó chưa có compute, sau đó đã deploy và xác minh A100 thật ở smoke/full run.
- [x] Tạo data root riêng `D:/vits-envs/vits-sft-v4-3o3gjyak`, lấy ba file QA v4 từ SSH và đối chiếu SHA-256 với manifest; plan local `READY`, 88 file, 32.526.510.122 byte. Các file còn lại dùng hard link tới data local: không sửa hoặc xóa nội dung nguồn trong khi upload/preflight.
- [x] Release ban đầu `D:/vits-envs/vits-sft-release`, commit `48f459cc60eede445a7e6aa9541a8cd62520de85`, đã qua 133 passed/19 skipped; hiện đã nâng lên bản sửa v2 bên dưới. Trên Windows dùng `GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0=core.autocrlf`, `GIT_CONFIG_VALUE_0=false` để archive giữ đúng byte provenance.
- [x] Chuẩn bị data root đúng nguồn v4 và source commit riêng; giữ QA cũ riêng, không đổi train/tune.
- [x] Data root chính `D:/llm-text-to-sql/data` đã đồng bộ đủ QA v4; CPU audit `20261124T023804717721Z-3da2ac05378846bab8aba5cd6fd716d6` xác nhận 8.162/551, 69 SQLite, 0 lỗi mask/EOS/context/truncate, decode 20 mẫu. Đây là inspection, được nối tiếp bởi preflight/GPU run ở dưới.
- [x] Strict CPU audit release sạch `20261124T024738488892Z-d580f3c6cc9446fbaa6c244444fa21e7` xác minh SQLite/source/token masks. Snapshot upload đủ 88 file; yêu cầu remote preflight ở thời điểm upload đã được hoàn tất sau đó, xem call `fc-01M868WY4NGJH142B3D6Y9EWJ9`.
- [x] Các lượt đầu deploy/preflight/smoke còn pending tại thời điểm ghi; sau đó app đã deploy, preflight, smoke và full A100 đều hoàn tất như ghi ở trên.
- [x] Upload tiếp tục từ PC theo lựa chọn của người dùng, worker persistent hoàn tất exit 0; credentials Modal không chuyển sang SSH. Các lượt trước bị deadline/ngắt không tạo READY. Đã dọn launcher upload tạm, giữ receipt JSON.
- [x] Deploy app `vits-sft-vi` từ release riêng; image build thành công. Tại thời điểm ghi chưa có preflight/smoke; các bước đó đã hoàn tất sau này, xem call/run IDs phía trên.
- [x] Preflight container đầu tiên phát hiện mount Volume v2 là symlink; đã sửa canonicalization chỉ tại mount anchor cố định, vẫn chặn symlink/hardlink descendants và giữ SSH strict mặc định. Receipt v2 dùng đường dẫn tương đối, không fallback v1.
- [x] Ruff đạt; regression bản sửa 60 passed/117 skipped trên Windows, **177 passed trên Linux CPU** (không GPU), log `outputs/training/diagnostics/modal_linux_checks.json`. Commit mới `d49e0c9093a2bc5a5ed1560945b6af2d143bb09c`, nhánh `sft-modal-a100-runtime-v2`, đã redeploy app từ release riêng. Không stage/commit các thay đổi ở project chính.
- [x] CPU Modal preflight hoàn tất: call `fc-01M861JXDGSQW3H2CKPGYKJAMD`, receipt v2 completed, commit/source/lock/snapshot bind đúng; 8.162/551, SQLite/source/token masks verified, 0 lỗi mask/EOS/context/truncate. Đã tải `run.json` về `outputs/training/diagnostics/modal_cpu_audit_run.json`; receipt ở `modal_preflight_result.json`.
- [x] Smoke hoàn tất trên **NVIDIA A100-SXM4-80GB**, run `20261124T055721440614Z-0f066ff4c5824000a7f7ab9f1253cb04`: 160 mẫu, 2 lượt, 20 update, có mẫu 13.440 token sau pad, 0 OOM/NaN/skip. Peak allocated 20,83 GiB/reserved 30,04 GiB; tune loss 0,188135 → 0,119703. Không chạy lặp smoke này.
- [x] Đã restore backup checkpoint 10 vào bản sao riêng, process mới resume 11–20 không reset LR/data cursor; 392 tensor LoRA thay đổi. Process mới khác reload checkpoint 20 và sinh/thực thi đúng SQL cho `bird-train-01246`. Đây là probe 1 câu, không phải EX toàn tune/dev. Xem `outputs/training/diagnostics/modal_smoke_summary.json` và `modal_recovery_result.json`.

Lệnh và mapping volume ở [README](../../README.md).
Qwen public + upload qua profile local nên không cần secret HF/SSH cho job.
Volume có phí storage khi giữ data/weights/backup sau khi GPU đã dừng.
Giới hạn function Modal 24 giờ không thay `sql_timeout_s: null`; nếu platform
ngắt phải resume checkpoint hoàn chỉnh, không auto retry tính phí.

## Việc tiếp theo — thực hiện theo thứ tự

**Trạng thái hiện tại:** full run `fc-01M8694WNYTPHW6S9VA6GYX7VZ` đã
`completed`; run `20261124T080437815915Z-e465ccb5726243e3bbbea63fc0bf7d5f`,
attempt `20261124T080437815859Z-f24b9db247e74705b63946e9e25a44ad`.
Đã hoàn thành 1.022/1.022 optimizer step (2 epoch), Qwen2.5-Coder-7B và đánh giá
checkpoint 511/1022 đủ 551 tune; logs, metrics, predictions/results và checkpoint
đã tải về thư mục archive ghi ở đầu checklist. Không gửi lại lệnh `full`.

### Bước 1 — Viết trainer và cấu hình QLoRA ở local

- [x] Có trainer/entrypoint SFT trực tiếp, loader base đúng revision, k-bit/LoRA, train/eval/save/reload/resume; CPU và Qwen 7B NF4/bf16 trên A100 đã qua smoke/recovery và full training, không thêm feedback trajectory.
- [x] Recipe baseline đã chạy: NF4/double quant/bf16, LoRA 16/32/0,05, LR `1e-4`, batch 1 × accumulation 16, context 16.384, checkpointing, không packing. Full thực tế 8.162 mẫu, 2 epoch, 1.022 update, warmup 31.
- [x] Nhóm `train`/lock và image Linux đã dùng thật: torch 2.9.1+cu128, Transformers 4.57.6/tokenizers 0.22.2, PEFT 0.17.1, Accelerate 1.11.0, bitsandbytes 0.48.2, TensorBoard 2.20.0. Không dùng TRL/Datasets.
- [x] Có `sft_audit.encode_messages`/`pad_batch` cho prefix mask, EOS và right padding; regression kiểm tra ranh giới context, EOS=PAD, mask rỗng, accumulation/remainder dự kiến và metadata resume/config/checkpoint mismatch.
- [x] Engine dùng encoder/padding đã audit, token-normalized loss/finite guards, JSONL/TensorBoard và checkpoint/verified backup thật. CPU đã reload/resume qua process mới, không chỉ kiểm tra inventory.

### Bước 2 — Preflight dữ liệu và token/mask trên CPU

- [x] Audit inspection đủ 8.162 train/551 tune, roles/IDs/DB-disjoint, hash gói/nguồn/index và cached prompt digest; không thêm mẫu ngoài fit hoặc đổi split/SQL. Đã chạy lại trên data root chính đồng bộ đủ QA v4, không còn dùng mirror nguồn tạm.
- [x] Tokenize/pad toàn bộ gói bằng Transformers 4.57.6/tokenizers 0.22.2: chỉ SQL/fence/EOS được tính loss; system/user/header/padding có label `-100`; 0 masked-all/EOS sai/truncate/context exceeded.
- [x] Decode 20 target, có `bird-train-07078`; 13.435 token đầy đủ, 13.440 sau pad, không bị cắt ở context 16.384.
- [x] Lưu recipe/schedule đã resolve, input/output paths, seed và counters dự kiến: 511 update/epoch, 1.022 tổng, warmup 31, update dư 2 mẫu. CPU tests kiểm tra metadata resume; không phải optimizer state đã reload.
- [x] Chạy lại audit toàn gói bằng env trainer với QA v4 đúng hash và verify 69 SQLite; 0 lỗi mask/EOS/context/truncate. Runtime NF4/bf16, CPU remote receipt, GPU smoke và full A100 đều đã nghiệm thu; xem kết quả run thực tế đầu checklist.

### Bước 3 — Chốt commit, publish code và chuẩn bị máy chạy

Máy SSH hiện là nguồn chuẩn bị dữ liệu, không phải máy GPU cho lượt này.
Modal nhận source archive từ cùng commit sạch và cài release bất biến bằng
publisher hiện có; không train từ legacy root hoặc editable source cũ.

- [x] Chốt code/config trên release riêng sạch và nhánh `sft-modal-a100-runtime-v2`; không stage/commit thay đổi ở project chính hoặc dataset/checkpoint/secret.
- [x] Source archive đúng commit đã backup vào `vits-sft-backups/source-releases/d49e0c9093a2bc5a5ed1560945b6af2d143bb09c/` cùng manifest; readback SHA-256 khớp CPU receipt. Nhánh release nằm chung Git database với project chính. Chưa push Git remote; không tự publish thay đổi ngoài phạm vi.
- [x] Deploy app từ commit sạch `d49e0c9093a2bc5a5ed1560945b6af2d143bb09c`, dependencies frozen; source/image binding đã qua CPU receipt thật, không dùng server `serve_vllm.py`.
- [x] Source train-first commit `ea560a2dc24d99a296cc36d0bb2c17e86266ba03` đã deploy; CPU preflight `fc-01M868WY4NGJH142B3D6Y9EWJ9` completed. Full call `fc-01M8694WNYTPHW6S9VA6GYX7VZ` completed trên A100; 1.022 step/2 epoch, Qwen2.5-Coder-7B và SFT checkpoint 511/1022 đã chấm đủ tune.
- [x] Data root chính đã đủ nguồn QA đúng SHA-256 của gói Việt; lưu nguyên QA cũ ở archive, đồng bộ toàn bộ QA v4 thay vì trộn ba file vào QA v3. Không đổi hash hoặc dataset để vượt guard.
- [x] GPU thật A100-SXM4-80GB, driver 620.70.06, CUDA 12.8, bf16 supported sau load; đã forward/backward mẫu dài nhất và resume thật. Không lấy RTX 4060 local làm bằng chứng.
- [x] Image train riêng với stack frozen đã build, qua CPU preflight và GPU NF4/bf16 smoke/recovery; outputs/cache/backup trên Volume riêng, credentials không đưa vào code/image.
- [x] Uploader đã gửi đúng 14 file gói + 5 nguồn + 69 SQLite; CPU remote đã kiểm lại bytes snapshot, không chỉ dựa vào READY upload.

### Bước 4 — Smoke GPU 160 mẫu và phục hồi checkpoint

Smoke/recovery đã hoàn tất trên gói hiện tại, gồm mẫu dài nhất. Đây là bước
đã xong, không cần chạy lại hoặc dùng adapter smoke để tiếp tục full run.

- [x] Đã lưu ID từng update; 160 mẫu phủ selection đã chốt, seed 42. `bird-train-07078` xuất hiện step 6/17, max padded length 13.440, không bỏ mẫu dài hoặc cắt descriptions/SQL.
- [x] Hoàn tất 2 lượt/20 update, warmup 2, checkpoint 10/20; base frozen, 40.370.176 tham số LoRA trainable. Restore từ backup và chạy tiếp làm thay đổi 392 tensor LoRA.
- [x] Loss/norm hữu hạn, 0 OOM/NaN/skip; tune cố định 551 câu có loss 0,188135 → 0,120231 → 0,119703. Raw step/eval/event logs, token counters, memory và overhead đã tải về `outputs/training/diagnostics/modal_smoke_attempt/`.
- [x] Save/backup/checksum đã đạt; bản sao từ backup resume 10 → 20 trong process mới, LR và batch IDs khớp run gốc. Process khác reload lại và sinh/thực thi SQL cho một câu tune cố định, timeout SQL null; original checkpoint/run không bị ghi đè.

Smoke và recovery đã đạt cho gói hiện tại, gồm mẫu dài nhất. Kết quả này
nghiệm thu pipeline/VRAM, **không chứng minh EX toàn tune/dev tăng**.

### Bước 5 — Full training

- [x] Khởi tạo adapter mới từ cùng base, không tiếp tục adapter smoke. Chạy đủ 2 epoch trên 8.162 mẫu: 511 optimizer update/epoch, 1.022 tổng, warmup 31; update cuối mỗi epoch có 2 mẫu.
- [x] Ghi raw JSONL mỗi update, TensorBoard, tune loss trước train/mỗi 100 update/cuối epoch; lưu checkpoint định kỳ và pin checkpoint 511/1022.
- [x] Run hoàn tất trên A100-80GB, source/data/model revision đã bind; step logs, eval-loss, events, metadata và mask audit đã lưu/tải. Adapter checkpoints và training state có trong archive local.
- [x] QLoRA 4-bit NF4, double quantization, bf16; LoRA r=16, alpha=32, dropout=0,05; LR `1e-4`, batch 1 × accumulation 16, context 16.384, gradient checkpointing, packing tắt.
- [x] SQL timeout không giới hạn (`sql_timeout_s: null`); không dùng dev trong train/chọn checkpoint.

### Bước 6 — Qwen2.5-Coder-7B và chấm checkpoint trên tune

- [x] Base model cùng prompt/config và các checkpoint SFT 511/1022 đã sinh SQL, chạy SQLite và lưu đủ **551/551 expected IDs**; missing = 0. Predictions/results/metrics ở archive local ghi đầu checklist.
- [x] EX: base **315/551 (57,17%)**; step 511 **353/551 (64,07%)**; step 1022 **356/551 (64,61%)**. Checkpoint 1022 hiện cao nhất trong các checkpoint được chấm; executable lần lượt 511/551, 531/551, 535/551. SQL errors: 40, 20, 16; timeout N/A/null.
- [x] Metrics lưu breakdown theo database, SQL class và prompt length; tune difficulty là N/A.
- [x] Paired transitions trên đủ 551 ID: step 511: base sai→SFT đúng **64**, base đúng→SFT sai **26**, cả hai đúng **289**, cả hai sai **172**; step 1022: **67**, **26**, **289**, **169**. Tính trực tiếp từ `results.jsonl` theo ID; `metrics.json` chưa chứa trường paired.
- [x] Chọn step 1022 theo EX tune cao nhất: 356/551; step 511 thấp hơn (353/551).
- [ ] Ghi `selection.json` với checkpoint step 1022, paired results và lý do chọn; file này chưa có trong artifacts.

Không chạy lại lệnh `full` bên dưới: đây là lệnh lịch sử của run đã hoàn tất.
Không chạy Modal/GPU thêm nếu chưa có quyết định cho tác vụ tiếp theo.

```bat
set "PY=D:\vits-envs\train-cpu\Scripts\python.exe"
set "SFT=D:\vits-envs\vits-sft-release\scripts\modal_train_job.py"
set "GIT_CONFIG_COUNT=1"
set "GIT_CONFIG_KEY_0=core.autocrlf"
set "GIT_CONFIG_VALUE_0=false"
set "SNAPSHOT=867e5303a18397c9a3eb239a111e48f2d0e59eb4dfbe711ffcb6329167e5fda2"
"%PY%" "%SFT%" full --snapshot "%SNAPSHOT%"
```

Call/run IDs ở đầu checklist; source release của run là commit
`ea560a2dc24d99a296cc36d0bb2c17e86266ba03`, không dùng checkout có thay đổi.

### Bước 7 — Chốt checkpoint và báo cáo cuối

- [x] Đã lưu quyết định trong `selection.json` ở archive run: chọn checkpoint 1022 theo EX tune cao nhất (356/551), không dùng dev.
- [ ] Chỉ khi có bằng chứng cần chỉnh: tối đa một vòng với một biến chính, run ID/adapter mới từ cùng base; so paired results trên tune, không dùng dev.
- [ ] Freeze checkpoint/config/data/prompt/generation; xác minh reload từ bản backup. Sau đó bổ sung pipeline hỗ trợ dev và snapshot đủ dev databases; Qwen2.5-Coder-7B và SFT đã chọn chạy dev Việt đúng một lần mỗi cấu hình, không chỉnh ngược sau khi xem dev.
- [ ] Tổng hợp chất lượng, chi phí/tài nguyên thực đo và hạn chế; tạo chart từ raw logs/results theo figures4papers. Nếu SFT không cải thiện thì báo kết quả thật, không đổi ngôn ngữ hoặc mẫu số để tìm điểm đẹp.

**Kết nối Kaggle và khả năng chạy dev:**
- [x] Đã đăng ký server Kaggle vào cấu hình Codex global bằng endpoint chính thức; Kaggle CLI cũng xác thực được và đọc được danh sách file của `phanvin/vits-bird`. Không chép token vào file cấu hình.
- [x] OAuth Codex bị Kaggle từ chối với HTTP 400 `ClientId too small: codex`. Đã đổi cấu hình global sang bearer-token env var `KAGGLE_MCP_TOKEN`; không lưu token trong TOML.
- [x] Đã tạo Kaggle API token riêng cho MCP, lưu vào biến môi trường người dùng Windows `KAGGLE_MCP_TOKEN` (không ghi token vào chat/TOML). Codex global config đã bật bearer-token; kiểm tra MCP `initialize` và `tools/list` đều HTTP 200, nhận 76 tools.
- [ ] Chuẩn bị luồng đánh giá adapter trên dev: checkpoint đã chọn và archive local có sẵn, nhưng cần đường đánh giá riêng dùng checkpoint đã freeze, prompt/schema descriptions giống tune, Qwen2.5-Coder-7B, toàn bộ ID dev và SQL không timeout. `vits-run --split dev` hiện chỉ chạy qua model endpoint; chưa xác minh endpoint nạp adapter SFT.
- [ ] Chưa tạo Kaggle GPU session hoặc chạy benchmark dev. Kaggle quota API báo 108.000 giây GPU tổng, 0 giây đã dùng/đặt trước, refresh 2026-11-28; quota không xác nhận số T4 chạy đồng thời. Chỉ gửi job sau khi luồng adapter và lưu artifact bền vững đã được xác minh.


Khi đánh giá phải chỉ rõ:
`--lang vi --column-descriptions data/processed/vibird_sft_vi/metadata.jsonl --timeout none`.
Không lấy các artifact QA nguồn làm một nhánh huấn luyện khác. Định nghĩa
metrics, schema log, checkpoint và nguồn tham khảo giữ ở mục dưới.

## Logs, metrics và biểu đồ của run

Các ô được tick phản ánh bằng chứng thực tế của smoke/full run và evaluation.
Metadata inspection trước train không thay thế logs. Phạm vi là SFT tiếng Việt;
xem mục 4–6 của [kế hoạch](ke-hoach-fine-tuning.md).

### 1. Trước khi train: lưu đủ để tái lập run

- [x] Có run/attempt/UTC và source/data digests thật cho GPU smoke, recovery và full; metadata của full bind source sạch, model/tokenizer revision và snapshot.
- [x] Lưu model/tokenizer ID và revision; template/prompt hash, EOS/pad, `lang=vi`, toàn bộ mô tả cột và quantization/dtype/backend khai báo. Không gọi cấu hình khai báo là quan sát model thực.
- [x] SHA-256 gói/nguồn/index/split/SQLite đã kiểm tra bytes cả local và CPU Modal; không chỉ dựa vào hash khai báo. Data counts/token audit được bind với source/template.
- [x] Lưu hyperparameter đã resolve, seeds, batch/accumulation/world size, lịch LR/eval/save và update dự kiến; không coi số dự kiến là Trainer đã chạy.
- [x] QLoRA 7B thật: 40.370.176 trainable / 7.655.986.688 tổng tham số gồm adapter, ratio 0,5273%, paired targets đúng, base frozen. Metadata inspection cũ vẫn null vì không load model, không lấy số tiny model thay thế.
- [x] Đã lưu package/lock/CPU/RAM/disk/GPU/driver; collector trước load được phân biệt với event `loaded_environment` sau load. Không dump `.env` hoặc credentials.
- [x] Post-load CUDA initialized=true, bf16 supported=true, torch 2.9.1+cu128 trên A100-SXM4-80GB; có step memory và execution logs thật.
- [x] Lưu 20 ID/decoded target và kiểm tra toàn bộ gói: count sau causal shift, EOS, mask/context/truncate; target chỉ SQL/fence/EOS, không gồm system/user/header/padding hoặc newline sau EOS.

### 2. Trong train: log theo optimizer update, không nhầm với microbatch

Baseline accumulation 16: một update thường gồm 16 microbatch; batch dư phải
ghi số mẫu thật. Giữ log raw để phân tích, không chỉ ảnh dashboard.

| Nhóm | Trường cần lưu | Tần suất | Dùng để phát hiện |
|---|---|---|---|
| Tiến độ | `global_step`, `optimizer_updates_completed`, epoch, microsteps, samples, batch IDs | Mỗi update | Skip mẫu, batch dư sai, resume/đếm step sai |
| Loss | `train_loss`, tổng NLL `loss_sum`, `supervised_tokens` | Mỗi update | Không học, mask rỗng, loss bị chuẩn hóa sai |
| Learning rate | LR thực dùng và LR sau scheduler; theo param group nếu khác nhau | Mỗi update | Warmup/reset khi resume, lịch LR sai |
| Gradient | `grad_norm_pre_clip`, ngưỡng clip, `clipped`, finite/skip status | Mỗi update | Update bất ổn; norm trên ngưỡng clip không tự là lỗi |
| Token/length | Non-pad input, supervised targets, padding count/ratio, max length, counter tích lũy | Mỗi update | Prompt dài gây chậm/OOM, denominator sai, truncate ngầm |
| Tốc độ | `step_time_s`, input tokens/s, supervised tokens/s | Mỗi update | Stall hoặc throughput giảm; tách eval/save/backup |
| VRAM | Allocated/reserved và peak của PyTorch theo phase/update | Mỗi update | Gần trần, peak theo mẫu dài; không gọi reserved là tensor đang dùng |
| Tài nguyên host/device | Process RSS, RAM khả dụng, disk free; GPU utilization/device memory nếu có | Mỗi 10 update và khi đổi phase | Thiếu RAM/ổ đĩa, GPU chờ dữ liệu hoặc process khác chiếm VRAM |
| Sự cố | OOM, NaN/Inf, skipped update, exception đã lọc secrets, batch IDs, last completed step | Ngay khi gặp, kể cả chưa kết thúc update | Biết lỗi ở mẫu/phase nào; không im lặng bỏ qua |

- [x] Code ghi JSONL mỗi update, TensorBoard step đầu/mỗi 10; full GPU logs thật có run/attempt/UTC, LR/norm/clip/tokens/padding/time/status và VRAM. Raw logs đã tải về archive local.
- [x] `train_loss = loss_sum / supervised_tokens` trên cả accumulation window; test so gradient với full batch và remainder. Engine chỉ chiếu logits tại vị trí target, shift một lần.
- [x] Finite guard trước optimizer; lỗi dừng, không skip mẫu. JSON đổi số không hữu hạn thành null kèm cờ; events có loại lỗi/batch IDs/global_step. Không lọc loss để làm đẹp.
- [ ] Với GPU timing, ghi phương pháp đồng bộ/CUDA events và overhead; reset peak rõ ranh giới, không để eval lồng nhau làm mất peak train. Chỉ số không đo được là `null` có lý do, không giả là 0.
- [x] Có UTC/phase/duration cho preflight/load/tune/checkpoint/backup, event resume sau restore; per-ID generation/SQLite elapsed tách riêng. Counter overhead và timing scope ghi ở kế hoạch, NVML chỉ snapshot.
- [x] Không thu token accuracy/entropy vì loop không cung cấp sẵn; không thêm forward/logits chỉ để lấy chỉ số phụ. NLL và EX không bị thay bằng accuracy teacher-forcing.
- [x] Không log perplexity/reward/PPO/DPO riêng; có thể suy perplexity từ NLL đúng scope khi báo cáo.

### 3. Đánh giá: loss và SQL trả lời hai câu hỏi khác nhau

- [x] **Tune loss:** trước train, mỗi 100 update và cuối epoch; đủ 551 tune, cùng mask; lưu NLL/count/loss/step/checkpoint/thời gian.
- [x] **Sinh SQL/chấm SQLite:** Qwen2.5-Coder-7B sau full training và checkpoint SFT 511/1022; cả ba đủ 551 IDs, SQL timeout null; per-ID predictions/results/metrics đã lưu.
- [x] Generation/scoring dùng `sql_timeout_s: null`; không giới hạn thời gian truy vấn SQL. `timeout_rate: null` là N/A, không phải 0%.
- [x] Per-ID `predictions.jsonl` lưu `id`, `db_id`, SQL/text sinh ra, finish reason, truncation, input/output tokens và generation latency; `results.jsonl` lưu correct/executable, lỗi và thời gian chạy SQLite. Breakdown DB/SQL class/prompt length có trong metrics.
- [x] Tổng hợp EX, executable, SQL error, missing/empty, truncation với numerator/denominator; breakdown theo database/SQL class/prompt length. Tune difficulty là N/A.
- [x] Paired transitions đã tính trên 551 ID; chi tiết số sửa đúng/sửa hỏng và số giao nhau ở Bước 6. `metrics.json` gốc vẫn `paired: null`.
- [x] Quy tắc chọn theo EX tune áp dụng: step 1022 cao nhất (356/551). Chưa lưu `selection.json`; không dùng exact string match/train loss/dev để chọn.
- [x] Các lượt chấm tune đã completed; không có lượt nào bị dừng thủ công hoặc đánh dấu completed giả.

### 4. File, checkpoint và sao lưu bắt buộc

Mỗi run dùng `outputs/training/vibird-vi/qwen2.5-coder-7b/<run_id>/`, nằm ngoài
source release qua `outputs/` dùng chung trên SSH.

| Artifact | Nội dung |
|---|---|
| `run.json`, `mask_examples.json` | Code/data/config binding bất biến và audit; trạng thái/kết thúc thực nằm trong attempt events, không sửa status của immutable run |
| `steps.jsonl` | Các update raw, loss numerator/denominator, LR/norm/tokens/time/VRAM |
| `events.jsonl` | Phase/resource snapshots, lỗi, save/backup/resume, thời gian thực đã tiêu tốn |
| `eval_loss.jsonl` | Tune NLL/count/loss và checkpoint được đánh giá |
| `inventory/checkpoints.jsonl` | Path/hash/step/epoch, complete/pin/verified backup và retention; save/backup durations ở phase events |
| Predictions/results/metrics theo checkpoint | Bằng chứng per-ID để tính EX, paired comparison và subgroup |
| `selection.json` | Checkpoint đã chọn, metrics tune và lý do/tie-break |
| TensorBoard events | Xem scalar nhanh; không thay JSONL/results để tái tạo báo cáo |

- [x] Append/flush JSONL, snapshot logs/TensorBoard/metadata và evaluation sang backup khi đổi phase, eval/save, step đầu/mỗi 10 update và close. Giữ mọi attempt khi resume; tiến độ cuối lấy từ checkpoint, không cộng đôi step replay.
- [x] Code save mỗi 50 update, giữ hai resume gần nhất và pin cuối epoch; adapter/tokenizer/optimizer/scheduler/RNG/data cursor đầy đủ. Full checkpoints đã backup và tải local; reload adapter đã dùng để chấm SQL.
- [x] Checksum inventory/backup đã xác minh; archive local chứa logs/metadata, mọi checkpoint được tải về, và predictions/results/metrics base/511/1022. Không cần giữ GPU để giữ artifacts.

### 5. Kiểm chứng logging và artifacts sau smoke/full run

- [x] Raw JSONL/JSON nối theo run/attempt/step/checkpoint/ID; units rõ và không có secret/full tensor. Run metadata, `steps.jsonl`, `eval_loss.jsonl`, `events.jsonl`, `attempt.json`, `mask_examples.json` đã tải.
- [x] Adapter có trainable parameters, gradients/update hữu hạn và thay đổi; base frozen. Trainable count 40.370.176/7.655.986.688 (0,5273%).
- [x] Counter mẫu/token, batch dư và loss NLL/supervised-token được ghi theo optimizer update; run kết thúc ở đúng global step 1.022.
- [x] Save → backup → local download đã kiểm chứng; checkpoint 511/1022 reload được để sinh/chấm; artifacts còn tồn tại sau khi GPU dừng.
- [x] Có raw data cho sáu chart vận hành: train/tune loss, LR, norm, throughput/step time, VRAM, EX/executable theo checkpoint. **Chưa render chart**; chart báo cáo phải tuân thủ figures4papers.

### Nguồn đã đối chiếu

- [TRL SFTTrainer 0.24.0](https://huggingface.co/docs/trl/v0.24.0/en/sft_trainer#logged-metrics): CE, entropy/token accuracy, norm trước clip và điều kiện assistant mask.
- [Transformers Trainer 4.57.1](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer): bộ lọc NaN/Inf chỉ ảnh hưởng log, save state, token counter và hạn chế memory tracker.
- [Hugging Face — Fixing Gradient Accumulation](https://huggingface.co/blog/gradient_accumulation): tổng NLL chia tổng token, không trung bình đều loss từng microbatch.
- [PyTorch CUDA semantics](https://docs.pytorch.org/docs/2.15/notes/cuda.html): timing bất đồng bộ, allocated/reserved/peak và caching allocator.
- [PEFT checkpoint format](https://huggingface.co/docs/peft/developer_guides/checkpoint) và [Accelerate checkpointing](https://huggingface.co/docs/accelerate/usage_guides/checkpoint): phân biệt adapter inference và state cần để resume.

Tài liệu phiên bản mới là nguồn tham khảo, không phải bộ dependency train đã
được cài/pin. Phải xác minh field/hook/reduction thực tế ở stack dùng trong smoke.
