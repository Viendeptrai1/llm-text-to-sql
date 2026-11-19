"""Database plots shared by the ViSpider and ViBIRD notebooks.

Inputs and export callbacks are explicit; importing this module draws nothing.
"""

import matplotlib.pyplot as plt
from .database_analysis import select_split
from matplotlib.ticker import MaxNLocator


def _split_colors(palette):
    return {"train": palette["blue_main"], "dev": palette["green"], "test": palette["red"]}


def plot_database_ranking(
    db_stats, split, metric, letter, description, filename, *, dataset, palette, finalize, top_n=20
):
    group = select_split(db_stats, split, require_schema=(metric == "n_tables"))
    ranked = group.sort_values([metric, "db_id"], ascending=[False, True]).head(top_n)
    scope = "Toàn bộ" if len(group) <= top_n else f"Top {top_n}/{len(group)}"
    fig, ax = plt.subplots(figsize=(12, max(5, len(ranked) * 0.38 + 2)))
    bars = ax.barh(
        ranked["db_id"],
        ranked[metric].astype(int),
        color=palette["blue_secondary"],
        edgecolor="black",
        linewidth=1,
    )
    ax.bar_label(bars, padding=3)
    ax.invert_yaxis()
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set(
        title=f"{letter}. {dataset} — {split.title()}: {description} ({scope})",
        xlabel=description,
        ylabel="Database",
    )
    ax.tick_params(axis="y", labelsize=12)
    ax.set_xlim(0, max(1, float(ranked[metric].max())) * 1.15)
    finalize(fig, f"{split}/{filename}")


def plot_tables_distribution(db_stats, split, *, dataset, palette, finalize):
    """Count databases by their number of user tables within one split."""
    group = select_split(db_stats, split, require_schema=True)
    table_counts = group["n_tables"].astype(int)
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.hist(
        table_counts,
        bins=[x - 0.5 for x in range(table_counts.min(), table_counts.max() + 2)],
        color=palette["blue_secondary"],
        edgecolor="black",
        linewidth=0.8,
    )
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=15))
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set(
        title=f"A. {dataset} — {split.title()}: phân bố số bảng/database",
        xlabel="Số bảng trong database",
        ylabel="Số database",
    )
    finalize(fig, f"{split}/A_tables_distribution")


def plot_tables_comparison(db_stats, splits, *, dataset, palette, finalize):
    """Compare table-count histograms using common bins and percentage axes."""
    colors = _split_colors(palette)
    comparison_groups = {
        split: select_split(db_stats, split, require_schema=True) for split in splits
    }
    max_tables = max(int(group["n_tables"].max()) for group in comparison_groups.values())
    common_bins = [x - 0.5 for x in range(0, max_tables + 2)]
    fig, axes = plt.subplots(
        1, len(splits), figsize=(6 * len(splits), 5), sharex=True, sharey=True, squeeze=False
    )
    for ax, split in zip(axes.flat, splits, strict=True):
        values = comparison_groups[split]["n_tables"].to_numpy(dtype=int)
        ax.hist(
            values,
            bins=common_bins,
            weights=[100 / len(values)] * len(values),
            color=colors[split],
            edgecolor="black",
            linewidth=0.8,
        )
        ax.set(title=f"{split.title()} ({len(values)} database)", xlabel="Số bảng/database")
        ax.set_xlim(0, max_tables + 1)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=7))
    axes[0, 0].set_ylabel("Tỷ lệ database trong tập (%)")
    fig.suptitle(f"{dataset}: phân bố số bảng giữa các tập", fontsize=16)
    finalize(fig, "comparison/tables_distribution")


def plot_tables_boxplot(db_stats, splits, *, dataset, palette, finalize):
    """Compare database table counts in one shared boxplot."""
    colors = _split_colors(palette)
    box_groups = [
        select_split(db_stats, split, require_schema=True)["n_tables"].to_numpy(dtype=float)
        for split in splits
    ]
    fig, ax = plt.subplots(figsize=(9, 5))
    boxes = ax.boxplot(
        box_groups,
        tick_labels=[split.title() for split in splits],
        patch_artist=True,
        showmeans=True,
        medianprops={"color": "black", "linewidth": 2},
        meanprops={"marker": "D", "markerfacecolor": "white", "markeredgecolor": "black"},
    )
    for patch, split in zip(boxes["boxes"], splits, strict=True):
        patch.set_facecolor(colors[split])
    ax.set(
        title=f"{dataset}: so sánh số bảng/database",
        xlabel="Tập dữ liệu",
        ylabel="Số bảng/database",
        ylim=(0, None),
    )
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    finalize(fig, "comparison/tables_boxplot")


def plot_questions_distribution(db_stats, splits, *, dataset, palette, finalize):
    """Compare cumulative question counts per database across splits."""
    colors = _split_colors(palette)
    fig, ax = plt.subplots(figsize=(10, 5))
    for split in splits:
        values = sorted(select_split(db_stats, split)["n_questions"].astype(int).tolist())
        percentages = [100 * (i + 1) / len(values) for i in range(len(values))]
        ax.step(
            [0, *values],
            [0, *percentages],
            where="post",
            label=split.title(),
            color=colors[split],
            linewidth=2.5,
        )
    ax.set(
        title=f"{dataset}: phân bố số câu hỏi/database",
        xlabel="Số câu hỏi/database",
        ylabel="Tỷ lệ database tích lũy (%)",
        xlim=(0, None),
        ylim=(0, 105),
    )
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.legend()
    finalize(fig, "comparison/questions_distribution")
