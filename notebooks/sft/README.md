# SFT Qwen và Gemma

Thư mục quản lý cấu hình và tiến trình chạy lại SFT cho `Qwen/Qwen2.5-Coder-7B-Instruct` và `google/gemma-4-E4B-it` trên ViBIRD.

Đối chiếu input SFT/inference và phân tích mức tăng EX Gemma: [GEMMA_SFT_AUDIT.md](GEMMA_SFT_AUDIT.md). Đã phát hiện vLLM `auto` thêm dấu cách cuối system của Gemma; code phục vụ mới cố định nội dung dạng chuỗi. Kết quả GPU cũ được giữ nguyên.

Phân tích 689 câu sai, bảy ví dụ đã kiểm chứng trên SQLite và loader LoRA: [GEMMA_ERROR_INVESTIGATION.md](GEMMA_ERROR_INVESTIGATION.md). Chưa chốt nguyên nhân huấn luyện/runtime khi chưa có đối chứng sinh mới.

Theo dõi **EX tune** bằng `gemma/watch_ex.cmd`, `qwen/watch_ex.cmd`, hoặc `uv run --locked python notebooks/sft/watch_ex.py` để xem cả hai. Monitor hiển thị stage điều phối, số SQL đã sinh/chấm trên 551 câu cho checkpoint 511/1.022, EX khi đủ kết quả và checkpoint được chọn. Không tạo job, không tính lại loss và không chạy dev.

Theo dõi GPU trực tiếp bằng `gemma/watch_gpu.cmd` hoặc `qwen/watch_gpu.cmd`: GPU utilization, VRAM used/total, công suất và nhiệt độ. Script chạy `nvidia-smi` trong container train đang tồn tại, không tạo GPU mới. Thêm `--once` để xem một lần.

Đọc [kế hoạch](PLAN.md) và cập nhật [checklist tiến trình](CHECKLIST.md) sau mỗi bước có bằng chứng xác nhận.

Hai model đang chạy song song trên hai account. Xem [CHECKLIST](CHECKLIST.md) và PLAN riêng để biết run ID và mốc quan sát mới nhất. [Hướng dẫn CMD](RUN_TRAIN_AND_SELECT.md) gồm full SFT rồi chọn checkpoint bằng EX tune. Không chạy dev trong đợt này.

Xem [log và artifact SFT](LOGGING.md) để biết các loss/tham số được lưu tự động, vị trí backup, CSV cho báo cáo và lệnh tải về máy.

Theo dõi tiến trình bằng [Gemma watch_sft.cmd](gemma/watch_sft.cmd) hoặc [Qwen watch_sft.cmd](qwen/watch_sft.cmd). Script kiểm tra log sau mỗi lượt đọc khoảng 1 giây, chỉ in khi có step/loss/sự kiện mới; hiển thị epoch, batch/microbatch đã hoàn tất và optimizer step. Dữ liệu phụ thuộc đồng bộ volume; monitor không tạo job GPU. Thêm `--once` để xem một lần hoặc `--dashboard` để hiện bảng đầy đủ khi dữ liệu thay đổi.

## Notebook theo mô hình

| Thứ tự | Notebook | Kế hoạch riêng |
|---|---|---|
| Chạy trước | [Gemma 4 E4B](gemma/finetune_gemma.ipynb) | [PLAN Gemma](gemma/PLAN.md) |
| Chạy song song | [Qwen2.5-Coder-7B](qwen/finetune_qwen.ipynb) | [PLAN Qwen](qwen/PLAN.md) |

Gemma dùng `ayaka-cursor4/main`, Qwen dùng `huynghiem/main`; volume/cache thuộc riêng từng workspace. Notebook dùng [mã điều phối chung](notebook_workflow.py), cell có `execute=False` để xem trước. Các run thực tế đã được gửi bằng script; không cần chạy notebook hay gửi lại train khi mở laptop. Mỗi thao tác remote kiểm tra profile trỏ đúng workspace.

Đăng nhập lại khi cần bằng `uv run --locked --group modal modal token new --profile ayaka-cursor4 --no-activate --verify`. Người dùng đã thông báo đăng nhập xong. Kiểm tra kết nối độc lập được để trong notebook cho lần chạy sau. Call ID, run ID và endpoint được lưu dưới `outputs/training/notebook_sessions/<model>/session.json` khi thực thi bước tương ứng.

| Thành phần | Vai trò |
|---|---|
| [Recipe chung](configs/shared_sft_lora_bf16.yaml) | Toàn bộ siêu tham số LoRA BF16 cho cả hai mô hình |
| [Registry mô hình](configs/model_registry.yaml) | Model ID, revision và thiết lập suy luận theo kiến trúc |
| [Cấu hình Modal](configs/modal_training_runtime.json) | A100-80GB, profile, volume, tài nguyên CPU/RAM |
| [App train](modal_apps/train_sft.py) | CPU preflight và train qua cùng mã, tách app và môi trường theo model |
| [App inference](modal_apps/serve_inference.py) | vLLM 0.34.0, BF16. Bật `SFT_COMPARISON=1` để chốt L40S và context 16.384 |

