"""Loaders, checks and charts for the fine-tuning results notebook."""

import json
import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from notebooks.common.figure_style import PALETTE, apply_figure_style, finalize_figure  # noqa: F401
from notebooks.common.shared_plots import plot_table  # noqa: F401
from vitext2sql.statistics import wilson

COLORS = {
    "Qwen2.5-Coder-7B": PALETTE["neutral"],
    "SFT · epoch 1": PALETTE["green"],
    "SFT · epoch 2": PALETTE["blue_main"],
}
SMOOTH_WINDOW = 25


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path):
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def load_evaluation(directory):
    """Read one completed evaluation and check it covers every expected ID exactly once."""
    metrics = read_json(directory / "metrics.json")
    evaluation_config = read_json(directory / "config.json")
    rows = pd.DataFrame(read_jsonl(directory / "results.jsonl"))
    expected_ids = evaluation_config["expected_ids"]
    if metrics.get("status") != "completed" or metrics.get("completed") is not True:
        raise ValueError(f"Chưa chấm hoàn tất: {directory}")
    if (
        len(rows) != len(expected_ids)
        or rows["id"].duplicated().any()
        or set(rows["id"]) != set(expected_ids)
        or len(rows) != metrics["n"]
    ):
        raise ValueError(f"Thiếu hoặc trùng ID: {directory}")
    if rows["pending"].any() or rows["missing"].any() or rows["generation_error"].notna().any():
        raise ValueError(f"Còn câu chưa sinh/chấm xong: {directory}")
    for field, observed in (
        ("ex", int(rows["correct"].sum())),
        ("executable", int(rows["pred_executable"].sum())),
        ("sql_error", int(rows["pred_error"].notna().sum())),
    ):
        if observed != metrics["counts"][field]:
            raise ValueError(f"Metrics không khớp per-ID {field}: {directory}")
    return {"metrics": metrics, "config": evaluation_config, "rows": rows.set_index("id")}


def compare_inputs(evaluations):
    """Refuse to compare evaluations that differ in prompt, data, generation config or IDs."""
    first = next(iter(evaluations.values()))
    for evaluation in evaluations.values():
        if (
            evaluation["config"]["comparison_fingerprint"]
            != first["config"]["comparison_fingerprint"]
        ):
            raise ValueError("Không được so base/SFT khác prompt, dữ liệu hoặc generation config.")
        if set(evaluation["rows"].index) != set(first["rows"].index):
            raise ValueError("Các mô hình không được chấm cùng ID.")


def metric_table(evaluations):
    table = []
    for label, evaluation in evaluations.items():
        m = evaluation["metrics"]
        n = m["n"]
        table.append(
            {
                "Mô hình": label,
                "Số câu": n,
                "Đúng": m["counts"]["ex"],
                "EX (%)": 100 * m["counts"]["ex"] / n,
                "Chạy được (%)": 100 * m["counts"]["executable"] / n,
                "SQL lỗi (%)": 100 * m["counts"]["sql_error"] / n,
            }
        )
    return pd.DataFrame(table).set_index("Mô hình")


def paired_counts(base_rows, sft_rows):
    paired = base_rows[["correct"]].join(sft_rows[["correct"]], lsuffix="_base", rsuffix="_sft")
    base, sft = paired["correct_base"], paired["correct_sft"]
    return {
        "Sửa đúng": int((~base & sft).sum()),
        "Làm sai": int((base & ~sft).sum()),
        "Cả hai đúng": int((base & sft).sum()),
        "Cả hai sai": int((~base & ~sft).sum()),
    }


def _mark_epochs(ax, epoch_steps, total_updates):
    for step in epoch_steps:
        ax.axvline(step, color="#767676", linestyle="--", linewidth=1, alpha=0.6)
    ax.set_xlabel("Optimizer step")
    ax.set_xlim(0, total_updates * 1.02)


def plot_metrics(table, title, filename, *, figure_dir):
    fig, axes = plt.subplots(1, 3, figsize=(17, 5.5))
    for ax, metric in zip(axes, ["EX (%)", "Chạy được (%)", "SQL lỗi (%)"], strict=True):
        values = table[metric].to_numpy()
        bars = ax.bar(
            range(len(table)),
            values,
            color=[COLORS[label] for label in table.index],
            edgecolor="#4D4D4D",
            linewidth=1,
        )
        ax.bar_label(bars, labels=[f"{value:.2f}" for value in values], padding=5, fontsize=12)
        ax.set_xticks(range(len(table)), [label.replace(" · ", "\n") for label in table.index])
        ax.set_title(metric)
        ax.set_ylim(0, 108 if metric != "SQL lỗi (%)" else max(12, values.max() * 1.35))
    fig.suptitle(title, fontsize=18)
    finalize_figure(fig, filename, figure_dir=figure_dir)


