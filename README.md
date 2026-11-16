# vitext2sql

Mã nguồn cho tiểu luận chuyên ngành **"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"**.

Ý tưởng: LLM sinh câu SQL, hệ thống chạy thử câu đó trên cơ sở dữ liệu thật, rồi dùng kết quả (lỗi cú pháp, lỗi tên cột, kết quả rỗng, ...) làm tín hiệu để cải thiện mô hình. Tín hiệu này được khai thác theo hai hướng:

1. **Lúc suy luận**: mô hình tự sửa câu SQL dựa trên phản hồi thực thi.
2. **Lúc huấn luyện**: fine-tune mô hình bằng dữ liệu được tạo hoặc lọc nhờ thực thi.

Mục tiêu thực nghiệm là so sánh nhiều mô hình và nhiều phương pháp để chọn ra tổ hợp tốt nhất.

## Hiện trạng

| Thành phần | Trạng thái |
|---|---|
| Tải dữ liệu ViSpider, ViBIRD và database gốc | Xong |
| Thực thi SQL an toàn trên SQLite (chỉ đọc, có giới hạn thời gian) | Xong |
| Chấm Execution Accuracy (EX), phân tích theo độ khó và loại SQL | Xong |
| Baseline zero-shot | Xong, chưa chạy với mô hình thật |
| Script phục vụ mô hình bằng vLLM trên Modal | Đã viết, chưa deploy thử |
| Phương pháp tự sửa bằng phản hồi thực thi | Chưa làm |
| Fine-tune với tín hiệu thực thi | Chưa làm |

## Dữ liệu

| Bộ | Nguồn | Split | Ghi chú |
|---|---|---|---|
| [ViSpider](https://huggingface.co/datasets/hoadm/vispider) | Spider dịch sang tiếng Việt | train 8.659 · dev 1.034 · test 2.147 | Chỉ có câu hỏi |
| [ViBIRD](https://huggingface.co/datasets/hoadm/vibird) | BIRD dịch sang tiếng Việt | train 9.428 · dev 1.534 | Có thêm `evidence` (kiến thức ngoài), dev có nhãn độ khó |

Hai bộ trên Hugging Face chỉ chứa câu hỏi và SQL chuẩn. File SQLite để thực thi lấy từ bản phát hành gốc của [Spider](https://yale-lily.github.io/spider) và [BIRD](https://bird-bench.github.io/). Tên bảng, tên cột và giá trị trong database vẫn là tiếng Anh; chỉ câu hỏi và evidence là tiếng Việt.

Database của BIRD train chưa được tải (rất nặng). Khi cần fine-tune trên ViBIRD train thì chạy thêm `--bird-train`.

## Cài đặt

Cần [uv](https://docs.astral.sh/uv/) và Python 3.11 trở lên.

```bash
uv sync
```

```bash
uv run python scripts/download_data.py
```

Lệnh tải tạo thư mục `data/` khoảng 3,1 GB (không đưa vào git).

Kiểm tra nhanh toàn bộ pipeline mà không cần mô hình, bằng cách dùng chính SQL chuẩn làm dự đoán:

```bash
uv run vits-run --dataset vibird --method gold
```

Kết quả mong đợi: ViSpider dev 100%, ViBIRD dev khoảng 99,9% (hai câu SQL chuẩn của BIRD chạy quá 30 giây nên bị tính là sai).

## Chạy mô hình trên Modal

Các mô hình khai báo trong [configs/models.yaml](configs/models.yaml):

| Khóa | Mô hình |
|---|---|
| `qwen2.5-coder-7b` | Qwen/Qwen2.5-Coder-7B-Instruct |
| `seed-coder-8b` | ByteDance-Seed/Seed-Coder-8B-Instruct |
| `qwen3.5-9b` | Qwen/Qwen3.5-9B (đang tắt chế độ thinking để so sánh công bằng) |

Tạo secret chứa khóa truy cập một lần duy nhất:

```bash
modal secret create vits-vllm VLLM_API_KEY=<chuỗi ngẫu nhiên dài>
```

Deploy một mô hình (mỗi mô hình là một app riêng tên `vits-<khóa>`):

```bash
MODEL=qwen2.5-coder-7b uv run --group serve modal deploy modal_apps/serve_vllm.py
```

Lệnh deploy in ra URL của server. Chép `.env.example` thành `.env`, điền `LLM_BASE_URL=<url>/v1` và `LLM_API_KEY` trùng với khóa trong secret.

GPU mặc định là L40S, đổi bằng biến `GPU`. Modal tính tiền theo thời gian container chạy; server tự tắt sau 5 phút không có request. Dừng hẳn bằng:

```bash
uv run --group serve modal app stop vits-qwen2.5-coder-7b
```

## Chạy thí nghiệm

Thử 50 câu trước:

```bash
uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method zero_shot --limit 50
```

Chạy cả tập dev:

```bash
uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method zero_shot
```

Tham số hay dùng: `--lang en` (dùng câu hỏi tiếng Anh gốc để đo khoảng cách ngôn ngữ), `--sample-rows 3` (thêm vài dòng dữ liệu mẫu vào prompt), `--tag` (đặt tên biến thể), `--base-url` (ghi đè endpoint khi đổi mô hình).

Kết quả nằm trong `outputs/<dataset>-<split>-<lang>/<model>/<method>/`:

- `predictions.jsonl`: câu SQL sinh ra và phản hồi thô của mô hình
- `results.jsonl`: đúng/sai và lỗi thực thi của từng câu
- `metrics.json`: EX tổng và theo độ khó, loại SQL

Chạy lại cùng lệnh sẽ tiếp tục từ chỗ dừng. Chấm lại một file dự đoán:

```bash
uv run vits-eval outputs/vibird-dev-vi/qwen2.5-coder-7b/zero_shot/predictions.jsonl
```

## Cách chấm điểm

Một dự đoán đúng khi nó chạy được và trả về **cùng tập dòng** với SQL chuẩn. Đây là định nghĩa EX chính thức của BIRD, được áp dụng cho cả ViSpider để dùng một thước đo thống nhất. Hệ quả: không xét thứ tự dòng và dòng trùng, có xét thứ tự cột. Con số trên ViSpider vì vậy có thể lệch nhẹ so với bộ chấm test-suite chính thức của Spider.

Câu nào không có dự đoán (request lỗi, chạy dở) được tính là sai.

## Cấu trúc

```
configs/models.yaml        danh sách mô hình, dùng chung cho Modal và client
modal_apps/serve_vllm.py   phục vụ mô hình bằng vLLM trên Modal
scripts/download_data.py   tải dữ liệu và database
src/vitext2sql/
  data.py                  nạp ViSpider/ViBIRD về một kiểu Example chung
  executor.py              chạy SQL trên SQLite, nguồn duy nhất của phản hồi thực thi
  schema.py                chuyển database thành mô tả schema cho prompt
  prompts.py               dựng prompt, tách SQL khỏi câu trả lời
  llm.py                   client gọi endpoint kiểu OpenAI
  methods/                 các phương pháp; thêm phương pháp mới ở đây
  evaluation.py            định nghĩa EX và tổng hợp chỉ số
  run.py, evaluate.py      lệnh vits-run, vits-eval
tests/                     kiểm thử, không cần dữ liệu tải về
```

## Phát triển

```bash
uv run pytest
```

```bash
uv run ruff check . && uv run ruff format .
```

## Giấy phép dữ liệu

ViSpider và ViBIRD: CC BY-SA 4.0. Spider: CC BY-SA 4.0. BIRD: theo giấy phép gốc của BIRD.
