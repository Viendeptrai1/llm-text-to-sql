"""Inline and export comparable views of SQLite audit results."""

from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter

from notebooks.EDA.eda_utils.figure_style import PALETTE, apply_figure_style, finalize_figure

from .sql_quality import LABELS


def plot_audit(counts, *, title, filename, figure_dir):
    apply_figure_style()
    total = sum(counts.values())
    values = [counts[key] for key in LABELS]
    colors = [PALETTE[name] for name in (
        "green", "blue_secondary", "blue_secondary", "neutral",
        "red", "red", "red", "neutral", "neutral",
    )]
    fig, ax = plt.subplots(figsize=(11.5, 6.6))
    bars = ax.barh([LABELS[key] for key in LABELS], [100 * n / total for n in values],
                   color=colors, edgecolor="black", linewidth=0.8)
    annotations = [f"{n:,} ({100 * n / total:.2f}%)".replace(",", ".") for n in values]
    ax.bar_label(bars, labels=annotations, padding=5, fontsize=10, clip_on=False)
    ax.set(title=f"{title} (n = {total:,})".replace(",", "."),
           xlabel="Tỷ lệ câu SQL", xlim=(0, 100))
    ax.xaxis.set_major_formatter(PercentFormatter())
    ax.invert_yaxis()
    finalize_figure(fig, filename, figure_dir=figure_dir)