def plot_paired_changes(
    paired, *, figure_dir, ylabel="Số câu trên tune", filename="tune_paired_changes"
):
    fig, ax = plt.subplots(figsize=(9, 5.5))
    x = np.arange(len(paired))
    for offset, column, color in [
        (-0.19, "Sửa đúng", PALETTE["green"]),
        (0.19, "Làm sai", PALETTE["red"]),
    ]:
        bars = ax.bar(
            x + offset,
            paired[column],
            width=0.36,
            label=column,
            color=color,
            edgecolor="#4D4D4D",
            linewidth=1,
        )
        ax.bar_label(bars, padding=4)
    ax.set_xticks(x, paired.index)
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, paired[["Sửa đúng", "Làm sai"]].to_numpy().max() * 1.28)
    ax.legend(loc="upper left")
    finalize_figure(fig, filename, figure_dir=figure_dir)


def plot_ex_by_database(base_rows, sft_rows, sft_label, *, figure_dir):
    databases = base_rows.groupby("db_id")["correct"].agg(["mean", "size"]).sort_index()
    db_sft = sft_rows.groupby("db_id")["correct"].mean().reindex(databases.index)
    y = np.arange(len(databases))
    fig, ax = plt.subplots(figsize=(11, 6.5))
    for i, db_id in enumerate(databases.index):
        ax.plot(
            [100 * databases.loc[db_id, "mean"], 100 * db_sft.loc[db_id]],
            [i, i],
            color=PALETTE["neutral"],
            linewidth=3,
            zorder=1,
        )
    ax.scatter(
        100 * databases["mean"], y, color="#767676", s=65, label="Qwen2.5-Coder-7B", zorder=2
    )
    ax.scatter(
        100 * db_sft,
        y,
        color=PALETTE["blue_main"],
        s=75,
        marker="D",
        label=sft_label,
        zorder=3,
    )
    ax.set_yticks(y, [f"{db} (n={int(databases.loc[db, 'size'])})" for db in databases.index])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("EX (%)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.16), ncol=2)
    finalize_figure(fig, "tune_ex_by_database", figure_dir=figure_dir)


def _spread_labels(values, min_gap):
    """Nudge label positions apart so text at the end of the lines does not overlap."""
    order = np.argsort(values)
    placed = np.array(values, dtype=float)
    for k in range(1, len(order)):
        prev, cur = order[k - 1], order[k]
        placed[cur] = max(placed[cur], placed[prev] + min_gap)
    return placed


def plot_database_traces(evaluations, *, figure_dir):
    """figures4papers figure_MACL overview style: one thin line per tune database, bold line
    for the whole tune subset; left panel is EX, right panel is the change from the model
    before training."""
    labels = list(evaluations)
    base = evaluations[labels[0]]["rows"]
    sizes = base.groupby("db_id").size().sort_index()
    ex = pd.DataFrame(
        {
            label: 100 * evaluation["rows"].groupby("db_id")["correct"].mean()
            for label, evaluation in evaluations.items()
        }
    ).reindex(sizes.index)
    overall = pd.Series(
        {label: 100 * ev["rows"]["correct"].mean() for label, ev in evaluations.items()}
    )
    x = np.arange(len(labels))
    shades = plt.get_cmap("Blues")(np.linspace(0.35, 0.75, len(sizes)))
    fig, axes = plt.subplots(1, 2, figsize=(16, 6.2))
    for ax, delta in zip(axes, (False, True), strict=True):
        data = ex.sub(ex[labels[0]], axis=0) if delta else ex
        total = overall - overall.iloc[0] if delta else overall
        for color, (_, row) in zip(shades, data.iterrows(), strict=True):
            ax.plot(x, row.to_numpy(), color=color, alpha=0.75, linewidth=1.6)
            ax.scatter(x, row.to_numpy(), color=color, s=22, zorder=3)
        ax.plot(
            x,
            total.to_numpy(),
            color=PALETTE["blue_main"],
            linewidth=4,
            marker="o",
            markersize=9,
            label="Toàn bộ tune",
            zorder=4,
        )
        span = np.ptp(data.to_numpy())
        ends = _spread_labels(data[labels[-1]].to_numpy(), 0.055 * span)
        for color, db_id, y_end in zip(shades, data.index, ends, strict=True):
            ax.text(
                x[-1] + 0.08,
                y_end,
                f"{db_id} (n={sizes[db_id]})",
                va="center",
                fontsize=10.5,
                color=color * np.array([0.8, 0.8, 0.8, 1]),
            )
        if delta:
            ax.axhline(0, color="#767676", linewidth=1, linestyle="--")
            ax.set_ylabel("EX thay đổi so với trước train (điểm %) ↑")
        else:
            ax.set_ylabel("EX trên tune (%) ↑")
            ax.legend(loc="upper left", fontsize=12)
        ax.set_xticks(x, labels, fontsize=12)
        ax.set_xlim(-0.2, len(labels) - 1 + 1.05)
    finalize_figure(fig, "tune_database_traces", figure_dir=figure_dir)


def plot_training_loss(steps, tune_loss, *, epoch_steps, total_updates, figure_dir):
    window = SMOOTH_WINDOW
    weighted_loss = (
        steps["loss_sum"].rolling(window, min_periods=1).sum()
        / steps["supervised_tokens"].rolling(window, min_periods=1).sum()
    )
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))
    axes[0].plot(
        steps["global_step"],
        steps["train_loss"],
        color=PALETTE["blue_secondary"],
        alpha=0.22,
        linewidth=0.9,
        label="Mỗi update",
    )
    axes[0].plot(
        steps["global_step"],
        weighted_loss,
        color=PALETTE["blue_main"],
        linewidth=2,
        label=f"Trung bình {window} update",
    )
    axes[0].set_title("Train")
    axes[0].legend(fontsize=11)
    axes[1].plot(
        tune_loss["global_step"],
        tune_loss["eval_loss"],
        color=PALETTE["red"],
        marker="o",
        linewidth=2,
    )
    axes[1].set_title("Tune · toàn bộ câu")
    for ax in axes:
        ax.set_ylabel("NLL / token đáp án")
        ax.set_ylim(bottom=0)
        _mark_epochs(ax, epoch_steps, total_updates)
    finalize_figure(fig, "training_loss", figure_dir=figure_dir)


