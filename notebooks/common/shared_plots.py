"""Plots used by more than one notebook stage."""

from collections import Counter

import numpy as np
from IPython.display import Image, display
from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter

from notebooks.common.figure_style import PALETTE, apply_figure_style, finalize_figure  # noqa: F401
from vitext2sql.analysis.vibird import EVIDENCE_LABELS
from vitext2sql.preparation.sql_quality import LABELS

_AUDIT_COLORS = {
    key: PALETTE[name]
    for key, name in zip(
        LABELS,
        (
            "green",
            "blue_secondary",
            "blue_secondary",
            "neutral",
            "red",
            "red",
            "red",
            "neutral",
            "neutral",
        ),
        strict=True,
    )
}


def plot_audit(counts, *, title, filename, figure_dir):
    """SQLite outcome shares for one set of SQL; outcomes that never occur are left out."""
    apply_figure_style()
    total = sum(counts.values())
    keys = [key for key in LABELS if counts[key]]
    fig, ax = plt.subplots(figsize=(11.5, 0.75 * len(keys) + 1.6))
    bars = ax.barh(
        [LABELS[key] for key in keys],
        [100 * counts[key] / total for key in keys],
        color=[_AUDIT_COLORS[key] for key in keys],
        edgecolor="black",
        linewidth=0.8,
    )
    annotations = [f"{_count_text(counts[k])} ({100 * counts[k] / total:.2f}%)" for k in keys]
    ax.bar_label(bars, labels=annotations, padding=5, fontsize=10, clip_on=False)
    ax.set(title=title, xlabel="SQL (%)", xlim=(0, 100))
    ax.xaxis.set_major_formatter(PercentFormatter())
    ax.invert_yaxis()
    finalize_figure(fig, filename, figure_dir=figure_dir)


def plot_audit_compare(counts_by_set, *, title, filename, figure_dir):
    """SQLite outcome shares for two sets of SQL side by side (e.g. before and after repair)."""
    apply_figure_style()
    _plot_coverage(
        {
            name: {LABELS[key]: values[key] for key in LABELS}
            for name, values in counts_by_set.items()
        },
        title=title,
        xlabel="SQL (%)",
        filename=filename,
        palette=PALETTE,
        finalize=lambda fig, name: finalize_figure(fig, name, figure_dir=figure_dir),
    )


def _count_text(count):
    return f"{count:,}".replace(",", ".")


def _plot_coverage(counts, *, title, xlabel, filename, palette, finalize):
    """Compare the share in each status, within each of two cohorts."""
    statuses = [
        status
        for status in next(iter(counts.values()))
        if any(values[status] for values in counts.values())
    ]
    fig, ax = plt.subplots(figsize=(11, 1.2 * len(statuses) + 1.6))
    for (cohort, values), offset, color in zip(
        counts.items(),
        (-0.19, 0.19),
        ("blue_main", "green"),
        strict=True,
    ):
        total = sum(values.values())
        percentages = [100 * values[key] / total if total else 0 for key in statuses]
        bars = ax.barh(
            [i + offset for i in range(len(statuses))],
            percentages,
            height=0.35,
            color=palette[color],
            edgecolor="black",
            linewidth=0.7,
            label=cohort,
        )
        labels = [f"{pct:.1f}%" if pct >= 0.1 or not pct else "<0.1%" for pct in percentages]
        ax.bar_label(bars, labels=labels if total else [""] * len(statuses), padding=5, fontsize=10)
    ax.set(
        yticks=range(len(statuses)),
        yticklabels=statuses,
        title=title,
        xlabel=xlabel,
        xlim=(0, 115),
        xticks=range(0, 101, 20),
    )
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(PercentFormatter())
    ax.legend(loc="lower right", fontsize=11, frameon=False)
    finalize(fig, filename)


def plot_evidence_counts(counts, *, filename, palette, finalize):
    labeled = {
        cohort: {label: values[key] for key, label in EVIDENCE_LABELS.items()}
        for cohort, values in counts.items()
    }
    _plot_coverage(
        labeled,
        title="Evidence tiếng Anh",
        xlabel="Câu hỏi (%)",
        filename=filename,
        palette=palette,
        finalize=finalize,
    )


def plot_difficulty(questions_by_split, *, dataset, palette, finalize):
    questions = questions_by_split.get("dev")
    counts = Counter()
    if questions is not None:
        for question in questions:
            value = question.get("difficulty")
            label = value.strip() if isinstance(value, str) else ""
            counts[label or "Chưa có nhãn"] += 1
    known = ("simple", "moderate", "challenging")
    categories = [*known, *sorted(set(counts) - set(known))]
    names = {
        "simple": "Đơn giản\n(simple)",
        "moderate": "Trung bình\n(moderate)",
        "challenging": "Khó\n(challenging)",
    }
    fig, ax = plt.subplots(figsize=(10, 6))
    values = [counts[category] for category in categories]
    if questions:
        bars = ax.bar(
            range(len(categories)),
            values,
            color=palette["blue_secondary"],
            edgecolor="black",
            linewidth=0.8,
        )
        ax.bar_label(bars, padding=3)
    ax.set_xticks(
        range(len(categories)), [names.get(category, category) for category in categories]
    )
    ax.set(
        title="Độ khó · Dev",
        xlabel="Độ khó",
        ylabel="Số câu hỏi",
        ylim=(0, max(1, max(values, default=0) * 1.16)),
    )
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    if not questions:
        ax.text(0.5, 0.5, "Không có dữ liệu", ha="center", va="center", transform=ax.transAxes)
    finalize(fig, "comparison/difficulty")


