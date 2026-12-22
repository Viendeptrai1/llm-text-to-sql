# Vận hành

Mọi lệnh chạy từ gốc repository, trừ khi ghi rõ là chạy trên máy SSH. Dependency được tách theo nhóm (`eda`, `preflight`, `train`, `modal`, `sync`, `serve`). Không cài thêm hay nâng cấp gì trong môi trường GPU đang chạy chỉ để đọc báo cáo.

> Lệnh deploy hoặc run trên Modal, và job trên Colab/Kaggle, đều thuê GPU và **tốn tiền**. Chỉ chạy khi thật sự cần, không dùng như một bước kiểm tra.

## 1. Suy luận và chấm điểm

```bash
# Kiểm tra pipeline, không cần mô hình: dev phải đạt ~99,87% (2 câu gold chạy quá 30 giây)
uv run vits-run --dataset vibird --method gold

# Phát triển trên tune
uv run vits-run --dataset vibird --split train --subset tune --lang vi \
  --model qwen2.5-coder-7b --method zero_shot \
  --column-descriptions data/processed/vibird_sft_vi/metadata.jsonl --tag vi-full-descriptions

# Phản hồi thực thi, cấu hình chính (mặc định: empty, gợi ý giá trị + schema, 2 vòng)
uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method exec_feedback ...

uv run vits-eval outputs/<...>/predictions.jsonl      # chấm lại
uv run vits-analyze outputs/<...>/predictions.jsonl   # phân tích từng lần thử của exec_feedback
```

Kết quả được ghi vào `outputs/<dataset>-<split>-<lang>/<model>/<method>[-<tag>]/`, gồm `predictions.jsonl`, `results.jsonl`, `metrics.json` và `run_config.json`. Chạy lại cùng lệnh sẽ tiếp tục từ chỗ đang dở. Khi đổi prompt hoặc giới hạn thời gian SQL thì phải đặt tag mới.

Các cờ hay dùng:

- `--timeout none`: không giới hạn thời gian chạy SQL (lượt chọn checkpoint của Huy).
- Số liệu báo cáo trên dev được chấm lại bằng `uv run python scripts/rescore_timeouts.py`: SQL mô hình tối đa 300 giây, SQL đáp án không giới hạn, chỉ chạy lại những câu đã chạm giới hạn 30 giây (`vits-eval`/`vits-analyze --gold-timeout none --reuse-finished`). Vòng PHTT không chạy lại; giới hạn 30 giây trong vòng vẫn là một phần của phương pháp.
- `--lang en`: chạy đối chứng bằng câu hỏi tiếng Anh.
- `--sample-rows N`: thêm N dòng dữ liệu mẫu vào prompt.
- `--shuffle SEED --limit N`: chạy thử trên mẫu nhỏ.
- `--base-url` / `--served-model`: trỏ tới endpoint khác. Ollama mặc định chỉ có context 4.096 token và cắt prompt dài mà không báo, nên chỉ dùng để thử nhanh.

**Phục vụ mô hình gốc bằng vLLM.** `notebooks/sft/configs/model_registry.yaml` khai báo 12 mô hình ứng viên. File này được dùng cho cả phía serve (weights, revision, context, cờ vLLM) lẫn phía `llm.py` (tham số request). Các cách phục vụ:

- **Colab L4 (cách đang dùng):**
  1. Tạo phiên: `colab new -s vits --gpu L4`.
  2. Cài môi trường: `bash scripts/colab_setup.sh`.
  3. Lấy lệnh khởi động server: `scripts/vllm_cmd.py`.
  4. Khi xong việc: `colab stop -s vits`.
- **Modal:**
  1. Tạo secret: `modal secret create vits-vllm VLLM_API_KEY=...`.
  2. Deploy: `MODEL=qwen2.5-coder-7b uv run --group serve modal deploy notebooks/sft/modal_apps/serve_inference.py`.
  3. Điền `LLM_BASE_URL` và `LLM_API_KEY` vào `.env`.

  Server tự tắt sau 5 phút không có request.

