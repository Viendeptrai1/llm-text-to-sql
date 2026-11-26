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
| Baseline zero-shot | Xong; 12 mô hình trên `tune` ([docs/chon-mo-hinh.md](docs/chon-mo-hinh.md)); kết quả chính thức trên dev/test: [docs/ket-qua-dev-test.md](docs/ket-qua-dev-test.md) |
| Phục vụ mô hình bằng vLLM | Chạy trên Colab L4 (`scripts/colab_setup.sh`, `scripts/vllm_cmd.py`); script Modal đã viết, chưa deploy |
| Phương pháp tự sửa bằng phản hồi thực thi (`exec_feedback`) | Phiên bản 2 (gợi ý giá trị + gợi ý schema); trên `tune` tăng 2–5 điểm EX so với zero-shot. Thiết kế và kết quả: [docs/phan-hoi-thuc-thi.md](docs/phan-hoi-thuc-thi.md) |
| Baseline few-shot (ví dụ từ `fit`, chọn ngẫu nhiên hoặc theo TF-IDF) | Xong; không hơn zero-shot, kém trên ViBIRD; ghép với phản hồi không cộng dồn ([docs/few-shot.md](docs/few-shot.md)) |
| Phân tích: ablation nội dung phản hồi trên dev/test, phân tích lỗi 100 câu, chất lượng bản dịch 397 câu | Xong lượt đầu; nhãn chờ tác giả rà trên tab **Rà nhãn** của web demo ([docs/phan-tich-loi.md](docs/phan-tich-loi.md), [docs/chat-luong-ban-dich.md](docs/chat-luong-ban-dich.md)) |
| Fine-tune với tín hiệu thực thi | Chưa làm |

## Dữ liệu

