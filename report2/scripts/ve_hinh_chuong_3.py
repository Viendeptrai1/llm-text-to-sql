"""Redraw figures 3.1, 3.4, 3.7, 3.8 and C.2 with the wording of report2 (same data and plots as the notebooks).

Run: uv run --group eda python report2/scripts/ve_hinh_chuong_3.py
"""

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

sys.path.insert(0, str(ROOT / "notebooks" / "EDA" / "02_xu_ly" / "plots"))

import processing_plots as pp  # noqa: E402

from notebooks.benchmark.plots import benchmark_plots as bp  # noqa: E402

HINH = ROOT / "report2" / "hinh"
OLD_PART, NEW_PART = "PHTT kích hoạt, sửa trượt", "Có dấu hiệu, sửa chưa đúng"

LABELS = {
    "Lần thử\nđầu": "Không\nsửa",
    "Khi lỗi": "Báo lỗi,\nquá thời gian",
    "Rỗng/\nNULL": "+ rỗng,\nNULL",
    "Rỗng/NULL\n+ giá trị": "+ gợi ý\ngiá trị",
    "Mọi câu\n+ giá trị": "Mọi\ntruy vấn",
    "L4\n(+ lược đồ)": "+ gợi ý\nlược đồ",
}
# The report adds the schema hints to the empty/NULL setting, so that bar follows it.
ORDER = ["Không\nsửa", "Báo lỗi,\nquá thời gian", "+ rỗng,\nNULL", "+ gợi ý\ngiá trị", "+ gợi ý\nlược đồ", "Mọi\ntruy vấn"]
COLORS = {"Qwen2.5-Coder-7B": bp.PALETTE["blue_main"], "Gemma 4 E4B": bp.PALETTE["green"]}


def save(fig, name):
    fig.tight_layout(pad=2)
    fig.savefig(HINH / f"{name}.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def filtering():
    """Figure 3.1: from the ViBIRD train file to the SFT data."""
    split = json.loads((ROOT / "splits" / "vibird_train.json").read_text(encoding="utf-8"))
    removed = {
        k.replace("quá hạn hoặc không ổn định", "quá thời gian"): v
        for k, v in pp.exclusion_groups(split["excluded"]).items()
    }
    counts = split["counts"]
    sft = 8162  # samples in data/processed/vibird_sft_vi
    print(removed, counts)

    def save_renamed(fig, name, **_):
        axis = fig.axes[0].yaxis
        old, new = "Loại khi đóng gói SFT", "Loại khi chuẩn bị SFT"
        labels = [t.get_text() for t in axis.get_ticklabels()]
        assert old in labels, labels
        axis.set_ticklabels([new if t == old else t for t in labels])
        save(fig, name)

    pp.plot_filtering(
        sum(counts.values()), removed, counts["tune"], counts["fit"] - sft,
        palette=bp.PALETTE, finalize=save_renamed, name="hinh-3-3-sang-loc-du-lieu",
    )  # fmt: skip


def error_groups():
    """Figures 3.7 and C.2: the four outcome groups, and how SFT moves questions between them."""

    def save_renamed(fig, name, **_):
        for ax in fig.axes:
            for axis in (ax.xaxis, ax.yaxis):
                labels = [t.get_text() for t in axis.get_ticklabels()]
                if "Sửa trượt" in labels:
                    axis.set_ticklabels(["Sửa chưa đúng" if t == "Sửa trượt" else t for t in labels])
        for text in fig.findobj(plt.Text):
            if text.get_text() == OLD_PART:
                text.set_text(NEW_PART)
        save(fig, name)

    bp.finalize_figure = save_renamed
    budget = bp.load_error_budget(ROOT / "outputs")
    print(budget.to_string())
    bp.plot_error_budget(budget, figure_dir=None, name="hinh-4-10-nhom-loi", figsize=(12, 3.3))
    bp.plot_budget_transitions(
        bp.load_budget_transitions(ROOT / "outputs"), figure_dir=None, name="phu-luc-c-chuyen-nhom-sft",
        figsize=(9.5, 5),
    )


def language_gap():
    """Figure 3.8: zero-shot EX on Vietnamese and English questions.

    Vietnamese is the first attempt of the final PHTT run, the zero-shot row of table 3.8.
    """
    table = bp.load_language_gap_d(ROOT / "outputs")
    table = table[table["Mức"].eq("Zero-shot")].copy()
    budget = bp.load_error_budget(ROOT / "outputs").set_index("Mô hình")
    table["Tiếng Việt"] = table["Mô hình"].map(budget["Đúng ngay lần đầu (%)"])
    print(table[["Mô hình", "Tiếng Việt", "Tiếng Anh"]].to_string())
    fig, ax = plt.subplots(figsize=(9, 2.7))
    for offset, column, color in (
        (-0.2, "Tiếng Việt", bp.PALETTE["blue_main"]),
        (0.2, "Tiếng Anh", bp.PALETTE["neutral"]),
    ):
        bars = ax.bar(
            [i + offset for i in range(len(table))], table[column], width=0.38,
            color=color, edgecolor="#4D4D4D", linewidth=1, label=column,
        )  # fmt: skip
        labels = [f"{v:.2f}".replace(".", ",") for v in table[column]]
        ax.bar_label(bars, labels=labels, padding=3, fontsize=12)
    ax.set_xticks(range(len(table)), table["Mô hình"])
    ax.set_ylabel("EX (%)")
    ax.set_ylim(0, 70)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=13)
    save(fig, "hinh-4-8-viet-anh")


def feedback_design():
    """Figure 3.4: tune EX by feedback setting and by round limit."""
    settings, rounds = bp.load_feedback_design(ROOT / "outputs")
    settings["Cấu hình"] = settings["Cấu hình"].map(LABELS)
    pivot = settings.pivot(index="Mô hình", columns="Cấu hình", values="EX (%)")
    print(pivot.round(2).to_string(), rounds.to_string(), sep="\n")
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.6), gridspec_kw={"width_ratios": [2.2, 1]})
    bp._model_bars(axes[0], pivot.reindex(index=list(COLORS), columns=ORDER), COLORS, fontsize=10)
    for text in axes[0].texts:
        text.set_text(text.get_text().replace(".", ","))
    axes[0].legend(loc="upper left", ncol=2, fontsize=11)
    axes[0].tick_params(axis="x", labelsize=11)
    for model, color in COLORS.items():
        rows = rounds[rounds["Mô hình"].eq(model)]
        axes[1].plot(rows["Số vòng"], rows["EX (%)"], marker="o", color=color, linewidth=2.5)
    axes[1].set_xlabel("Số lượt sửa tối đa")
    axes[1].set_xticks(range(5))
    for ax in axes:
        ax.set_ylabel("EX (%)")
        ax.set_ylim(0, 75)
    fig.tight_layout(pad=2)
    fig.savefig(HINH / "hinh-3-4-cau-hinh-phan-hoi.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    bp.apply_figure_style()
    filtering()
    error_groups()
    language_gap()
    feedback_design()
