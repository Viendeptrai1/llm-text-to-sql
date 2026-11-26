"""Question/SQL plots shared by the ViSpider and ViBIRD notebooks.

Only consume query_analysis output; never execute or rewrite SQL. PNG/PDF
display/export uses the callback configured with figure_style in each notebook.
"""

from textwrap import fill

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator
from .query_analysis import COMPONENTS


def sql_groups(frame):
    """Group exact SQL strings within each split/database, without normalization."""
    return (
        frame.groupby(["split", "db_id", "sql"], sort=True, dropna=False)
        .agg(n_questions_vi=("question_vi", "nunique"), n_records=("id", "size"))
        .reset_index()
    )


def _groups(frame, split):
    selected = frame if split is None else frame.loc[frame["split"].eq(split)]
    return list(selected.groupby("split", sort=False))


def _color(palette, split):
    return palette[{"train": "blue_main", "dev": "green", "test": "red"}[split]]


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


def plot_sql_classes(frame, split=None, *, dataset, palette, finalize):
    """Chart 1: provided classes, with missing labels included in all denominators."""
    classes = sorted(frame["sql_class"].unique())
    groups = _groups(frame, split)
    fig, axes = plt.subplots(
        1,
        len(groups),
        figsize=(6 * len(groups), max(5, 0.45 * len(classes) + 2)),
        sharex=True,
        sharey=True,
        squeeze=False,
    )
    for ax, (name, group) in zip(axes.flat, groups, strict=True):
        values = group["sql_class"].value_counts().reindex(classes, fill_value=0)
        bars = ax.barh(
            classes,
            values * 100 / len(group),
            color=_color(palette, name),
            edgecolor="black",
            linewidth=0.8,
        )
        ax.bar_label(bars, fmt="%.1f%%", padding=3, fontsize=10)
        ax.set(
            title=f"{name.title()} — {len(group):,} câu hỏi",
            xlabel="Tỷ lệ tất cả câu hỏi (%)",
            xlim=(0, 115),
        )
        ax.tick_params(axis="y", labelsize=11)
    axes[0, 0].invert_yaxis()
    axes[0, 0].set_ylabel("sql_class có sẵn")
    _finish(fig, "01_sql_class: nhãn cấu trúc có sẵn", split, dataset, finalize)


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
    axes[0, 0].set_ylabel("Tỷ lệ SQL phân tích được (%)")
    _finish(fig, "03_tables: số bảng thực sự được truy vấn", split, dataset, finalize)


def plot_join_depth(frame, split=None, *, dataset, palette, finalize):
    """Chart 4: separate join and Subquery/CTE-boundary depth distributions."""
    groups = _groups(frame, split)
    nrows, ncols = (2, len(groups)) if split is None else (1, 2)
    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=(6 * ncols, 9 if split is None else 5),
        sharex="row" if split is None else False,
        sharey="row" if split is None else True,
        squeeze=False,
    )
    for row, (field, label) in enumerate(
        [
            ("n_joins", "Số JOIN trong toàn câu SQL"),
            ("subquery_depth", "Độ sâu truy vấn con/CTE lớn nhất"),
        ]
    ):
        categories = list(range(int(frame[field].max()) + 1)) if frame[field].notna().any() else [0]
        for col, (name, group) in enumerate(groups):
            ax = axes[row, col] if split is None else axes[0, row]
            parsed = group.loc[group["parse_ok"], field]
            _discrete(ax, parsed, categories, _color(palette, name), True)
            ax.set(title=f"{name.title()} — phân tích {len(parsed):,}/{len(group):,}", xlabel=label)
        label_axis = axes[row, 0] if split is None else axes[0, row]
        label_axis.set_ylabel("Tỷ lệ SQL phân tích được (%)")
    _finish(fig, "04_join_depth: JOIN và truy vấn lồng", split, dataset, finalize)


def plot_question_lengths(frame, split=None, *, dataset, palette, finalize):
    """Chart 5: original English and Vietnamese character lengths, common bins."""
    groups = _groups(frame, split)
    maximum = max(frame["question"].str.len().max(), frame["question_vi"].str.len().max(), 1)
    bins = np.linspace(0, maximum, 31)
    nrows, ncols = (2, len(groups)) if split is None else (1, 2)
    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=(6 * ncols, 9 if split is None else 5),
        sharex=True,
        sharey=True,
        squeeze=False,
    )
    for row, (field, language) in enumerate(
        [("question", "Tiếng Anh"), ("question_vi", "Tiếng Việt")]
    ):
        for col, (name, group) in enumerate(groups):
            values = group[field].str.len().to_numpy()
            ax = axes[row, col] if split is None else axes[0, row]
            ax.hist(
                values,
                bins=bins,
                weights=np.full(len(values), 100 / len(values)),
                color=_color(palette, name),
                edgecolor="black",
                linewidth=0.7,
            )
            ax.set(
                title=f"{name.title()} — {language}, {len(values):,} câu hỏi",
                xlabel="Độ dài câu hỏi (ký tự, kể cả khoảng trắng)",
                xlim=(0, maximum),
            )
        label_axis = axes[row, 0] if split is None else axes[0, row]
        label_axis.set_ylabel("Tỷ lệ tất cả câu hỏi (%)")
    _finish(fig, "05_question_length: độ dài câu hỏi hai ngôn ngữ", split, dataset, finalize)