# Palette green is a fill color; text needs a darker shade to stay readable.
_TEXT_GREEN = "#2E7D32"
_CHANGE_WORDS = ("Thay đổi", "Chênh lệch", "Δ")
_DECIMAL_WORDS = ("%", "(s)", "TB", "trung vị", "P95", "NLL", "loss")


_LOWER_BETTER = ("lỗi", "sai", "Thời gian", "(s)", "NLL", "loss")
_UNCOLORED = ("Số câu", "Token", "token")


def _direction(row_label, first_column):
    """+1 when a rise is good, -1 when a fall is good, 0 when it is neutral."""
    label = f"{row_label} {first_column}"
    if any(word in label for word in _UNCOLORED):
        return 0
    return -1 if any(word in label for word in _LOWER_BETTER) else 1


def _is_change(label):
    return any(word in str(label) for word in _CHANGE_WORDS)


def _format_cell(value, row, column):
    """Integers stay whole; rates, times and means get two decimals."""
    if isinstance(value, str) or value is None:
        return "" if value is None else value
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if number != number:
        return "–"
    labels = f"{row} {column}"
    decimals = 0 if number.is_integer() and not any(w in labels for w in _DECIMAL_WORDS) else 2
    text = f"{number:,.{decimals}f}".replace(",", " ")
    if _is_change(column) or _is_change(row):
        text = "0" if number == 0 else (f"+{text}" if number > 0 else text.replace("-", "−"))
    return text


def plot_table(table, name, *, figure_dir, index=True, show=True):
    """Render a DataFrame as a booktabs-style table image (PNG + PDF).

    ``show=False`` only writes the files (for exports whose numbers the notebook
    already shows). Three horizontal rules (top, below header, bottom), no vertical lines,
    numbers right-aligned, and change columns/rows colored green (+) or red (−).
    """
    apply_figure_style()
    frame = table.reset_index() if index else table.copy()
    if index and str(frame.columns[0]) in ("index", "None"):
        frame = frame.rename(columns={frame.columns[0]: ""})
    columns = [str(c) for c in frame.columns]
    rows = frame.itertuples(index=False, name=None)
    cells = [
        [str(r[0]) if i == 0 else _format_cell(v, r[0], frame.columns[i]) for i, v in enumerate(r)]
        for r in rows
    ]
    raw = frame.to_numpy()

    widths = [
        max(len(columns[j]), *(len(row[j]) for row in cells)) * 0.13 + 0.45
        for j in range(len(columns))
    ]
    row_h = 0.42
    fig_w = sum(widths)
    fig_h = row_h * (len(cells) + 1) + 0.3
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(0, fig_w)
    ax.set_ylim(0, fig_h)
    ax.axis("off")

    edges = np.concatenate([[0], np.cumsum(widths)])
    top = fig_h - 0.15
    pad = 0.12

    def put(j, y, text, **style):
        numeric = j > 0
        x = edges[j + 1] - pad if numeric else edges[j] + pad
        ax.text(x, y, text, ha="right" if numeric else "left", va="center", fontsize=13, **style)

    header_y = top - row_h / 2
    for j, label in enumerate(columns):
        put(j, header_y, label, fontweight="bold")
    for i, row in enumerate(cells):
        y = top - row_h * (i + 1.5)
        for j, text in enumerate(row):
            color = "black"
            value = raw[i][j]
            if j > 0 and (_is_change(frame.columns[j]) or _is_change(raw[i][0])):
                try:
                    number = float(value)
                    direction = _direction(raw[i][0], frame.columns[0])
                    if number and direction:
                        color = _TEXT_GREEN if number * direction > 0 else PALETTE["red"]
                except (TypeError, ValueError):
                    pass
            put(j, y, text, color=color)

    bottom = top - row_h * (len(cells) + 1)
    for y, width in ((top, 2.0), (top - row_h, 1.0), (bottom, 2.0)):
        ax.plot([0, fig_w], [y, y], color="black", linewidth=width, solid_capstyle="butt")

    (figure_dir / name).parent.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "pdf"):
        fig.savefig(
            figure_dir / f"{name}.{extension}", dpi=300, bbox_inches="tight", facecolor="white"
        )
    if show:
        display(Image(filename=str(figure_dir / f"{name}.png"), width=min(1000, int(fig_w * 110))))
    plt.close(fig)
