# Notebooks

- [EDA](EDA/) (01–08) — tải, xử lý và thống kê dữ liệu ViBIRD.
- [SFT](sft/README.md) — huấn luyện Qwen và Gemma trên Modal. [Cấu hình, điểm EX dev và link tải adapter](sft/SFT_BENCHMARK_SUMMARY.md).
- [Evaluation](evaluation/) (09–10) — notebook chấm trên Kaggle.
- [Kết quả SFT](11_ket_qua_sft/11_bao_cao_sft.ipynb) (11) — log train, EX tune và benchmark dev.

Mở notebook bằng Jupyter hoặc VS Code và chọn kernel `.venv`. Chạy riêng báo cáo SFT từ gốc repo bằng `uv run --locked --group eda python scripts/run_notebooks.py --only 11`.

Báo cáo đọc bản trích số liệu đi kèm. Khi có log gốc trong `outputs/`, chạy `uv run --locked python scripts/export_sft_report.py` để xuất lại bản trích.