### SFT + PHTT trên Modal (03/12/2026)

Adapter lấy bản công khai của Huy trên Hugging Face (`huyicpc/vibird-qwen-cp511-alpha32`, `huyicpc/vibird-gemma-cp1022-alpha16`, đối chiếu SHA-256 của `adapter_model.safetensors` với `adapter_sha256` trong `run_config.json` của lượt dev SFT). Bản Gemma α32 chỉ khác `lora_alpha` trong `adapter_config.json`. Chép lên volume `vits-adapters` rồi phục vụ cạnh mô hình gốc; `HF_CACHE_VOLUME` dùng lại cache trọng số sẵn có của workspace:

```bash
modal volume put vits-adapters adapters/gemma-cp1022-a16 /gemma-cp1022-a16 --profile kotorikotorii0
MODEL=gemma-4-e4b SFT_COMPARISON=1 APP_SUFFIX=sft HF_CACHE_VOLUME=huggingface-cache HF_CACHE_VOLUME_VERSION=1 \
  LORA="gemma-4-e4b-sft-a32=/adapters/gemma-cp1022-a32 gemma-4-e4b-sft-a16=/adapters/gemma-cp1022-a16" \
  uv run --group modal modal deploy --profile kotorikotorii0 notebooks/sft/modal_apps/serve_inference.py
# chọn alpha trên tune (cả hai alpha cùng một server)
uv run vits-run --dataset vibird --split train --subset tune --lang vi --model gemma-4-e4b --method zero_shot \
  --column-descriptions $DESC --base-url $URL --served-model gemma-4-e4b-sft-a16 --tag sft-cp1022-a16 \
  --workers 32 --eval-workers 1
# SFT + PHTT trên dev, đúng cờ của PHTT cuối, giới hạn 30 giây như lượt PHTT của mô hình gốc
uv run vits-run --dataset vibird --split dev --lang vi --model gemma-4-e4b --method exec_feedback \
  --fb-diagnostics --fb-suspect zero_result,vi_literal --column-descriptions $DESC \
  --base-url $URL --served-model gemma-4-e4b-sft-a16 --tag sft-cp1022-a16 --workers 64
uv run vits-analyze outputs/vibird-dev-vi/gemma-4-e4b/exec_feedback-sft-cp1022-a16-with-descriptions/predictions.jsonl
uv run --group modal modal app stop vits-gemma-4-e4b-sft --profile kotorikotorii0 -y
```

`--tag` thay tên cấu hình phản hồi trong tên thư mục; các cờ vẫn được ghi đủ trong `run_config.json`. Tắt server ngay khi lượt chạy chuyển sang bước `evaluate` (không còn gọi mô hình). Tổng chi phí cả hai mô hình lần này khoảng 0,6 USD trên L40S.

### Chạy ViSQL với Gemma-SFT trên GPU thuê (18/12/2026)

Dùng để demo hoặc chụp ảnh Chương 4. Cần một GPU có bf16, từ 22 GB VRAM, Max CUDA từ 13.0 trở lên, ổ đĩa 60 GB. Lần chạy ngày 18/12/2026 dùng RTX PRO 4000 trên vast.ai, khoảng 0,24 USD/giờ, template **NVIDIA CUDA**, loại On-Demand. Từ lúc bấm thuê tới lúc mô hình sẵn sàng mất khoảng 16 phút.

