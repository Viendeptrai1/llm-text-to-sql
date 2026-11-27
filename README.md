# vitext2sql

Mã nguồn tiểu luận **"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"**, thực nghiệm trên **ViBIRD**. Dự án so sánh hai hướng với baseline zero-shot:

- **Phản hồi thực thi lúc suy luận** (`exec_feedback`): mô hình xem kết quả chạy câu SQL của chính nó rồi sửa lại.
- **SFT QLoRA**: fine-tune Qwen2.5-Coder-7B trực tiếp từ câu hỏi tiếng Việt sang SQL đáp án.

## Kết quả chính (ViBIRD dev, 1.534 câu, EX %)

| Mô hình | Zero-shot (L0) | + Phản hồi thực thi (L4) |
|---|---:|---:|
| Qwen2.5-Coder-7B | 47,59 | 51,56 |
| Gemma 4 E4B | 51,37 | **56,58** |
| Qwen2.5-Coder-7B SFT (ckpt 1022)† | 52,61 | **56,13** |

† Đo trong môi trường của thí nghiệm SFT: prompt có toàn bộ mô tả cột, Transformers NF4 trên T4, không giới hạn thời gian SQL. Hai hàng trên đo bằng vLLM bf16 trên L4, prompt không có mô tả cột, giới hạn SQL 30 giây. Không so trực tiếp số giữa hai môi trường. Điều kiện đo và các đối chứng có trong [docs/ket-qua.md](docs/ket-qua.md).

## Bắt đầu

Cần Python ≥ 3.11 và [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python scripts/download_data.py              # thêm --bird-train nếu cần database train (~32 GB)
uv run vits-run --dataset vibird --method gold      # kiểm tra pipeline, không gọi mô hình: ~99,87%
uv run pytest && uv run ruff check .
```

Để mở notebook, cài thêm `uv sync --group eda` rồi chọn kernel `.venv`.

## Tài liệu

| File | Nội dung |
|---|---|
| [docs/du-lieu.md](docs/du-lieu.md) | ViBIRD, chia tune/fit/dev, gói SFT tiếng Việt, EDA |
| [docs/phuong-phap.md](docs/phuong-phap.md) | Prompt, cách chấm EX, thiết kế phản hồi thực thi, recipe QLoRA |
| [docs/ket-qua.md](docs/ket-qua.md) | Kết quả trên dev, đối chứng, artifact |
| [docs/van-hanh.md](docs/van-hanh.md) | Lệnh chạy và chấm điểm, huấn luyện trên Modal, phục vụ mô hình qua SSH, đồng bộ code |
| [report/](report/README.md) | Bản thảo tiểu luận |

Tài liệu lịch sử, giữ nguyên nội dung gốc:

- [docs/chon-mo-hinh.md](docs/chon-mo-hinh.md): chọn 12 mô hình.
- [docs/ket-qua-dev-test.md](docs/ket-qua-dev-test.md): nhật ký kết quả ngày 19/11.
- [notebooks/training/](notebooks/training/ke-hoach-fine-tuning.md): kế hoạch và checklist fine-tuning.
- [notebooks/EDA/02_xu_ly/bao-cao-xu-ly-vibird.md](notebooks/EDA/02_xu_ly/bao-cao-xu-ly-vibird.md): báo cáo xử lý dữ liệu.

## Cấu trúc

```text
src/vitext2sql/     package chính
  data.py, schema.py, prompts.py, llm.py      dữ liệu, prompt, gọi mô hình
  executor.py, evaluation.py, statistics.py   chạy SQL chỉ đọc, EX, Wilson/McNemar
  methods/, feedback.py                       zero_shot, gold, exec_feedback
  preparation/, analysis/, training/          đóng gói SFT, phân tích EDA, trainer QLoRA
  run.py, evaluate.py, analyze.py             CLI vits-run / vits-eval / vits-analyze
notebooks/          việc làm theo giai đoạn: EDA (trước xử lý → xử lý → sau xử lý) → training → evaluation → results
scripts/            tải dữ liệu, chia tập, báo cáo, Modal, serve, đồng bộ code
configs/            models.yaml, recipe SFT, Modal, serving
modal_apps/         app Modal: serve vLLM, train QLoRA
splits/             danh sách tune/fit/excluded đã chốt
demo/               web demo (python -m demo)
report/             bản thảo tiểu luận
tests/              kiểm thử
```

`data/`, `outputs/` và `.env` không đưa vào git. Artifact train lớn được lưu ngoài repo, trong `D:/vits-training-archive/`.

Giấy phép dữ liệu: ViBIRD CC BY-SA 4.0; BIRD theo giấy phép của bản phát hành gốc.
