<div align="center">

<h1><code>vitext2sql</code></h1>

<h3>Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi</h3>

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Dataset](https://img.shields.io/badge/Dataset-ViBIRD-orange)](https://huggingface.co/datasets/hoadm/vibird)
[![Model](https://img.shields.io/badge/Model-Qwen2.5--Coder--7B-0F4D92)](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)
[![Fine-tuning](https://img.shields.io/badge/QLoRA-r%3D16-8BCF8B)](configs/sft_qwen25_coder_7b_vi.yaml)
[![License](https://img.shields.io/badge/ViBIRD-CC_BY--SA_4.0-lightgrey)](https://creativecommons.org/licenses/by-sa/4.0/)

</div>

Đây là mã nguồn và kết quả của tiểu luận chuyên ngành về **Text-to-SQL cho câu hỏi tiếng Việt**: cho một câu hỏi tiếng Việt và một cơ sở dữ liệu SQLite, mô hình ngôn ngữ phải viết câu SQL trả lời đúng câu hỏi đó. Toàn bộ thực nghiệm làm trên **ViBIRD**, bản tiếng Việt của bộ benchmark BIRD, và được chấm bằng **EX (Execution Accuracy)**: câu SQL đúng khi chạy ra cùng tập dòng với SQL đáp án.

Đề tài so sánh hai cách cải thiện một mô hình nhỏ (≤ 10 tỷ tham số) so với cách gọi trực tiếp (zero-shot):

1. **Phản hồi thực thi lúc suy luận.** Chạy câu SQL của mô hình trên database; nếu SQL lỗi hoặc trả về rỗng, gửi lại cho mô hình nội dung lỗi, các giá trị thật có trong database và gợi ý về schema để nó tự sửa. Không cần huấn luyện thêm.
2. **Fine-tuning có giám sát (SFT) bằng QLoRA.** Huấn luyện Qwen2.5-Coder-7B trên 8.162 cặp câu hỏi tiếng Việt và SQL đáp án đã được làm sạch.

Kết quả chính: **phản hồi thực thi đầy đủ tăng EX ở cả ba mô hình (+3,5 đến +5,2 điểm) mà không làm hỏng câu nào**, chỉ tốn thêm khoảng 0,2–0,3 lần gọi mô hình mỗi câu. Cấu hình tốt nhất trong điều kiện đo của mô hình fine-tune là **SFT + phản hồi thực thi, đạt 56,13% EX** trên 1.534 câu ViBIRD dev. Các thí nghiệm đối chứng cho thấy phần cải thiện đến từ *nội dung* của phản hồi: bảo mô hình tự xem lại mà không cho thông tin gì thì không giúp, thậm chí còn làm giảm điểm.

Mọi số liệu và hình dưới đây được tạo bởi các notebook trong [`notebooks/`](notebooks/README.md), từ kết quả đã lưu trong `outputs/`.

<br>

## Kết quả chính

### Độ chính xác của sáu cấu hình chính
<img src="assets/readme/headline_ex.png" width="800">

Mỗi cột là một cấu hình; vạch đen là khoảng tin cậy 95% (Wilson). Cột xanh đậm là cấu hình đề xuất. Hai mô hình gốc và mô hình SFT được đo trong **hai điều kiện khác nhau** (xem [Điều kiện đo](#điều-kiện-đo)), nên so sánh hợp lệ nhất là giữa các cột của cùng một mô hình.

### Bảng benchmark đầy đủ (EX %, ViBIRD dev, 1.534 câu)

| Mô hình | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại có chọn lọc | L3 chỉ báo tín hiệu | L4 phản hồi đầy đủ |
|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | 47,59 | 46,61 | 48,50 | 49,15 | 51,56 |
| Gemma 4 E4B | 51,37 | 53,46 | 53,26 | 54,63 | **56,58** |
| Qwen2.5-Coder-7B SFT (ckpt 1022)† | 52,61 | 51,76 | 52,80 | 52,80 | **56,13** |

† Điều kiện B: prompt có toàn bộ mô tả cột, Transformers NF4/fp16 trên T4, SQL không giới hạn thời gian. Hai hàng trên ở điều kiện A.

Năm mức L0–L4 là một "thang thông tin" về lượng thông tin thực thi mô hình nhận được. L0 sinh SQL một lần. L1 bảo mô hình tự xem lại mọi câu mà không chạy SQL. L2 chỉ xem lại những câu SQL lỗi hoặc trả về rỗng. L3 báo thêm rằng kết quả có dấu hiệu sai. L4 đưa đầy đủ thông báo lỗi, gợi ý giá trị và gợi ý schema. Tất cả đều cho tối đa hai vòng sửa.

<div align="center">

<h3 align="left">Bảng màu EX và token theo mọi mức</h3>
<img src="assets/readme/heatmap_ex_tokens.png" width="800">

</div>

Dòng cuối của mỗi bảng là mức thay đổi khi chuyển từ L0 lên L4: EX tăng +3,97 / +5,21 / +3,52 điểm, đổi lại mỗi câu tốn thêm khoảng 350–465 token.

### Hiệu quả theo mô hình và độ khó
<img src="assets/readme/radar_difficulty.png" width="650">

Mỗi trục là một mô hình kết hợp với một nhóm câu (tổng, simple, moderate, challenging); mỗi nhóm có thang riêng. Đường phản hồi đầy đủ (L4) nằm ngoài cùng ở cả 12 trục, tức tốt nhất ở mọi mô hình và mọi mức độ khó. Đường tự xem lại (L1) thường nằm bên trong đường zero-shot ở hai mô hình Qwen.

<br>

## Vì sao phản hồi thực thi hiệu quả

### Tự xem lại không có thông tin thì làm hỏng câu đúng
<img src="assets/readme/oracle_l1_l4.png" width="800">

"Mức trần" là tỷ lệ câu có ít nhất một lần thử đúng trong quá trình sửa. Ở L1, EX được nộp thấp hơn mức trần: mô hình từng viết đúng rồi tự "sửa" thành sai. Với mô hình SFT, L1 đổi SQL ở 138 câu, trong đó 60 câu vốn đã đúng, nên sửa đúng 8 câu nhưng làm hỏng 21 câu (p = 0,024). Ở L4, EX nộp bằng đúng mức trần: phản hồi chỉ được gửi khi SQL lỗi hoặc rỗng, nên không đụng tới câu đúng, và cả ba mô hình đều làm hỏng **0 câu**.

### Phản hồi cứu được loại lỗi nào
<img src="assets/readme/repairs_by_status.png" width="800">

Trong các câu sai ở lần thử đầu, L4 sửa được 21–34% số câu có SQL lỗi, 14–31% số câu trả về rỗng và 9–22% số câu toàn NULL. Gemma 4 tận dụng phản hồi tốt nhất. Các câu SQL chạy ra dữ liệu nhưng sai nghĩa (nhóm lớn nhất) nằm ngoài tầm của phương pháp, vì khi đó không có tín hiệu thực thi nào để phản hồi.

<div align="center">

<h3 align="left">EX tăng thêm so với chi phí &emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp; EX theo độ khó (L0 → L4)</h3>

<p align="left">
<img align="left" src="assets/readme/gain_vs_tokens.png" width="400">
<img align="left" src="assets/readme/difficulty_l0_l4.png" width="400">
<br clear="all">
</p>

</div>

Bên trái: các điểm L4 nằm cao và về bên trái (tăng nhiều, tốn ít), còn L1 nằm xa bên phải vì tốn gấp đôi token. Bên phải: L4 tăng EX ở cả ba nhóm độ khó; mức tăng lớn nhất thường rơi vào nhóm challenging.

<br>

## Fine-tuning QLoRA

<div align="center">

<h3 align="left">Loss khi huấn luyện &emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp; Chọn checkpoint trên tune</h3>

<p align="left">
<img align="left" src="assets/readme/train_loss.png" width="400">
<img align="left" src="assets/readme/train_tune_checkpoints.png" width="400">
<br clear="all">
</p>

</div>

Qwen2.5-Coder-7B-Instruct được fine-tune bằng QLoRA: mô hình gốc lượng tử hóa NF4 4-bit và đóng băng, chỉ train adapter LoRA rank 16 (α = 32, dropout 0,05) gắn vào cả 7 projection của attention và MLP. Tổng cộng **40,4 triệu tham số được train (0,53%)**, 2 epoch = 1.022 update với batch hiệu dụng 16 và learning rate 1e-4 theo lịch cosine. Loss chỉ tính trên phần SQL đáp án; schema và câu hỏi chỉ làm ngữ cảnh. Lần train chạy 5,81 giờ trên một A100 80 GB (Modal), xử lý 37,6 triệu token.

Checkpoint được chọn theo EX trên tập `tune` (551 câu, 7 database không có trong train), không dùng dev: Qwen2.5-Coder-7B đạt 57,17%, sau epoch 1 là 64,07%, sau epoch 2 là **64,61%**, nên chọn checkpoint 1022. Trên dev, chỉ 5,02% câu SQL của mô hình SFT bị lỗi khi chạy ở L0, và còn 1,04% sau phản hồi đầy đủ (L4).

<details>
<summary><strong>Chi phí suy luận của adapter LoRA</strong></summary>

<img src="assets/readme/cost_seconds_per_token.png" width="600">

Mô hình SFT sinh chậm hơn khoảng 34% mỗi token (0,177 so với 0,132 giây trung vị trên T4), dù số token đầu ra gần bằng nhau. Nguyên nhân là adapter LoRA chưa được gộp vào trọng số nên mỗi bước sinh phải tính thêm. Gộp adapter (merge) trước khi triển khai sẽ bỏ được phần chậm này.

</details>

<br>

## Dữ liệu

<div align="center">

<h3 align="left">Quy mô database (train và dev) &emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp; Thành phần SQL</h3>

<p align="left">
<img align="left" src="assets/readme/data_schema.png" width="450">
<img align="left" src="assets/readme/data_sql_components.png" width="300">
<br clear="all">
</p>

</div>

ViBIRD có 9.428 câu train và 1.534 câu dev; mỗi câu gồm câu hỏi và evidence đã dịch sang tiếng Việt, SQL đáp án, còn database SQLite lấy từ BIRD gốc (tên bảng, tên cột và giá trị vẫn là tiếng Anh). Dev gồm 11 database với 925 câu simple, 464 moderate và 145 challenging; dev chỉ dùng để báo cáo, chạy một lần cho mỗi cấu hình đã chốt.

Tập train được chia theo nguyên database thành `tune` (551 câu, dùng chọn mô hình, thiết kế phương pháp và chọn checkpoint) và `fit` (8.270 câu, dùng để fine-tune). 607 câu bị loại vì không chấm được bằng thực thi: SQL đáp án lỗi hoặc chạy quá 30 giây (479), đọc một bảng rỗng (25), hoặc lọc theo giá trị mà database lưu ở dạng khác (103).

<img src="assets/readme/data_sft_selection.png" width="650">

Trước khi đóng gói dữ liệu SFT, các câu train (ngoài `tune`) được rà soát: SQL có chạy được không, evidence có khớp không, có trùng lặp hay mâu thuẫn không. Kết quả giữ 8.272 câu, đưa 241 câu sang xem lại và loại 354 câu. Gói SFT tiếng Việt cuối cùng có **8.162 câu train và 551 câu tune**; mỗi mẫu chứa schema của cả database, toàn bộ mô tả cột có sẵn, evidence và câu hỏi tiếng Việt. Khoảng 0,1% số mẫu còn lỗi dịch từ ViBIRD gốc (lẫn tiếng Trung, câu hỏi bị cắt); các mẫu này được ghi lại chứ không sửa.

<details>
<summary><strong>Khoảng cách tiếng Việt và tiếng Anh</strong></summary>

<img src="assets/readme/language_gap.png" width="600">

Với cùng database và cùng đáp án, câu hỏi tiếng Việt thấp hơn câu hỏi tiếng Anh gốc khoảng 3–6 điểm EX. Phản hồi thực thi tăng điểm ở cả hai ngôn ngữ nhưng chưa thu hẹp được khoảng cách này.

</details>

<br>

## Điều kiện đo

| | Điều kiện A | Điều kiện B |
|---|---|---|
| Mô hình | Qwen2.5-Coder-7B, Gemma 4 E4B | Qwen2.5-Coder-7B SFT (checkpoint 1022) |
| Prompt | schema, evidence, câu hỏi | thêm toàn bộ mô tả cột |
| Backend | vLLM bf16, GPU L4 | Transformers + PEFT NF4/fp16, GPU T4 (Kaggle) |
| Giới hạn chạy SQL | 30 giây | không giới hạn |

Mọi lần chạy đều giải mã tham lam (greedy), tối đa 1.024 token mỗi câu trả lời, và được chấm trên đủ 1.534 câu dev (câu thiếu dự đoán tính là sai). Trong điều kiện B, câu SQL đầu tiên của cả 1.534 câu ở các lần chạy L1, L3, L4 trùng y hệt lần đo L0, nên các mức trong cùng hàng so sánh trực tiếp được.

<br>

## Notebook

Các notebook trong [`notebooks/`](notebooks/README.md) được đánh số theo thứ tự chạy; mỗi giai đoạn có một file `plots/*.py` chứa code vẽ, notebook chỉ gọi hàm và giải thích.

| # | Notebook | Nội dung |
|---|---|---|
| 01–03 | `EDA/01_truoc_xu_ly/` | Tải ViBIRD và SQLite, đánh giá ban đầu tập train, khám phá dữ liệu gốc |
| 04–05 | `EDA/02_xu_ly/` | Sàng lọc nguồn, đóng gói dữ liệu SFT tiếng Việt |
| 06–08 | `EDA/03_sau_xu_ly/` | Đánh giá sau xử lý, kiểm tra từng mẫu, biểu đồ tổng hợp |
| 09–10 | `evaluation/` | Benchmark dev và các mức phản hồi của mô hình SFT trên Kaggle (GPU) |
| 11 | `results/11_ket_qua_fine_tuning` | Nhật ký huấn luyện và chọn checkpoint |
| 12 | `results/12_danh_gia_truoc_sau_finetuning` | Dev trước và sau fine-tuning: EX, McNemar, độ khó, loại lỗi, thời gian |
| 13 | `results/13_chi_phi_va_phan_tich` | Chi phí huấn luyện và suy luận, phản hồi trên mô hình SFT |
| 14 | `benchmark/14_tong_hop_benchmark` | Tổng hợp benchmark của mọi mô hình và mọi mức phản hồi |

Hình được vẽ theo quy tắc của [figures4papers](https://github.com/ChenLiu-1996/figures4papers).

<br>

## Sử dụng

<details>
<summary><strong>Cài đặt và kiểm tra nhanh</strong></summary>

Cần Python ≥ 3.11 và [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python scripts/download_data.py              # thêm --bird-train nếu cần database train (~32 GB)
uv run vits-run --dataset vibird --method gold      # kiểm tra pipeline, không gọi mô hình: ~99,87%
uv run pytest && uv run ruff check .
```

Chạy lại toàn bộ notebook (chỉ đọc dữ liệu, không ghi đè gói SFT):

```bash
uv sync --group eda
uv run --group eda python scripts/run_notebooks.py
```

</details>

<details>
<summary><strong>Chạy một cấu hình benchmark</strong></summary>

```bash
# Zero-shot trên tập tune
uv run vits-run --dataset vibird --split train --subset tune --lang vi \
  --model qwen2.5-coder-7b --method zero_shot \
  --column-descriptions data/processed/vibird_sft_vi/metadata.jsonl

# Phản hồi thực thi đầy đủ (L4) trên dev
uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method exec_feedback

uv run vits-eval outputs/<...>/predictions.jsonl      # chấm lại
uv run vits-analyze outputs/<...>/predictions.jsonl   # phân tích từng lần thử
```

Các mức đối chứng dùng `--fb-trigger always --fb-content none` (L1) và `--fb-content signal` (L3). Hướng dẫn huấn luyện trên Modal, phục vụ mô hình và chạy trên Kaggle nằm trong [docs/van-hanh.md](docs/van-hanh.md).

</details>

<details>
<summary><strong>Cấu trúc thư mục</strong></summary>

```text
src/vitext2sql/     package chính
  data.py, schema.py, prompts.py, llm.py      dữ liệu, prompt, gọi mô hình
  executor.py, evaluation.py, statistics.py   chạy SQL chỉ đọc, EX, Wilson/McNemar
  methods/, feedback.py                       zero_shot, gold, exec_feedback
  preparation/, analysis/, training/          đóng gói SFT, phân tích EDA, trainer QLoRA
  run.py, evaluate.py, analyze.py             CLI vits-run / vits-eval / vits-analyze
notebooks/          notebook 01–14 theo giai đoạn, mỗi giai đoạn có plots/*.py
scripts/            tải dữ liệu, chia tập, báo cáo, Modal, Kaggle, serve, đồng bộ code
configs/            models.yaml, recipe SFT, Modal, serving
splits/             danh sách tune/fit/excluded đã chốt
outputs/            kết quả các lần chạy (predictions, metrics, analysis)
report/             bản thảo tiểu luận
assets/readme/      hình dùng trong README
tests/              kiểm thử
```

`data/` và `.env` không đưa vào git; artifact huấn luyện lớn được lưu ngoài repository.

</details>

<details>
<summary><strong>Tài liệu chi tiết</strong></summary>

| File | Nội dung |
|---|---|
| [docs/du-lieu.md](docs/du-lieu.md) | ViBIRD, chia tune/fit/dev, gói SFT tiếng Việt |
| [docs/phuong-phap.md](docs/phuong-phap.md) | Prompt, cách chấm EX, thiết kế phản hồi thực thi, recipe QLoRA |
| [docs/ket-qua.md](docs/ket-qua.md) | Bảng kết quả, đối chứng, artifact |
| [docs/van-hanh.md](docs/van-hanh.md) | Chạy, chấm điểm, huấn luyện, phục vụ mô hình |
| [report/](report/README.md) | Bản thảo tiểu luận |

</details>

<br>

## Giấy phép dữ liệu

ViBIRD phát hành theo giấy phép CC BY-SA 4.0; database BIRD theo giấy phép của bản phát hành gốc.