Vòng lặp huấn luyện nằm trong [training](../../src/vitext2sql/training), bootstrap Modal nằm trong [modal_training.py](../../src/vitext2sql/modal_training.py).

## Cấu trúc thư mục

```text
sft/
├── README.md
├── PLAN.md
├── CHECKLIST.md
├── RUN_TRAIN_AND_SELECT.md              # Các lệnh CMD lưu để chạy hôm nay/ngày mai
├── run_sft.py                          # prepare, train, result, serve, select, stop
├── notebook_workflow.py                # Điều phối và xem trước lệnh dùng chung
├── gemma/
│   ├── finetune_gemma.ipynb
│   ├── run_sft.cmd
│   └── PLAN.md
├── qwen/
│   ├── finetune_qwen.ipynb
│   ├── run_sft.cmd
│   └── PLAN.md
├── configs/
│   ├── shared_sft_lora_bf16.yaml       # Siêu tham số train chung
│   ├── model_registry.yaml            # Danh sách model và revision
│   └── modal_training_runtime.json    # GPU, tài nguyên và volume train
└── modal_apps/
    ├── train_sft.py                    # Huấn luyện trên Modal
    └── serve_inference.py              # Suy luận vLLM trên Modal
```

## Dữ liệu đã chốt

| Gói | Nội dung | Kaggle |
|---|---|---|
| Train và tune | `train.jsonl` 8.162 mẫu, `tune.jsonl` 551 mẫu, index, metadata và audit Qwen | [ViBIRD VI SFT Train Tune](https://www.kaggle.com/datasets/quanghuy123/vibird-sft-vi-train-tune-867e5303) |
| Dev | `vibird_dev.json` 1.534 record gốc và metadata mô tả cột | [ViBIRD VI Dev Evaluation](https://www.kaggle.com/datasets/quanghuy123/vibird-vi-dev-867e5303) |
| SQLite | `bird/train_databases` cho tune và `bird/dev_databases` cho dev | [BIRD SQLite v1](https://www.kaggle.com/datasets/phanvin/vits-bird/versions/1) |

Manifest snapshot gốc là `867e5303a18397c9a3eb239a111e48f2d0e59eb4dfbe711ffcb6329167e5fda2`. Hai gói Kaggle cung cấp conversations/record và metadata. Cần thêm SQLite để chấm thực thi. Audit Gemma phải được tạo với tokenizer riêng trước khi train.

Đường dẫn local mặc định là `data/processed/vibird_sft_vi` cho train/tune và `data/vibird/vibird_dev.json` cho dev. `VITS_DATA_DIR` cho phép đặt dữ liệu ngoài repository. Kiểm tra SHA-256 theo manifest khi tải gói về và giữ nguyên nội dung train/tune.

## Kiểm tra local

Chạy từ gốc dự án. Hai lệnh sau chỉ in kế hoạch và trạng thái mã nguồn.

```bash
uv run --locked python scripts/modal_train_job.py plan --model qwen2.5-coder-7b
uv run --locked python scripts/modal_train_job.py plan --model gemma-4-e4b
```

Recipe mặc định của `vits-prepare-run` và `vits-train` là BF16 chung. Cả hai nhận `--model`. CPU audit Qwen dùng nhóm `preflight`, Gemma dùng `preflight-gemma`. Các nhóm thư viện này chạy trong môi trường riêng theo khóa dependency.

`model_key: qwen2.5-coder-7b` trong recipe là giá trị mặc định khi bỏ qua `--model`. Truyền `--model gemma-4-e4b` sẽ chọn Gemma và áp dụng toàn bộ siêu tham số trong cùng file.

## Chuẩn bị lệnh đánh giá

Thay `RUN_ID` bằng ID thật của artifact train. Lệnh sau chỉ in các lệnh Bash cần thực hiện khi bắt đầu giai đoạn đánh giá.

```bash
uv run --locked python scripts/select_sft_checkpoint.py plan --model qwen2.5-coder-7b --run-id RUN_ID
uv run --locked python scripts/select_sft_checkpoint.py plan --model gemma-4-e4b --run-id RUN_ID
```

Sau khi có đủ EX hai checkpoint trên tune, chạy `summarize` với cùng model/run ID. Dùng `plan --selected-step 511` hoặc `1022` để in lệnh chấm dev sau khi đã chọn checkpoint. Các lệnh `modal deploy` được in ra sẽ tạo tài nguyên khi người vận hành chạy chúng.

Mã deploy lấy snapshot Git đã commit. Hướng dẫn vận hành nền tảng nằm tại [docs/van-hanh.md](../../docs/van-hanh.md). [Nhật ký Qwen cũ](../training/ke-hoach-fine-tuning.md) ghi lại thí nghiệm trước.

## Chạy trên hai account

Cấu hình `model_workspaces` chỉ đổi profile/workspace/environment theo model; recipe và tài nguyên huấn luyện giữ chung. Mỗi tiến trình tự chọn account theo model key, không đổi active profile toàn máy. Gemma ở `ayaka-cursor4/main`, Qwen ở `huynghiem/main`. Hai account có snapshot cùng manifest, được kiểm chứng bằng CPU preflight; snapshot Qwen cũ được dùng lại với audit Qwen.
