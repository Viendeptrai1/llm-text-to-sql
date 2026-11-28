"""Run the project notebooks in order, read-only by default.

    uv run --group eda python scripts/run_notebooks.py            # all local steps
    uv run --group eda python scripts/run_notebooks.py --only 3 8  # chosen steps
    uv run --group eda python scripts/run_notebooks.py --out runs/  # leave notebooks untouched

Notebooks only read data and write figures/tables. Data packages are rebuilt
only with --rebuild, which archives the old package first (see
vitext2sql.preparation.safe_output). Steps 9-10 run on Kaggle GPUs and are
listed but never executed here.
"""

import argparse
import asyncio
import os
import sys
import time
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks"

# (number, path, what it does). Order is the run order.
STEPS = [
    (1, "EDA/01_truoc_xu_ly/01_tai_du_lieu.ipynb", "Tải/kiểm tra ViBIRD và SQLite"),
    (2, "EDA/01_truoc_xu_ly/02_danh_gia_ban_dau.ipynb", "Đánh giá ban đầu tập train"),
    (3, "EDA/01_truoc_xu_ly/03_eda_du_lieu_goc.ipynb", "EDA dữ liệu gốc"),
    (4, "EDA/02_xu_ly/04_sang_loc_vibird.ipynb", "Sàng lọc nguồn (chỉ đọc)"),
    (5, "EDA/02_xu_ly/05_chuan_bi_sft_tieng_viet.ipynb", "Gói SFT tiếng Việt (chỉ đọc)"),
    (6, "EDA/03_sau_xu_ly/06_danh_gia_sau_xu_ly.ipynb", "Đánh giá sau xử lý"),
    (7, "EDA/03_sau_xu_ly/07_thong_ke_record_sft.ipynb", "Thống kê record SFT"),
    (8, "EDA/03_sau_xu_ly/08_eda_sau_xu_ly.ipynb", "EDA sau xử lý"),
    (9, "evaluation/09_kaggle_benchmark_dev.ipynb", "Benchmark dev (Kaggle GPU)"),
    (10, "evaluation/sft_feedback/10_kaggle_sft_feedback.ipynb", "SFT + feedback (Kaggle GPU)"),
    (11, "results/11_ket_qua_fine_tuning.ipynb", "Kết quả fine-tuning"),
    (12, "results/12_danh_gia_truoc_sau_finetuning.ipynb", "Đánh giá trước/sau fine-tuning"),
    (13, "results/13_chi_phi_va_phan_tich.ipynb", "Chi phí và phân tích thêm"),
    (14, "benchmark/14_tong_hop_benchmark.ipynb", "Tổng hợp benchmark"),
]
KAGGLE_ONLY = {9, 10}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", type=int, nargs="+", help="chỉ chạy các bước này")
    parser.add_argument("--from", dest="start", type=int, default=1, help="bắt đầu từ bước")
    parser.add_argument("--out", type=Path, help="ghi notebook đã chạy vào thư mục này")
    parser.add_argument("--timeout", type=int, default=3600, help="giây tối đa mỗi cell")
    parser.add_argument("--stop-on-error", action="store_true", help="dừng ở bước lỗi đầu tiên")
    parser.add_argument(
        "--rebuild", action="store_true", help="tạo lại gói dữ liệu (bản cũ được lưu trữ trước)"
    )
    return parser.parse_args()


def run(number, relative, timeout, out):
    path = NB / relative
    notebook = nbformat.read(path, as_version=4)
    # "python3" resolves to this interpreter, so the kernel sees the project env.
    client = NotebookClient(
        notebook,
        timeout=timeout,
        kernel_name="python3",
        resources={"metadata": {"path": str(path.parent)}},
    )
    try:
        client.execute()
    finally:
        target = path if out is None else out / path.name
        target.parent.mkdir(parents=True, exist_ok=True)
        nbformat.write(notebook, target)


def main():
    args = parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # Vietnamese output on Windows consoles
    if sys.platform == "win32":  # zmq needs a selector loop; avoids a warning per notebook
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    os.environ["VITS_REBUILD"] = "1" if args.rebuild else "0"
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    chosen = [s for s in STEPS if (s[0] in args.only if args.only else s[0] >= args.start)]
    print(f"Chế độ: {'TẠO LẠI dữ liệu' if args.rebuild else 'chỉ đọc dữ liệu'}\n")
    summary = []
    for number, relative, label in chosen:
        if number in KAGGLE_ONLY:
            summary.append((number, label, "bỏ qua (chạy trên Kaggle)", 0.0))
            continue
        print(f"[{number:02d}] {label} ...", flush=True)
        start = time.monotonic()
        try:
            run(number, relative, args.timeout, args.out)
            status = "xong"
        except CellExecutionError as error:
            last = str(error).strip().splitlines()[-1]
            status = f"LỖI: {last[:120]}"
        summary.append((number, label, status, time.monotonic() - start))
        print(f"     {status} ({summary[-1][3]:.0f} s)", flush=True)
        if status.startswith("LỖI") and args.stop_on_error:
            break

    print("\nTóm tắt")
    for number, label, status, seconds in summary:
        print(f"  {number:02d}  {label:<34} {status}  {seconds:6.0f} s")
    return 1 if any(s[2].startswith("LỖI") for s in summary) else 0


if __name__ == "__main__":
    sys.exit(main())