1. Tạo key bằng `ssh-keygen -t ed25519 -f ~/.ssh/vast_ed25519`, rồi dán tệp `.pub` vào mục **Keys** trên vast.ai trước khi thuê.
2. Lấy `IP` và `PORT` ở nút SSH của máy thuê, chép script lên và chạy. Script cài vLLM 0.34.0, tải Gemma và adapter công khai, rồi phục vụ tên `gemma-sft` tại `127.0.0.1:8000` của máy thuê:

   ```bash
   scp -i ~/.ssh/vast_ed25519 -P PORT scripts/serve_gemma_sft.sh root@IP:/workspace/setup.sh
   ssh -f -i ~/.ssh/vast_ed25519 -p PORT root@IP 'cd /workspace && nohup setsid bash setup.sh > setup.log 2>&1 < /dev/null'
   ssh -i ~/.ssh/vast_ed25519 -p PORT root@IP 'tail -5 /workspace/setup.log'   # chờ "Application startup complete"
   ```

3. Nối cổng về máy mình và mở ViSQL (`VITS_DATA_DIR` chỉ cần khi dữ liệu nằm ngoài repo, và phải có `processed/vibird_sft_vi/metadata.jsonl`):

   ```bash
   ssh -f -N -i ~/.ssh/vast_ed25519 -p PORT -L 18000:127.0.0.1:8000 root@IP
   VISQL_MODEL_URL=http://127.0.0.1:18000/v1 VISQL_MODEL=gemma-sft VISQL_MODEL_LABEL="Gemma 4 E4B (SFT)" \
     VISQL_MODEL_API_KEY=none uv run --frozen python -m demo --port 8770
   ```

4. Chụp lại ảnh Chương 4 (cần Google Chrome): `uv run --no-project --with playwright python report2/scripts/chup_visql.py <thư mục>`.
5. Xong việc, bấm **Destroy** trên vast.ai. Nếu chỉ **Stop**, tiền ổ đĩa vẫn bị tính.

## 2. Huấn luyện LoRA

Recipe là LoRA trên mô hình bf16, dùng chung cho Qwen và Gemma 4 E4B ([`notebooks/sft/configs/shared_sft_lora_bf16.yaml`](../notebooks/sft/configs/shared_sft_lora_bf16.yaml), chọn mô hình bằng `--model`). Cả hai đã huấn luyện đủ 1.022 bước ngày 02/12/2026 và đã chọn checkpoint trên tune (Qwen 511, Gemma 1.022); quy trình và kết quả ở [notebooks/sft/](../notebooks/sft/README.md). Không gửi job GPU chỉ để kiểm tra cấu trúc dự án.

**Gemma dùng nhóm thư viện riêng** (`preflight-gemma`, `train-gemma`: transformers 5); thay `--group preflight`/`--group train` trong các lệnh dưới đây. Gói dữ liệu cần thêm token audit của Gemma (tạo một lần, vài giây):

```bash
uv run --group preflight-gemma python -m vitext2sql.preparation.token_audit_vi --data-dir "$VITS_DATA_DIR" \
  --model google/gemma-4-E4B-it --revision 4ecc2ba63bcac23ba4a767fc87025b1450f84c9c --tokens gemma
```

**Code sinh dữ liệu đã đổi sau khi đóng gói** (`data.py`, `prompts.py`…): bước kiểm tra sẽ dựng lại toàn bộ prompt train/tune bằng code hiện tại và chỉ cho qua nếu giống từng byte với gói; các file đã đổi được ghi vào `producer_code_drift`.

**Chọn checkpoint bằng vLLM:** `uv run python scripts/select_sft_checkpoint.py plan --model MODEL --run-id RUN` in lệnh chép adapter của hai checkpoint cuối epoch (511, 1.022) từ volume backup sang `vits-adapters`, deploy [`serve_inference.py`](../notebooks/sft/modal_apps/serve_inference.py) với `SFT_COMPARISON=1` và chạy zero-shot trên `tune`; `summarize` chọn checkpoint có EX cao nhất (bằng nhau thì lấy checkpoint sớm hơn). `--selected-step` in lệnh chấm dev cho checkpoint đã chọn.

**Chuẩn bị (CPU, không tải trọng số):** `vits-prepare-run` kiểm tra hash của nguồn, gói dữ liệu và split, rồi duyệt toàn bộ mẫu để kiểm tra template, prefix mask, EOS và padding.

