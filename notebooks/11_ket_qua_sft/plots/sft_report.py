"""Tables and publication figures for the two completed ViBIRD SFT runs."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from notebooks.common.figure_style import PALETTE, apply_figure_style, finalize_figure


def training_table(report):
    return pd.DataFrame(
        {
            "Mô hình": run["model"],
            "Bước cập nhật": len(run["train"]),
            "Tham số LoRA": f"{run['trainable_parameters']:,}".replace(",", "."),
            "Thời gian tính train (giờ)": round(run["total_compute_seconds"] / 3600, 2),
            "VRAM cấp phát đỉnh (GiB)": round(run["peak_allocated_bytes"] / 1024**3, 2),
        }
        for run in report["training"].values()
    )


def checkpoint_table(report):
    return pd.DataFrame(
        {
            "Mô hình": run["model"],
            "Bước": checkpoint["step"],
            "Câu đúng": f"{checkpoint['correct']}/{checkpoint['n']}",
            "EX (%)": f"{checkpoint['ex']:.2f}".replace(".", ","),
            "Được chọn": "Có" if checkpoint["step"] == run["selected_step"] else "",
        }
        for run in report["training"].values()
        for checkpoint in run["checkpoint_ex"]
    )


def dev_table(report):
    return pd.DataFrame(
        {
            "Mô hình": row["model"],
            "Cấu hình": row["configuration"],
            "Checkpoint": row["checkpoint"] or "—",
            "Câu đúng": row["correct"],
            "EX (%)": f"{100 * row['correct'] / row['n']:.2f}".replace(".", ","),
            "Chấm dev": row["protocol"],
        }
        for row in report["dev"]
    )


def plot_loss(report, figure_dir, titles=("Train", "Tune"), name="loss_sft_train_tune"):
    """titles: panel titles; the report uses its own set names ("Dữ liệu SFT", "Tập kiểm định")."""
    apply_figure_style()
    fig, (train_ax, tune_ax) = plt.subplots(1, 2, figsize=(12, 4.3), sharex=True)
    colors = (PALETTE["blue_main"], PALETTE["red"])
    for run, color in zip(report["training"].values(), colors, strict=True):
        train = pd.DataFrame(run["train"])
        tune = pd.DataFrame(run["tune"])
        loss = train["loss_sum"].rolling(25, min_periods=1).sum()
        tokens = train["supervised_tokens"].rolling(25, min_periods=1).sum()
        train_ax.plot(train["global_step"], train["train_loss"], color=color, alpha=0.14, lw=0.7)
        train_ax.plot(train["global_step"], loss / tokens, color=color, lw=2, label=run["model"])
        tune_ax.plot(tune["global_step"], tune["eval_loss"], "o-", color=color, lw=2, ms=4)

    for ax, title in zip((train_ax, tune_ax), titles, strict=True):
        ax.set(title=title, xlabel="Bước cập nhật", ylabel="NLL / token đáp án", ylim=(0, None))
        ax.set_xlim(0, 1022)
        ax.set_xticks([0, 250, 511, 750, 1022])
        ax.axvline(511, color=PALETTE["neutral"], linestyle="--", lw=1, zorder=0)
    train_ax.legend(loc="upper right", fontsize=11)
    finalize_figure(fig, name, figure_dir=figure_dir)


def plot_dev_ex(report, figure_dir):
    apply_figure_style()
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.9), sharex=True, sharey=True)
    colors = [PALETTE[key] for key in ("neutral", "blue_main", "green")]
    for ax, run in zip(axes, report["training"].values(), strict=True):
        rows = [row for row in report["dev"] if row["model"] == run["model"]]
        values = [100 * row["correct"] / row["n"] for row in rows]
        bars = ax.barh(
            [row["configuration"] for row in rows],
            values,
            color=colors,
            edgecolor="#4D4D4D",
            linewidth=0.9,
            height=0.68,
        )
        ax.bar_label(bars, labels=[f"{value:.2f}".replace(".", ",") for value in values], padding=4)
        ax.set(title=run["model"], xlabel="Execution Accuracy (EX, %)", xlim=(0, 70))
        ax.set_xticks([0, 20, 40, 60])
    axes[0].invert_yaxis()
    finalize_figure(fig, "ex_dev_qwen_gemma", figure_dir=figure_dir)