def plot_token_counts(frame, split=None, *, dataset, palette, finalize):
    """Chart 6: lexer-token counts, including tokenizable unparsed SQL."""
    groups = _groups(frame, split)
    maximum = max(float(frame["token_count"].max()), 1) if frame["token_count"].notna().any() else 1
    bins = np.linspace(0, maximum, 31)
    fig, axes = plt.subplots(
        1, len(groups), figsize=(6 * len(groups), 5), sharex=True, sharey=True, squeeze=False
    )
    for ax, (name, group) in zip(axes.flat, groups, strict=True):
        values = group["token_count"].dropna().to_numpy(dtype=int)
        if len(values):
            ax.hist(
                values,
                bins=bins,
                weights=np.full(len(values), 100 / len(values)),
                color=_color(palette, name),
                edgecolor="black",
                linewidth=0.7,
            )
        else:
            _empty(ax)
        ax.set(
            title=f"{name.title()} — đếm được {len(values):,}/{len(group):,}",
            xlabel="Số token lexer SQL (không phải token LLM)",
            xlim=(0, maximum),
        )
    axes[0, 0].set_ylabel("Tỷ lệ SQL đếm được token (%)")
    _finish(fig, "06_sql_tokens: độ dài SQL theo lexer", split, dataset, finalize)


def plot_paraphrase_groups(frame, split=None, *, dataset, palette, finalize):
    """Chart 7: SQL-group counts, not record counts or semantic SQL clusters."""
    grouped = sql_groups(frame)
    if split is not None:
        grouped = grouped.loc[grouped["split"].eq(split)]
    categories = list(range(1, int(grouped["n_questions_vi"].max()) + 1))
    groups = _groups(grouped, split)
    fig, axes = plt.subplots(
        1, len(groups), figsize=(6 * len(groups), 5), sharex=True, sharey=True, squeeze=False
    )
    for ax, (name, group) in zip(axes.flat, groups, strict=True):
        _discrete(ax, group["n_questions_vi"], categories, _color(palette, name), split is None)
        ax.set(
            title=f"{name.title()} — {len(group):,} nhóm SQL chính xác",
            xlabel="Số câu hỏi tiếng Việt khác nhau / nhóm SQL",
        )
    axes[0, 0].set_ylabel("Tỷ lệ nhóm SQL trong tập (%)" if split is None else "Số nhóm SQL")
    _finish(fig, "07_paraphrases: cách hỏi khác nhau cho cùng SQL", split, dataset, finalize)


def plot_class_heatmaps(frame, split, *, dataset, palette, finalize):
    """Chart 8: every database, at most 20 rows/page, fixed class order and scale."""
    group = frame.loc[frame["split"].eq(split)]
    classes = sorted(frame["sql_class"].unique())
    counts = (
        pd.crosstab(group["db_id"], group["sql_class"])
        .reindex(columns=classes, fill_value=0)
        .sort_index()
    )
    percentages = counts.div(counts.sum(axis=1), axis=0) * 100
    cmap = LinearSegmentedColormap.from_list("query_class_blue", ["white", palette["blue_main"]])
    pages = (len(percentages) + 19) // 20
    for page, start in enumerate(range(0, len(percentages), 20), start=1):
        table = percentages.iloc[start : start + 20]
        fig, ax = plt.subplots(
            figsize=(max(11, len(classes) * 0.65 + 4), max(4, len(table) * 0.43 + 2.7))
        )
        image = ax.imshow(table.to_numpy(), cmap=cmap, vmin=0, vmax=100, aspect="auto")
        ax.set_xticks(
            range(len(classes)),
            [fill(label, 15) for label in classes],
            rotation=45,
            ha="right",
            fontsize=11,
        )
        totals = counts.loc[table.index].sum(axis=1)
        ax.set_yticks(
            range(len(table)), [f"{db} (n={totals.loc[db]:,})" for db in table.index], fontsize=11
        )
        for row in range(len(table)):
            for col in range(len(classes)):
                value = table.iloc[row, col]
                ax.text(
                    col,
                    row,
                    f"{value:.1f}",
                    ha="center",
                    va="center",
                    fontsize=9,
                    color="white" if value >= 55 else "black",
                )
        ax.set(
            title=f"{dataset} — {split.title()}: sql_class theo database — trang {page}/{pages}\n"
            f"Database {start + 1}–{start + len(table)}/{len(percentages)}; "
            "mỗi hàng = 100% câu hỏi",
            xlabel="sql_class có sẵn (cùng thứ tự ở mọi tập)",
            ylabel="Database và số câu hỏi",
        )
        fig.colorbar(
            image, ax=ax, label="Tỷ lệ câu hỏi trong database (%)", ticks=[0, 25, 50, 75, 100]
        )
        finalize(fig, f"{split}/query_08_class_heatmap_{page:02d}")