def plot_learning_rate(steps, warmup_steps, *, epoch_steps, total_updates, figure_dir):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(
        steps["global_step"], steps["learning_rate_used"], color=PALETTE["blue_main"], linewidth=2
    )
    ax.axvline(warmup_steps, color=PALETTE["red"], linestyle=":", label="Hết warmup")
    ax.set_ylabel("Learning rate")
    ax.set_ylim(bottom=0)
    ax.ticklabel_format(axis="y", style="sci", scilimits=(0, 0))
    _mark_epochs(ax, epoch_steps, total_updates)
    ax.legend()
    finalize_figure(fig, "training_learning_rate", figure_dir=figure_dir)


def plot_gradient_norm(steps, *, epoch_steps, total_updates, figure_dir):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(
        steps["global_step"],
        steps["grad_norm_pre_clip"],
        color=PALETTE["blue_main"],
        linewidth=1.1,
        alpha=0.8,
    )
    ax.plot(
        steps["global_step"],
        steps["clip_threshold"],
        color=PALETTE["red"],
        linestyle="--",
        label="Ngưỡng clipping",
    )
    ax.set_ylabel("Gradient norm")
    ax.set_ylim(bottom=0)
    _mark_epochs(ax, epoch_steps, total_updates)
    ax.legend()
    finalize_figure(fig, "training_gradient_norm", figure_dir=figure_dir)


def plot_speed(steps, *, epoch_steps, total_updates, figure_dir):
    window = SMOOTH_WINDOW
    step_time = steps["step_time_s"]
    throughput = steps["input_tokens"] / step_time
    weighted_throughput = (
        steps["input_tokens"].rolling(window, min_periods=1).sum()
        / step_time.rolling(window, min_periods=1).sum()
    )
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))
    for ax, raw, smooth, ylabel in [
        (axes[0], step_time, step_time.rolling(window, min_periods=1).mean(), "Giây / update"),
        (axes[1], throughput, weighted_throughput, "Token đầu vào / giây"),
    ]:
        ax.plot(
            steps["global_step"], raw, color=PALETTE["blue_secondary"], alpha=0.22, linewidth=0.9
        )
        ax.plot(steps["global_step"], smooth, color=PALETTE["blue_main"], linewidth=2)
        ax.set_ylabel(ylabel)
        ax.set_ylim(bottom=0)
        _mark_epochs(ax, epoch_steps, total_updates)
    finalize_figure(fig, "training_speed", figure_dir=figure_dir)


def plot_gpu_memory(steps, *, epoch_steps, total_updates, figure_dir):
    fig, ax = plt.subplots(figsize=(10, 5))
    for field, label, color in [
        ("gpu_peak_allocated_bytes", "Peak allocated", PALETTE["blue_main"]),
        ("gpu_peak_reserved_bytes", "Peak reserved (gồm cache)", PALETTE["green"]),
    ]:
        ax.plot(steps["global_step"], steps[field] / 2**30, label=label, color=color, linewidth=1.7)
    ax.set_ylabel("Bộ nhớ GPU (GiB)")
    ax.set_ylim(bottom=0)
    _mark_epochs(ax, epoch_steps, total_updates)
    ax.legend(fontsize=12)
    finalize_figure(fig, "training_gpu_memory", figure_dir=figure_dir)


