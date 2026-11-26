"""Shared figures4papers styling and inline PNG/PDF export for EDA."""

import matplotlib.pyplot as plt
from IPython.display import Image, display

# Adapted from figures4papers design-theory.md and figure_ImmunoStruct/plot_bars.py.
# https://github.com/ChenLiu-1996/figures4papers
PALETTE = {
    "blue_main": "#0F4D92",
    "blue_secondary": "#3775BA",
    "green": "#8BCF8B",
    "red": "#B64342",
    "neutral": "#CFCECE",
}


def apply_figure_style():
    """Apply the existing notebook style, including Vietnamese font support."""
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
            "font.size": 15,
            "axes.titlesize": 16,
            "axes.labelsize": 15,
            "axes.spines.right": False,
            "axes.spines.top": False,
            "axes.linewidth": 2,
            "legend.frameon": False,
            "text.usetex": False,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
        }
    )


def finalize_figure(fig, name, *, figure_dir):
    """Display and export using figures4papers layout/export conventions."""
    (figure_dir / name).parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(pad=2)
    for extension in ("png", "pdf"):
        fig.savefig(
            figure_dir / f"{name}.{extension}",
            dpi=300,
            bbox_inches="tight",
            facecolor="white",
        )
    display(Image(filename=str(figure_dir / f"{name}.png"), width=1000))
    plt.close(fig)
