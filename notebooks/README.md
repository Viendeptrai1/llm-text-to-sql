# notebooks/

Toàn bộ phần việc, chia theo giai đoạn:

| Thư mục | Nội dung |
|---|---|
| `EDA/01_truoc_xu_ly/` | Tải ViBIRD (`download_vibird`), khám phá dữ liệu thô (`vibird_eda`), đánh giá ban đầu tập train (`01_audit_vibird`). |
| `EDA/02_xu_ly/` | Sàng lọc nguồn (`02_prepare_vibird`), đóng gói SFT tiếng Việt (`05_chuan_bi_sft_tieng_viet`), báo cáo xử lý, hai snapshot rà soát. |
| `EDA/03_sau_xu_ly/` | Đánh giá sau xử lý (`03_evaluate_vibird`), kiểm tra từng record (`04_thong_ke_record_sft`), tổng hợp biểu đồ cuối (`vibird_eda_final`). |
| `common/` | Style biểu đồ (`figure_style.py`) và các biểu đồ dùng ở nhiều bước (`shared_plots.py`). |
| `data_preparation/` | Chỉ còn bốn file JSON rà soát. `manifest.json` của gói SFT ghi lại đường dẫn của chúng, nên không được di chuyển, đổi tên hay format lại. |
| `training/` | Kế hoạch fine-tuning và checklist QLoRA (tài liệu lịch sử). |
| `evaluation/` | Notebook benchmark ViBIRD dev trên Kaggle. |
| `results/` | `danh_gia_truoc_sau_finetuning`: hiệu suất trước và sau fine-tuning trên ViBIRD dev cùng các metric. `ket_qua_fine_tuning`: chọn checkpoint trên tune và nhật ký huấn luyện. |

Mỗi thư mục bước (và `results/`) có một thư mục con `plots/` chứa **một file `.py`** gom toàn bộ code vẽ của bước đó: `raw_plots.py`, `processing_plots.py`, `processed_plots.py`, `results_plots.py`. Notebook chỉ import từ file này rồi gọi hàm; không viết code vẽ trong notebook.

Tên notebook giữ số thứ tự cũ (01–05) để dễ tra lịch sử. Hình sinh ra (`EDA/figures/`, `results/figures/`) không đưa vào git. Giải thích chi tiết ở [docs/du-lieu.md](../docs/du-lieu.md) và [docs/ket-qua.md](../docs/ket-qua.md).
