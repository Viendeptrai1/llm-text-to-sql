<div align="center">

<h1><code>vitext2sql</code></h1>

<h3>Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi</h3>

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Dataset](https://img.shields.io/badge/Dataset-ViBIRD-orange)](https://huggingface.co/datasets/hoadm/vibird)
[![Model](https://img.shields.io/badge/Model-Qwen2.5--Coder--7B-0F4D92)](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)
[![Fine-tuning](https://img.shields.io/badge/LoRA_BF16-r%3D16-8BCF8B)](notebooks/sft/configs/shared_sft_lora_bf16.yaml)
[![Code license](https://img.shields.io/badge/Code-MIT-blue)](LICENSE)
[![Data license](https://img.shields.io/badge/ViBIRD-CC_BY--SA_4.0-lightgrey)](https://creativecommons.org/licenses/by-sa/4.0/)

</div>

Mã nguồn, dữ liệu kết quả và báo cáo của tiểu luận chuyên ngành **"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"** (Khoa Công nghệ Thông tin, Trường Đại học Công nghệ Kỹ thuật TP.HCM, 2026).

Đề tài nghiên cứu cách giúp các mô hình ngôn ngữ lớn mã nguồn mở cỡ nhỏ (tối đa khoảng 10 tỉ tham số, chạy được trên một GPU) trả lời câu hỏi tiếng Việt trên cơ sở dữ liệu có tên bảng, tên cột và giá trị tiếng Anh. Thực nghiệm dùng bộ dữ liệu [ViBIRD](https://huggingface.co/datasets/hoadm/vibird), bản tiếng Việt của BIRD, và so sánh hai hướng cải thiện với baseline zero-shot:

- **Phản hồi thực thi lúc suy luận:** chạy thử câu SQL của mô hình ở chế độ chỉ đọc; nếu câu lỗi, quá hạn, trả về rỗng hoặc toàn NULL, gửi lại cho mô hình thông báo lỗi kèm gợi ý giá trị và gợi ý lược đồ lấy từ chính cơ sở dữ liệu. Vòng sửa không dùng SQL chuẩn và không cần huấn luyện thêm.
- **Tinh chỉnh có giám sát bằng LoRA:** tinh chỉnh Qwen2.5-Coder-7B-Instruct và Gemma 4 E4B trên trọng số gốc bf16, cùng 8.162 mẫu tiếng Việt đã sàng lọc và cùng một công thức huấn luyện.

Ví dụ dưới đây lấy từ ứng dụng minh họa ViSQL. Với câu hỏi "Liệt kê mã các đoàn tàu chạy theo hướng đông.", mô hình viết điều kiện lọc bằng tiếng Việt (`direction = 'đông'`) nên truy vấn trả về 0 dòng. Phản hồi thực thi báo cho mô hình rằng cột này chỉ lưu `'east'` và `'west'`, và ở lượt sửa, mô hình viết lại đúng giá trị:

![So sánh câu SQL lần sinh đầu và câu SQL sau vòng sửa trong ViSQL](report/hinh/hinh-5-4-che-do-nha-phat-trien.png)

<br>

## Hệ thống

Hai hướng cải thiện dùng chung một quy trình: dựng prompt từ câu hỏi tiếng Việt và lược đồ SQLite tiếng Anh, gọi mô hình, chạy câu SQL ở chế độ chỉ đọc, rồi chấm EX. Mô hình đã tinh chỉnh được dùng bằng cách nạp adapter LoRA cạnh mô hình gốc trên cùng máy chủ vLLM; mọi bước còn lại giữ nguyên.

![Kiến trúc hệ thống với hai hướng cải thiện](report/hinh/hinh-3-1-kien-truc-he-thong.png)

Vòng phản hồi chỉ được kích hoạt khi câu SQL lỗi, quá hạn, trả về rỗng, toàn NULL hoặc có kết quả đáng ngờ, và chạy tối đa 2 vòng. Vòng lặp dừng sớm nếu mô hình trả lại câu cũ hoặc lặp một câu đã thử; nếu lần sửa cuối bị lỗi, hệ thống nộp lần chạy được gần nhất.

![Vòng lặp phản hồi thực thi](report/hinh/hinh-3-2-vong-lap-phan-hoi.png)

<br>

## Kết quả chính

Độ chính xác thực thi (EX, %) và Soft F1 trên toàn bộ 1.534 câu của tập kiểm tra, câu hỏi tiếng Việt, prompt có toàn bộ mô tả cột (**đầu vào D**), vLLM bf16. Câu SQL của mô hình được chấm với giới hạn 300 giây, SQL chuẩn không giới hạn. Zero-shot và SFT là lần thử đầu của lượt PHTT và lượt SFT + PHTT.

| Cấu hình | Qwen2.5-Coder-7B: EX | Soft F1 | Gemma 4 E4B: EX | Soft F1 | Lần gọi / câu |
|---|---:|---:|---:|---:|---:|
| Zero-shot | 46,28 | 49,38 | 54,24 | 56,88 | 1,00 |
| PHTT (phản hồi thực thi) | 52,28 | 56,20 | 61,54 | 65,08 | 1,27–1,36 |
| SFT (LoRA) | 53,46 | 56,12 | 57,56 | 59,85 | 1,00 |
| **SFT + PHTT** | **58,02** | **61,28** | **63,89** | **66,77** | 1,22–1,25 |

![EX trên tập kiểm tra của bốn cấu hình](report/hinh/hinh-4-3a-so-sanh-bon-cau-hinh.png)

![Bốn nhóm câu trên tập kiểm tra trước và sau SFT](report/hinh/hinh-4-10-nhom-loi.png)

Các phát hiện chính:

- **PHTT không làm sai câu nào**, trên cả mô hình gốc lẫn mô hình SFT: +6,00 điểm ở Qwen và +7,30 điểm ở Gemma so với zero-shot (sửa đúng 92 và 112 câu), +4,56 và +6,32 điểm trên mô hình SFT, với khoảng 1,2–1,4 lần gọi mỗi câu.
- **SFT tăng EX nhưng không chọn lọc:** +7,18 điểm ở Qwen và +3,32 điểm ở Gemma, là hiệu của 219/126 câu đúng thêm và 109/75 câu vốn đúng bị làm sai.
- **Hai hướng cộng được với nhau:** SFT + PHTT cao nhất ở cả hai mô hình.
- **Lỗi im lặng là giới hạn còn lại:** khoảng 25–26% câu chạy ra dữ liệu sai mà không có dấu hiệu nào, ở cả mô hình gốc lẫn mô hình SFT. SFT sửa được một phần lỗi im lặng cũ nhưng cũng tạo ra lỗi im lặng mới.
- Trong thang phản hồi, báo lỗi/rỗng và kiểm tra **kết quả đáng ngờ** đóng góp nhiều nhất; chẩn đoán nguyên nhân gần như không đổi EX; tự xem lại không có thông tin thực thi tốn gấp đôi lượt gọi mà không giúp. Few-shot không giúp, kể cả khi ghép với phản hồi.
- Câu hỏi tiếng Việt thấp hơn câu hỏi tiếng Anh gốc 2–7 điểm; phản hồi không thu hẹp khoảng cách này.

<details>
<summary><strong>Thang phản hồi trên mô hình gốc</strong></summary>

| Cấu hình | Qwen2.5-Coder-7B: EX | Soft F1 | Gemma 4 E4B: EX | Soft F1 | Lần gọi / câu |
|---|---:|---:|---:|---:|---:|
| Zero-shot | 46,28 | 49,38 | 54,24 | 56,88 | 1,00 |
| + Báo lỗi/rỗng | 48,70 | 52,24 | 57,89 | 61,00 | 1,23–1,29 |
| + Gợi ý giá trị | 49,87 | 53,73 | 59,32 | 62,67 | 1,21–1,30 |
| + Gợi ý lược đồ | 50,59 | 54,57 | 58,93 | 62,32 | 1,21–1,30 |
| + Kết quả đáng ngờ | 52,15 | 56,09 | 61,34 | 64,82 | 1,26–1,36 |
| **PHTT** (+ Chẩn đoán nguyên nhân) | **52,28** | **56,20** | **61,54** | **65,08** | 1,27–1,36 |
| Tự xem lại (đối chứng) | 45,37 | 48,41 | 55,80 | 58,38 | 2,22–2,25 |

![EX trên tập kiểm tra theo thang cấu hình](report/hinh/hinh-4-3-bang-cuoi-dev.png)

</details>

<details>
<summary><strong>Kết quả cũ ở Điều kiện A (không có mô tả cột, thang L0–L4)</strong></summary>

| Mô hình | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại có chọn lọc | L3 chỉ báo tín hiệu | L4 phản hồi cơ bản |
|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | 47,59 | 46,61 | 48,50 | 49,15 | 51,63 |
| Gemma 4 E4B | 51,43 | 53,52 | 53,32 | 54,69 | 56,65 |

<img src="assets/readme/heatmap_ex_tokens.png" width="800">

<img src="assets/readme/radar_difficulty.png" width="650">

</details>

Chi tiết, các đối chứng và giới hạn của từng kết quả ở [Chương 4 của báo cáo](report/chuong/04-thuc-nghiem.md).

<br>

## Phản hồi thực thi sửa được gì và không sửa được gì

### Tự xem lại không có thông tin dễ làm hỏng câu đúng (Điều kiện A)

<img src="assets/readme/oracle_l1_l4.png" width="800">

"Mức trần" là tỷ lệ câu có ít nhất một lần thử đúng trong quá trình sửa. Ở L1, EX được nộp thấp hơn mức trần: mô hình từng viết đúng rồi tự "sửa" thành sai. Qwen2.5-Coder-7B ở L1 sửa đúng 18 câu nhưng làm sai 34 câu. Riêng Gemma 4 được lợi từ L1 (sửa đúng 58, làm sai 24), tức khả năng tự sửa khác nhau giữa các mô hình. Ở L4, EX nộp bằng đúng mức trần và không câu nào bị làm sai; điều này phần lớn là do thiết kế, vì phản hồi chỉ được gửi cho câu đã lỗi hoặc rỗng.

### Phản hồi cứu được loại lỗi nào

<img src="assets/readme/repairs_by_status.png" width="800">

Trong các câu sai ở lần thử đầu, L4 sửa được 21–34% số câu có SQL lỗi, 14–31% số câu trả về rỗng và 9–22% số câu toàn NULL; Gemma 4 tận dụng phản hồi tốt nhất. Nhóm lớn nhất, các câu SQL chạy ra dữ liệu nhưng sai nghĩa, nằm ngoài tầm của phương pháp vì không có tín hiệu thực thi nào để phản hồi.

<p align="center">
<img src="assets/readme/gain_vs_tokens.png" width="49%">
<img src="assets/readme/difficulty_l0_l4.png" width="49%">
</p>

Bên trái: các điểm L4 nằm cao và lệch trái (tăng nhiều, tốn ít token), còn L1 nằm xa bên phải vì tốn gấp đôi token. Bên phải: L4 tăng EX ở cả ba nhóm độ khó, nhiều nhất ở nhóm challenging.

<br>

## Tinh chỉnh LoRA

![Loss trên dữ liệu SFT và tập kiểm định](report/hinh/hinh-4-5-loss-sft.png)

Cả hai mô hình được tinh chỉnh với cùng một công thức ([shared_sft_lora_bf16.yaml](notebooks/sft/configs/shared_sft_lora_bf16.yaml)): trọng số gốc bf16 không lượng tử hóa, adapter LoRA rank 16 (α = 32, dropout 0,05) gắn vào 7 phép chiếu của tầng chú ý và MLP (40,4 triệu tham số ở Qwen, 34,9 triệu ở Gemma, chỉ phần văn bản), 2 epoch (1.022 bước cập nhật), lô hiệu dụng 16, tốc độ học 10⁻⁴ theo lịch cosine; hàm mất mát chỉ tính trên phần SQL đáp án. Huấn luyện mất 4,92 giờ (Qwen) và 8,04 giờ (Gemma) trên một GPU A100 80 GB.

Checkpoint và hệ số α lúc suy luận được chọn theo EX trên tập kiểm định, không theo loss (loss chạm đáy sớm rồi tăng nhẹ trong khi EX vẫn tăng): Qwen dùng checkpoint 511 với α = 32, Gemma dùng checkpoint 1022 với α = 16. Adapter được công bố trên Hugging Face: [`huyicpc/vibird-qwen-cp511-alpha32`](https://huggingface.co/huyicpc/vibird-qwen-cp511-alpha32) và [`huyicpc/vibird-gemma-cp1022-alpha16`](https://huggingface.co/huyicpc/vibird-gemma-cp1022-alpha16).

<br>

## Dữ liệu

<p align="center">
<img src="assets/readme/data_schema.png" width="60%">
<img src="assets/readme/data_sql_components.png" width="30%">
</p>

ViBIRD công bố tập train (9.428 câu trên 69 cơ sở dữ liệu) và tập dev (1.534 câu trên 11 cơ sở dữ liệu). Mỗi câu gồm câu hỏi và kiến thức ngoài (evidence) đã dịch sang tiếng Việt cùng SQL đáp án; cơ sở dữ liệu SQLite lấy từ BIRD gốc nên tên bảng, tên cột và giá trị vẫn là tiếng Anh. Tập dev, dùng làm tập kiểm tra, gồm 925 câu simple, 464 moderate và 145 challenging.

Phần train của ViBIRD được chia theo nguyên cơ sở dữ liệu thành tập kiểm định (551 câu) và tập huấn luyện (8.270 câu), sau khi loại 607 câu không chấm được bằng thực thi: SQL đáp án lỗi hoặc chạy quá 30 giây (479), đọc bảng rỗng (25), hoặc lọc theo giá trị mà cơ sở dữ liệu lưu ở dạng khác (103). Dữ liệu SFT lấy từ tập huấn luyện, loại thêm 108 câu có nghi vấn về nội dung, còn **8.162 mẫu**; mỗi mẫu chứa lược đồ của cả cơ sở dữ liệu, toàn bộ mô tả cột có sẵn, kiến thức ngoài và câu hỏi tiếng Việt.

<details>
<summary><strong>Khoảng cách tiếng Việt và tiếng Anh</strong></summary>

<img src="assets/readme/language_gap.png" width="600">

Với cùng cơ sở dữ liệu và cùng đáp án, câu hỏi tiếng Việt thấp hơn câu hỏi tiếng Anh gốc khoảng 3–6 điểm EX. Phần lớn chênh lệch là câu SQL lỗi và câu trả về rỗng, tức mô hình nối sai sang tên cột hoặc giá trị tiếng Anh. Phản hồi thực thi tăng điểm ở cả hai ngôn ngữ nhưng chưa thu hẹp được khoảng cách này.

</details>

<br>

## Cách đánh giá

- **Độ đo:** EX theo định nghĩa của BIRD: câu dự đoán đúng khi trả về cùng tập dòng với SQL chuẩn (bỏ qua thứ tự dòng và dòng trùng, giữ thứ tự cột). Mẫu số luôn là toàn bộ tập; câu thiếu dự đoán bị tính sai.
- **Chia tập:** các tập được gọi theo vai trò. **Tập kiểm định** dùng để chọn mô hình, thiết kế phản hồi và chọn checkpoint; **tập huấn luyện** dùng để tinh chỉnh và lấy ví dụ few-shot; **tập kiểm tra** (phần dev của ViBIRD, vì BIRD không công bố tập test) chỉ dùng để báo cáo, chạy một lần cho mỗi cấu hình đã chốt và không lọc câu nào. Danh sách câu của từng phần nằm trong [splits/](splits/).

| Tên trong báo cáo | Số câu | Tên trong mã nguồn và `outputs/` |
|---|---:|---|
| Phần train của ViBIRD (trước khi loại 607 câu) | 9.428 | `train` |
| Tập huấn luyện (dữ liệu SFT: 8.162 mẫu) | 8.270 | `fit` (gói `vibird_sft_vi`) |
| Tập kiểm định | 551 | `tune` |
| Tập kiểm tra | 1.534 | `dev` |

- **Thống kê:** khoảng tin cậy Wilson 95% cho mỗi tỷ lệ, kiểm định McNemar chính xác cho mỗi so sánh trên cùng tập câu hỏi.
- **Hai điều kiện đo:** mọi lần chạy đều giải mã tham lam (greedy), tối đa 1.024 token mỗi câu trả lời, vLLM 0.34 bf16.

| | Điều kiện A (sàng lọc) | Đầu vào D (kết quả chính) |
|---|---|---|
| Dùng cho | Chọn mô hình, thiết kế phản hồi ban đầu | Mọi kết quả chính, kể cả mô hình SFT |
| Prompt | Lược đồ, kiến thức ngoài, câu hỏi | Thêm toàn bộ mô tả cột |
| Phục vụ mô hình | GPU L4 | GPU L40S; adapter LoRA nạp cạnh mô hình gốc |
| Giới hạn chạy SQL | 30 giây | 30 giây trong vòng sửa; khi chấm tập kiểm tra: SQL của mô hình 300 giây, SQL chuẩn không giới hạn (`scripts/rescore_timeouts.py`) |

<br>

## Cài đặt

Cần Python 3.11 trở lên và [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python scripts/download_data.py      # ViBIRD + cơ sở dữ liệu dev của BIRD
uv run vits-run --dataset vibird --method gold
uv run pytest && uv run ruff check .
```

Lệnh `gold` nộp chính SQL chuẩn làm dự đoán, không gọi mô hình, dùng để kiểm tra dữ liệu và bộ chấm: kết quả phải đạt khoảng 99,87% (2 câu SQL chuẩn chạy quá 30 giây). Cơ sở dữ liệu train của BIRD rất lớn (hàng chục GB) và chỉ cần cho huấn luyện hoặc demo; tải thêm bằng cờ `--bird-train`. Biến môi trường `VITS_DATA_DIR` đổi thư mục chứa dữ liệu.

## Chạy thực nghiệm

Các lượt chạy gọi mô hình qua một endpoint tương thích OpenAI. Cách đơn giản nhất là phục vụ mô hình bằng [vLLM](https://docs.vllm.ai/) trên máy có GPU; lệnh `vllm serve` cho từng mô hình (trọng số, revision, độ dài ngữ cảnh) được sinh từ [notebooks/sft/configs/model_registry.yaml](notebooks/sft/configs/model_registry.yaml):

```bash
uv run python scripts/vllm_cmd.py qwen2.5-coder-7b --gpu l4     # in lệnh vllm serve
```

Sau đó chạy và chấm:

```bash
# Zero-shot trên tập kiểm tra (dev)
uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method zero_shot \
  --base-url http://127.0.0.1:8000/v1

# PHTT bản cuối: kích hoạt khi lỗi hoặc rỗng, gợi ý giá trị và lược đồ, chẩn đoán, kết quả đáng ngờ, tối đa 2 vòng
uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method exec_feedback \
  --fb-diagnostics --fb-suspect zero_result,vi_literal \
  --column-descriptions data/processed/vibird_sft_vi/metadata.jsonl \
  --base-url http://127.0.0.1:8000/v1

uv run vits-eval outputs/<...>/predictions.jsonl       # chấm lại
uv run vits-analyze outputs/<...>/predictions.jsonl    # phân tích từng lần thử của vòng sửa
```

Các mức đối chứng dùng `--fb-trigger always --fb-content none` (L1) và `--fb-content signal` (L3). Kết quả ghi vào `outputs/<dataset>-<split>-<lang>/<model>/<method>[-<tag>]/`; chạy lại cùng lệnh sẽ tiếp tục từ chỗ dở. Các cờ khác (`--lang en`, `--timeout none`, few-shot `--shots`) và quy trình huấn luyện LoRA ở [docs/van-hanh.md](docs/van-hanh.md).

Notebook kết quả SFT đọc bản trích log train và điểm EX đã lưu. Chạy riêng báo cáo mới từ gốc dự án:

```bash
uv sync --group eda
uv run --group eda python scripts/run_notebooks.py --only 11
```

<details>
<summary><strong>Danh sách notebook</strong></summary>

Các notebook trong [notebooks/](notebooks/README.md) được đánh số theo thứ tự chạy; mỗi giai đoạn có một file `plots/*.py` chứa code vẽ, notebook chỉ gọi hàm và giải thích. Hình được vẽ theo quy tắc của [figures4papers](https://github.com/ChenLiu-1996/figures4papers).

| # | Notebook | Nội dung |
|---|---|---|
| 01–03 | `EDA/01_truoc_xu_ly/` | Tải ViBIRD và SQLite, đánh giá ban đầu tập train, khám phá dữ liệu gốc |
| 04–05 | `EDA/02_xu_ly/` | Sàng lọc nguồn, đóng gói dữ liệu SFT tiếng Việt |
| 06–08 | `EDA/03_sau_xu_ly/` | Đánh giá sau xử lý, kiểm tra từng mẫu, biểu đồ tổng hợp |
| 11 | [`11_ket_qua_sft/11_bao_cao_sft.ipynb`](notebooks/11_ket_qua_sft/11_bao_cao_sft.ipynb) | Log train, chọn checkpoint và EX dev của Qwen và Gemma |

</details>

## Demo ViSQL

[demo/](demo/README.md) là ứng dụng web chạy cục bộ dùng lại đúng prompt, vòng phản hồi và hàm thực thi chỉ đọc của repo, với hai chế độ:

- **Người dùng** (`/`): giao diện chat; mỗi đoạn chat gắn với một cơ sở dữ liệu. Câu hỏi cần dữ liệu được viết lại cho đủ nghĩa rồi chạy PHTT bản cuối, câu còn lại được trả lời từ cuộc trò chuyện; có lệnh `/sql`, `/chat`, `/evidence` và sơ đồ lược đồ.
- **Nhà phát triển** (`/dev`): chọn từng cấu hình phản hồi, so sánh câu SQL trước và sau vòng sửa, xem nhật ký thực thi.

```bash
uv run python -m demo      # mở http://127.0.0.1:8765
```

Mặc định ứng dụng chạy Qwen2.5-Coder-3B-Instruct qua MLX trên máy Mac dùng chip Apple; đặt `VISQL_MODEL_URL` (và `VISQL_MODEL`, `VISQL_MODEL_API_KEY`) để dùng một endpoint tương thích OpenAI. Demo cần cơ sở dữ liệu train của BIRD (`--bird-train`).

![Chế độ người dùng của ViSQL](report/hinh/hinh-5-1-che-do-nguoi-dung.png)

## Cấu trúc thư mục

```text
src/vitext2sql/   gói chính
  data.py, schema.py, prompts.py, llm.py       dữ liệu, lược đồ, prompt, gọi mô hình
  executor.py, evaluation.py, statistics.py    chạy SQL chỉ đọc, chấm EX, Wilson và McNemar
  feedback.py, methods/                        phản hồi thực thi; zero_shot, few_shot, exec_feedback, gold
  preparation/, training/, analysis/           đóng gói dữ liệu SFT, huấn luyện LoRA, phân tích dữ liệu
  run.py, evaluate.py, analyze.py              lệnh vits-run, vits-eval, vits-analyze
notebooks/        notebook 01–11 theo giai đoạn, mỗi giai đoạn có plots/*.py
outputs/          dự đoán và kết quả chấm của các lượt chạy trong báo cáo
splits/           danh sách câu của tập kiểm định, tập huấn luyện và các câu bị loại
notebooks/sft/configs/          cấu hình 12 mô hình, công thức huấn luyện LoRA
scripts/          tải dữ liệu, chia tập, phục vụ mô hình, báo cáo
demo/             ứng dụng ViSQL
report/           báo cáo tiểu luận (Word và Markdown) và script dựng báo cáo
assets/readme/    hình dùng trong README
tests/            kiểm thử
```

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [report/](report/README.md) | Báo cáo tiểu luận: [bản Word](report/bao-cao-hoan-chinh.docx), [bản Markdown](report/bao-cao-hoan-chinh.md) và [mục lục](report/muc-luc.md) |
| [docs/du-lieu.md](docs/du-lieu.md) | ViBIRD, cách chia tập, gói dữ liệu SFT tiếng Việt |
| [docs/phuong-phap.md](docs/phuong-phap.md) | Prompt, cách chấm EX, thiết kế phản hồi thực thi, công thức LoRA |
| [docs/ket-qua.md](docs/ket-qua.md) | Bảng kết quả và các đối chứng |
| [docs/van-hanh.md](docs/van-hanh.md) | Lệnh chạy, chấm điểm, huấn luyện và phục vụ mô hình |

## Dữ liệu và giấy phép

- Mã nguồn phát hành theo giấy phép [MIT](LICENSE).
- [ViBIRD](https://huggingface.co/datasets/hoadm/vibird) và [BIRD](https://bird-bench.github.io/) giữ giấy phép của bản phát hành gốc (CC BY-SA 4.0). Repo không kèm tệp câu hỏi hay cơ sở dữ liệu gốc; `scripts/download_data.py` tải chúng từ nguồn chính thức. Các tệp trong `outputs/` có trích câu SQL và mã câu hỏi của hai bộ dữ liệu này.
- Adapter LoRA đã huấn luyện được công bố trên Hugging Face (xem mục Tinh chỉnh LoRA), không kèm trong repo.

## Tác giả

Phan Quốc Viễn và Nghiêm Quang Huy, Khoa Công nghệ Thông tin, Trường Đại học Công nghệ Kỹ thuật TP.HCM. Giảng viên hướng dẫn: TS. Phan Thị Huyền Trang.
