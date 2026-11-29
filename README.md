# vitext2sql: Text-to-SQL tiếng Việt với phản hồi thực thi

Mã nguồn, dữ liệu kết quả và báo cáo của tiểu luận chuyên ngành **"Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi"** (Khoa Công nghệ Thông tin, Trường Đại học Sư phạm Kỹ thuật TP.HCM, 2026).

Đề tài nghiên cứu cách giúp các mô hình ngôn ngữ lớn mã nguồn mở cỡ nhỏ (tối đa khoảng 10 tỉ tham số, chạy được trên một GPU) trả lời câu hỏi tiếng Việt trên cơ sở dữ liệu có tên bảng, tên cột và giá trị tiếng Anh. Thực nghiệm dùng bộ dữ liệu [ViBIRD](https://huggingface.co/datasets/hoadm/vibird) và so sánh hai hướng cải thiện với baseline zero-shot:

- **Phản hồi thực thi lúc suy luận:** chạy thử câu SQL của mô hình ở chế độ chỉ đọc; nếu câu lỗi, quá hạn, trả về rỗng hoặc toàn NULL, gửi lại cho mô hình thông báo lỗi kèm gợi ý giá trị và gợi ý lược đồ lấy từ chính cơ sở dữ liệu. Vòng sửa không dùng SQL chuẩn.
- **Tinh chỉnh có giám sát bằng QLoRA:** tinh chỉnh Qwen2.5-Coder-7B-Instruct trên 8.162 mẫu tiếng Việt đã sàng lọc.

Ví dụ dưới đây lấy từ ứng dụng minh họa ViSQL. Với câu hỏi "Liệt kê mã các đoàn tàu chạy theo hướng đông.", mô hình viết điều kiện lọc bằng tiếng Việt (`direction = 'đông'`) nên truy vấn trả về 0 dòng. Phản hồi thực thi báo cho mô hình rằng cột này chỉ lưu `'east'` và `'west'`, và ở lượt sửa, mô hình viết lại đúng giá trị:

![So sánh câu SQL lần sinh đầu và câu SQL sau vòng sửa trong ViSQL](report/hinh/hinh-5-2-so-sanh-sql.png)

## Hệ thống

Hai hướng cải thiện dùng chung một quy trình: dựng prompt từ câu hỏi tiếng Việt và lược đồ SQLite tiếng Anh, gọi mô hình, chạy câu SQL ở chế độ chỉ đọc, rồi chấm EX. Mô hình đã tinh chỉnh được dùng bằng cách nạp adapter QLoRA vào mô hình gốc; mọi bước còn lại giữ nguyên.

![Kiến trúc hệ thống với hai hướng cải thiện](report/hinh/hinh-3-1-kien-truc-he-thong.png)

Vòng phản hồi chỉ được kích hoạt khi câu SQL lỗi, quá hạn, trả về rỗng hoặc toàn NULL, và chạy tối đa 2 vòng. Vòng lặp dừng sớm nếu mô hình trả lại câu cũ hoặc lặp một câu đã thử; nếu lần sửa cuối bị lỗi, hệ thống nộp lần chạy được gần nhất.

![Vòng lặp phản hồi thực thi](report/hinh/hinh-3-2-vong-lap-phan-hoi.png)

## Kết quả chính

Độ chính xác thực thi (EX, %) trên toàn bộ 1.534 câu ViBIRD dev, câu hỏi tiếng Việt:

| Mô hình | Zero-shot (L0) | + Phản hồi thực thi (L4) | Lần gọi mô hình / câu (L4) |
|---|---:|---:|---:|
| Qwen2.5-Coder-7B-Instruct | 47,59 | 51,56 | 1,30 |
| Gemma 4 E4B-it | 51,37 | **56,58** | 1,24 |
| Qwen2.5-Coder-7B sau QLoRA † | 52,61 | **56,13** | 1,21 |

† Hàng này đo ở điều kiện khác hai hàng trên: prompt có mô tả cột, Transformers + PEFT NF4 trên T4, không giới hạn thời gian chạy SQL. Hai hàng trên đo bằng vLLM bf16 trên L4, prompt không có mô tả cột, giới hạn 30 giây. Trong cùng điều kiện với hàng †, Qwen2.5-Coder-7B gốc đạt 47,13%. Mọi so sánh chỉ hợp lệ trong cùng một điều kiện đo.

Để biết mức tăng đến từ đâu, đề tài dùng một thang đối chứng năm mức trên cùng vòng lặp: L0 là zero-shot; L1 cho mô hình tự xem lại mọi câu mà không có thông tin thực thi; L2 chỉ cho tự xem lại những câu lỗi hoặc rỗng; L3 chỉ báo rằng kết quả có dấu hiệu sai; L4 gửi phản hồi đầy đủ. Thanh sai số là khoảng tin cậy Wilson 95%.

![EX trên ViBIRD dev theo thang thông tin L0–L4](report/hinh/hinh-4-3-thang-thong-tin-dev.png)

Các phát hiện chính:

- Mọi mức tăng ở bảng trên đều có ý nghĩa thống kê (kiểm định McNemar chính xác, p < 0,001).
- Thang đối chứng L0–L4 cho thấy phần quyết định là **nội dung** phản hồi (lỗi SQLite, gợi ý giá trị, gợi ý lược đồ), không phải việc gọi mô hình thêm một lượt. Few-shot với ví dụ từ cơ sở dữ liệu khác làm giảm EX khoảng 2,8 điểm.
- Phản hồi thực thi và tinh chỉnh cùng sửa một loại lỗi: sai tên cột và sai dạng giá trị. Khoảng 30% câu dev có câu SQL chạy ra dữ liệu nhưng sai nghĩa; nhóm này đặt trần khoảng 70% cho mọi phương pháp chỉ kích hoạt theo kết quả thực thi.
- Câu hỏi tiếng Việt thấp hơn câu hỏi tiếng Anh gốc 3–6 điểm, phần lớn do thêm câu SQL lỗi và câu trả về rỗng.

Chi tiết, các đối chứng và giới hạn của từng kết quả ở [Chương 4 của báo cáo](report/chuong/04-thuc-nghiem.md).

## Cách đánh giá

- **Độ đo:** EX theo định nghĩa của BIRD: câu dự đoán đúng khi trả về cùng tập dòng với SQL chuẩn (bỏ qua thứ tự dòng và dòng trùng, giữ thứ tự cột). Mẫu số luôn là toàn bộ tập; câu thiếu dự đoán bị tính sai.
- **Chia tập:** tập train của ViBIRD được tách theo cơ sở dữ liệu thành `tune` (551 câu, 7 cơ sở dữ liệu) để chọn mô hình, thiết kế phản hồi và chọn checkpoint, và `fit` (8.270 câu, 62 cơ sở dữ liệu) để huấn luyện và lấy ví dụ few-shot. Tập dev (1.534 câu, 11 cơ sở dữ liệu) chỉ dùng để báo cáo, chạy một lần cho mỗi cấu hình đã chốt và không lọc câu nào. Danh sách câu của từng phần nằm trong [splits/](splits/).
- **Thống kê:** khoảng tin cậy Wilson 95% cho mỗi tỷ lệ, kiểm định McNemar chính xác cho mỗi so sánh trên cùng tập câu hỏi.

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

Các lượt chạy gọi mô hình qua một endpoint tương thích OpenAI. Cách đơn giản nhất là phục vụ mô hình bằng [vLLM](https://docs.vllm.ai/) trên máy có GPU; lệnh `vllm serve` cho từng mô hình (trọng số, revision, độ dài ngữ cảnh) được sinh từ [configs/models.yaml](configs/models.yaml):

```bash
uv run python scripts/vllm_cmd.py qwen2.5-coder-7b --gpu l4     # in lệnh vllm serve
```

Sau đó chạy và chấm:

```bash
# Zero-shot trên dev
uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method zero_shot \
  --base-url http://127.0.0.1:8000/v1

# Phản hồi thực thi, cấu hình L4 (mặc định: kích hoạt khi lỗi hoặc rỗng, gợi ý giá trị và lược đồ, tối đa 2 vòng)
uv run vits-run --dataset vibird --model qwen2.5-coder-7b --method exec_feedback \
  --base-url http://127.0.0.1:8000/v1

uv run vits-eval outputs/<...>/predictions.jsonl       # chấm lại
uv run vits-analyze outputs/<...>/predictions.jsonl    # phân tích từng lần thử của vòng sửa
```

Kết quả ghi vào `outputs/<dataset>-<split>-<lang>/<model>/<method>[-<tag>]/`; chạy lại cùng lệnh sẽ tiếp tục từ chỗ dở. Các cờ khác (`--lang en`, `--timeout none`, các trục của phản hồi `--fb-*`, few-shot `--shots`) và quy trình huấn luyện QLoRA ở [docs/van-hanh.md](docs/van-hanh.md).

Thư mục [outputs/](outputs/) đã có sẵn dự đoán và kết quả chấm của các lượt chạy trong báo cáo, nên có thể tính lại mọi bảng và biểu đồ mà không cần GPU, chẳng hạn bằng notebook [14_tong_hop_benchmark](notebooks/benchmark/14_tong_hop_benchmark.ipynb) (cài thêm `uv sync --group eda`).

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
notebooks/        phân tích dữ liệu, huấn luyện, đánh giá và biểu đồ, theo thứ tự các bước
outputs/          dự đoán và kết quả chấm của các lượt chạy trong báo cáo
splits/           danh sách câu của tune, fit và các câu bị loại
configs/          cấu hình 12 mô hình, công thức huấn luyện QLoRA
scripts/          tải dữ liệu, chia tập, phục vụ mô hình, báo cáo
demo/             ứng dụng ViSQL
report/           báo cáo tiểu luận (Word và Markdown) và script dựng báo cáo
tests/            kiểm thử
```

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [report/](report/README.md) | Báo cáo tiểu luận: [bản Word](report/bao-cao-hoan-chinh.docx), [bản Markdown](report/bao-cao-hoan-chinh.md) và [mục lục](report/muc-luc.md) |
| [docs/du-lieu.md](docs/du-lieu.md) | ViBIRD, cách chia tune/fit/dev, gói dữ liệu SFT tiếng Việt |
| [docs/phuong-phap.md](docs/phuong-phap.md) | Prompt, cách chấm EX, thiết kế phản hồi thực thi, công thức QLoRA |
| [docs/ket-qua.md](docs/ket-qua.md) | Bảng kết quả và các đối chứng |
| [docs/van-hanh.md](docs/van-hanh.md) | Lệnh chạy, chấm điểm, huấn luyện và phục vụ mô hình |

## Dữ liệu và giấy phép

- Mã nguồn phát hành theo giấy phép [MIT](LICENSE).
- [ViBIRD](https://huggingface.co/datasets/hoadm/vibird) và [BIRD](https://bird-bench.github.io/) giữ giấy phép của bản phát hành gốc (CC BY-SA 4.0). Repo không kèm tệp câu hỏi hay cơ sở dữ liệu gốc; `scripts/download_data.py` tải chúng từ nguồn chính thức. Các tệp trong `outputs/` có trích câu SQL và mã câu hỏi của hai bộ dữ liệu này.
- Adapter QLoRA đã huấn luyện chưa được công bố cùng repo.

## Tác giả

Phan Quốc Viễn và Nghiêm Quang Huy, Khoa Công nghệ Thông tin, Trường Đại học Sư phạm Kỹ thuật TP.HCM. Giảng viên hướng dẫn: TS. Phan Thị Huyền Trang.