def plot_lengths_padding(steps, max_length, *, epoch_steps, total_updates, figure_dir):
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))
    axes[0].scatter(
        steps["global_step"],
        steps["max_sequence_length"],
        color=PALETTE["blue_main"],
        s=4,
        alpha=0.35,
        linewidths=0,
    )
    axes[0].axhline(max_length, color=PALETTE["red"], linestyle="--", label="Context cấu hình")
    axes[0].set_ylabel("Độ dài tối đa (token)")
    axes[0].set_ylim(bottom=0)
    axes[0].legend(fontsize=11)
    padding_percent = 100 * steps["padding_tokens"] / steps["padded_input_tokens"]
    axes[1].plot(
        steps["global_step"],
        padding_percent,
        color=PALETTE["blue_secondary"],
        alpha=0.3,
        linewidth=1,
    )
    axes[1].plot(
        steps["global_step"],
        padding_percent.rolling(SMOOTH_WINDOW, min_periods=1).mean(),
        color=PALETTE["blue_main"],
        linewidth=2,
    )
    axes[1].set_ylabel("Token padding (%)")
    axes[1].set_ylim(0, max(1, padding_percent.max() * 1.25))
    for ax in axes:
        _mark_epochs(ax, epoch_steps, total_updates)
    finalize_figure(fig, "training_lengths_padding", figure_dir=figure_dir)


# --- Dev evaluation: before vs after fine-tuning ------------------------------------------

DIFFICULTY_ORDER = ["simple", "moderate", "challenging"]
ERROR_PATTERNS = [
    ("Sai tên cột", "no such column"),
    ("Sai tên bảng", "no such table"),
    ("Cột mơ hồ", "ambiguous column"),
    ("Lỗi cú pháp", "syntax error"),
    ("Sai tên hàm", "no such function"),
]
MODEL_COLORS = [PALETTE["neutral"], PALETTE["blue_main"]]


def summary_row(label, rows):
    """All headline metrics of one evaluation, computed from its per-question rows."""
    n = len(rows)
    correct = int(rows["correct"].sum())
    executable = int(rows["pred_executable"].sum())
    low, high = wilson(correct, n)
    generation = rows["generation_elapsed_s"]
    return {
        "Mô hình": label,
        "Số câu": n,
        "Đúng": correct,
        "EX (%)": 100 * correct / n,
        "EX CI95 thấp (%)": low,
        "EX CI95 cao (%)": high,
        "Chạy được (%)": 100 * executable / n,
        "SQL lỗi (%)": 100 * int(rows["pred_error"].notna().sum()) / n,
        "Chạy được nhưng sai (%)": 100 * (executable - correct) / n,
        "Thời gian sinh TB (s)": generation.mean(),
        "Thời gian sinh trung vị (s)": generation.median(),
        "Thời gian sinh P95 (s)": generation.quantile(0.95),
        "Token đầu vào TB": rows["input_tokens"].mean(),
        "Token đầu ra TB": rows["output_tokens"].mean(),
    }


def summary_table(evaluations):
    rows = [summary_row(label, e["rows"]) for label, e in evaluations.items()]
    return pd.DataFrame(rows).set_index("Mô hình")


def exact_mcnemar(fixed, broken):
    """Exact two-sided McNemar p-value without rounding (the shared helper rounds to 4 places)."""
    n = fixed + broken
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(fixed, broken) + 1)) / 2**n
    return min(1.0, 2 * tail)


def paired_test(base_rows, sft_rows):
    """Per-question transitions and the exact McNemar p-value on the discordant pairs."""
    counts = paired_counts(base_rows, sft_rows)
    return counts, exact_mcnemar(counts["Sửa đúng"], counts["Làm sai"])


def breakdown(base_rows, sft_rows, key, order=None):
    """EX of base and SFT per group (difficulty, SQL class or database)."""
    table = pd.DataFrame(
        {
            "Số câu": base_rows.groupby(key).size(),
            "EX Qwen2.5-Coder-7B (%)": 100 * base_rows.groupby(key)["correct"].mean(),
            "EX SFT (%)": 100 * sft_rows.groupby(key)["correct"].mean(),
        }
    )
    table["Thay đổi (điểm %)"] = table["EX SFT (%)"] - table["EX Qwen2.5-Coder-7B (%)"]
    if order is not None:
        return table.reindex([group for group in order if group in table.index])
    return table.sort_values("Số câu", ascending=False)


def error_category(message):
    if not isinstance(message, str):
        return None
    text = message.lower()
    for label, pattern in ERROR_PATTERNS:
        if pattern in text:
            return label
    return "Lỗi khác"


