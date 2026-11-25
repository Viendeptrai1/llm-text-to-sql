# vitext2sql

Phạm vi hiện tại là **SFT trực tiếp trên ViBIRD với câu hỏi và evidence tiếng Việt**,
dùng `Qwen/Qwen2.5-Coder-7B-Instruct`. Đầu vào gồm schema SQLite, toàn bộ mô tả
cột có sẵn của database, evidence và câu hỏi; đầu ra là gold SQL. Schema, tên cột,
giá trị và mô tả CSV giữ nguyên tiếng Anh. Máy GPU cloud hiện không khả dụng;
hướng chạy SFT chuyển sang **Modal A100 80 GB**, đã đạt smoke GPU và recovery; chưa chạy full. Xem
[kế hoạch fine-tuning](notebooks/train/ke-hoach-fine-tuning.md) và
[checklist](notebooks/train/checklist.md).

`exec_feedback` là phương pháp lúc suy luận, được báo cáo riêng. Thí nghiệm SFT
này không tạo trajectory SQL sai → feedback → SQL sửa và không sinh SQL tổng hợp
rồi lọc bằng thực thi để huấn luyện.

Mục tiêu thực nghiệm là so sánh nhiều mô hình và nhiều phương pháp để chọn ra tổ hợp tốt nhất.

## Hiện trạng

| Thành phần | Trạng thái |
|---|---|
| Tải dữ liệu ViBIRD và database BIRD gốc | Xong |
| Thực thi SQL trên SQLite chỉ đọc, timeout tùy chọn | Xong; SFT mới chọn `--timeout none` |
| Chấm Execution Accuracy (EX), phân tích theo độ khó và loại SQL | Xong |
| Baseline zero-shot | Có kết quả lịch sử; cần baseline tiếng Việt trên 551 tune với cùng prompt toàn bộ mô tả, backend và lượng tử hóa của SFT |
| Phục vụ mô hình bằng vLLM | Chạy trên Colab L4 (`scripts/colab_setup.sh`, `scripts/vllm_cmd.py`); script Modal đã viết, chưa deploy |
| Phương pháp tự sửa bằng phản hồi thực thi (`exec_feedback`) | Có kết quả inference lịch sử; không thuộc pipeline SFT trực tiếp lần này |
| Chuẩn bị dữ liệu để fine-tune | Gói `data/processed/vibird_sft_vi/` đã hoàn thành: 8.162 train, 551 tune, toàn bộ mô tả cột có sẵn |
| SFT QLoRA tiếng Việt | Đã đạt CPU preflight remote, smoke 7B trên A100 80 GB và recovery từ backup; chưa chạy full hoặc chấm dev |

[Bảng tổng hợp EX theo mô hình, phương pháp và bộ dữ liệu](docs/ket-qua-dev-test.md)
nằm ở đầu báo cáo; dấu — chỉ các cấu hình chưa chạy.

## Dữ liệu

