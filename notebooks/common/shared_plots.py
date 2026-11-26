"""Plots used by more than one notebook stage."""

from collections import Counter

from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter

from notebooks.common.figure_style import PALETTE, apply_figure_style, finalize_figure  # noqa: F401
from vitext2sql.analysis.vibird import EVIDENCE_LABELS
from vitext2sql.preparation.sql_quality import LABELS


def plot_audit(counts, *, title, filename, figure_dir):
    apply_figure_style()
    total = sum(counts.values())
    values = [counts[key] for key in LABELS]
    colors = [
        PALETTE[name]
        for name in (
            "green",
            "blue_secondary",
            "blue_secondary",
            "neutral",
            "red",
            "red",
            "red",
            "neutral",
            "neutral",
        )
    ]
    fig, ax = plt.subplots(figsize=(11.5, 6.6))
    bars = ax.barh(
        [LABELS[key] for key in LABELS],
        [100 * n / total for n in values],
        color=colors,
        edgecolor="black",
        linewidth=0.8,
    )
    annotations = [f"{n:,} ({100 * n / total:.2f}%)".replace(",", ".") for n in values]
    ax.bar_label(bars, labels=annotations, padding=5, fontsize=10, clip_on=False)
    ax.set(
        title=f"{title} (n = {total:,})".replace(",", "."), xlabel="Tỷ lệ câu SQL", xlim=(0, 100)
    )
    ax.xaxis.set_major_formatter(PercentFormatter())
    ax.invert_yaxis()
    finalize_figure(fig, filename, figure_dir=figure_dir)


def _count_text(count):
    return f"{count:,}".replace(",", ".")


def _plot_coverage(counts, *, title, xlabel, filename, palette, finalize):
    """Compare the share in each status, within each of two cohorts."""
    fig, ax = plt.subplots(figsize=(11, 5))
    statuses = list(next(iter(counts.values())))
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
            label=f"{cohort} (n={_count_text(total)})",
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
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.25), ncol=2, fontsize=11)
    finalize(fig, filename)


def plot_evidence_counts(counts, *, filename, palette, finalize):
    labeled = {
        cohort: {label: values[key] for key, label in EVIDENCE_LABELS.items()}
        for cohort, values in counts.items()
    }
    _plot_coverage(
        labeled,
        title="Tình trạng evidence tiếng Anh",
        xlabel="Tỷ lệ câu hỏi trong từng tập",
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
        title=f"{dataset} — Dev: nhãn độ khó",
        xlabel="Nhãn độ khó",
        ylabel="Số câu hỏi",
        ylim=(0, max(1, max(values, default=0) * 1.16)),
    )
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    if not questions:
        ax.text(0.5, 0.5, "Không có dữ liệu Dev", ha="center", va="center", transform=ax.transAxes)
    finalize(fig, "comparison/difficulty")
