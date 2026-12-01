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

Mã nguồn, dữ liệu kết quả và báo cáo của tiểu luận chuyên ngành **"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"** (Khoa Công nghệ Thông tin, Trường Đại học Sư phạm Kỹ thuật TP.HCM, 2026).

Đề tài nghiên cứu cách giúp các mô hình ngôn ngữ lớn mã nguồn mở cỡ nhỏ (tối đa khoảng 10 tỉ tham số, chạy được trên một GPU) trả lời câu hỏi tiếng Việt trên cơ sở dữ liệu có tên bảng, tên cột và giá trị tiếng Anh. Thực nghiệm dùng bộ dữ liệu [ViBIRD](https://huggingface.co/datasets/hoadm/vibird), bản tiếng Việt của BIRD, và so sánh hai hướng cải thiện với baseline zero-shot:

- **Phản hồi thực thi lúc suy luận:** chạy thử câu SQL của mô hình ở chế độ chỉ đọc; nếu câu lỗi, quá hạn, trả về rỗng hoặc toàn NULL, gửi lại cho mô hình thông báo lỗi kèm gợi ý giá trị và gợi ý lược đồ lấy từ chính cơ sở dữ liệu. Vòng sửa không dùng SQL chuẩn và không cần huấn luyện thêm.
- **Tinh chỉnh có giám sát bằng QLoRA:** tinh chỉnh Qwen2.5-Coder-7B-Instruct trên 8.162 mẫu tiếng Việt đã sàng lọc.

Ví dụ dưới đây lấy từ ứng dụng minh họa ViSQL. Với câu hỏi "Liệt kê mã các đoàn tàu chạy theo hướng đông.", mô hình viết điều kiện lọc bằng tiếng Việt (`direction = 'đông'`) nên truy vấn trả về 0 dòng. Phản hồi thực thi báo cho mô hình rằng cột này chỉ lưu `'east'` và `'west'`, và ở lượt sửa, mô hình viết lại đúng giá trị:

![So sánh câu SQL lần sinh đầu và câu SQL sau vòng sửa trong ViSQL](report/hinh/hinh-5-2-so-sanh-sql.png)

<br>

## Hệ thống

Hai hướng cải thiện dùng chung một quy trình: dựng prompt từ câu hỏi tiếng Việt và lược đồ SQLite tiếng Anh, gọi mô hình, chạy câu SQL ở chế độ chỉ đọc, rồi chấm EX. Mô hình đã tinh chỉnh được dùng bằng cách nạp adapter QLoRA vào mô hình gốc; mọi bước còn lại giữ nguyên.

![Kiến trúc hệ thống với hai hướng cải thiện](report/hinh/hinh-3-1-kien-truc-he-thong.png)

Vòng phản hồi chỉ được kích hoạt khi câu SQL lỗi, quá hạn, trả về rỗng hoặc toàn NULL, và chạy tối đa 2 vòng. Vòng lặp dừng sớm nếu mô hình trả lại câu cũ hoặc lặp một câu đã thử; nếu lần sửa cuối bị lỗi, hệ thống nộp lần chạy được gần nhất.

![Vòng lặp phản hồi thực thi](report/hinh/hinh-3-2-vong-lap-phan-hoi.png)

<br>

## Kết quả chính

Độ chính xác thực thi (EX, %) và Soft F1 trên toàn bộ 1.534 câu của tập kiểm tra (tập dev của ViBIRD), câu hỏi tiếng Việt, prompt có toàn bộ mô tả cột (**đầu vào D**), vLLM bf16, giới hạn SQL 30 giây. Mỗi dòng cộng thêm một thành phần của phản hồi thực thi; **PHTT** là cấu hình cuối cùng.

| Cấu hình | Qwen2.5-Coder-7B: EX | Soft F1 | Gemma 4 E4B: EX | Soft F1 | Lần gọi / câu |
|---|---:|---:|---:|---:|---:|
| Zero-shot | 46,22 | 49,32 | 54,17 | 56,80 | 1,00 |
| + Báo lỗi/rỗng | 48,63 | 52,17 | 57,82 | 60,94 | 1,23–1,29 |
| + Gợi ý giá trị | 49,80 | 53,66 | 59,26 | 62,60 | 1,21–1,30 |
| + Gợi ý lược đồ | 50,52 | 54,51 | 58,87 | 62,25 | 1,21–1,30 |
| + Kết quả đáng ngờ | 52,09 | 56,02 | 61,28 | 64,75 | 1,26–1,36 |
| **PHTT** (+ Chẩn đoán nguyên nhân) | **52,22** | **56,13** | **61,47** | **65,01** | 1,27–1,36 |
| Tự xem lại (đối chứng) | 45,31 | 48,34 | 55,74 | 58,29 | 2,22–2,25 |

![EX trên tập kiểm tra theo thang cấu hình](report/hinh/hinh-4-3-bang-cuoi-dev.png)

Các phát hiện chính:

- PHTT tăng EX +6,00 điểm ở Qwen và +7,30 điểm ở Gemma so với zero-shot (McNemar chính xác, p < 10⁻²⁷), sửa đúng 92 và 112 câu mà không làm sai câu nào, với khoảng 1,3 lần gọi mô hình mỗi câu.
- Báo lỗi/rỗng và kiểm tra **kết quả đáng ngờ** (kết quả chỉ là một số 0, lọc theo chuỗi tiếng Việt không có trong cột) đóng góp nhiều nhất. Chẩn đoán nguyên nhân gần như không đổi EX. Tự xem lại không có thông tin thực thi tốn gấp đôi lượt gọi mà không giúp: phần quyết định là **nội dung** phản hồi.
- Khoảng 26% câu chạy ra dữ liệu nhưng sai mà không có dấu hiệu nào, đặt trần khoảng 73–74% cho mọi phương pháp kích hoạt theo tín hiệu thực thi. Gần một nửa số câu còn sai trả về đúng kích thước nhưng sai giá trị, tức lỗi hiểu câu hỏi.
- Tinh chỉnh QLoRA tăng EX của Qwen2.5-Coder-7B từ 47,13% lên 52,61% (56,13% khi kèm phản hồi), đo ở điều kiện riêng: Transformers NF4 trên T4, không giới hạn thời gian. Adapter học trên trọng số NF4 không chạy được nguyên vẹn trên vLLM bf16, nên đang được huấn luyện lại bằng LoRA bf16 (nhánh `sft-lora-bf16`).
- Câu hỏi tiếng Việt thấp hơn câu hỏi tiếng Anh gốc 2–7 điểm; phản hồi không thu hẹp khoảng cách này.

<details>
<summary><strong>Kết quả cũ ở Điều kiện A (không có mô tả cột, thang L0–L4)</strong></summary>

| Mô hình | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại có chọn lọc | L3 chỉ báo tín hiệu | L4 phản hồi cơ bản |
|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | 47,59 | 46,61 | 48,50 | 49,15 | 51,56 |
| Gemma 4 E4B | 51,37 | 53,46 | 53,26 | 54,63 | 56,58 |
| Qwen2.5-Coder-7B SFT (checkpoint 1022, Điều kiện B) | 52,61 | 51,76 | 52,80 | 52,80 | 56,13 |

<img src="assets/readme/heatmap_ex_tokens.png" width="800">

<img src="assets/readme/radar_difficulty.png" width="650">

</details>

Chi tiết, các đối chứng và giới hạn của từng kết quả ở [Chương 4 của báo cáo](report/chuong/04-thuc-nghiem.md).

<br>

## Phản hồi thực thi sửa được gì và không sửa được gì

### Tự xem lại không có thông tin dễ làm hỏng câu đúng

<img src="assets/readme/oracle_l1_l4.png" width="800">

"Mức trần" là tỷ lệ câu có ít nhất một lần thử đúng trong quá trình sửa. Ở L1, EX được nộp thấp hơn mức trần: mô hình từng viết đúng rồi tự "sửa" thành sai. Qwen2.5-Coder-7B ở L1 sửa đúng 18 câu nhưng làm sai 34 câu; mô hình SFT sửa đúng 8 câu, làm sai 21 câu. Riêng Gemma 4 được lợi từ L1 (sửa đúng 58, làm sai 24), tức khả năng tự sửa khác nhau giữa các mô hình. Ở L4, EX nộp bằng đúng mức trần và không câu nào bị làm sai; điều này phần lớn là do thiết kế, vì phản hồi chỉ được gửi cho câu đã lỗi hoặc rỗng.

### Phản hồi cứu được loại lỗi nào

<img src="assets/readme/repairs_by_status.png" width="800">

Trong các câu sai ở lần thử đầu, L4 sửa được 21–34% số câu có SQL lỗi, 14–31% số câu trả về rỗng và 9–22% số câu toàn NULL; Gemma 4 tận dụng phản hồi tốt nhất. Nhóm lớn nhất, các câu SQL chạy ra dữ liệu nhưng sai nghĩa, nằm ngoài tầm của phương pháp vì không có tín hiệu thực thi nào để phản hồi.

<p align="center">
<img src="assets/readme/gain_vs_tokens.png" width="49%">
<img src="assets/readme/difficulty_l0_l4.png" width="49%">
</p>

Bên trái: các điểm L4 nằm cao và lệch trái (tăng nhiều, tốn ít token), còn L1 nằm xa bên phải vì tốn gấp đôi token. Bên phải: L4 tăng EX ở cả ba nhóm độ khó, nhiều nhất ở nhóm challenging.

<br>

## Tinh chỉnh QLoRA

<p align="center">
<img src="assets/readme/train_loss.png" width="49%">
<img src="assets/readme/train_tune_checkpoints.png" width="49%">
</p>

Qwen2.5-Coder-7B-Instruct được tinh chỉnh bằng QLoRA: mô hình gốc lượng tử hóa NF4 4-bit và đóng băng, chỉ huấn luyện adapter LoRA rank 16 (α = 32, dropout 0,05) gắn vào cả 7 phép chiếu của tầng chú ý và MLP, tổng cộng **40,4 triệu tham số (0,53%)**. Huấn luyện 2 epoch (1.022 bước cập nhật) với lô hiệu dụng 16 và tốc độ học 10⁻⁴ theo lịch cosine; hàm mất mát chỉ tính trên phần SQL đáp án. Lần huấn luyện chạy 5,81 giờ trên một GPU A100 80 GB, xử lý 37,6 triệu token.

Checkpoint được chọn theo EX trên tập kiểm định, không dùng tập kiểm tra: mô hình gốc đạt 57,17%, sau epoch 1 là 64,07%, sau epoch 2 là **64,61%**, nên chọn checkpoint 1022. Loss trên tập kiểm định chạm đáy rất sớm rồi tăng nhẹ trong khi EX vẫn tăng, nên chọn theo loss sẽ chọn sai. Trên tập kiểm tra, SFT giảm số câu SQL lỗi từ 163 xuống 77, nhưng tỷ lệ câu chạy được mà sai nghĩa gần như không đổi; SFT cũng làm sai 109 câu vốn đúng và làm giảm EX ở nhóm câu khó.

<details>
<summary><strong>Chi phí suy luận của adapter LoRA</strong></summary>

<img src="assets/readme/cost_seconds_per_token.png" width="600">

Mô hình SFT sinh chậm hơn khoảng 34% mỗi token (0,177 so với 0,132 giây trung vị trên T4), dù số token đầu ra gần bằng nhau, vì adapter LoRA chưa được gộp vào trọng số. Gộp adapter trước khi triển khai sẽ bỏ được phần chậm này.

</details>

<br>

## Dữ liệu

<p align="center">
<img src="assets/readme/data_schema.png" width="60%">
<img src="assets/readme/data_sql_components.png" width="30%">
</p>

ViBIRD công bố tập train (9.428 câu trên 69 cơ sở dữ liệu) và tập dev (1.534 câu trên 11 cơ sở dữ liệu). Mỗi câu gồm câu hỏi và kiến thức ngoài (evidence) đã dịch sang tiếng Việt cùng SQL đáp án; cơ sở dữ liệu SQLite lấy từ BIRD gốc nên tên bảng, tên cột và giá trị vẫn là tiếng Anh. Tập dev, dùng làm tập kiểm tra, gồm 925 câu simple, 464 moderate và 145 challenging.

Tập train của ViBIRD (gọi là tập nguồn ViBIRD-train) được chia theo nguyên cơ sở dữ liệu thành tập kiểm định (551 câu) và tập huấn luyện (8.270 câu), sau khi loại 607 câu không chấm được bằng thực thi: SQL đáp án lỗi hoặc chạy quá 30 giây (479), đọc bảng rỗng (25), hoặc lọc theo giá trị mà cơ sở dữ liệu lưu ở dạng khác (103). Dữ liệu SFT lấy từ tập huấn luyện, loại thêm 108 câu có nghi vấn về nội dung, còn **8.162 mẫu**; mỗi mẫu chứa lược đồ của cả cơ sở dữ liệu, toàn bộ mô tả cột có sẵn, kiến thức ngoài và câu hỏi tiếng Việt.

<details>
<summary><strong>Khoảng cách tiếng Việt và tiếng Anh</strong></summary>

<img src="assets/readme/language_gap.png" width="600">

Với cùng cơ sở dữ liệu và cùng đáp án, câu hỏi tiếng Việt thấp hơn câu hỏi tiếng Anh gốc khoảng 3–6 điểm EX. Phần lớn chênh lệch là câu SQL lỗi và câu trả về rỗng, tức mô hình nối sai sang tên cột hoặc giá trị tiếng Anh. Phản hồi thực thi tăng điểm ở cả hai ngôn ngữ nhưng chưa thu hẹp được khoảng cách này.

</details>

<br>

## Cách đánh giá

- **Độ đo:** EX theo định nghĩa của BIRD: câu dự đoán đúng khi trả về cùng tập dòng với SQL chuẩn (bỏ qua thứ tự dòng và dòng trùng, giữ thứ tự cột). Mẫu số luôn là toàn bộ tập; câu thiếu dự đoán bị tính sai.
- **Chia tập:** các tập được gọi theo vai trò. **Tập kiểm định** dùng để chọn mô hình, thiết kế phản hồi và chọn checkpoint; **tập huấn luyện** dùng để tinh chỉnh và lấy ví dụ few-shot; **tập kiểm tra** (tập dev của ViBIRD, vì BIRD không công bố tập test) chỉ dùng để báo cáo, chạy một lần cho mỗi cấu hình đã chốt và không lọc câu nào. Danh sách câu của từng phần nằm trong [splits/](splits/).

| Tên trong báo cáo | Số câu | Tên trong mã nguồn và `outputs/` |
|---|---:|---|
| Tập nguồn ViBIRD-train | 9.428 | `train` |
| Tập huấn luyện (dữ liệu SFT: 8.162 mẫu) | 8.270 | `fit` (gói `vibird_sft_vi`) |
| Tập kiểm định | 551 | `tune` |
| Tập kiểm tra | 1.534 | `dev` |

- **Thống kê:** khoảng tin cậy Wilson 95% cho mỗi tỷ lệ, kiểm định McNemar chính xác cho mỗi so sánh trên cùng tập câu hỏi.
- **Hai điều kiện đo:** mọi lần chạy đều giải mã tham lam (greedy), tối đa 1.024 token mỗi câu trả lời.

| | Điều kiện A | Điều kiện B |
|---|---|---|
| Mô hình | Qwen2.5-Coder-7B, Gemma 4 E4B | Qwen2.5-Coder-7B gốc và SFT (checkpoint 1022) |
| Prompt | Lược đồ, kiến thức ngoài, câu hỏi | Thêm toàn bộ mô tả cột |
| Phục vụ mô hình | vLLM bf16, GPU L4 | Transformers + PEFT NF4/fp16, GPU T4 |
| Giới hạn chạy SQL | 30 giây | Không giới hạn |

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

# Phản hồi thực thi, cấu hình L4 (mặc định: kích hoạt khi lỗi hoặc rỗng, gợi ý giá trị và lược đồ, tối đa 2 vòng)
uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method exec_feedback \
  --base-url http://127.0.0.1:8000/v1

uv run vits-eval outputs/<...>/predictions.jsonl       # chấm lại
uv run vits-analyze outputs/<...>/predictions.jsonl    # phân tích từng lần thử của vòng sửa
```

Các mức đối chứng dùng `--fb-trigger always --fb-content none` (L1) và `--fb-content signal` (L3). Kết quả ghi vào `outputs/<dataset>-<split>-<lang>/<model>/<method>[-<tag>]/`; chạy lại cùng lệnh sẽ tiếp tục từ chỗ dở. Các cờ khác (`--lang en`, `--timeout none`, few-shot `--shots`) và quy trình huấn luyện QLoRA ở [docs/van-hanh.md](docs/van-hanh.md).

Thư mục [outputs/](outputs/) đã có sẵn dự đoán và kết quả chấm của các lượt chạy trong báo cáo, nên có thể tính lại mọi bảng và biểu đồ mà không cần GPU bằng các notebook:

```bash
uv sync --group eda
uv run --group eda python scripts/run_notebooks.py     # chỉ đọc dữ liệu, không ghi đè gói SFT
```

<details>
<summary><strong>Danh sách notebook</strong></summary>

Các notebook trong [notebooks/](notebooks/README.md) được đánh số theo thứ tự chạy; mỗi giai đoạn có một file `plots/*.py` chứa code vẽ, notebook chỉ gọi hàm và giải thích. Hình được vẽ theo quy tắc của [figures4papers](https://github.com/ChenLiu-1996/figures4papers).

| # | Notebook | Nội dung |
|---|---|---|
| 01–03 | `EDA/01_truoc_xu_ly/` | Tải ViBIRD và SQLite, đánh giá ban đầu tập train, khám phá dữ liệu gốc |
| 04–05 | `EDA/02_xu_ly/` | Sàng lọc nguồn, đóng gói dữ liệu SFT tiếng Việt |
| 06–08 | `EDA/03_sau_xu_ly/` | Đánh giá sau xử lý, kiểm tra từng mẫu, biểu đồ tổng hợp |
| 09–10 | `evaluation/` | Benchmark trên tập kiểm tra và các mức phản hồi của mô hình SFT trên Kaggle (GPU) |
| 11 | `results/11_ket_qua_fine_tuning` | Nhật ký huấn luyện và chọn checkpoint |
| 12 | `results/12_danh_gia_truoc_sau_finetuning` | Dev trước và sau tinh chỉnh: EX, McNemar, độ khó, loại lỗi, thời gian |
| 13 | `results/13_chi_phi_va_phan_tich` | Chi phí huấn luyện và suy luận, phản hồi trên mô hình SFT |
| 14 | `benchmark/14_tong_hop_benchmark` | Tổng hợp benchmark của mọi mô hình và mọi mức phản hồi, hình cho báo cáo |

</details>

## Demo ViSQL

[demo/](demo/README.md) là ứng dụng web chạy cục bộ dùng lại đúng prompt, vòng phản hồi và hàm thực thi chỉ đọc của repo. Người dùng hỏi bằng tiếng Việt trên một cơ sở dữ liệu SQLite, xem câu SQL đầu tiên đặt cạnh câu sau vòng sửa, và xem từng thông điệp đã gửi cho mô hình.

```bash
uv run python -m demo      # mở http://127.0.0.1:8765
```

Mặc định ứng dụng chạy Qwen2.5-Coder-3B-Instruct qua MLX trên máy Mac dùng chip Apple; đặt `VISQL_MODEL_URL` để dùng một endpoint tương thích OpenAI khác. Demo cần cơ sở dữ liệu train của BIRD (`--bird-train`).

![Giao diện chính của ViSQL](report/hinh/hinh-5-1-giao-dien-visql.png)

## Cấu trúc thư mục

```text
src/vitext2sql/   gói chính
  data.py, schema.py, prompts.py, llm.py       dữ liệu, lược đồ, prompt, gọi mô hình
  executor.py, evaluation.py, statistics.py    chạy SQL chỉ đọc, chấm EX, Wilson và McNemar
  feedback.py, methods/                        phản hồi thực thi; zero_shot, few_shot, exec_feedback, gold
  preparation/, training/, analysis/           đóng gói dữ liệu SFT, huấn luyện QLoRA, phân tích dữ liệu
  run.py, evaluate.py, analyze.py              lệnh vits-run, vits-eval, vits-analyze
notebooks/        notebook 01–14 theo giai đoạn, mỗi giai đoạn có plots/*.py
outputs/          dự đoán và kết quả chấm của các lượt chạy trong báo cáo
splits/           danh sách câu của tập kiểm định, tập huấn luyện và các câu bị loại
notebooks/sft/configs/          cấu hình 12 mô hình, công thức huấn luyện QLoRA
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
| [docs/phuong-phap.md](docs/phuong-phap.md) | Prompt, cách chấm EX, thiết kế phản hồi thực thi, công thức QLoRA |
| [docs/ket-qua.md](docs/ket-qua.md) | Bảng kết quả và các đối chứng |
| [docs/van-hanh.md](docs/van-hanh.md) | Lệnh chạy, chấm điểm, huấn luyện và phục vụ mô hình |

## Dữ liệu và giấy phép

- Mã nguồn phát hành theo giấy phép [MIT](LICENSE).
- [ViBIRD](https://huggingface.co/datasets/hoadm/vibird) và [BIRD](https://bird-bench.github.io/) giữ giấy phép của bản phát hành gốc (CC BY-SA 4.0). Repo không kèm tệp câu hỏi hay cơ sở dữ liệu gốc; `scripts/download_data.py` tải chúng từ nguồn chính thức. Các tệp trong `outputs/` có trích câu SQL và mã câu hỏi của hai bộ dữ liệu này.
- Adapter QLoRA đã huấn luyện chưa được công bố cùng repo.

## Tác giả

Phan Quốc Viễn và Nghiêm Quang Huy, Khoa Công nghệ Thông tin, Trường Đại học Sư phạm Kỹ thuật TP.HCM. Giảng viên hướng dẫn: TS. Phan Thị Huyền Trang.