def error_table(evaluations):
    """Count SQLite error messages of each model by type."""
    table = pd.DataFrame(
        {
            label: e["rows"]["pred_error"].map(error_category).value_counts()
            for label, e in evaluations.items()
        }
    )
    table = table.fillna(0).astype(int)
    order = [label for label, _ in ERROR_PATTERNS] + ["Lỗi khác"]
    return table.reindex([group for group in order if group in table.index])


def plot_dev_overview(summary, *, figure_dir):
    """Three panels: EX with its 95% interval, executable rate and SQL error rate."""
    fig, axes = plt.subplots(1, 3, figsize=(17, 5.5))
    for ax, metric in zip(axes, ["EX (%)", "Chạy được (%)", "SQL lỗi (%)"], strict=True):
        values = summary[metric].to_numpy()
        error = None
        if metric == "EX (%)":
            error = [
                values - summary["EX CI95 thấp (%)"].to_numpy(),
                summary["EX CI95 cao (%)"].to_numpy() - values,
            ]
        bars = ax.bar(
            range(len(summary)),
            values,
            color=MODEL_COLORS[: len(summary)],
            edgecolor="#4D4D4D",
            linewidth=1,
            yerr=error,
            capsize=8,
        )
        ax.bar_label(bars, labels=[f"{value:.2f}" for value in values], padding=6, fontsize=12)
        ax.set_xticks(range(len(summary)), summary.index)
        ax.set_title(metric)
        ax.set_ylim(0, 108 if metric != "SQL lỗi (%)" else max(12, values.max() * 1.35))
    fig.suptitle("Qwen2.5-Coder-7B và SFT · Dev", fontsize=18)
    finalize_figure(fig, "dev_overview", figure_dir=figure_dir)


def plot_breakdown(table, *, title, filename, figure_dir, horizontal=False):
    """Grouped bars of EX per group: grey is base, blue is SFT; labels carry group sizes."""
    labels = [
        f"{group} (n={int(n)})" for group, n in zip(table.index, table["Số câu"], strict=True)
    ]
    positions = np.arange(len(table))
    width = 0.38
    if horizontal:
        fig, ax = plt.subplots(figsize=(11, max(5, 0.6 * len(table) + 1.5)))
    else:
        fig, ax = plt.subplots(figsize=(max(9, 1.8 * len(table)), 5.5))
    for offset, column, color, name in [
        (-width / 2, "EX Qwen2.5-Coder-7B (%)", MODEL_COLORS[0], "Qwen2.5-Coder-7B"),
        (width / 2, "EX SFT (%)", MODEL_COLORS[1], "SFT"),
    ]:
        style = {"label": name, "color": color, "edgecolor": "#4D4D4D", "linewidth": 1}
        if horizontal:
            bars = ax.barh(positions + offset, table[column], height=width, **style)
        else:
            bars = ax.bar(positions + offset, table[column], width=width, **style)
        ax.bar_label(bars, labels=[f"{v:.1f}" for v in table[column]], padding=3, fontsize=10)
    if horizontal:
        ax.set_yticks(positions, labels)
        ax.invert_yaxis()
        ax.set_xlim(0, 100)
        ax.set_xlabel("EX (%)")
        ax.legend(loc="lower right")
    else:
        ax.set_xticks(positions, [label.replace(" (", "\n(") for label in labels])
        ax.set_ylim(0, 100)
        ax.set_ylabel("EX (%)")
        ax.legend(loc="upper right")
    ax.set_title(title)
    finalize_figure(fig, filename, figure_dir=figure_dir)


def plot_error_types(errors, *, figure_dir):
    """Horizontal bars counting SQLite errors of each type for base and SFT."""
    fig, ax = plt.subplots(figsize=(11, 5.5))
    positions = np.arange(len(errors))
    height = 0.38
    for offset, column, color in zip(
        [-height / 2, height / 2], errors.columns, MODEL_COLORS, strict=True
    ):
        bars = ax.barh(
            positions + offset,
            errors[column],
            height=height,
            label=column,
            color=color,
            edgecolor="#4D4D4D",
            linewidth=1,
        )
        ax.bar_label(bars, padding=3, fontsize=11)
    ax.set_yticks(positions, errors.index)
    ax.invert_yaxis()
    ax.set_xlabel("Số câu SQL lỗi")
    ax.set_xlim(0, errors.to_numpy().max() * 1.2)
    ax.legend(loc="lower right")
    finalize_figure(fig, "dev_error_types", figure_dir=figure_dir)


