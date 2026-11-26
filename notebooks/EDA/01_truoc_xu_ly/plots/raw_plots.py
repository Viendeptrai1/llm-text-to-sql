"""Charts for the raw-data notebooks (before processing)."""

import stat
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator

from notebooks.common.figure_style import PALETTE, apply_figure_style, finalize_figure  # noqa: F401
from notebooks.common.shared_plots import plot_audit, plot_difficulty, plot_evidence_counts  # noqa: F401
from vitext2sql.analysis.queries import COMPONENTS
from vitext2sql.analysis.vibird import _GOLD_STATUSES, _SPLITS, _UNKNOWN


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
                    items,
                    bins=bins,
                    weights=np.full(len(items), 100 / len(items)),
                    color=colors[split],
                    edgecolor="black",
                    linewidth=0.8,
                )
            else:
                ax.text(
                    0.5,
                    0.5,
                    "Chưa có dữ liệu schema",
                    transform=ax.transAxes,
                    ha="center",
                    va="center",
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
                sizes,
                bins=bins,
                weights=np.full(len(sizes), 100 / len(sizes)),
                color=colors[split],
                edgecolor="black",
                linewidth=0.8,
            )
        else:
            ax.text(
                0.5,
                0.5,
                "Không có file SQLite > 0 byte",
                transform=ax.transAxes,
                ha="center",
                va="center",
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
        (
            float(ranked["n_questions"].max())
            for ranked in ranked_groups.values()
            if not ranked.empty
        ),
        default=0,
    )
    for ax, split in zip(axes, ("train", "dev"), strict=True):
        ranked = ranked_groups[split]
        total, missing = totals[split]
        scope = "top 20" if split == "train" else "tất cả"
        ax.set_title(
            f"{split.title()} — {scope}\nHiển thị {len(ranked)}/{total}; thiếu số câu: {missing}"
        )
        if ranked.empty:
            ax.text(
                0.5,
                0.5,
                "Chưa có số câu hỏi",
                transform=ax.transAxes,
                ha="center",
                va="center",
            )
        else:
            bars = ax.barh(
                ranked["db_id"],
                ranked["n_questions"],
                color=colors[split],
                edgecolor="black",
                linewidth=0.8,
            )
            ax.bar_label(bars, fmt="%d", padding=3, fontsize=10)
            ax.invert_yaxis()
        ax.set(xlabel="Số câu hỏi", xlim=(0, max(1, maximum * 1.15)))
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.tick_params(axis="y", labelsize=11)
    axes[0].set_ylabel("Database")
    fig.suptitle(f"{dataset}: số câu hỏi theo database", fontsize=16)
    finalize(fig, "comparison/question_ranking_comparison")


def _groups(frame, split):
    selected = frame if split is None else frame.loc[frame["split"].eq(split)]
    return list(selected.groupby("split", sort=False))


def _color(palette, split):
    return palette[{"train": "blue_main", "dev": "green"}[split]]


def _finish(fig, metric, split, dataset, finalize):
    scope = "So sánh các tập" if split is None else split.title()
    fig.suptitle(f"{dataset} — {scope}: {metric.partition(':')[2].strip()}", fontsize=16)
    finalize(fig, f"{split or 'comparison'}/query_{metric.split(':')[0]}")


def _empty(ax):
    ax.text(0.5, 0.5, "Không có mẫu hợp lệ", ha="center", va="center", transform=ax.transAxes)


