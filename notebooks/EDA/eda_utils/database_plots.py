"""Database plots for the ViBIRD notebook.

Inputs and export callbacks are explicit; importing this module draws nothing.
"""

import stat
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator


def _split_colors(palette):
    return {"train": palette["blue_main"], "dev": palette["green"]}


def plot_schema_comparison(db_stats, *, dataset, palette, finalize):
    """Compare table and column count distributions with common bins."""
    colors = _split_colors(palette)
    splits = ("train", "dev")
    fig, axes = plt.subplots(2, 2, figsize=(16, 11), sharex="row", sharey=True)
    for row, (metric, description) in enumerate(
        (("n_tables", "Số bảng/database"), ("n_columns", "Số cột/database"))
    ):
        groups = {split: db_stats.loc[db_stats["split"] == split] for split in splits}
        values = {
            split: group.loc[group["schema_status"] == "Đã đọc", metric].dropna().tolist()
            for split, group in groups.items()
        }
        maximum = max((max(items) for items in values.values() if items), default=0)
        step = max(1, int(np.ceil((maximum + 1) / 15)))
        bins = np.arange(0, maximum + step + 1, step)
        for col, split in enumerate(splits):
            ax = axes[row, col]
            items = values[split]
            total = len(groups[split])
            ax.set_title(
                f"{split.title()} — {description}\n"
                f"Có {len(items)}/{total}; thiếu {total - len(items)}"
            )
            if items:
                ax.hist(
                    items, bins=bins, weights=np.full(len(items), 100 / len(items)),
                    color=colors[split], edgecolor="black", linewidth=0.8,
                )
            else:
                ax.text(
                    0.5, 0.5, "Chưa có dữ liệu schema", transform=ax.transAxes,
                    ha="center", va="center",
                )
            ax.set(xlabel=description, xlim=(0, bins[-1]), ylim=(0, 105))
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))
            if col == 0:
                ax.set_ylabel("Tỷ lệ database có dữ liệu (%)")
    fig.suptitle(f"{dataset}: phân bố số bảng và số cột theo tập", fontsize=16)
    finalize(fig, "comparison/schema_comparison")


def plot_file_sizes(db_stats, *, dataset, palette, finalize):
    """Compare SQLite file-size distributions in decimal MB on a log axis."""
    colors = _split_colors(palette)
    splits = ("train", "dev")
    groups = {split: db_stats.loc[db_stats["split"] == split] for split in splits}
    sizes_by_split = {}
    unavailable = {}
    for split, group in groups.items():
        sizes = []
        missing = 0
        empty = 0
        for path in group["db_path"]:
            try:
                info = Path(path).stat()
                if not stat.S_ISREG(info.st_mode):
                    missing += 1
                elif info.st_size == 0:
                    empty += 1
                else:
                    sizes.append(info.st_size / 1_000_000)
            except (OSError, TypeError, ValueError):
                missing += 1
        sizes_by_split[split] = sizes
        unavailable[split] = (missing, empty)

    all_sizes = [size for sizes in sizes_by_split.values() for size in sizes]
    if all_sizes:
        minimum, maximum = min(all_sizes), max(all_sizes)
        if minimum == maximum:
            minimum, maximum = minimum / 1.5, maximum * 1.5
        bins = np.geomspace(minimum, maximum, 13)
        bins[0], bins[-1] = minimum, maximum
    else:
        bins = np.geomspace(0.1, 10, 13)
    fig, axes = plt.subplots(1, 2, figsize=(16, 6), sharex=True, sharey=True)
    for ax, split in zip(axes, splits, strict=True):
        sizes = sizes_by_split[split]
        missing, empty = unavailable[split]
        ax.set_title(
            f"{split.title()} — vẽ {len(sizes)}/{len(groups[split])}\n"
            f"Không đọc được {missing}; 0 byte {empty}"
        )
        if sizes:
            ax.hist(
                sizes, bins=bins, weights=np.full(len(sizes), 100 / len(sizes)),
                color=colors[split], edgecolor="black", linewidth=0.8,
            )
        else:
            ax.text(
                0.5, 0.5, "Không có file SQLite > 0 byte", transform=ax.transAxes,
                ha="center", va="center",
            )
        ax.set_xscale("log")
        ax.set(xlabel="Dung lượng file SQLite (MB, thang log)", xlim=(bins[0], bins[-1]))
        ax.set_ylim(0, 105)
    axes[0].set_ylabel("Tỷ lệ database có file > 0 byte (%)")
    fig.suptitle(f"{dataset}: phân bố dung lượng file SQLite", fontsize=16)
    finalize(fig, "comparison/file_sizes")


def plot_question_ranking_comparison(db_stats, *, dataset, palette, finalize):
    """Rank Train's top 20 and every Dev database by question count."""
    colors = _split_colors(palette)
    fig, axes = plt.subplots(1, 2, figsize=(22, 11), sharex=True)
    ranked_groups = {}
    totals = {}
    for split in ("train", "dev"):
        group = db_stats.loc[db_stats["split"] == split]
        ranked = group.dropna(subset=["n_questions"]).sort_values(
            ["n_questions", "db_id"], ascending=[False, True]
        )
        totals[split] = (len(group), len(group) - len(ranked))
        ranked_groups[split] = ranked.head(20) if split == "train" else ranked

    maximum = max(
        (float(ranked["n_questions"].max()) for ranked in ranked_groups.values()
         if not ranked.empty),
        default=0,
    )
    for ax, split in zip(axes, ("train", "dev"), strict=True):
        ranked = ranked_groups[split]
        total, missing = totals[split]
        scope = "top 20" if split == "train" else "tất cả"
        ax.set_title(
            f"{split.title()} — {scope}\n"
            f"Hiển thị {len(ranked)}/{total}; thiếu số câu: {missing}"
        )
        if ranked.empty:
            ax.text(
                0.5, 0.5, "Chưa có số câu hỏi", transform=ax.transAxes,
                ha="center", va="center",
            )
        else:
            bars = ax.barh(
                ranked["db_id"], ranked["n_questions"],
                color=colors[split], edgecolor="black", linewidth=0.8,
            )
            ax.bar_label(bars, fmt="%d", padding=3, fontsize=10)
            ax.invert_yaxis()
        ax.set(xlabel="Số câu hỏi", xlim=(0, max(1, maximum * 1.15)))
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.tick_params(axis="y", labelsize=11)
    axes[0].set_ylabel("Database")
    fig.suptitle(f"{dataset}: số câu hỏi theo database", fontsize=16)
    finalize(fig, "comparison/question_ranking_comparison")