def plot_generation_time(evaluations, *, figure_dir):
    """Box plot of seconds spent generating each SQL; the box spans the middle half."""
    labels = list(evaluations)
    data = [evaluations[label]["rows"]["generation_elapsed_s"].to_numpy() for label in labels]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    box = ax.boxplot(
        data,
        patch_artist=True,
        showmeans=True,
        showfliers=False,
        widths=0.5,
        medianprops={"color": "#1A1A1A", "linewidth": 2},
        meanprops={"marker": "D", "markerfacecolor": "white", "markeredgecolor": "#1A1A1A"},
    )
    for patch, color in zip(box["boxes"], MODEL_COLORS, strict=False):
        patch.set_facecolor(color)
    ax.set_xticks(range(1, len(labels) + 1), labels)
    ax.set_ylabel("Thời gian / câu (giây)")
    ax.set_ylim(bottom=0)
    finalize_figure(fig, "dev_generation_time", figure_dir=figure_dir)


# --- Cost and extra analyses ---------------------------------------------------------------

FEEDBACK_RUNS = {
    # level: (output folder tag, which (trigger, rounds) cell of the analysis grid to read)
    "L1": ("always-review-r2-sft1022", ("always", 2)),
    "L2": ("always-review-r2-sft1022", ("empty", 2)),  # derived from the L1 run
    "L3": ("empty-signal-r2-sft1022", ("empty", 2)),
    "L4": ("empty-hints-schema-rows0-r2-sft1022", ("empty", 2)),
}
LEVEL_NAMES = {
    "L0": "L0 · zero-shot",
    "L1": "L1 · tự xem lại mọi câu",
    "L2": "L2 · tự xem lại có chọn lọc",
    "L3": "L3 · chỉ báo tín hiệu",
    "L4": "L4 · phản hồi đầy đủ",
}


def load_feedback_levels(model_dir):
    """Analysis-grid rows of each feedback level for the SFT model; missing runs are skipped.

    L0 is the first attempt of any run (same prompt, same greedy call), L2 is the L1 run cut
    where an `empty` trigger would have stopped, as in scripts/report_controls.py."""
    levels = {}
    for level, (tag, (trigger, rounds)) in FEEDBACK_RUNS.items():
        path = model_dir / f"exec_feedback-{tag}-with-descriptions" / "analysis.json"
        if not path.is_file():
            continue
        analysis = read_json(path)
        grid = {(row["trigger"], row["rounds"]): row for row in analysis["grid"]}
        levels[level] = dict(
            grid[(trigger, rounds)],
            n=analysis["n"],
            grid=analysis["grid"],
            stop_reasons=analysis.get("stop_reasons"),
        )
        if "L0" not in levels:
            levels["L0"] = dict(grid[("error", 0)], n=analysis["n"], grid=analysis["grid"])
    return {level: levels[level] for level in LEVEL_NAMES if level in levels}


def feedback_table(levels):
    rows = []
    for level, row in levels.items():
        rows.append(
            {
                "Cấu hình": LEVEL_NAMES[level],
                "EX (%)": row["ex"],
                "EX CI95 thấp (%)": row["ex_ci95"][0],
                "EX CI95 cao (%)": row["ex_ci95"][1],
                "Sửa đúng": row["fixed"],
                "Làm sai": row["broken"],
                "McNemar p": f"{exact_mcnemar(row['fixed'], row['broken']):.2g}"
                if level != "L0"
                else "—",
                "Lần gọi / câu": row["calls_per_example"],
                "Token vào / câu": row["prompt_tokens_per_example"],
                "Token ra / câu": row["completion_tokens_per_example"],
                "Token / câu": row["prompt_tokens_per_example"]
                + row["completion_tokens_per_example"],
                "Giây / câu (gồm chờ)": row["llm_seconds_per_example"],
            }
        )
    return pd.DataFrame(rows).set_index("Cấu hình")


def plot_feedback_ladder(table, *, figure_dir):
    """EX of each feedback level with its 95% interval; the dashed line is L0."""
    values = table["EX (%)"].to_numpy()
    error = [
        values - table["EX CI95 thấp (%)"].to_numpy(),
        table["EX CI95 cao (%)"].to_numpy() - values,
    ]
    colors = (
        [PALETTE["neutral"]]
        + [PALETTE["blue_secondary"]] * (len(table) - 2)
        + [PALETTE["blue_main"]]
    )
    fig, ax = plt.subplots(figsize=(max(9, 2.2 * len(table)), 5.8))
    bars = ax.bar(
        range(len(table)),
        values,
        color=colors[: len(table)],
        edgecolor="#4D4D4D",
        linewidth=1,
        yerr=error,
        capsize=8,
    )
    ax.bar_label(bars, labels=[f"{v:.2f}" for v in values], padding=6, fontsize=12)
    ax.axhline(values[0], color="#767676", linestyle="--", linewidth=1)
    ax.set_xticks(range(len(table)), [label.replace(" · ", "\n") for label in table.index])
    ax.set_ylabel("EX trên ViBIRD dev (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Mô hình SFT với từng mức phản hồi")
    finalize_figure(fig, "sft_feedback_ladder", figure_dir=figure_dir)