def _discrete(ax, values, categories, color, percent):
    values = values.dropna().astype(int)
    counts = values.value_counts().reindex(categories, fill_value=0)
    heights = counts * (100 / len(values)) if percent and len(values) else counts
    ax.bar(categories, heights, color=color, edgecolor="black", linewidth=0.8)
    step = max(1, (len(categories) + 11) // 12)
    ax.set_xticks(sorted({categories[0], *categories[::step], categories[-1]}))
    ax.set_xlim(categories[0] - 0.6, categories[-1] + 0.6)
    ax.set_ylim(bottom=0)
    if not percent:
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    if values.empty:
        _empty(ax)


def plot_components(frame, split=None, *, dataset, palette, finalize):
    """Chart 2: overlapping SQL component prevalence among parsed records."""
    groups = _groups(frame, split)
    if split is None:
        percentages = []
        labels = []
        for name, group in groups:
            parsed = group.loc[group["parse_ok"]]
            percentages.append(parsed[list(COMPONENTS)].astype(float).mean().to_numpy() * 100)
            labels.append(f"{name.title()}\n{len(parsed):,}/{len(group):,}")
        matrix = np.column_stack(percentages)
        cmap = LinearSegmentedColormap.from_list(
            "component_prevalence", ["white", palette["blue_main"]]
        )
        cmap.set_bad(palette["neutral"])
        fig, ax = plt.subplots(figsize=(max(7, len(groups) * 2.5), 8))
        image = ax.imshow(np.ma.masked_invalid(matrix), cmap=cmap, vmin=0, vmax=100, aspect="auto")
        ax.set_xticks(range(len(groups)), labels)
        ax.tick_params(axis="x", labelsize=11)
        ax.set_yticks(range(len(COMPONENTS)), COMPONENTS)
        for row, column in np.ndindex(matrix.shape):
            value = matrix[row, column]
            ax.text(
                column,
                row,
                "N/A" if np.isnan(value) else f"{value:.1f}%",
                ha="center",
                va="center",
                fontsize=12,
                color="white" if np.isfinite(value) and value >= 55 else "black",
            )
        ax.set(xlabel="Tập dữ liệu và số SQL phân tích được/tổng số", ylabel="Thành phần SQL")
        fig.colorbar(image, ax=ax, label="Tỷ lệ SQL phân tích được (%)", ticks=[0, 25, 50, 75, 100])
        _finish(fig, "02_components: thành phần SQL", split, dataset, finalize)
        return
    fig, axes = plt.subplots(
        1, len(groups), figsize=(6 * len(groups), 7), sharex=True, sharey=True, squeeze=False
    )
    for ax, (name, group) in zip(axes.flat, groups, strict=True):
        parsed = group.loc[group["parse_ok"]]
        percentages = parsed[list(COMPONENTS)].astype(float).mean() * 100
        if len(parsed):
            bars = ax.barh(
                COMPONENTS,
                percentages,
                color=_color(palette, name),
                edgecolor="black",
                linewidth=0.8,
            )
            ax.bar_label(bars, fmt="%.1f%%", padding=3, fontsize=10)
        else:
            ax.set_yticks(range(len(COMPONENTS)), COMPONENTS)
            _empty(ax)
        ax.set(
            title=f"{name.title()} — phân tích {len(parsed):,}/{len(group):,}",
            xlabel="Tỷ lệ SQL phân tích được (%)",
            xlim=(0, 115),
        )
    axes[0, 0].invert_yaxis()
    _finish(fig, "02_components: thành phần SQL (có thể đồng xuất hiện)", split, dataset, finalize)


def plot_table_counts(frame, split=None, *, dataset, palette, finalize):
    """Chart 3: number of distinct physical base tables, not schema size."""
    groups = _groups(frame, split)
    categories = (
        list(range(int(frame["n_tables"].max()) + 1)) if frame["n_tables"].notna().any() else [0]
    )
    fig, axes = plt.subplots(
        1, len(groups), figsize=(6 * len(groups), 5), sharex=True, sharey=True, squeeze=False
    )
    for ax, (name, group) in zip(axes.flat, groups, strict=True):
        parsed = group.loc[group["parse_ok"], "n_tables"]
        _discrete(ax, parsed, categories, _color(palette, name), True)
        ax.set(
            title=f"{name.title()} — phân tích {len(parsed):,}/{len(group):,}",
            xlabel="Số bảng vật lý khác nhau trong SQL",
        )
    tallest = max((bar.get_height() for ax in axes.flat for bar in ax.patches), default=0)
    axes[0, 0].set_ylim(0, max(1, tallest * 1.1))
    axes[0, 0].set_ylabel("Tỷ lệ SQL phân tích được (%)")
    _finish(fig, "03_tables: số bảng thực sự được truy vấn", split, dataset, finalize)


def plot_question_lengths(frame, split=None, *, dataset, palette, finalize):
    """Compare English question lengths using the same character bins."""
    groups = _groups(frame, split)
    maximum = max(1, frame["question"].str.len().max())
    bins = np.linspace(0, maximum, 31)
    fig, axes = plt.subplots(
        1, len(groups), figsize=(6 * len(groups), 5), sharex=True, sharey=True, squeeze=False
    )
    for ax, (name, group) in zip(axes.flat, groups, strict=True):
        values = group["question"].fillna("").str.len().to_numpy()
        ax.hist(
            values,
            bins=bins,
            weights=np.full(len(values), 100 / len(values)),
            color=_color(palette, name),
            edgecolor="black",
            linewidth=0.7,
        )
        ax.set(
            title=f"{name.title()} — {len(values):,} câu hỏi",
            xlabel="Độ dài câu hỏi (ký tự)",
            xlim=(0, maximum),
            ylim=(0, None),
        )
    axes[0, 0].set_ylabel("Tỷ lệ câu hỏi trong tập (%)")
    _finish(fig, "05_question_length_en: độ dài câu hỏi tiếng Anh", split, dataset, finalize)


def _grouped_horizontal(ax, frame, statuses, palette, *, percentage=False):
    """Draw split counts or within-split percentages, labeling every nonzero bar."""
    colors = {"train": palette["blue_secondary"], "dev": palette["green"]}
    totals = {split: int(frame["split"].eq(split).sum()) for split in _SPLITS}
    max_value = 0.0
    for offset, split in zip((-0.19, 0.19), _SPLITS, strict=True):
        group = frame.loc[frame["split"].eq(split)]
        counts = group["status"].value_counts()
        values = [int(counts.get(status, 0)) for status in statuses]
        heights = (
            [100 * count / totals[split] for count in values]
            if percentage and totals[split]
            else values
        )
        positions = [index + offset for index in range(len(statuses))]
        label = (
            f"{split.title()} (n={totals[split]:,})"
            if totals[split]
            else f"{split.title()} (không có dữ liệu)"
        )
        bars = ax.barh(
            positions,
            heights,
            height=0.36,
            color=colors[split],
            edgecolor="black",
            linewidth=0.7,
            label=label,
        )
        max_value = max(max_value, *heights) if heights else max_value
        for bar, count, value in zip(bars, values, heights, strict=True):
            if count:
                text = f"{value:.2f}% ({count:,})" if percentage else f"{count:,}"
                ax.annotate(
                    text,
                    (bar.get_width(), bar.get_y() + bar.get_height() / 2),
                    xytext=(4, 0),
                    textcoords="offset points",
                    va="center",
                    fontsize=10,
                )
    ax.set_yticks(range(len(statuses)), statuses)
    ax.invert_yaxis()
    ax.set_xlim(0, max(1, max_value * (1.45 if percentage else 1.22)))
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=not percentage))
    ax.set_xlabel("Tỷ lệ câu hỏi trong tập (%)" if percentage else "Số mục")
    ax.legend(fontsize=10, loc="upper left", bbox_to_anchor=(0, -0.22), ncol=2)