| Bộ | Nguồn | Split | Ghi chú |
|---|---|---|---|
| [ViSpider](https://huggingface.co/datasets/hoadm/vispider) | Spider dịch sang tiếng Việt | train 8.659 · dev 1.034 · test 2.147 | Chỉ có câu hỏi |
| [ViBIRD](https://huggingface.co/datasets/hoadm/vibird) | BIRD dịch sang tiếng Việt | train 9.428 · dev 1.534 | Có thêm `evidence` (kiến thức ngoài), dev có nhãn độ khó |

Hai bộ trên Hugging Face chỉ chứa câu hỏi và SQL chuẩn. File SQLite để thực thi lấy từ bản phát hành gốc của [Spider](https://yale-lily.github.io/spider) và [BIRD](https://bird-bench.github.io/). Tên bảng, tên cột và giá trị trong database vẫn là tiếng Anh; chỉ câu hỏi và evidence là tiếng Việt.

Database của BIRD train (32 GB sau khi giải nén) không tải về máy cá nhân. Khi cần thì chạy thêm `--bird-train` trên một máy đủ ổ đĩa.

### Dữ liệu trên Kaggle

Toàn bộ dữ liệu, kể cả BIRD train, đã được đưa lên hai Kaggle dataset riêng tư:

| Dataset | Nội dung |
|---|---|
| `phanvin/vits-spider` | `vispider/` (câu hỏi, `tables.json`, `test_tables.json`), `spider/database/`, `spider/test_database/` (chỉ file `.sqlite`) |
| `phanvin/vits-bird` | `vibird/` (câu hỏi), `bird/dev_databases/`, `bird/train_databases/` (kèm `train_tables.json` và các file `database_description/*.csv` mô tả cột) |

Kaggle cần rất lâu để xử lý dataset có nhiều file CSV: `vits-bird` mất khoảng một giờ sau khi upload xong mới dùng được, và trong lúc đó API trả lỗi 403 như thể dataset không tồn tại. `vits-spider` chỉ giữ file `.sqlite` nên được tạo trong vài giây.

Trên một phiên Kaggle có gắn hai dataset:

```bash
source scripts/kaggle_data.sh                     # Spider + BIRD dev
WITH_BIRD_TRAIN=1 source scripts/kaggle_data.sh   # thêm BIRD train (32 GB)
```

Script chép database từ dataset sang ổ cục bộ của máy Kaggle rồi đặt `VITS_DATA_DIR`. Phải chép vì truy vấn đọc thẳng từ thư mục dataset gắn vào (`/kaggle/input`) chậm đến mức `--method gold` trên ViBIRD dev chỉ đạt 80,4% (300 câu gold quá 30 giây). Sau khi chép sang ổ cục bộ thì đạt 99,87% như trên máy cá nhân. Thời gian chép đo được: Spider khoảng 40 giây, BIRD dev khoảng 1 giây, BIRD train khoảng 4 phút.

Biến `VITS_DATA_DIR` cho code biết thư mục dữ liệu khi nó không nằm ở `data/`.

### Dữ liệu cho Colab

Toàn bộ `data/` (câu hỏi, database Spider chỉ gồm file `.sqlite`, BIRD dev và train) có trong dataset riêng tư `kotorii1/vits-data` trên Hugging Face, 35 GB. Máy Colab tải về trong vài phút bằng `bash scripts/colab_setup.sh`, nhanh hơn nhiều so với tải BIRD từ server gốc.

### Dùng tập nào cho việc gì

| Tập | Vai trò |
|---|---|
| ViSpider train, ViBIRD train | chia thành `tune` và `fit` (xem dưới) |
| `tune` | chọn mô hình, thiết kế và tinh chỉnh phương pháp (bộ phản hồi thực thi, prompt) |
| `fit` | dữ liệu fine-tune, nguồn ví dụ few-shot |
| ViSpider dev + test, ViBIRD dev | **chỉ để báo cáo**, chạy một lần sau khi đã chốt phương pháp |

`tune` gồm trọn một số database của tập train, nên giống dev/test ở chỗ mô hình chưa từng thấy schema đó, và không bao giờ được dùng để huấn luyện. Chọn database bằng seed cố định; trong 200 seed, giữ seed cho phân bố loại SQL (`sql_class`) gần với toàn bộ tập train nhất.

Câu nào không chấm được bằng thực thi thì bị loại khỏi cả hai tập con và được liệt kê kèm lý do:

| Lý do | ViSpider train | ViBIRD train |
|---|---|---|
| SQL chuẩn lỗi hoặc chạy quá 30 giây (`--method gold`) | 3 | 479 |
| SQL chuẩn đọc một bảng không có dòng nào: câu SQL nào trả về rỗng cũng "đúng" | 1.495 | 25 |
| SQL chuẩn lọc theo giá trị mà database lưu ở dạng khác (hoa thường, khoảng trắng, dấu câu, dấu, hoặc nằm trong giá trị dài hơn: `'Little Mermaid'` so với `'The Little Mermaid'`), nên đáp án rỗng sai lý do | 13 | 103 |

Hai lý do sau do `scripts/check_gold.py` phát hiện. Phần lớn bảng rỗng của ViSpider nằm ở các database `train_others` (geo, scholar, academic, restaurants, imdb, yelp) mà bản Spider gốc phát hành gần như trống. Câu hỏi về thứ database thật sự không có (đáp án rỗng là đúng) thì được giữ lại. Dev và test không bao giờ bị lọc.

| | `tune` | `fit` | Bị loại |
|---|---|---|---|
| ViSpider train | 545 câu, 9 database | 6.603 | 1.511 |
| ViBIRD train | 551 câu, 7 database | 8.270 | 607 |

Nếu cần thêm dữ liệu cho fine-tune thuần trên SQL chuẩn (không dựa vào thực thi), có thể dùng lại các câu "đọc bảng rỗng": SQL chuẩn của chúng vẫn đúng.

Danh sách nằm trong `splits/<dataset>_train.json` và được commit cùng code. Tạo lại bằng `uv run python scripts/make_splits.py` (đọc kết quả `--method gold` trên tập train nếu có). Chạy trên một tập con:

```bash
uv run vits-run --dataset vispider --split train --subset tune --model qwen2.5-coder-7b --method exec_feedback
```

Kết quả nằm trong `outputs/vispider-train.tune-vi/...`.

Câu hỏi trong dev và test đều được dịch bằng mô hình mã nguồn mở (`translation_method = oss`). Tập train trộn ba cách dịch (người 15%, GPT 25%, mô hình mã nguồn mở 60%), nên khi phân tích trên `tune` có thể tách riêng nhóm `oss` để sát điều kiện của dev/test.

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
scripts/make_splits.py     chia tập train thành tune / fit, ghi ra splits/
scripts/check_gold.py      tìm SQL chuẩn có đáp án rỗng sai lý do (bảng rỗng, giá trị lệch dạng)
scripts/colab_setup.sh     dựng máy Colab: vLLM, môi trường, dữ liệu từ HF (kotorii1/vits-data)
scripts/vllm_cmd.py        lệnh vllm serve cho một mô hình (L4 hoặc 2×T4)
scripts/select_models.py   chạy zero-shot từng mô hình trên tập tune, ghi thời gian và token
scripts/reextract_sql.py   tách lại SQL từ câu trả lời thô đã lưu rồi chấm lại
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
