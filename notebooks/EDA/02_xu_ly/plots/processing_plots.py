"""Charts for the processing notebooks."""

from notebooks.common.figure_style import PALETTE, apply_figure_style, finalize_figure  # noqa: F401
from notebooks.common.shared_plots import (  # noqa: F401
    _plot_coverage,
    plot_audit,
    plot_audit_compare,
)


def plot_vietnamese_evidence_sources(counts, *, palette, finalize):
    """Compare evidence provenance for the Vietnamese train and tune packages."""
    labels = {
        "vi": "Gợi ý tiếng Việt",
        "vi_translated_en": "Dịch từ gợi ý tiếng Anh",
        "en_fallback": "Gợi ý tiếng Anh thay thế",
        "verified_csv": "Bổ sung từ CSV đã kiểm tra",
        "missing": "Không có gợi ý",
    }
    labeled = {
        cohort: {label: values.get(key, 0) for key, label in labels.items()}
        for cohort, values in counts.items()
    }
    _plot_coverage(
        labeled,
        title="Nguồn evidence",
        xlabel="Record (%)",
        filename="vietnamese_evidence_sources",
        palette=palette,
        finalize=finalize,
    )