def plot_feedback_rounds(levels, *, figure_dir):
    """EX after 0, 1 and 2 repair rounds for each feedback level."""
    fig, ax = plt.subplots(figsize=(9, 5.5))
    palette = {
        "L1": PALETTE["red"],
        "L2": PALETTE["green"],
        "L3": PALETTE["neutral"],
        "L4": PALETTE["blue_main"],
    }
    for level in ("L1", "L2", "L3", "L4"):
        if level not in levels:
            continue
        trigger = FEEDBACK_RUNS[level][1][0]
        points = sorted(
            (row["rounds"], row["ex"]) for row in levels[level]["grid"] if row["trigger"] == trigger
        )
        ax.plot(
            [p[0] for p in points],
            [p[1] for p in points],
            marker="o",
            linewidth=2.2,
            color=palette[level],
            label=LEVEL_NAMES[level],
            # L2 often coincides with L3; dash it and draw it on top so both stay visible.
            linestyle="--" if level == "L2" else "-",
            zorder=4 if level == "L2" else 3,
        )
    ax.set_xticks([0, 1, 2])
    ax.set_xlabel("Số vòng sửa tối đa")
    ax.set_ylabel("EX trên ViBIRD dev (%)")
    ax.legend(loc="upper left", fontsize=11)
    finalize_figure(fig, "sft_feedback_rounds", figure_dir=figure_dir)


# Points that sit close together (L2 and L3 have the same EX) get their labels moved apart.
LABEL_OFFSETS = {"SFT · L0": (-10, 8), "SFT · L2": (8, -16), "SFT · L3": (8, 8)}


def plot_cost_tradeoff(points, *, figure_dir):
    """Accuracy against tokens the model processes per question (input + output, every call).

    Tokens are comparable across runs; wall-clock time is not, since the feedback runs shared
    one sequential server between two workers."""
    fig, ax = plt.subplots(figsize=(10, 6))
    for _, row in points.iterrows():
        ax.scatter(
            row["Token / câu"],
            row["EX (%)"],
            s=120,
            color=row["color"],
            edgecolor="#1A1A1A",
            zorder=3,
        )
        ax.annotate(
            row["Cấu hình"],
            (row["Token / câu"], row["EX (%)"]),
            textcoords="offset points",
            xytext=LABEL_OFFSETS.get(row["Cấu hình"], (8, 6)),
            ha="right" if LABEL_OFFSETS.get(row["Cấu hình"], (8, 6))[0] < 0 else "left",
            fontsize=11,
        )
    ax.set_xlabel("Token mô hình xử lý / câu (vào + ra, mọi lần gọi)")
    ax.set_ylabel("EX trên ViBIRD dev (%)")
    ax.set_xlim(0, points["Token / câu"].max() * 1.3)
    ax.set_ylim(max(0, points["EX (%)"].min() - 6), points["EX (%)"].max() + 4)
    finalize_figure(fig, "cost_tradeoff", figure_dir=figure_dir)


def token_speed(evaluations):
    """Per-question generation cost: seconds per output token, from benchmark rows."""
    rows = []
    for label, evaluation in evaluations.items():
        r = evaluation["rows"]
        per_token = r["generation_elapsed_s"] / r["output_tokens"]
        rows.append(
            {
                "Mô hình": label,
                "Token ra trung vị": r["output_tokens"].median(),
                "Giây / token trung vị": per_token.median(),
                "Token / giây trung vị": (1 / per_token).median(),
                "Giây / câu trung vị": r["generation_elapsed_s"].median(),
            }
        )
    return pd.DataFrame(rows).set_index("Mô hình")


def plot_seconds_per_token(evaluations, *, figure_dir):
    """Box plot of generation seconds per output token for base and SFT."""
    labels = list(evaluations)
    data = [
        (e["rows"]["generation_elapsed_s"] / e["rows"]["output_tokens"]).to_numpy()
        for e in evaluations.values()
    ]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    box = ax.boxplot(
        data,
        patch_artist=True,
        showmeans=True,
        showfliers=False,
        widths=0.5,
        medianprops={"color": "#1A1A1A", "linewidth": 2},
        meanprops={"marker": "D", "markerfacecolor": "white", "markeredgecolor": "#1A1A1A"},
    )
    for patch, color in zip(box["boxes"], MODEL_COLORS, strict=False):
        patch.set_facecolor(color)
    ax.set_xticks(range(1, len(labels) + 1), labels)
    ax.set_ylabel("Giây cho mỗi token đầu ra")
    ax.set_ylim(bottom=0)
    finalize_figure(fig, "dev_seconds_per_token", figure_dir=figure_dir)


