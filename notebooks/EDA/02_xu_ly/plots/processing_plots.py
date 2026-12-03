"""Charts for the processing notebooks."""

import matplotlib.pyplot as plt
import numpy as np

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


# Report figures for chapter 3.2 ---------------------------------------------------------
SPLIT_LABELS = ("Tập huấn luyện", "Tập kiểm định", "Tập kiểm tra")
TRANSLATION = {"human": "Người", "gpt": "GPT", "oss": "Mô hình mở"}
SQL_GROUPS = {
    "JOIN": "Nối bảng",
    "JOIN_ORDER": "Nối bảng + sắp xếp",
    "AGG_ONLY": "Chỉ gộp",
    "NESTED": "Lồng nhau",
}


def split_profile(train_rows, dev_rows, subsets, evidence_status):
    """Percent of questions per split by translation source, evidence and SQL class.

    train_rows / dev_rows: ViBIRD records; subsets: {"fit": ids, "tune": ids};
    evidence_status: vitext2sql.data.evidence_status (English evidence).
    """
    by_id = {row["id"]: row for row in train_rows}
    splits = dict(
        zip(
            SPLIT_LABELS,
            ([by_id[i] for i in subsets["fit"]], [by_id[i] for i in subsets["tune"]], dev_rows),
            strict=True,
        )
    )

    def percent(rows, key):
        counts = {}
        for row in rows:
            counts[key(row)] = counts.get(key(row), 0) + 1
        return {k: 100 * v / len(rows) for k, v in counts.items()}

    return {
        "Nguồn dịch": {
            name: percent(rows, lambda r: TRANSLATION[r["translation_method"]])
            for name, rows in splits.items()
        },
        "Kiến thức ngoài": {
            name: percent(
                rows, lambda r: "Có" if evidence_status(r["evidence"]) == "present" else "Thiếu"
            )
            for name, rows in splits.items()
        },
        "Loại câu SQL": {
            name: percent(rows, lambda r: SQL_GROUPS.get(r["sql_class"], "Khác"))
            for name, rows in splits.items()
        },
    }


def plot_split_profile(profile, *, palette, finalize, name="split_profile"):
    """One 100% stacked horizontal bar per split in each panel of the profile."""
    colors = {
        "Nguồn dịch": {
            "Người": palette["blue_main"],
            "GPT": palette["blue_secondary"],
            "Mô hình mở": palette["green"],
        },
        "Kiến thức ngoài": {"Có": palette["blue_main"], "Thiếu": palette["red"]},
        "Loại câu SQL": {
            "Nối bảng": palette["blue_main"],
            "Nối bảng + sắp xếp": palette["blue_secondary"],
            "Chỉ gộp": "#9DB9DD",
            "Lồng nhau": palette["green"],
            "Khác": palette["neutral"],
        },
    }
    fig, axes = plt.subplots(3, 1, figsize=(11, 8.4), sharex=True)
    y = np.arange(len(SPLIT_LABELS))[::-1]
    for ax, (title, rows) in zip(axes, profile.items(), strict=True):
        left = np.zeros(len(SPLIT_LABELS))
        for part, color in colors[title].items():
            widths = np.array([rows[split].get(part, 0.0) for split in SPLIT_LABELS])
            bars = ax.barh(y, widths, left=left, height=0.62, color=color, edgecolor="white",
                           linewidth=1.2, label=part)  # fmt: skip
            dark = color in (palette["blue_main"], palette["blue_secondary"], palette["red"])
            ax.bar_label(
                bars,
                labels=[f"{w:.0f}" if w >= 8 else "" for w in widths],
                label_type="center",
                fontsize=12,
                color="white" if dark else "black",
            )
            left += widths
        ax.set(title=title, xlim=(0, 100))
        ax.set_yticks(y, SPLIT_LABELS)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=12)
    axes[-1].set_xlabel("Câu hỏi (%)")
    finalize(fig, name)


def exclusion_groups(excluded):
    """Group the reasons stored in splits/vibird_train.json["excluded"] into four causes."""
    groups = {"SQL chuẩn lỗi": 0, "quá hạn hoặc không ổn định": 0, "lọc sai giá trị": 0,
              "đọc bảng rỗng": 0}  # fmt: skip
    for reason in excluded.values():
        if reason.startswith(("timeout", "unstable")):
            groups["quá hạn hoặc không ổn định"] += 1
        elif reason.startswith("gold value"):
            groups["lọc sai giá trị"] += 1
        elif reason.startswith("gold reads a table with no rows"):
            groups["đọc bảng rỗng"] += 1
        else:
            groups["SQL chuẩn lỗi"] += 1
    return groups


def plot_filtering(total, removed, tune, sft_removed, *, palette, finalize, name="filtering"):
    """Waterfall from the ViBIRD train file to the SFT data: kept sets in blue, removals in red."""
    steps = [("Tập train ViBIRD", total, "keep")]
    steps += [(f"Loại: {k}", -v, "drop") for k, v in removed.items()]
    steps += [("Tách tập kiểm định", -tune, "split")]
    fit = total - sum(removed.values()) - tune
    steps += [("Tập huấn luyện", fit, "keep"), ("Loại khi đóng gói SFT", -sft_removed, "drop")]
    steps += [("Dữ liệu SFT", fit - sft_removed, "keep")]
    color = {"keep": palette["blue_main"], "drop": palette["red"], "split": palette["green"]}
    fig, ax = plt.subplots(figsize=(11, 5.2))
    level = 0
    y = np.arange(len(steps))[::-1]
    for yi, (_label, value, kind) in zip(y, steps, strict=True):
        if kind == "keep":
            left, width, level = 0, value, value
        else:
            left, width, level = level + value, -value, level + value
        ax.barh(yi, width, left=left, height=0.62, color=color[kind], edgecolor="white")
        text = f"{abs(value):,}".replace(",", ".")
        ax.text(left + width + 60, yi, text if kind == "keep" else f"−{text}", va="center",
                fontsize=12)  # fmt: skip
    ax.set_yticks(y, [label for label, _, _ in steps])
    ax.set(xlim=(0, total * 1.12), xlabel="Số câu hỏi")
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}".replace(",", "."))
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    finalize(fig, name)