def plot_description_coverage(data, *, dataset, palette, finalize):
    tables, columns = data
    fig, axes = plt.subplots(1, 2, figsize=(17, 6))
    known_tables = tables.loc[tables["table"].notna()]
    known_columns = columns.loc[columns["origin"].eq("SQLite")]
    _grouped_horizontal(
        axes[0], known_tables, ("trùng tên", "khác tên", "không có CSV", _UNKNOWN), palette
    )
    _grouped_horizontal(axes[1], known_columns, ("có mô tả", "mô tả rỗng", _UNKNOWN), palette)
    axes[0].set_title("Tên CSV theo bảng SQLite")
    axes[0].set_xlabel("Số bảng")
    axes[1].set_title("Nội dung column_description")
    axes[1].set_xlabel("Số cột SQLite")
    missing = tables.loc[tables["table"].isna()].groupby("split").size()
    unmatched = columns.loc[columns["origin"].eq("CSV không khớp")].groupby("split").size()
    notice = ", ".join(f"{split.title()}: {int(missing.get(split, 0))}" for split in _SPLITS)
    extra = ", ".join(f"{split.title()}: {int(unmatched.get(split, 0))}" for split in _SPLITS)
    fig.suptitle(
        f"{dataset}: mô tả bảng và cột trong CSV\n"
        f"Database thiếu schema: {notice}; dòng CSV không khớp: {extra}",
        fontsize=15,
    )
    finalize(fig, "comparison/description_coverage")


def plot_gold_status(frame, *, dataset, palette, finalize):
    extra = sorted(set(frame["status"].dropna()) - set(_GOLD_STATUSES))
    statuses = (*_GOLD_STATUSES, *extra)
    fig, ax = plt.subplots(figsize=(12, max(7, len(statuses) * 0.8 + 2)))
    _grouped_horizontal(ax, frame, statuses, palette, percentage=True)
    ax.set_title(
        f"{dataset}: trạng thái gold từ kết quả đã lưu\nKết quả không ghi nguồn gốc lần chạy",
        fontsize=15,
    )
    finalize(fig, "comparison/gold_status")