def plot_time_vs_tokens(evaluations, *, figure_dir):
    """Scatter of generation time against output length, one point per question."""
    fig, ax = plt.subplots(figsize=(10, 6))
    for (label, evaluation), color in zip(evaluations.items(), MODEL_COLORS, strict=False):
        r = evaluation["rows"]
        ax.scatter(
            r["output_tokens"],
            r["generation_elapsed_s"],
            s=10,
            alpha=0.35,
            color=color,
            edgecolor="none",
            label=label,
        )
    ax.set_xlabel("Số token đầu ra của câu trả lời")
    ax.set_ylabel("Thời gian sinh (giây)")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", markerscale=3)
    finalize_figure(fig, "dev_time_vs_tokens", figure_dir=figure_dir)


def add_length_groups(evaluations, groups=4):
    """Split questions into equal-size groups by prompt length (same cut for both models)."""
    lengths = next(iter(evaluations.values()))["rows"]["input_tokens"]
    bins = pd.qcut(lengths, groups, retbins=True)[1]
    labels = [
        f"{int(lo):,}–{int(hi):,}".replace(",", ".")
        for lo, hi in zip(bins[:-1], bins[1:], strict=True)
    ]
    for evaluation in evaluations.values():
        rows = evaluation["rows"]
        rows["prompt_length"] = pd.cut(
            rows["input_tokens"], bins, labels=labels, include_lowest=True
        ).astype(str)
    return labels


def training_cost(steps, events, attempt):
    """One table of what the training run cost, from the step and event logs."""
    gpu = steps["resources"].dropna().map(lambda r: r["gpus"][0])
    phases = events.loc[events["event"].eq("phase_finished")].groupby("phase")["duration_s"]
    phase_s, phase_n = phases.sum(), phases.size()
    stamps = pd.to_datetime(events.set_index("event")["utc"])
    wall_h = (stamps["attempt_closed"] - stamps["attempt_opened"]).total_seconds() / 3600
    return pd.DataFrame(
        [
            ("GPU", "A100 80 GB (Modal)"),
            ("Optimizer update", f"{len(steps):,}"),
            ("Thời gian train (tổng step)", f"{steps['step_time_s'].sum() / 3600:.2f} giờ"),
            (
                "  trong đó forward + backward",
                f"{steps['forward_backward_duration_s'].sum() / 3600:.2f} giờ",
            ),
            ("  trong đó optimizer", f"{steps['optimizer_duration_s'].sum() / 60:.1f} phút"),
            ("  trong đó nạp dữ liệu", f"{steps['data_duration_s'].sum() / 60:.1f} phút"),
            ("Tổng thời gian lần chạy (mở → đóng)", f"{wall_h:.2f} giờ"),
            (
                "Đo loss trên tune",
                f"{phase_s.get('tune_loss', 0) / 60:.1f} phút ({phase_n.get('tune_loss', 0)} lần)",
            ),
            (
                "Chấm EX trên tune (sinh SQL + chạy)",
                f"{phase_s.get('epoch_evaluation', 0) / 60:.1f} phút",
            ),
            (
                "Lưu checkpoint + backup",
                f"{(phase_s.get('checkpoint', 0) + phase_s.get('backup', 0)) / 60:.1f} phút",
            ),
            ("Token đầu vào đã xử lý", f"{int(steps['input_tokens'].sum()):,}"),
            (
                "Token được tính loss (SQL + EOS)",
                f"{int(steps['supervised_tokens'].sum()):,} "
                f"({100 * steps['supervised_tokens'].sum() / steps['input_tokens'].sum():.1f}%)",
            ),
            ("Tốc độ trung bình", f"{steps['tokens_per_s'].mean():,.0f} token/giây"),
            ("Update bị cắt gradient", f"{100 * steps['clipped'].mean():.1f}%"),
            (
                "VRAM cao nhất (allocated)",
                f"{steps['gpu_peak_allocated_bytes'].max() / 2**30:.1f} GiB",
            ),
            (
                "Mức dùng GPU trung bình",
                f"{gpu.map(lambda g: g['utilization_percent']).mean():.0f}% ({len(gpu)} lần đo)",
            ),
            ("Công suất GPU trung bình", f"{gpu.map(lambda g: g['power_watts']).mean():.0f} W"),
            (
                "Tham số được train",
                f"{attempt['runtime_model']['trainable_parameters']:,} "
                f"({100 * attempt['runtime_model']['trainable_ratio']:.2f}%)"
                if "runtime_model" in attempt
                else "—",
            ),
        ],
        columns=["Chỉ số", "Giá trị"],
    )