```bash
uv run --group preflight vits-prepare-run --inspect            # khi còn thay đổi chưa commit
uv run --group preflight vits-prepare-run --inspect --verify-sqlite
```

Mỗi run nằm trong `outputs/training/vibird-vi/<mô hình>/<run_id>/`, gồm:

- `run.json`: config, code, dữ liệu và digest của mô hình; nội dung cố định sau khi tạo.
- `mask_examples.json`: các mẫu mask để xem tay.
- `attempts/<id>/`: môi trường, log từng step, TensorBoard, checkpoint.

**Train trên Linux có GPU:**

```bash
export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/vits-train"
uv sync --frozen --group train
uv run --frozen --group train vits-train train --smoke --data-dir "$VITS_DATA_DIR" --backup-dir "$VITS_BACKUP_DIR"
uv run --frozen --group train vits-train train         --data-dir "$VITS_DATA_DIR" --backup-dir "$VITS_BACKUP_DIR"
# resume / đánh giá: thêm --run-dir RUN --resume-from CHECKPOINT (giữ --smoke nếu là run smoke)
uv run --frozen --group train vits-train evaluate --run-dir "$RUN" --resume-from "$CKPT" ...
```

Checkpoint lưu adapter, optimizer, scheduler, RNG và con trỏ dữ liệu. Hệ thống giữ hai checkpoint gần nhất cộng checkpoint cuối mỗi epoch, và chỉ dọn checkpoint cũ sau khi đã backup và đối chiếu hash. Khi mất runtime, khôi phục **cả thư mục run** rồi resume từ checkpoint mới nhất. Chương trình từ chối chạy nếu code, dữ liệu hoặc config không khớp với run.

**Trên Modal (cách đã dùng cho full run):**

- **App:** [`notebooks/sft/modal_apps/train_sft.py`](../notebooks/sft/modal_apps/train_sft.py), cấu hình trong [`notebooks/sft/configs/modal_training_runtime.json`](../notebooks/sft/configs/modal_training_runtime.json).
- **GPU:** `A100-80GB`, không dùng A100 40 GB và không tự chuyển sang L4.
- **Bốn Volume:** `vits-sft-data` (chỉ đọc), `vits-sft-runs`, `vits-sft-backups`, `vits-sft-hf-cache`.

Volume **vẫn tính phí lưu trữ** sau khi job kết thúc. Mỗi function call chạy tối đa 24 giờ.

```bash
uv run --frozen --group train --group modal python scripts/modal_train_job.py status|plan
uv run --frozen --group modal python scripts/modal_train_data.py --plan|--upload --data-dir "$VITS_DATA_DIR"
uv run --frozen --group modal python scripts/modal_train_job.py deploy
uv run --frozen --group modal python scripts/modal_train_job.py preflight --snapshot "$SNAPSHOT" --wait
uv run --frozen --group modal python scripts/modal_train_job.py smoke|full|evaluate --snapshot "$SNAPSHOT" [--run-id ... --checkpoint-step ...]
uv run --frozen --group modal python scripts/modal_train_job.py result --call-id ID
```

**Gemma trên Modal:** thêm `--model gemma-4-e4b` vào *mọi* lệnh `modal_train_job.py` (deploy, preflight, smoke, full, evaluate). Gemma có app riêng (`vits-sft-vi-gemma`, image cài `train-gemma`), biên nhận preflight riêng (`modal-preflight-gemma-4-e4b/`) và thư mục kết quả riêng (`training/vibird-vi/gemma-4-e4b/`); bốn Volume dùng chung. Snapshot dữ liệu phải chứa đủ ba file token của Gemma: `modal_train_data.py` tự upload khi gói có đủ bộ. Snapshot đã upload trước đó mà thiếu bộ này thì xóa thư mục `snapshots/<id>` trên `vits-sft-data` rồi upload lại (snapshot không cho thêm file).

