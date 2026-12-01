# notebooks/

Các notebook được đánh số theo **thứ tự chạy**, từ 01 đến 14.

## Chạy toàn bộ

```bash
uv sync --group eda
uv run --group eda python scripts/run_notebooks.py
```

Lệnh trên chạy lần lượt các bước 01–14 và in bảng tóm tắt ở cuối. Bước nào lỗi thì vẫn chạy tiếp các bước sau. Notebook được ghi lại kèm kết quả mới, nên mở ra là thấy ngay bảng và biểu đồ.

- Chỉ chạy vài bước: `--only 3 8`. Chạy từ một bước trở đi: `--from 6`.
- Giữ nguyên notebook gốc, ghi bản đã chạy ra thư mục khác: `--out runs/`.
- Dừng ở bước lỗi đầu tiên: `--stop-on-error`.

Cũng có thể mở từng notebook trong Jupyter/VS Code (chọn kernel `.venv`) và chạy từ trên xuống.

## Không ghi đè dữ liệu

Mặc định mọi notebook **chỉ đọc** dữ liệu. Chúng chỉ ghi hình, bảng và CSV vào `EDA/figures/`, `results/figures/` và `benchmark/figures/`; các file này được tạo lại mỗi lần chạy.

Chỉ hai bước có thể tạo lại dữ liệu đã đóng băng, và chỉ khi được yêu cầu rõ:

| Bước | Thư mục có thể bị tạo lại |
|---|---|
| 04 | `data/processed/vibird_sft_en/` |
| 05 | `data/processed/vibird_sft_vi/`, gói đã dùng để huấn luyện |

Muốn tạo lại thì chạy `scripts/run_notebooks.py --rebuild` (hoặc đặt biến môi trường `VITS_REBUILD=1`). Trước khi ghi, bản cũ được chép sang `data/archives/<tên>-<thời gian>/`. Không cần tạo lại để xem kết quả.

Bước 01 chỉ tải khi chưa có dữ liệu (đặt `VITS_DOWNLOAD=1` để tải phần còn thiếu).

## Các bước

| # | Notebook | Nội dung | Cần |
|---|---|---|---|
| 01 | `EDA/01_truoc_xu_ly/01_tai_du_lieu` | Tải và kiểm tra ViBIRD, SQLite | Internet nếu chưa có `data/` |
| 02 | `EDA/01_truoc_xu_ly/02_danh_gia_ban_dau` | Đánh giá ban đầu tập train | `data/` |
| 03 | `EDA/01_truoc_xu_ly/03_eda_du_lieu_goc` | Khám phá dữ liệu gốc | `data/` |
| 04 | `EDA/02_xu_ly/04_sang_loc_vibird` | Sàng lọc nguồn tiếng Anh | `data/processed/vibird_sft_en/` |
| 05 | `EDA/02_xu_ly/05_chuan_bi_sft_tieng_viet` | Gói SFT tiếng Việt | `data/processed/vibird_sft_vi/` |
| 06 | `EDA/03_sau_xu_ly/06_danh_gia_sau_xu_ly` | Đánh giá sau xử lý | bước 04 |
| 07 | `EDA/03_sau_xu_ly/07_thong_ke_record_sft` | Kiểm tra từng record SFT | bước 04–05 |
| 08 | `EDA/03_sau_xu_ly/08_eda_sau_xu_ly` | Biểu đồ tổng hợp sau xử lý | bước 04–05 |
| 09 | `evaluation/09_kaggle_benchmark_dev` | Chấm ViBIRD dev | GPU Kaggle, không chạy cục bộ |
| 10 | `evaluation/sft_feedback/10_kaggle_sft_feedback` | SFT + phản hồi thực thi | GPU Kaggle, không chạy cục bộ |
| 11 | `results/11_ket_qua_fine_tuning` | Chọn checkpoint, nhật ký huấn luyện | archive huấn luyện |
| 12 | `results/12_danh_gia_truoc_sau_finetuning` | Dev trước và sau fine-tuning | kết quả bước 09 |
| 13 | `results/13_chi_phi_va_phan_tich` | Chi phí huấn luyện và suy luận, phản hồi trên mô hình SFT | archive + `outputs/` |
| 14 | `benchmark/14_tong_hop_benchmark` | Tổng hợp benchmark: EX, token, thời gian, lỗi SQL, độ khó, tiếng Việt/Anh | `outputs/vibird-dev-*/` |

Bước 11–12 đọc archive kết quả tại `../vits-training-archive/` (đổi bằng `VITS_ARTIFACTS_DIR`). Huấn luyện chạy trên Modal theo [kế hoạch](training/ke-hoach-fine-tuning.md), không nằm trong notebook.

## Thư mục khác

| Thư mục | Nội dung |
|---|---|
| `common/` | Style biểu đồ (`figure_style.py`), biểu đồ và bảng ảnh dùng chung (`shared_plots.py`). |
| `*/plots/` | Mỗi giai đoạn một file `.py` chứa toàn bộ code vẽ; notebook chỉ gọi hàm. |
| `data_preparation/` | Bốn file JSON rà soát. `manifest.json` của gói SFT ghi đường dẫn của chúng: không di chuyển, đổi tên hay format lại. |
| `training/` | Kế hoạch fine-tuning và checklist QLoRA. |
| [`sft/`](sft/README.md) | Cấu hình huấn luyện, cấu hình mô hình và app Modal. |

Hình sinh ra không đưa vào git. Chi tiết ở [docs/du-lieu.md](../docs/du-lieu.md) và [docs/ket-qua.md](../docs/ket-qua.md).
