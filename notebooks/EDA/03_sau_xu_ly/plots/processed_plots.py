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
    labels = ["Dùng để huấn luyện", "Cần xem lại", "Loại khỏi tập huấn luyện"]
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
        title=f"Kết quả sàng lọc {_count_text(total)} câu ngoài tune",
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
        label=f"Tỷ lệ chung: {overall:.1f}% số câu",
    )
    ax.scatter(worst["total"], worst["kept_pct"], color=palette["red"], s=55, zorder=3)
    ax.annotate(
        f"{worst['db_id']}: {worst['clean']}/{worst['total']} câu",
        (worst["total"], worst["kept_pct"]),
        textcoords="offset points",
        xytext=(-8, 8),
        ha="right",
        va="bottom",
        fontsize=11,
        color=palette["red"],
    )
    ax.set(
        title=f"Tỷ lệ giữ lại theo cơ sở dữ liệu (n = {len(databases)})",
        xlabel="Số câu gốc của từng cơ sở dữ liệu",
        ylabel="Tỷ lệ câu được giữ",
        xlim=(0, databases["total"].max() * 1.05),
        ylim=(0, 100),
    )
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.yaxis.set_major_formatter(PercentFormatter())
    ax.legend(loc="lower left", fontsize=11)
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
        title="Phân bố nhóm câu lệnh SQL trước và sau sàng lọc",
        xlabel="Tỷ lệ số câu trong từng tập",
        xlim=(0, min(100, shares.max().max() + 12)),
    )
    ax.xaxis.set_major_formatter(PercentFormatter())
    ax.legend(loc="lower right")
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
        title="Độ phủ mô tả tiếng Anh của các cột SQLite đã biết",
        xlabel="Tỷ lệ cột SQLite đã biết trong từng tập",
        filename="english_column_coverage",
        palette=palette,
        finalize=finalize,
    )


def plot_record_missing(counts, total, *, palette, finalize):
    """Show the share of SFT records without each prompt or answer component."""
    percentages = [100 * count / total if total else 0 for count in counts.values()]
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(
        list(counts), percentages, color=palette["blue_main"], edgecolor="black", linewidth=0.7
    )
    ax.bar_label(
        bars,
        labels=[
            f"{_count_text(count)} ({percent:.1f}%)"
            for count, percent in zip(counts.values(), percentages, strict=True)
        ],
        padding=5,
        fontsize=11,
    )
    ax.set(
        title=f"Thành phần không có trong {_count_text(total)} record SFT",
        xlabel="Tỷ lệ record (%)",
        xlim=(0, max(10, max(percentages, default=0) * 1.35)),
    )
    ax.invert_yaxis()
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.xaxis.set_major_formatter(PercentFormatter())
    finalize(fig, "record_missing_components")
