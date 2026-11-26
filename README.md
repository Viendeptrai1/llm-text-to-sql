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

Để tải đầy đủ phục vụ EDA, chạy các cell từ trên xuống:

- `EDA/download_vispider.ipynb`: JSON/schema và SQLite train/dev/test.
- `EDA/download_vibird.ipynb`: JSON và SQLite train/dev, bao gồm BIRD train rất lớn.

Hai notebook dùng lại script tải, luôn lưu vào `data/` ở gốc dự án và kiểm tra
từng database được tham chiếu trong JSON sau khi tải. BIRD train cần hàng chục GB
sau giải nén, cộng dung lượng ZIP và giải nén tạm. Nếu chỉ cần JSON, dùng
`uv run python scripts/download_data.py --only vispider vibird`.

Cell tải ViBIRD hiển thị stdout/stderr trực tiếp và nối log vào
`outputs/downloads/vibird.log`. Nếu tiến trình thất bại, thông báo chứa các dòng
lỗi cuối; đọc lỗi gốc thay vì chỉ dựa vào mã thoát. Giữ file `.part` để tiếp tục
tải khi máy chủ hỗ trợ HTTP Range.

Hai notebook EDA được tổ chức theo từng split riêng: `EDA/vispider_eda.ipynb`
gồm Train → Dev → Test; `EDA/vibird_eda.ipynb` gồm Train → Dev.
Cell đầu của ViSpider chạy độc lập để xem số record/database theo split, giải thích
bảy trường JSON (gồm `query`) và hiển thị mẫu; đổi `OVERVIEW_SPLIT` để chọn tập.
Mỗi split bắt đầu bằng bảng tổng quan và các biểu đồ database: phân bố số bảng,
xếp hạng số bảng và xếp hạng số câu hỏi theo database. Boxplot chỉ giữ ở mục
so sánh chung, không lặp lại cho từng split.
Biểu đồ xếp hạng hiển thị top 20 nếu split có hơn 20 database, đồng hạng sắp theo `db_id`.
Mục `So sánh các tập dữ liệu` ngang cấp với các split có bảng tổng quan chung,
histogram đặt cạnh nhau với cùng thang đo và tỷ lệ phần trăm, boxplot chung,
và đường tỷ lệ tích lũy số câu hỏi/database. Các hình này lưu riêng tại
`EDA/figures/<dataset>/comparison/` và hiện ngay dưới cell vẽ.
Cài thư viện bằng `uv sync --group eda`, chọn kernel Python của `.venv`, rồi
chạy từ trên xuống. ViSpider đọc schema JSON, loại bảng nội bộ `sqlite_` và
không tính mục cột đặc biệt `*`.

Các hàm dùng lại được import từ module trong `EDA/`, không định nghĩa trong notebook:

- `figure_style.py`: palette, cấu hình figures4papers và xuất PNG/PDF kèm hình inline.
- `database_analysis.py`: đọc schema SQLite qua executor và chọn đúng split.
- `database_plots.py`: histogram số bảng, xếp hạng database, boxplot chung và đường tích lũy.
- `query_analysis.py` / `query_plots.py`: phân tích câu hỏi/SQL và vẽ tám nhóm biểu đồ.

Notebook giữ phần đọc dữ liệu, bảng thống kê, lời giải thích và lệnh gọi biểu đồ,
ví dụ `database_plots["tables"]("train")` hoặc `query_plots["components"]()`.
Sau khi sửa module, chọn **Restart Kernel → Run All** để nạp lại hàm mới.

Phần câu hỏi và SQL bổ sung tám nhóm phân tích cho từng split:

1. Tỷ lệ nhãn `sql_class` có sẵn.
2. Tỷ lệ xuất hiện các thành phần SQL (WHERE, JOIN, GROUP BY, HAVING…).
3. Số bảng vật lý khác nhau được SQL tham chiếu.
4. Số JOIN và độ sâu truy vấn con/CTE, đặt cạnh nhau.
5. Độ dài câu hỏi Anh/Việt theo ký tự, đặt cạnh nhau.
6. Độ dài SQL theo token lexer SQLGlot SQLite, không phải token LLM.
7. Số câu hỏi tiếng Việt khác nhau trong mỗi nhóm chuỗi SQL giống hệt nhau
   trên cùng database. Mỗi split đếm số nhóm; khi so sánh dùng tỷ lệ nhóm.
8. Heatmap `database × sql_class`, chuẩn hóa mỗi hàng thành 100% và chia trang
   tối đa 20 database để không bỏ sót database.

Mỗi hình có đoạn giải thích ngay trước cell vẽ và nhận xét dựa trên dữ liệu hiện tại
ngay sau hình. Khi thay dữ liệu, cần kiểm tra và cập nhật lại nhận xét; chạy notebook
không tự viết lại phần này. Mục so sánh dùng chung danh mục,
khoảng chia và thang đo giữa các split. Thành phần SQL được so sánh bằng heatmap:
hàng là thành phần, cột là split, mỗi ô ghi tỷ lệ và dùng chung thang màu 0–100%.
Nhãn cột ghi số SQL phân tích được/tổng số; N/A khác với 0%. Các thành phần có thể
đồng xuất hiện nên tổng tỷ lệ không nhất thiết bằng 100%. Heatmap loại SQL theo
database được xem tại từng split, không vẽ lặp ở mục so sánh.
Bảng ví dụ giữ nguyên câu hỏi/SQL để đối chiếu cách diễn đạt.

`EDA/eda_utils/query_analysis.py` phân tích AST bằng SQLGlot, không thực thi hay sửa gold SQL.
Bí danh/CTE không được đếm như bảng vật lý mới; self-JOIN vẫn chỉ có một bảng gốc
nhưng có phép JOIN. Độ sâu truy vấn ngoài là 0; truy vấn con và định nghĩa CTE thêm
một mức, nhánh UNION không tự thêm mức. `EDA/eda_utils/query_plots.py` dùng chung các hàm vẽ.
ViSpider test có toàn bộ `sql_class` rỗng, được hiển thị là “Chưa có nhãn”, không
tự suy ra nhãn thay thế. Record parser lỗi vẫn được giữ và báo rõ; biểu đồ cấu trúc
chỉ dùng SQL phân tích được và ghi mẫu số. Bảng kiểm tra độ phủ có ở đầu notebook.

`EDA/vibird_eda.ipynb` thống kê database/câu hỏi từ JSON và số bảng/cột từ SQLite
ở `data/bird/<split>_databases/`. ViBIRD không kèm schema JSON như ViSpider:
nếu thiếu SQLite, bảng thống kê ghi NA và biểu đồ số bảng báo rõ split thiếu,
không dùng database của split khác hoặc dữ liệu một phần để thay thế.
Tải đầy đủ bằng `EDA/download_vibird.ipynb`. Nếu chỉ cần SQLite dev, dùng
`uv run python scripts/download_data.py --only bird`.

Biểu đồ tuân theo [figures4papers](https://github.com/ChenLiu-1996/figures4papers):
font sans-serif, palette và bố cục theo hướng dẫn upstream; notebook xuất PNG
300 DPI và PDF vào `EDA/figures/<dataset>/<split>/` (không đưa vào git).
Để lưu bộ mẫu tham khảo cục bộ:

```bash
git clone --depth 1 https://github.com/ChenLiu-1996/figures4papers.git third_party/figures4papers
```

Cập nhật khi cần bằng `git -C third_party/figures4papers pull --ff-only`.
Bản clone chỉ để tham khảo; chạy notebook không cần kết nối tới repo này.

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
