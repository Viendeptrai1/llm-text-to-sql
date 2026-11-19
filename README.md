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
