"""Charts for the post-processing notebooks."""

from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter, StrMethodFormatter

from notebooks.common.figure_style import PALETTE, apply_figure_style, finalize_figure  # noqa: F401
from notebooks.common.shared_plots import (  # noqa: F401
    _count_text,
    _plot_coverage,
    plot_difficulty,
    plot_evidence_counts,
)


def plot_sft_selection(counts, *, palette, finalize):
    """Show the three decisions for the same training pool."""
    labels = ["Giữ", "Xem lại", "Loại"]
    values = [counts[group] for group in ("clean", "review", "rejected")]
    total = sum(values)
    fig, ax = plt.subplots(figsize=(10, 4.1))
    bars = ax.barh(
        labels,
        values,
        color=[palette["green"], palette["neutral"], palette["red"]],
        edgecolor="black",
        linewidth=0.9,
    )
    annotations = [f"{_count_text(n)} ({n / total:.1%})" for n in values]
    ax.bar_label(bars, labels=annotations, padding=6, fontsize=12)
    ax.set(
        title="Sàng lọc dữ liệu",
        xlabel="Số câu",
        xlim=(0, max(values) * 1.28),
    )
    ax.invert_yaxis()
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:.0f}"))
    finalize(fig, "sft_selection")


def plot_database_retention(databases, *, palette, finalize):
    """Compare the retained share against the original sample count for each database."""
    worst = databases.loc[databases["kept_pct"].idxmin()]
    overall = 100 * databases["clean"].sum() / databases["total"].sum()
    fig, ax = plt.subplots(figsize=(9, 5.3))
    ax.scatter(
        databases["total"],
        databases["kept_pct"],
        s=44,
        color=palette["blue_main"],
        alpha=0.75,
        edgecolor="white",
        linewidth=0.5,
    )
    ax.axhline(
        overall,
        color="#4D4D4D",
        linestyle="--",
        linewidth=1.4,
        label=f"Trung bình ({overall:.1f}%)",
    )
    ax.scatter(worst["total"], worst["kept_pct"], color=palette["red"], s=55, zorder=3)
    ax.annotate(
        worst["db_id"],
        (worst["total"], worst["kept_pct"]),
        textcoords="offset points",
        xytext=(-8, 8),
        ha="right",
        va="bottom",
        fontsize=11,
        color=palette["red"],
    )
    ax.set(
        title="Tỷ lệ giữ theo database",
        xlabel="Số câu gốc",
        ylabel="Câu được giữ (%)",
        xlim=(0, databases["total"].max() * 1.05),
        ylim=(0, 100),
    )
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.yaxis.set_major_formatter(PercentFormatter())
    ax.legend(loc="lower left", fontsize=11, frameon=False)
    finalize(fig, "database_retention")


def plot_sql_class_shift(shares, *, palette, finalize):
    """Compare shares of the dataset-provided SQL classes, not query difficulty."""
    fig, ax = plt.subplots(figsize=(10, 7.2))
    positions = range(len(shares))
    for col, color, offset in (("fit cũ", "blue_main", -0.18), ("SFT", "green", 0.18)):
        values = shares[col]
        bars = ax.barh(
            [i + offset for i in positions],
            values,
            height=0.34,
            color=palette[color],
            label=col,
            edgecolor="black",
            linewidth=0.7,
        )
        display_values = ["<0.1%" if 0 < value < 0.1 else f"{value:.1f}%" for value in values]
        ax.bar_label(bars, labels=display_values, padding=4, fontsize=10)
    ax.set_yticks(list(positions), shares.index)
    ax.invert_yaxis()
    ax.set(
        title="Loại SQL",
        xlabel="Câu (%)",
        xlim=(0, min(100, shares.max().max() + 12)),
    )
    ax.xaxis.set_major_formatter(PercentFormatter())
    ax.legend(loc="lower right", frameon=False)
    finalize(fig, "sql_class_shift")


def plot_column_coverage(coverage, *, palette, finalize):
    labels = {
        "columns_described": "Có mô tả CSV",
        "columns_missing": "Thiếu mô tả CSV",
        "columns_unverified": "Chưa xác minh mô tả",
    }
    counts = {
        cohort: {label: values[key] for key, label in labels.items()}
        for cohort, values in coverage.items()
    }
    _plot_coverage(
        counts,
        title="Mô tả cột",
        xlabel="Cột (%)",
        filename="english_column_coverage",
        palette=palette,
        finalize=finalize,
    )
