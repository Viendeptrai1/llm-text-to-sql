"""Build Chapter 3 figures from ViBIRD records and the saved split manifest."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from make_splits import N_SEEDS, mix, split_by_db, tv_distance  # noqa: E402

BLUE, GREEN, GREY, EDGE = "#0F4D92", "#8BCF8B", "#CFCECE", "#4D4D4D"
FILENAMES = {
    "cleaning": "ch3-lam-sach-vibird.png",
    "seed": "ch3-so-sanh-cach-chia.png",
    "classes": "ch3-phan-bo-loai-sql.png",
}
STYLE = {
    "font.family": "DejaVu Sans",
    "font.size": 10.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "axes.linewidth": 1.2,
    "legend.frameon": False,
    "savefig.dpi": 300,
    "savefig.facecolor": "white",
}


def number(value: float, decimals: int = 2) -> str:
    return f"{value:.{decimals}f}".replace(".", ",")


def read_json(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def fit_reason(text: str) -> str:
    if text.startswith("Câu hỏi và SQL có điểm"):
        return "Câu hỏi và SQL cần xác minh"
    if text.startswith("Giá trị SQL"):
        return "Giá trị lọc thiếu căn cứ"
    if text.startswith("Evidence tiếng Anh"):
        return "Kiến thức ngoài không hợp lệ"
    if text.startswith("Chưa xác nhận"):
        return "Chưa xác nhận được kết quả"
    if text.startswith(("Trùng hoàn toàn", "conflicting_sql", "Cùng đầu vào")):
        return "Đầu vào trùng hoặc xung đột"
    raise ValueError(f"Unrecognized SFT exclusion: {text}")


def train_reason(text: str) -> str:
    if text.startswith("gold value "):
        return "Giá trị lọc không khớp"
    if text.startswith("gold reads a table"):
        return "Truy vấn đọc bảng rỗng"
    if text == "timeout" or text.startswith("unstable:"):
        return "Quá hạn hoặc chạy thiếu ổn định"
    if text.startswith("OperationalError:"):
        return "SQLite báo lỗi"
    raise ValueError(f"Unrecognized split exclusion: {text}")


def write_figure(fig, output: Path, key: str) -> None:
    fig.savefig(output / FILENAMES[key], bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def plot_cleaning(split: dict, output: Path) -> None:
    groups = Counter(train_reason(r) for r in split["excluded"].values())
    exclusion_file = ROOT / "data/processed/vibird_sft_vi/fit_exclusions.jsonl"
    exclusions = [json.loads(line) for line in exclusion_file.read_text(encoding="utf-8").splitlines()]
    sft = Counter(fit_reason(r["reason"]) for r in exclusions)
    assert len(exclusions) == len({r["id"] for r in exclusions}) == 108
    assert {r["id"] for r in exclusions} <= set(split["subsets"]["fit"])
    fig, axes = plt.subplots(2, 1, figsize=(7.55, 5.15), height_ratios=(4, 5))
    for ax, stats, title, color, xmax, tick in (
        (axes[0], groups, "A. Làm sạch train", BLUE, 390, 100),
        (axes[1], sft, "B. Chuẩn bị SFT", GREEN, 75, 20),
    ):
        labels, values = zip(*stats.most_common())
        bars = ax.barh(labels, values, height=.60, color=color, edgecolor=EDGE, lw=.8)
        ax.invert_yaxis()
        ax.bar_label(bars, padding=5, fontsize=11)
        ax.set(xlim=(0, xmax), xlabel="Câu bị loại (câu)")
        ax.xaxis.set_major_locator(MultipleLocator(tick))
        ax.set_title(title, loc="left", fontsize=11.5, fontweight="bold", pad=7)
    fig.tight_layout(pad=.75, h_pad=1.45)
    write_figure(fig, output, "cleaning")


def plot_seed_selection(raw: list[dict], split: dict, output: Path) -> None:
    reference = mix(raw, "sql_class")
    distances = []
    selected_dbs = set(split["tune_dbs"])
    for seed in range(N_SEEDS):
        dbs = set(split_by_db(raw, split["target"], split["max_db_size"], seed))
        held_out = [r for r in raw if r["db_id"] in dbs]
        distance = tv_distance(reference, mix(held_out, "sql_class"))
        distances.append((distance, seed))
        if seed == split["seed"]:
            assert dbs == selected_dbs
            assert round(distance, 4) == split["tv_distance"]
    distances.sort()
    assert distances[0][1] == split["seed"]
    values = 100 * np.array([distance for distance, _ in distances])
    fig, ax = plt.subplots(figsize=(7.4, 3.3))
    ranks = np.arange(1, len(values) + 1)
    ax.scatter(ranks, values, s=17, color=GREY, edgecolors="#7E7E7E", linewidths=.45)
    ax.scatter(1, values[0], facecolor=BLUE, edgecolor=EDGE, s=72, zorder=4)
    ax.annotate(
        f"Seed {split['seed']} · {number(values[0])}%",
        (1, values[0]), (25, 3.5), textcoords="data",
        fontweight="bold", color=BLUE, ha="left", va="center",
        arrowprops={"arrowstyle": "-", "color": BLUE, "shrinkA": 4, "shrinkB": 5},
    )
    median = float(np.median(values))
    ax.axhline(median, color="#808080", linewidth=.85, linestyle=(0, (4, 3)), zorder=0)
    ax.annotate(f"Trung vị {number(median)}%", (190, median), xytext=(0, -5),
                textcoords="offset points", ha="right", va="top", color=EDGE)
    ax.set(
        xlim=(-5, 207), ylim=(0, 18.25),
        xticks=[1, 50, 100, 150, 200], yticks=[0, 4, 8, 12, 16],
        xlabel="Thứ hạng cách chia",
        ylabel="Khoảng cách biến phân toàn phần (%)",
    )
    fig.tight_layout(pad=1.05)
    write_figure(fig, output, "seed")


def plot_sql_classes(fit: list[dict], tune: list[dict], output: Path) -> None:
    p, q = mix(fit, "sql_class"), mix(tune, "sql_class")
    labels = sorted(p.keys() | q.keys(), key=lambda name: -p.get(name, 0))
    fit_values = np.array([100 * p.get(k, 0) for k in labels])
    tune_values = np.array([100 * q.get(k, 0) for k in labels])
    difference = tune_values - fit_values
    y = np.arange(len(labels))
    fig, (ax, diff) = plt.subplots(
        1, 2, figsize=(7.6, 5.2), sharey=True, gridspec_kw={"width_ratios": (1.4, 1)}
    )
    ax.barh(y - .17, fit_values, height=.32, color=GREY, edgecolor=EDGE, lw=.55,
            label="Huấn luyện")
    ax.barh(y + .17, tune_values, height=.32, color=BLUE, edgecolor=EDGE, lw=.55,
            label="Kiểm định")
    ax.set_yticks(y, labels)
    ax.set_ylim(len(y) - .5, -.5)
    ax.set(xlim=(0, 63), xticks=[0, 15, 30, 45, 60], xlabel="Tỷ lệ câu hỏi (%)")
    ax.set_title("Phân bố loại SQL", loc="left", fontweight="bold", fontsize=11.5)
    diff.axvline(0, color=EDGE, lw=.9)
    diff.barh(y, difference, height=.49, color=[BLUE if v >= 0 else "#E9A6A1" for v in difference],
              edgecolor=EDGE, lw=.55)
    diff.tick_params(axis="y", left=False, labelleft=False)
    diff.spines["left"].set_visible(False)
    diff.set(xlim=(-1.48, 1.48), xticks=[-1, -.5, 0, .5, 1], xlabel="Chênh lệch (điểm phần trăm)")
    diff.xaxis.set_major_formatter(FuncFormatter(lambda v, _: number(v, 1)))
    diff.set_title("Kiểm định − huấn luyện", loc="left", fontweight="bold", fontsize=11.5)
    for yy, val in zip(y, difference):
        shift = .05 if val >= 0 else -.05
        diff.text(val + shift, yy, f"{val:+.2f}".replace(".", ",").replace("-", "−"),
                  ha="left" if val >= 0 else "right", va="center", fontsize=9.3)

    fig.legend(*ax.get_legend_handles_labels(), loc="lower center", ncol=2, bbox_to_anchor=(.5, .005))
    fig.tight_layout(rect=(0, .075, 1, 1), pad=1, w_pad=.85)
    write_figure(fig, output, "classes")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "report/hinh")
    args = parser.parse_args()
    raw = read_json("data/vibird/vibird_train.json")
    split = read_json("splits/vibird_train.json")
    by_id = {r["id"]: r for r in raw}
    fit = [by_id[key] for key in split["subsets"]["fit"]]
    tune = [by_id[key] for key in split["subsets"]["tune"]]
    assert len(raw) == len(by_id) == 9428 and len(fit) == 8270 and len(tune) == 551
    assert {r["db_id"] for r in fit}.isdisjoint({r["db_id"] for r in tune})
    assert len(fit) + len(tune) + len(split["excluded"]) == len(raw)
    plt.rcParams.update(STYLE)
    args.output.mkdir(parents=True, exist_ok=True)
    plot_cleaning(split, args.output)
    plot_seed_selection(raw, split, args.output)
    plot_sql_classes(fit, tune, args.output)


if __name__ == "__main__":
    main()
