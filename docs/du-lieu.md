# Dữ liệu

Dự án chỉ dùng **ViBIRD**: bản tiếng Việt của BIRD. Câu hỏi và evidence được dịch sang tiếng Việt; tên bảng, tên cột, giá trị và mô tả cột giữ nguyên tiếng Anh.

## Nguồn và vị trí

| Thành phần | Nguồn | Vị trí local |
|---|---|---|
| Câu hỏi, evidence, SQL đáp án | HF [`hoadm/vibird`](https://huggingface.co/datasets/hoadm/vibird) | `data/vibird/vibird_{train,dev}.json` (9.428 · 1.534 câu) |
| SQLite + CSV mô tả cột | [BIRD](https://bird-bench.github.io/) | `data/bird/{dev,train}_databases/` (11 · 70 database) |
| BIRD train gốc (đối chiếu evidence) | `train.zip` của BIRD | `data/vibird/bird_train_original.json` |
| Gói SFT tiếng Việt | tự xây dựng | `data/processed/vibird_sft_vi/` |

```bash
uv run python scripts/download_data.py               # JSON + database dev
uv run python scripts/download_data.py --bird-train  # thêm database train (~32 GB)
```

`VITS_DATA_DIR` trỏ code tới thư mục dữ liệu khác `data/`. Bản sao riêng tư: HF `kotorii1/vits-data` (Colab, `scripts/colab_setup.sh`) và Kaggle `phanvin/vits-bird` (`source scripts/kaggle_data.sh`, thêm `WITH_BIRD_TRAIN=1` nếu cần train). Trên Kaggle phải chép database ra ổ cục bộ: đọc thẳng `/kaggle/input` chậm tới mức gold chỉ còn 80,4%.

## Chia tập

| Tập | Vai trò |
|---|---|
| `tune` (551 câu, 7 database) | chọn mô hình, phát triển phương pháp, chọn checkpoint |
| `fit` (8.270 câu) | dữ liệu fine-tune, nguồn few-shot |
| ViBIRD dev (1.534 câu) | **chỉ để báo cáo**, chạy một lần cho mỗi cấu hình đã chốt; không lọc câu nào |

`tune` và `fit` được chia theo nguyên database, nên `tune` cũng gồm các schema mô hình chưa thấy, giống dev. Danh sách nằm trong `splits/vibird_train.json` (tạo bằng `scripts/make_splits.py`, chọn bằng `--subset`). 607 câu train bị loại vì không chấm được bằng thực thi:

| Lý do | Số câu |
|---|---:|
| SQL đáp án lỗi hoặc chạy quá 30 giây | 479 |
| SQL đáp án đọc bảng rỗng, nên mọi câu trả về rỗng đều "đúng" | 25 |
| SQL đáp án lọc theo giá trị mà database lưu ở dạng khác (`'Little Mermaid'` so với `'The Little Mermaid'`) | 103 |

Hai lý do sau được phát hiện bằng `scripts/check_gold.py`.

## Gói SFT tiếng Việt

`data/processed/vibird_sft_vi/` có **8.162 mẫu train** (lấy từ `fit` sau khi sàng lọc) và **551 mẫu tune**. Mỗi mẫu là một hội thoại gồm schema của toàn database, toàn bộ mô tả cột có sẵn, evidence và câu hỏi tiếng Việt; SQL đáp án nằm ở lượt `assistant`. Khi thiếu evidence, prompt ghi `Không có thông tin.` và không tự thêm thông tin từ CSV.

| File | Nội dung |
|---|---|
| `train.jsonl`, `tune.jsonl` | hội thoại (`messages`) |
| `*_index.jsonl` | ID, database, nguồn evidence, các sửa SQL đã xác minh, hash prompt |
| `metadata.jsonl` | mô tả cột dùng cho prompt train và đánh giá (`--column-descriptions`) |
| `fit_exclusions.jsonl`, `clean_outside_fit.jsonl` | 108 câu của `fit` bị loại và 106 câu sạch nằm ngoài `fit`, kèm lý do; chỉ lưu để truy nguồn |
| `manifest.json` | hash của nguồn, code, SQLite và đầu ra |
| `*_token_lengths_qwen.jsonl`, `token_audit_qwen.json` | độ dài token theo từng mẫu |

Toàn bộ notebook nằm trong `notebooks/EDA/`, chia theo ba bước: `01_truoc_xu_ly/` (tải dữ liệu, EDA và audit dữ liệu thô), `02_xu_ly/` (sàng lọc và đóng gói SFT), `03_sau_xu_ly/` (đánh giá và trực quan hóa sau xử lý). [Báo cáo xử lý](../notebooks/EDA/02_xu_ly/bao-cao-xu-ly-vibird.md) ghi lại các quyết định. Code nằm ở `vitext2sql.preparation`. `data/processed/vibird_sft_en/` là đầu ra rà soát nguồn tiếng Anh: vẫn cần để truy nguồn, nhưng không phải dữ liệu train.

Bốn file JSON rà soát trong `notebooks/data_preparation/` (`curated_repairs`, `semantic_review`, `verified_evidence_rules`, `verified_column_notes`) đã được manifest ghi lại theo đúng đường dẫn và nội dung: không đổi tên, không di chuyển, không format lại.

Xác minh sâu (đọc toàn bộ SQLite, nên chạy trên cloud):

```bash
uv run --group eda python -c "from pathlib import Path; from vitext2sql.data import DATA_DIR; from vitext2sql.preparation.vietnamese_sft import read_vietnamese_sft; print(read_vietnamese_sft(Path.cwd(), DATA_DIR)['counts'])"
```

## Khám phá dữ liệu

Thứ tự đọc: [tải dữ liệu](../notebooks/EDA/01_truoc_xu_ly/01_tai_du_lieu.ipynb) → [EDA ViBIRD](../notebooks/EDA/01_truoc_xu_ly/03_eda_du_lieu_goc.ipynb) → [EDA sau xử lý](../notebooks/EDA/03_sau_xu_ly/08_eda_sau_xu_ly.ipynb). Cài môi trường bằng `uv sync --group eda`. Phân tích nằm ở `vitext2sql.analysis`, hàm vẽ nằm trong thư mục `plots/` của từng bước (ví dụ `01_truoc_xu_ly/plots/raw_plots.py`); style và biểu đồ dùng chung ở `notebooks/common/`. Hình xuất PNG 300 DPI và PDF vào `notebooks/EDA/figures/` (không đưa vào git), theo quy tắc của [figures4papers](https://github.com/ChenLiu-1996/figures4papers) (bản tham khảo đặt tại `third_party/figures4papers/`).

Giấy phép: ViBIRD CC BY-SA 4.0; BIRD theo giấy phép của bản phát hành gốc.