| Bộ | Nguồn | Split | Ghi chú |
|---|---|---|---|
| [ViBIRD](https://huggingface.co/datasets/hoadm/vibird) | Câu hỏi/evidence tiếng Việt cho SFT hiện tại; trường tiếng Anh giữ làm nguồn đối chiếu | train 9.428 · dev 1.534 | Dev có nhãn độ khó; train/tune không có nhãn này |

ViBIRD trên Hugging Face chứa câu hỏi và SQL chuẩn. SQLite và CSV mô tả cột lấy
từ [BIRD](https://bird-bench.github.io/). Gói SFT tiếng Việt đã dịch 5 evidence
tiếng Anh cần bổ sung từ nguồn. Khi thiếu evidence gốc, prompt ghi
`Không có thông tin.` và không tự thêm facts CSV. Các mô tả cột có sẵn được đưa
đầy đủ vào prompt, giữ nguyên ngôn ngữ nguồn.

`data/processed/vibird_sft_en/` là đầu ra kiểm tra và sàng lọc nguồn tiếng Anh,
vẫn cần cho provenance và quá trình đóng gói tiếng Việt. Đây không phải tập
huấn luyện hiện tại; kết quả inference tiếng Anh lịch sử được giữ đúng nhãn.

Database BIRD train khoảng 32 GB sau khi giải nén. Nếu chưa có, tải thêm bằng `--bird-train` trên máy đủ ổ đĩa; xử lý toàn tập nên chạy trên cloud.

### Dữ liệu trên Kaggle

Dữ liệu, kể cả BIRD train, đã được đưa lên Kaggle dataset riêng tư:

| Dataset | Nội dung |
|---|---|
| `phanvin/vits-bird` | `vibird/` (câu hỏi), `bird/dev_databases/`, `bird/train_databases/` (kèm `train_tables.json` và các file `database_description/*.csv` mô tả cột) |

Kaggle cần rất lâu để xử lý dataset có nhiều file CSV: `vits-bird` mất khoảng một giờ sau khi upload xong mới dùng được, và trong lúc đó API trả lỗi 403 như thể dataset không tồn tại.

Trên một phiên Kaggle có gắn dataset:

```bash
source scripts/kaggle_data.sh                     # BIRD dev
WITH_BIRD_TRAIN=1 source scripts/kaggle_data.sh   # thêm BIRD train (32 GB)
```

Script chép database từ dataset sang ổ cục bộ của máy Kaggle rồi đặt `VITS_DATA_DIR`. Phải chép vì truy vấn đọc thẳng từ thư mục dataset gắn vào (`/kaggle/input`) chậm đến mức `--method gold` trên ViBIRD dev chỉ đạt 80,4% (300 câu gold quá 30 giây). Sau khi chép sang ổ cục bộ thì đạt 99,87% như trên máy cá nhân. Thời gian chép đo được: BIRD dev khoảng 1 giây, BIRD train khoảng 4 phút.

Biến `VITS_DATA_DIR` cho code biết thư mục dữ liệu khi nó không nằm ở `data/`.

### Dữ liệu cho Colab

Dữ liệu ViBIRD và database BIRD dev, train có trong dataset riêng tư `kotorii1/vits-data` trên Hugging Face. Máy Colab tải dữ liệu bằng `bash scripts/colab_setup.sh`, nhanh hơn nhiều so với tải BIRD từ server gốc.

### Dùng tập nào cho việc gì

| Tập | Vai trò |
|---|---|
| ViBIRD train | chia thành `tune` và `fit` (xem dưới) |
| `tune` | chọn mô hình, thiết kế và tinh chỉnh phương pháp (bộ phản hồi thực thi, prompt) |
| `fit` | dữ liệu fine-tune, nguồn ví dụ few-shot |
| ViBIRD dev | **chỉ để báo cáo**, chạy một lần sau khi đã chốt phương pháp |

`tune` gồm trọn một số database của tập train, nên giống dev ở chỗ mô hình chưa từng thấy schema đó, và không bao giờ được dùng để huấn luyện. Chọn database bằng seed cố định; trong 200 seed, giữ seed cho phân bố loại SQL (`sql_class`) gần với toàn bộ tập train nhất.

Câu nào không chấm được bằng thực thi thì bị loại khỏi cả hai tập con và được liệt kê kèm lý do:

| Lý do | ViBIRD train |
|---|---|
| SQL chuẩn lỗi hoặc chạy quá 30 giây (`--method gold`) | 479 |
| SQL chuẩn đọc một bảng không có dòng nào: câu SQL nào trả về rỗng cũng "đúng" | 25 |
| SQL chuẩn lọc theo giá trị mà database lưu ở dạng khác (hoa thường, khoảng trắng, dấu câu, dấu, hoặc nằm trong giá trị dài hơn: `'Little Mermaid'` so với `'The Little Mermaid'`), nên đáp án rỗng sai lý do | 103 |

Hai lý do sau do `scripts/check_gold.py` phát hiện. Câu hỏi về thứ database thật sự không có (đáp án rỗng là đúng) thì được giữ lại. Dev không bao giờ bị lọc.

| | `tune` | `fit` | Bị loại |
|---|---|---|---|
| ViBIRD train | 551 câu, 7 database | 8.270 | 607 |

Gói SFT tiếng Việt lấy 8.162 mẫu đã sàng lọc thuộc `fit`; `tune` giữ đủ 551 ID.

Danh sách nằm trong `splits/vibird_train.json` và được commit cùng code. Tạo lại bằng `uv run python scripts/make_splits.py` (đọc kết quả `--method gold` trên tập train nếu có). Chạy trên một tập con:

```bash
uv run vits-run --dataset vibird --split train --subset tune --lang vi --model qwen2.5-coder-7b --method zero_shot --column-descriptions data/processed/vibird_sft_vi/metadata.jsonl --tag vi-full-descriptions
```

Kết quả tiếng Việt nằm trong `outputs/vibird-train.tune-vi/...`; thư mục `-en` giữ kết quả đối chứng tiếng Anh riêng.

## Cài đặt

Cần [uv](https://docs.astral.sh/uv/) và Python 3.11 trở lên.

```bash
uv sync
```

### Đồng bộ code local → SSH

Local là nơi sửa code; SSH chỉ nhận **bản đã commit** để chạy. Công cụ gửi
archive từ Git, không clone đè lên thư mục chuẩn bị dữ liệu và không tự
commit/push Git. Push commit lên Git remote riêng để sao lưu lịch sử.

Thông tin truy cập nằm trong `.env` cục bộ: `ACCOUNT_CLOUD="ssh user@host -p PORT"`
và `PASS` (có thể để trống nếu SSH agent/key dùng được). Không đưa `.env` lên Git.
`configs/sync.json` giữ đường dẫn đích và fingerprint khóa máy chủ đã xác minh;
khi đổi máy chủ phải xác minh fingerprint qua kênh tin cậy trước khi cập nhật.

Chạy ở local:

```bash
uv run --group sync python scripts/sync_code.py check
# Rà soát và commit các thay đổi liên quan trước khi push; không tự gom git add .
uv run --group sync python scripts/sync_code.py push
```

`check` chỉ đọc và báo `local_commit`, `current_commit`, `in_sync`. Lệnh trả mã
khác 0 nếu local còn thay đổi, chưa có release, SSH khác commit hoặc trạng thái
SSH không an toàn. `push` từ chối nếu có file Git đã sửa hoặc file chưa theo dõi;
không gửi bản working tree dở dang.
Chỉ các thư mục source/config/test/notebook/tài liệu và file cấu hình gốc đã
cho phép được xuất. Không chuyển `data/`, `outputs/`, môi trường, cache,
checkpoint hoặc secret; file không an toàn trong phạm vi xuất làm lệnh dừng.

Trên SSH, bản code nằm tại `<remote_root>/.code-sync/releases/<commit>/`;
`current` trỏ tới bản đang dùng. Mỗi release có manifest hash/quyền file
để phát hiện sửa tay. Chuyển `current` là thao tác nguyên tử; giữ nguyên bản
cũ, và từ chối đồng bộ nếu code đang dùng bị sửa hoặc có file lạ. Mỗi release
liên kết `data/` và `outputs/` về thư mục dùng chung; không ghi đè nội dung đó.
Đây là bản xuất từ Git, không phải Git checkout trên SSH.

Sau khi publish thành công, mở terminal SSH và kích hoạt:

```bash
. /data/huynq/data/vibird-prep.TW5eQvNT/.code-sync/env.sh
"$UV_PROJECT_ENVIRONMENT/bin/python" -c "from vitext2sql.data import ROOT; print(ROOT)"
```

Script kích hoạt chuyển tới **đường dẫn release cụ thể**, đặt `PYTHONPATH`,
`VITS_DATA_DIR`, `UV_PROJECT_ENVIRONMENT` và `VITS_GIT_COMMIT`. Nhờ vậy môi
trường dùng chung không import nhầm source cũ, và provenance ghi đúng commit.
Nó không cài dependency, không sao chép secret và không khởi chạy GPU.
Chạy lại `check` trước mỗi run; không sửa code bên SSH. Terminal/kernel đã
mở trước đó không tự chuyển phiên bản: tạo phiên mới từ release khi muốn dùng
code mới. Kết quả lớn/checkpoint phải sao lưu riêng, không đồng bộ ngược tự động.

### Phase 1 — Tải dữ liệu và khám phá dữ liệu

Thứ tự notebook: [tải ViBIRD](notebooks/EDA/download_vibird.ipynb), rồi
[khám phá ViBIRD](notebooks/EDA/vibird_eda.ipynb).

```bash
uv run python scripts/download_data.py
```

Lệnh tải tạo thư mục `data/` (không đưa vào git). Mặc định chỉ tải database BIRD dev; thêm `--bird-train` nếu cần database train.

Để tải đầy đủ phục vụ EDA, chạy các cell của `notebooks/EDA/download_vibird.ipynb` từ trên xuống. Notebook dùng lại script tải, luôn lưu vào `data/` ở gốc dự án và kiểm tra từng database được tham chiếu trong JSON sau khi tải. BIRD train cần hàng chục GB sau giải nén, cộng dung lượng ZIP và giải nén tạm. Nếu chỉ cần JSON, dùng `uv run python scripts/download_data.py --only vibird`.

Cell tải ViBIRD hiển thị stdout/stderr trực tiếp và nối log vào
`outputs/downloads/vibird.log`. Nếu tiến trình thất bại, thông báo chứa các dòng
lỗi cuối; đọc lỗi gốc thay vì chỉ dựa vào mã thoát. Giữ file `.part` để tiếp tục
tải khi máy chủ hỗ trợ HTTP Range.

Notebook `notebooks/EDA/vibird_eda.ipynb` giới thiệu Train và Dev riêng, rồi đặt các
biểu đồ ở phần so sánh để không vẽ lặp. Các hàm phân tích và vẽ nằm trong
`notebooks/EDA/eda_utils/`; notebook chỉ nạp dữ liệu, hiển thị bảng, giải thích và gọi hàm.
Cài thư viện bằng `uv sync --group eda`, chọn kernel Python của `.venv`, rồi
chạy từ trên xuống. `VITS_DATA_DIR` có thể trỏ đến thư mục dữ liệu khác `data/`.
Cell nạp thư viện tự tải lại các module `eda_utils` đã có trong kernel, để dùng
đúng phiên bản mới khi chạy lại notebook mà không phải khởi động lại kernel.

Mười hình trong phần so sánh:

1. Phân bố số bảng và số cột trong một database.
2. Kích thước file SQLite theo MB trên trục logarithm.
3. Số câu hỏi theo database: top 20 Train và toàn bộ Dev.
4. Độ phủ file CSV mô tả bảng và trường `column_description` của cột.
5. Tình trạng evidence tiếng Anh.
6. Độ khó `simple`, `moderate`, `challenging` của Dev; Train không có nhãn.
7. Số bảng vật lý khác nhau được mỗi câu SQL truy vấn.
8. Tỷ lệ xuất hiện các thành phần SQL, như `WHERE` và `JOIN`.
9. Độ dài câu hỏi tiếng Anh theo ký tự, không phải token LLM.
10. Trạng thái thực thi SQL chuẩn từ kết quả kiểm tra đã lưu.

Mỗi hình có đoạn giải thích ngay trước cell vẽ, hiển thị trực tiếp trong output
và lưu PNG 300 DPI cùng PDF vào `notebooks/EDA/figures/vibird/comparison/`. Các tỷ lệ
được tính riêng theo tập; SQL lỗi parser không bị thay bằng số 0. Tên bảng, cột
và nội dung mô tả giữ nguyên theo BIRD. Mục cuối cho phép chọn một database và
một bảng để xem schema, câu hỏi mẫu và CSV mô tả.

Đối chiếu mô tả bắt đầu bằng tên file CSV và tên bảng, không phân biệt hoa
thường. File khác tên chỉ được gợi ý khi tập tên cột khớp duy nhất; bảng, cột
hoặc dòng CSV không đối chiếu được được báo riêng. `column_description` không
rỗng chỉ cho biết có nội dung, không đảm bảo mô tả đầy đủ. Các dấu `(no evidence)`
và `Không có bằng chứng.` được tính là không có evidence; biểu đồ này không đánh
giá chất lượng bản dịch.

Biểu đồ thực thi đọc `outputs/gold_check/vibird_<split>.jsonl`, không tự chạy
SQL. Nếu file hoặc bản ghi thiếu, kết quả được ghi là chưa kiểm tra; id trùng
và database không khớp được báo riêng. Các file đã lưu không ghi cấu hình hay
nguồn gốc lần chạy; phiên bản hiện tại của `scripts/check_gold.py` dùng timeout
30 giây. Kết quả rỗng không tự động là sai.

`database_analysis.py` đọc schema SQLite qua executor; `database_plots.py` vẽ
quy mô database; `query_analysis.py` và `query_plots.py` phân tích, vẽ SQL;
`vibird_quality.py` xử lý mô tả, evidence, độ khó và kết quả thực thi đã lưu.
`figure_style.py` áp dụng palette figures4papers và xuất hình. Nếu thiếu SQLite,
schema được báo thiếu và không thay bằng database của tập khác. Tải đầy đủ bằng
`notebooks/EDA/download_vibird.ipynb`; nếu chỉ cần SQLite dev, dùng
`uv run python scripts/download_data.py --only bird`.

Biểu đồ tuân theo [figures4papers](https://github.com/ChenLiu-1996/figures4papers):
font sans-serif, palette và bố cục theo hướng dẫn upstream; notebook xuất PNG
300 DPI và PDF vào `notebooks/EDA/figures/vibird/comparison/` (không đưa vào git).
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

Kết quả mong đợi: ViBIRD dev khoảng 99,9% (hai câu SQL chuẩn của BIRD chạy quá 30 giây nên bị tính là sai).

### Phase 2 — Dữ liệu SFT tiếng Việt

Gói hiện tại đã được chuẩn bị ở `data/processed/vibird_sft_vi/`: **8.162 mẫu
train và 551 mẫu tune**. Mỗi hội thoại có schema toàn database, toàn bộ mô tả
cột có sẵn bằng tiếng Anh, evidence/câu hỏi tiếng Việt và gold SQL ở vai trò
`assistant`. Evidence thiếu được ghi `Không có thông tin.`; không bịa mô tả
hoặc thêm facts CSV vào evidence.

Mở [05 — Gói SFT tiếng Việt](notebooks/data_preparation/05_chuan_bi_sft_tieng_viet.ipynb)
để xem dữ liệu, evidence, mô tả và token. Notebook mặc định đọc gói đã lưu;
tạo lại và xác minh sâu SQLite nên chạy trên cloud.

| Tệp trong `data/processed/vibird_sft_vi/` | Nội dung |
|---|---|
| `train.jsonl`, `tune.jsonl` | Hội thoại dùng cho huấn luyện và validation; mỗi dòng chỉ có `messages` |
| `train_index.jsonl`, `tune_index.jsonl` | ID, database, nguồn evidence, sửa SQL đã xác minh và hash prompt |
| `metadata.jsonl` | Mô tả cột dùng chung cho prompt huấn luyện/đánh giá; quy tắc CSV nguồn không được tự thêm vào evidence tiếng Việt |
| `review.jsonl` | Bản trùng, xung đột hoặc literal cũ cần xem lại; không tự thêm vào train |
| `fit_exclusions.jsonl` | 108 ID thuộc `fit` chính thức không vào train và lý do tương ứng |
| `clean_outside_fit.jsonl` | 106 mẫu sạch theo kiểm tra nguồn nhưng ngoài `fit`; không đưa vào train |
| `fit_exclusions_summary.json` | Tổng hợp lý do và dấu nhận dạng của hai danh sách trên |
| `manifest.json` | Hash nguồn, code, SQLite và đầu ra; số mẫu theo split |
| `*_token_lengths_qwen.jsonl`, `token_audit_qwen.json` | Độ dài prompt, đáp án, toàn hội thoại theo từng ID và tổng hợp |
| `README.md` | Hướng dẫn dùng gói và tái lập |

Train chỉ lấy giao giữa `fit` chính thức và mẫu đã qua sàng lọc. 106 mẫu ngoài
`fit` và 108 mẫu bị loại khỏi `fit` là provenance đã được lưu, không phải yêu cầu
đóng gói lại. Tune giữ đủ ID chính thức; không dùng tune hay Dev để cập nhật
trọng số. Dữ liệu gốc, SQLite, CSV và `splits/vibird_train.json` không bị ghi đè.
SQL qua các bước kiểm tra vẫn có thể sai nghĩa; gói không chứng nhận mọi câu SQL
hoặc evidence đều hoàn hảo.

Xác minh sâu bằng `read_vietnamese_sft(ROOT, DATA_DIR)` trên cloud sẽ đọc toàn bộ
SQLite. `peek_vietnamese_sft_manifest(DATA_DIR)` chỉ kiểm tra manifest để hiển thị,
không thay thế xác minh sâu. Ví dụ từ gốc repo trên cloud:

```bash
uv run --group eda python -c "from pathlib import Path; from vitext2sql.data import DATA_DIR; from notebooks.data_preparation.vietnamese_sft import read_vietnamese_sft; print(read_vietnamese_sft(Path.cwd(), DATA_DIR)['counts'])"
```

Đếm lại token của gói tiếng Việt khi thay tokenizer, template hoặc dữ liệu:

```bash
uv run --with "transformers>=4.45,<5" --with jinja2 python -m notebooks.data_preparation.token_audit_vi
```

Token audit không tải trọng số và không dùng GPU. Trainer `vits-train` đã tái sử
dụng prefix mask/padding, chỉ tính loss trên SQL/fence/EOS. Đã smoke model nhỏ
trên CPU qua train/save/reload/resume. Qwen 7B NF4/bf16 cũng đã đạt smoke A100
và recovery; xem [checklist](notebooks/train/checklist.md). Chưa chạy full/dev.

**Chính sách chấm SQL của thí nghiệm SFT mới:** không giới hạn thời gian thực
thi, cho cả gold và prediction. Dùng `--timeout none` khi tạo run; config/metrics
lưu `sql_timeout_s: null`. Ví dụ base matched trên tune (chỉ chạy khi đã chuẩn
bị và được phép dùng mô hình):

```bash
uv run vits-run --dataset vibird --split train --subset tune --lang vi --model qwen2.5-coder-7b --method zero_shot --column-descriptions data/processed/vibird_sft_vi/metadata.jsonl --timeout none --tag vi-full-descriptions-no-sql-timeout
```

`vits-eval` và `vits-analyze` không chỉ định timeout sẽ kế thừa policy trong
`run_config.json`; có thể chọn rõ `--timeout none`. Giá trị số dương vẫn dùng
ngân sách hữu hạn cho các cấu hình khác. Run cũ không có policy giữ fallback
30 giây; không sửa nhãn kết quả cũ hoặc gộp làm đối chứng cùng protocol. Đổi
timeout khi resume generation phải dùng tag mới. SQL elapsed vẫn được ghi;
timeout rate là N/A khi không bật deadline. HTTP timeout của LLM và giới hạn
output token không thay đổi. Nếu dừng process chấm thủ công, lượt chấm chưa hoàn
tất, không gọi là SQL timeout hay EX hoàn chỉnh.

#### Thu thập metadata trước train bằng CPU

`vits-prepare-run` chuẩn bị metadata và audit mask, **không tải trọng số 7B,
không train và không chạy SQL**. Recipe đã khai báo nằm ở
[`configs/sft_qwen25_coder_7b_vi.yaml`](configs/sft_qwen25_coder_7b_vi.yaml).
Nhóm `preflight` dùng Transformers 4.57.6/tokenizers 0.22.2 để khớp token audit;
nhóm này chỉ phục vụ audit; train/GPU dùng nhóm `train` đã được smoke riêng.

Khi local còn thay đổi chưa commit, chỉ chạy kiểm tra có nhãn inspection:

```bash
uv run --group preflight vits-prepare-run --inspect
```

Lệnh kiểm tra hash nguồn/gói/split, toàn bộ record train/tune, template, prefix,
EOS, labels và padding; lưu 20 target được decode, có mẫu dài nhất. Nó không
truncate mẫu vượt context hoặc ghi lại dataset. Tokenizer được tải đúng revision;
thêm `--local-files-only` nếu đã có cache. Inspection mặc định không đọc/hash
SQLite; thêm `--verify-sqlite` khi muốn kiểm tra cả bytes database.

**Local ngày 24/11/2026:** đã lấy đầy đủ snapshot QA v4 (14 file) từ SSH,
đối chiếu report/output SHA-256 và thay cả thư mục nguồn, không trộn QA v3/v4.
Bản cũ giữ ở `data/archives/vibird_sft_en-before-v4-20261124T023436Z/`.
Train/tune/manifest Việt không đổi bytes. Data plan hiện `READY`: 88 file,
32.526.510.122 byte. Audit inspection CPU đầy đủ có SQLite hash đã đạt,
0 lỗi mask/EOS/context/truncate; lượt CPU này không load model. Smoke GPU riêng đã đạt.
Chi tiết/artifact ở [checklist](notebooks/train/checklist.md).

Mỗi lần chuẩn bị mới tạo run/attempt riêng dưới
`outputs/training/vibird-vi/qwen2.5-coder-7b/`; CLI in đường dẫn thực tế:

- `run.json`: config đã resolve, schedule dự kiến từ số mẫu thật, code/data/model
  và tokenizer digests; binding bất biến, không phải kết quả training.
- `mask_examples.json`: các target SQL/fence/EOS và thông tin mask/padding để xem tay.
- `attempts/<attempt_id>/attempt.json`: thời điểm, môi trường/packages, CPU/RAM/disk,
  GPU/driver nếu đọc được, nguồn resume và quan sát model.

Không có model đã load thì trainable count/base-frozen là `null` kèm lý do;
không có CUDA/GPU quan sát được thì ghi chưa xác minh. Snapshot không import
Torch để khởi tạo CUDA; nếu trainer đã load Torch, collector có thể đọc build
CUDA và khả năng bf16 khi CUDA đã được khởi tạo. Không dump `.env`, toàn bộ
environment, token hay tensor weights.

Bỏ `--inspect` chỉ khi code đã commit sạch hoặc là release SSH có manifest
hợp lệ. Chế độ này luôn kiểm tra hash SQLite, nhưng vẫn chỉ **chuẩn bị metadata**,
không chứng minh model vừa VRAM hoặc sẵn sàng full training. Các kết quả
inspection không được gọi là run train chính thức.

Trainer `vits-train` dùng `record_model_metadata` trong `vitext2sql.run_metadata`
để ghi số tham số thực, paired LoRA targets và xác nhận base frozen.
`write_checkpoint_manifest` chỉ inventory/bind checkpoint đã lưu, không lưu hay
nạp optimizer/model. Muốn thêm attempt resume, khôi phục checkpoint đầy đủ vào
đúng thư mục run rồi dùng cả `--run-dir` và `--resume-from`; `vits-prepare-run`
chỉ kiểm tra binding/checksum. `vits-train` bên dưới mới nạp state để train tiếp.
Sai code/data/config hoặc checkpoint thiếu/sửa/thuộc run khác đều bị từ chối.

Metadata/checkpoints trong `outputs/training/` không đưa vào Git; cần backup
riêng ngoài runtime. Công cụ này không thay thế trainer, backward smoke và
save/reload/resume thực tế trong checklist.

#### Trainer QLoRA và checkpoint/resume

`vits-train train` dùng PyTorch + PEFT trực tiếp, không dùng TRL/Datasets.
Mỗi update tối ưu tổng NLL chia tổng supervised token của **cả accumulation
window**, kể cả batch dư. Qwen chỉ chiếu logits tại vị trí dự đoán target,
không cấp phát logits cho toàn schema 13k token; gradient vẫn đi qua context.
Không tự cắt schema, descriptions hoặc SQL khi thiếu context/VRAM.

Nhóm `train` đã lock: PyTorch 2.9.1, Transformers 4.57.6/tokenizers 0.22.2,
PEFT 0.17.1, Accelerate 1.11.0, bitsandbytes 0.48.2 (Linux), TensorBoard 2.20.0.
Đã kiểm tra stack CPU Windows riêng tại `D:/vits-envs/train-cpu`; tương thích
CUDA/NF4/bf16 trên A100 đã đạt smoke và recovery. Không nâng cấp env chuẩn bị dữ liệu tại chỗ.

Trên máy Linux chạy train, sau khi chọn đúng commit/release sạch:

```bash
export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/vits-train"
uv sync --frozen --group train
uv run --frozen --group train vits-train --help
```

Các lệnh dưới là ví dụ gọi trainer trực tiếp trên Linux; Modal dùng dispatcher
ở mục sau. `VITS_DATA_DIR` phải đủ gói Việt, QA đúng hash và SQLite; máy train không tự thấy đường dẫn
SSH. `VITS_BACKUP_DIR` phải là ổ/mount bền vững đã xác minh, ngoài source/output;
một thư mục có tên Drive trên ổ tạm không chứng minh dữ liệu sẽ còn khi mất máy.

```bash
# Smoke GPU riêng: 160 train, phủ 62 DB và chứa mẫu dài nhất; 20 update/warmup 2.
uv run --frozen --group train vits-train train --smoke \
  --data-dir "${VITS_DATA_DIR:?set VITS_DATA_DIR}" \
  --backup-dir "${VITS_BACKUP_DIR:?set durable backup path}"

# Full bắt đầu train adapter sau khi preflight, smoke GPU và recovery đạt.
uv run --frozen --group train vits-train train \
  --data-dir "$VITS_DATA_DIR" --backup-dir "$VITS_BACKUP_DIR"
```

Full bắt đầu train trước; chỉ chấm SQL baseline matched trên đủ 551 tune sau
khi training hoàn tất. SQL của checkpoint SFT vẫn được chấm sau mỗi epoch.
Base/SFT dùng cùng prompt/template/generation config; SQL không có deadline.
Lỗi sinh SQL giữ evaluation ở trạng thái incomplete, không tính là EX. Smoke
chỉ kiểm tra train/tune loss/checkpoint, không chấm toàn bộ SQL EX.

```bash
# RUN_DIR/CHECKPOINT lấy từ artifact thật; giữ --smoke nếu resume/evaluate run smoke.
uv run --frozen --group train vits-train train --smoke \
  --run-dir "${RUN_DIR:?set run directory}" --resume-from "${CHECKPOINT:?set checkpoint}" \
  --data-dir "$VITS_DATA_DIR" --backup-dir "$VITS_BACKUP_DIR"

uv run --frozen --group train vits-train evaluate --smoke \
  --run-dir "$RUN_DIR" --resume-from "$CHECKPOINT" \
  --data-dir "$VITS_DATA_DIR" --backup-dir "$VITS_BACKUP_DIR"
```

Nếu dùng output root tùy chỉnh, lặp lại `--out` khi resume/evaluate. SIGINT/SIGTERM
trong update được hoãn tới ranh giới có checkpoint; hủy generation/SQL giữ epoch
evaluation pending để retry. Không resume từ checkpoint cũ tới step đã tồn tại rồi
ghi đè nhánh lịch sử; dùng checkpoint mới nhất của run bị gián đoạn.

Mỗi attempt có `steps.jsonl`, `events.jsonl`, `eval_loss.jsonl`, TensorBoard.
Checkpoint có adapter/tokenizer, optimizer/scheduler, Python/NumPy/Torch/CUDA RNG
và epoch/data cursor; kiểm tra inventory trước `torch.load(weights_only=True)`.
Giữ hai checkpoint resume gần nhất và pin cuối epoch. Backup gồm cả run identity,
mask, logs và evaluation, không chỉ weights; được đối chiếu hash trước retention.
Sau mất runtime, khôi phục **cả thư mục run** từ backup về đúng output root, rồi
resume checkpoint đã hoàn tất. Base weights tải lại đúng revision, không nằm
trong backup adapter.

Bằng chứng CPU: [summary](outputs/training/diagnostics/cpu-engine-20261123/summary.json),
[step logs](outputs/training/diagnostics/cpu-engine-20261123/steps.jsonl).
Tiny Qwen + LoRA thật chạy 66 update; ngắt ở step 7, process mới tiếp tục tới
66 với adapter/optimizer/scheduler khớp bit với run liên tục. Đây không phải
kết quả ViBIRD. Lượt Qwen 7B/A100 hiện tại được ghi riêng ở mục Modal bên dưới.



#### Xem kết quả fine-tuning và logs đã tải về

Mở [`notebooks/train/ket_qua_fine_tuning.ipynb`](notebooks/train/ket_qua_fine_tuning.ipynb),
chọn kernel có nhóm `eda` (`uv sync --group eda`) rồi **Run All**.
Notebook chỉ đọc artifact local, không tải model, không train và không chạy lại SQL.

- `RUN_DIR` mặc định trỏ tới full run đã tải ở
  `D:/vits-training-archive/20261124T080437815915Z-e465ccb5726243e3bbbea63fc0bf7d5f/`.
  Đổi đường dẫn trong cell đầu hoặc đặt biến môi trường `VITS_TRAIN_ARCHIVE`.
- So sánh base/checkpoint 511/1022 trên tune: EX, SQL chạy được, SQL lỗi,
  số câu được sửa đúng/làm sai và EX theo database. Logs gồm train/tune loss,
  learning rate, gradient norm, thời gian/tốc độ, bộ nhớ GPU và độ dài/padding.
- Dev được tách riêng. Sau khi tải và giải nén kết quả Kaggle, đặt `DEV_DIR`
  hoặc `VITS_DEV_BENCHMARK` tới thư mục chứa `runtime.json`, `base/` và
  `checkpoint-1022/`. Chỉ vẽ dev khi cả hai lượt đã hoàn tất và cùng đầu vào;
  không dùng tỷ lệ tạm trong log hay baseline lịch sử khác cấu hình.
- Mỗi hình hiện trong output của cell, đồng thời xuất PNG 300 DPI và PDF;
  bảng xuất CSV tại `notebooks/train/figures/<run_id>/` (gitignored).


#### Hai endpoint trên máy SSH

Máy `huynq@103.130.211.150:10023` phục vụ hai mô hình độc lập, không chạy thêm
fine-tuning. Cấu hình nằm ở [`configs/cloud_models.json`](configs/cloud_models.json),
server ở [`scripts/serve_cloud_model.py`](scripts/serve_cloud_model.py), service
mẫu ở [`configs/vits-model@.service`](configs/vits-model@.service).

| Mô hình | GPU vật lý | API trên máy SSH | `--served-model` | User service |
|---|---|---|---|---|
| SFT checkpoint 1022 | 2 | `http://127.0.0.1:8002/v1` | `qwen2.5-coder-7b-sft` | `vits-model@sft` |
| Base cùng revision | 3 | `http://127.0.0.1:8003/v1` | `qwen2.5-coder-7b` | `vits-model@base` |

Cả hai dùng weights gốc revision `c03e6d358207e414f1eca0bb1891e29f1db0e242`,
NF4 double quantization, compute fp16, context tối đa 16.384 token. SFT nạp thêm
adapter đã chọn; base không nạp adapter. Không thay bằng checkpoint AWQ.
Backend là Transformers 4.57.6 + PEFT 0.17.1 + bitsandbytes 0.48.2, Torch
2.13.0/cu130 trên T4; đây không phải stack bf16/vLLM của kết quả lịch sử.
Khi đánh giá chính thức, ghi rõ backend/dtype và chạy matched base/SFT;
không ghép số của môi trường khác thành mức tăng do fine-tuning.

Server chỉ hỗ trợ chat văn bản, greedy (`temperature=0`), một đáp án, không
streaming/tools. Dùng `--model qwen2.5-coder-7b` và `--served-model` như bảng.
Mỗi endpoint xử lý lần lượt, vì vậy đặt **`--workers 1`** khi dùng `vits-run`.
Không cắt prompt âm thầm: prompt cộng số token yêu cầu sinh vượt context sẽ bị
từ chối. `/health` cho biết model, adapter hash, GPU và phiên bản runtime;
`/v1/models` cho biết tên model cần truyền.

Từ PC, giữ phiên tunnel sau trong một terminal:

```bash
ssh -N -p 10023 -L 8002:127.0.0.1:8002 -L 8003:127.0.0.1:8003 huynq@103.130.211.150
```

API chỉ bind localhost, không mở cổng model ra Internet. Hai user service được
enable để khởi động khi user manager khởi động. Launcher kiểm tra GPU theo UUID,
không chuyển sang GPU khác và không chiếm GPU đã có tiến trình.
Log và trạng thái xem trên máy SSH:

```bash
systemctl --user status vits-model@sft vits-model@base
journalctl --user -u vits-model@sft -u vits-model@base -f
```

Theo yêu cầu chạy liên tục, hai worker `vits-call@sft` và `vits-call@base` gửi
**request sinh SQL thật mỗi 10 giây/model**, không chỉ gọi health check.
Worker ở [`scripts/call_cloud_model.py`](scripts/call_cloud_model.py), service
ở [`configs/vits-call@.service`](configs/vits-call@.service). Mỗi request dùng
greedy và tối đa 16 token; mỗi model có worker riêng nên gọi đồng thời.
Nếu request lâu hơn 10 giây, worker đợi nó kết thúc, không chồng request hay
tích hàng đợi; lỗi được ghi log rồi thử tiếp. Đây là nhịp inference định kỳ,
không phải giữ GPU ở mức sử dụng 100%.

Hai worker đang enabled, `Restart=always`, không giới hạn thời gian chạy hay
số lần restart. Không có bước tự dừng sau smoke; chỉ dừng theo yêu cầu người
dùng. Request có timeout 120 giây để worker không kẹt vĩnh viễn, nhưng timeout
không kết thúc worker. Xem trạng thái và nhịp gọi:

```bash
systemctl --user status vits-call@sft vits-call@base
journalctl --user -u vits-call@sft -u vits-call@base -f
```

Để chủ động tắt **chỉ việc gọi định kỳ**, giữ model trong VRAM:

```bash
systemctl --user stop vits-call@sft vits-call@base
# Nếu không muốn worker tự chạy lại sau reboot:
systemctl --user disable --now vits-call@sft vits-call@base
# Bật lại khi cần:
systemctl --user enable --now vits-call@sft vits-call@base
```

**Khi đã quyết định dừng để fine-tune hoặc chạy job khác trên GPU 2/3**, dừng
cả worker lẫn endpoint tương ứng rồi kiểm tra VRAM. `systemctl stop` là thao tác
chủ động, không bị chính sách restart tự bật lại trong phiên hiện tại:

```bash
systemctl --user stop vits-call@sft vits-call@base
systemctl --user stop vits-model@sft vits-model@base
nvidia-smi
# Khi đã dùng GPU xong và muốn phục vụ lại:
systemctl --user reset-failed vits-model@sft vits-model@base
systemctl --user start vits-model@sft vits-model@base
systemctl --user start vits-call@sft vits-call@base
```

Nếu muốn cả endpoint lẫn worker không tự chạy sau reboot, dùng
`systemctl --user disable --now vits-call@sft vits-call@base vits-model@sft vits-model@base`.
Các service `gpu-vllm-coder7b`,
`gpu-vllm-coder7b-soak`, `gpu-llm-load`, `gpu-vllm-persistent` cũ đã bị disable;
controller/worker ROMO đã dừng, không xóa dữ liệu hay kết quả ROMO.

File triển khai trên cloud nằm ở `/data/huynq/data/vits-serving/`. Venv riêng
ở `venv/` chứa các package Transformers/PEFT/tokenizer/BNB đã pin; file
`venv/lib/python3.10/site-packages/serving_torch.pth` dùng lại Torch và các
phụ thuộc từ venv cũ `~/.cache/gpu-vllm-manager/venv`. Không xóa venv nguồn
này khi đang dùng endpoint. Weights cache và adapter vẫn còn sau khi stop.
Muốn đổi checkpoint, cập nhật đường dẫn và SHA-256 adapter trong config rồi
restart SFT; server không tự theo checkpoint mới tạo ra.

#### SFT trên Modal — setup ngày 24/11/2026

Đã xác minh profile `huynghiem`, environment `main` và tạo bốn Volume v2:

| Volume | Mount trong job | Mục đích |
|---|---|---|
| `vits-sft-data` | `/opt/vits/data` chỉ đọc | Snapshot gói Việt, nguồn QA và 69 SQLite |
| `vits-sft-runs` | `/opt/vits/outputs` | Run/attempt logs, TensorBoard, checkpoint, predictions |
| `vits-sft-backups` | `/vits-backups` | Bản backup đủ identity/logs/state đã kiểm hash |
| `vits-sft-hf-cache` | `/hf-cache` | Tokenizer và weights đúng revision, dùng lại giữa các job |

App định nghĩa ở [`modal_apps/train_qlora.py`](modal_apps/train_qlora.py), cấu hình
ở [`configs/modal_train.json`](configs/modal_train.json). Đây là batch job riêng,
không dùng/deploy server vLLM. Một function CPU preflight và một function GPU A100 80 GB;
GPU function chạy từng job, container dùng một lần, không giữ GPU chờ request.
Không auto retry. Checkpoint chỉ được retention sau khi backup volume rồi output
volume commit thành công.

GPU chốt cho SFT là `A100-80GB`, không phải `A100` mặc định 40 GB, không fallback
sang L4. Chọn 80 GB để tăng dư địa cho context 13k; không tự tăng batch/LR/rank
hoặc đổi QLoRA. A100 có mức giá khác L4; tốc độ/chi phí phải đo trong smoke,
không suy hệ số tăng tốc từ tên GPU. Base matched và SFT dùng cùng A100.

**Release riêng hiện tại:** `D:/vits-envs/vits-sft-release`, nhánh
`sft-modal-a100-runtime-v2`, commit `d49e0c9093a2bc5a5ed1560945b6af2d143bb09c`.
App [vits-sft-vi](https://modal.com/apps/huynghiem/main/deployed/vits-sft-vi)
đã redeploy bản sửa mount Volume v2. Không deploy từ checkout chính còn dirty.
Snapshot 88 file đã upload và qua CPU preflight remote: 8.162/551, 69 SQLite
verified, 0 lỗi mask/EOS/context/truncate. Smoke A100 80 GB đã hoàn tất 20 update,
có mẫu dài nhất 13.440 token sau pad, 0 OOM/NaN/skip. Đã resume từ backup step
10 lên 20 trên bản sao riêng, không reset LR/data cursor; fresh process reload
sinh và thực thi đúng một SQL tune cố định. Đây là kiểm tra vận hành, không phải
EX của toàn tune/dev và chưa phải full training.
Kết quả/logs ở `outputs/training/diagnostics/modal_smoke_summary.json`,
`modal_smoke_attempt/` và `modal_recovery_result.json`. Source archive đúng SHA
cũng đã backup vào `vits-sft-backups/source-releases/<commit>/`; đã download
readback và đối chiếu hash, không chứa dataset trong source archive.

Runtime chỉ canonicalize các mount anchor data/outputs/backup cố định, không
resolve symlink trong dữ liệu để né guard. SSH publisher mặc định vẫn strict;
Modal truyền canonical shared target đã xác minh và recheck khi publish.
Receipt schema v2 lưu vị trí audit tương đối với output Volume; v1 bị từ chối.
Regression bản sửa: Ruff đạt, 60 passed/117 skipped trên Windows và **177 passed
trên Linux CPU**. Bằng chứng 7B/CUDA đến từ lượt GPU smoke riêng ở trên.

Local dùng SDK Modal 1.6.4 trong env riêng, không chép credentials vào image:

```powershell
$env:UV_PROJECT_ENVIRONMENT = "D:/vits-envs/train-cpu"
uv run --frozen --group train --group modal python scripts/modal_train_job.py status
uv run --frozen --group train --group modal python scripts/modal_train_job.py plan
uv run --frozen --group train --group modal python scripts/modal_train_data.py --plan
```

`setup` là lệnh tạo volume rỗng/idempotent; `plan` chỉ đọc. Các lệnh dưới đây
**là thứ tự pipeline**, có phí storage/image-build/CPU/GPU tương ứng.
Không lặp upload snapshot hoặc deploy app đã có mà chưa kiểm tra trạng thái:

1. Data root local đã đúng QA v4; source chạy dùng release riêng sạch ở trên.
2. Chạy uploader trên máy có đủ data root và Modal profile. Nó chỉ gửi đúng
   14 file gói Việt + 5 nguồn JSON/QA + 69 SQLite; không gửi CSV, `.env`,
   notebook outputs hoặc dữ liệu thừa. READY chỉ ghi sau upload; CPU remote
   phải kiểm lại bytes. Snapshot đã có, kể cả upload dở, sẽ bị từ chối overwrite.
   Review/loại bỏ riêng prefix upload dở trước khi retry, không đổi dataset/hash.
3. Deploy đúng commit, chạy CPU preflight, rồi mới gọi smoke GPU.

```bash
# Tại checkout sạch và máy có data root chuẩn/profile huynghiem.
uv run --frozen --group modal python scripts/modal_train_data.py --upload --data-dir "$VITS_DATA_DIR"
uv run --frozen --group modal python scripts/modal_train_job.py deploy

# SHA của manifest gói Việt hiện tại; không phải tên tùy ý.
SNAPSHOT=867e5303a18397c9a3eb239a111e48f2d0e59eb4dfbe711ffcb6329167e5fda2
uv run --frozen --group modal python scripts/modal_train_job.py preflight --snapshot "$SNAPSHOT" --wait
uv run --frozen --group modal python scripts/modal_train_job.py smoke --snapshot "$SNAPSHOT"
```

Dispatcher gọi function đã deploy bằng `spawn`, in call ID; job không phụ thuộc
terminal còn mở. Dùng `result --call-id ID` để lấy kết quả hoặc xem dashboard.
Không dùng `modal run` tạo nhiều app train song song trên cùng run. CPU receipt
bind source/lock/recipe/data; thiếu hoặc sai receipt bị chặn **trước** spawn GPU.
Runtime kiểm lại source release/DB hashes, không bỏ guard dirty/provenance.

Để resume: action `smoke`/`full` cùng `--run-id` và `--checkpoint-step` từ run
thật; không tự tạo run mới khi checkpoint hỏng. Action `evaluate` cần hai cờ
này và thêm `--smoke` nếu adapter thuộc run smoke. Full tạo adapter mới sau
khi smoke/recovery/base matched được nghiệm thu; không tiếp tục adapter smoke.
Lệnh đầy đủ và trạng thái gate nằm trong checklist.

Qwen public và data upload bằng profile local nên không cần secret HF/SSH cho
app. Không sao chép `.env`, Modal token hoặc SSH password vào code/image.
Đã xác minh A100-SXM4-80GB/bf16 và smoke NF4: peak allocated 20,83 GiB, reserved 30,04 GiB. Chưa đo chi phí/full throughput.

Modal giới hạn một function call tối đa **24 giờ**; đây không phải timeout SQL.
Gold/prediction vẫn `timeout=None`; job có thể cần resume nếu platform dừng.
Volume lưu dữ liệu sau khi job kết thúc và **vẫn tính phí storage**; backup/cache
không tự bị xóa khi GPU tắt. Tham khảo
[Volumes/commit và pricing](https://modal.com/docs/guide/volumes),
[long resumable jobs](https://modal.com/docs/examples/long-training).

### Kiểm tra nguồn tiếng Anh

Các notebook [01](notebooks/data_preparation/01_audit_vibird.ipynb),
[02](notebooks/data_preparation/02_prepare_vibird.ipynb),
[03](notebooks/data_preparation/03_evaluate_vibird.ipynb) và
[04](notebooks/data_preparation/04_thong_ke_record_sft.ipynb) ghi lại kiểm tra và
sàng lọc nguồn trước khi đóng gói tiếng Việt. [Báo cáo xử lý](notebooks/data_preparation/bao-cao-xu-ly-vibird.md)
giải thích các quyết định, evidence và giới hạn kiểm tra. [EDA cuối](notebooks/EDA/vibird_eda_final.ipynb)
đọc snapshot nguồn này, không phải số mẫu train tiếng Việt.

Đầu ra `data/processed/vibird_sft_en/` gồm `clean.jsonl`, `review.jsonl`,
`rejected.jsonl`, hội thoại nguồn `sft.jsonl`, mô tả `column_descriptions.jsonl`,
báo cáo evidence, token và `report.json`. Snapshot này dùng chính sách chọn một
phần mô tả cũ; token tiếng Anh của nó không đại diện cho gói tiếng Việt hiện tại.
Giữ các tệp để truy nguồn, không dùng chúng làm recipe huấn luyện hiện tại.

Kiểm tra evidence nguồn cần `data/vibird/bird_train_original.json`, trích từ
`train/train.json` trong [BIRD Train gốc](https://bird-bench.oss-cn-beijing.aliyuncs.com/train.zip);
`scripts/download_data.py --bird-train` lưu tệp này. Các sửa đổi có căn cứ nằm
trong `curated_repairs.json`, nghi vấn ngữ nghĩa ở `semantic_review.json`, quy tắc
evidence ở `verified_evidence_rules.json`. Chúng chỉ tác động bản xử lý, không
sửa dữ liệu gốc. Notebook 03 đối chiếu SHA-256 nguồn/đầu ra nhưng không băm
SQLite hoặc CSV; không xem dấu vân tay này là xác minh toàn bộ database.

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

Các ví dụ dưới chạy mô hình gốc đã phục vụ, chưa phải mô hình đã fine-tune.
Phát triển cấu hình trên `tune`; Dev chỉ dùng báo cáo sau khi chốt cấu hình.

```bash
uv run vits-run --dataset vibird --split train --subset tune --lang vi --model qwen2.5-coder-7b --method zero_shot --limit 50 --column-descriptions data/processed/vibird_sft_vi/metadata.jsonl --tag vi-full-descriptions
```

Chạy cả tập dev:

```bash
uv run vits-run --dataset vibird --lang vi --model qwen2.5-coder-7b --method zero_shot --column-descriptions data/processed/vibird_sft_vi/metadata.jsonl --tag vi-full-descriptions
```

Mặc định dùng tiếng Việt; ví dụ vẫn ghi rõ `--lang vi` để cố định cấu hình. `--column-descriptions` đưa toàn bộ mô tả có sẵn của database vào prompt; bỏ cờ này để chạy đối chứng không mô tả. `--lang en` chỉ dành cho đối chứng tiếng Anh riêng. `--sample-rows 3` thêm dòng mẫu, `--tag` đặt tên biến thể và `--base-url` đổi endpoint. Khi thay hợp đồng prompt, dùng tag mới, tránh nối kết quả khác cấu hình.

Để benchmark server đang phục vụ `Qwen/Qwen2.5-14B-Instruct-AWQ`, tạo SSH tunnel
đến endpoint của server, rồi dùng `--model qwen2.5-14b-awq --served-model
Qwen/Qwen2.5-14B-Instruct-AWQ --base-url http://127.0.0.1:<port>/v1`. Ví dụ:

```bash
uv run vits-run --dataset vibird --split train --subset tune --lang vi --model qwen2.5-14b-awq --served-model Qwen/Qwen2.5-14B-Instruct-AWQ --base-url http://127.0.0.1:18007/v1 --method zero_shot --workers 4 --column-descriptions data/processed/vibird_sft_vi/metadata.jsonl --tag vi-full-descriptions
```

Server đang dùng bản AWQ, context 4.096 token, `revision=main` và hệ số phạt
lặp 1,05; các lần chạy trước dùng mô hình khác, ngữ cảnh lớn hơn và trọng số
không lượng tử hóa. Kiểm tra prompt cộng số token trả lời có vừa context và
ghi các khác biệt này khi so sánh; không tự khởi động lại server đang chạy.

Kết quả nằm trong `outputs/<dataset>-<split>-<lang>/<model>/<method>/`:

- `predictions.jsonl`: câu SQL sinh ra và phản hồi thô của mô hình
- `results.jsonl`: đúng/sai và lỗi thực thi của từng câu
- `metrics.json`: EX tổng và theo độ khó, loại SQL

Chạy lại cùng lệnh sẽ tiếp tục từ chỗ dừng. Chấm lại một file dự đoán:

```bash
uv run vits-eval outputs/vibird-dev-vi/qwen2.5-coder-7b/zero_shot/predictions.jsonl
```

## Cách chấm điểm

Một dự đoán đúng khi nó chạy được và trả về **cùng tập dòng** với SQL chuẩn. Đây là định nghĩa EX chính thức của BIRD. Hệ quả: không xét thứ tự dòng và dòng trùng, có xét thứ tự cột. Khi so sánh với bài báo khác, cần ghi rõ khác biệt về bộ chấm và tập dữ liệu.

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
  data.py                  nạp ViBIRD thành Example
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

ViBIRD: CC BY-SA 4.0. BIRD: theo giấy phép gốc của BIRD.