Thứ tự bắt buộc: dữ liệu đúng hash → deploy từ một **release sạch** (không deploy từ checkout còn thay đổi chưa commit) → CPU preflight → smoke GPU → full. Job GPU sẽ bị chặn nếu thiếu biên nhận preflight. Biên nhận các lượt Qwen và Gemma gần đây được ghi trong [nhật ký SFT](../notebooks/sft/history/CHECKLIST.md).

## 3. Phục vụ base và SFT trên máy SSH

Máy SSH phục vụ hai endpoint độc lập (cấu hình triển khai riêng của máy SSH, server [`scripts/serve_cloud_model.py`](../scripts/serve_cloud_model.py)):

| Mô hình | GPU | API (localhost của máy SSH) | `--served-model` | Service |
|---|---|---|---|---|
| SFT checkpoint 1022 | 2 | `127.0.0.1:8002/v1` | `qwen2.5-coder-7b-sft` | `vits-model@sft` |
| Qwen2.5-Coder-7B (không adapter) | 3 | `127.0.0.1:8003/v1` | `qwen2.5-coder-7b` | `vits-model@base` |

Cả hai endpoint dùng NF4/fp16 với context 16.384 token, chỉ hỗ trợ chat văn bản và giải mã greedy, xử lý tuần tự từng request. Vì vậy khi gọi bằng `vits-run` phải đặt `--workers 1`. Prompt dài vượt context sẽ bị từ chối chứ không bị cắt. Gọi từ PC qua tunnel:

```bash
ssh -N -p <port> -L 8002:127.0.0.1:8002 -L 8003:127.0.0.1:8003 <user>@<host>
```

Hai worker `vits-call@sft` và `vits-call@base` ([`scripts/call_cloud_model.py`](../scripts/call_cloud_model.py)) cứ 10 giây gửi một request sinh SQL thật tới mỗi mô hình. Cả hai đặt `Restart=always` và chỉ dừng khi người dùng yêu cầu. Sửa hay refactor repository không tự deploy, restart hoặc tắt chúng.

```bash
systemctl --user status vits-model@sft vits-model@base vits-call@sft vits-call@base
systemctl --user stop vits-call@sft vits-call@base     # chỉ dừng gọi định kỳ, mô hình vẫn nằm trong VRAM
systemctl --user stop vits-model@sft vits-model@base   # giải phóng GPU 2/3
systemctl --user start vits-model@sft vits-model@base vits-call@sft vits-call@base
```

Thư mục triển khai là `/data/huynq/data/vits-serving/`. Muốn đổi checkpoint thì cập nhật đường dẫn và SHA-256 của adapter trong config rồi restart service SFT.

## 4. Đồng bộ code lên SSH

Code chỉ được sửa ở local. Máy SSH chỉ nhận **bản đã commit**, xuất ra từ git; `data/`, `outputs/` và secret không bao giờ được gửi lên. Thông tin truy cập nằm trong `.env` (`ACCOUNT_CLOUD`, `PASS`); fingerprint của máy chủ được cung cấp trong file JSON bên ngoài repository qua `scripts/sync_code.py --config PATH`.

```bash
uv run --group sync python scripts/sync_code.py check --config PATH
uv run --group sync python scripts/sync_code.py push --config PATH
# trên SSH:
. /data/huynq/data/vibird-prep.TW5eQvNT/.code-sync/env.sh
```

Mỗi release nằm trong `.code-sync/releases/<commit>/` và có manifest hash. Symlink `current` được chuyển sang release mới trong một thao tác nguyên tử. Không sửa code trực tiếp trên SSH.

## 5. Kiểm tra code

```bash
uv run pytest
uv run ruff check .
```

Không chạy formatter cho toàn repository: các file đã được manifest dữ liệu ghi lại phải giữ nguyên nội dung, kể cả format. Chỉ format những file vừa sửa.
