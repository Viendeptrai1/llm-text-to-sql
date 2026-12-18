"""Loaders and charts for the benchmark summary notebook (all models x feedback levels)."""

import json
import math
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.legend_handler as mlegend_handler
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

from notebooks.common.figure_style import PALETTE, apply_figure_style, finalize_figure  # noqa: F401
from vitext2sql.statistics import mcnemar, wilson

LEVELS = ["L0", "L1", "L2", "L3", "L4"]
LEVEL_NAMES = {
    "L0": "L0 · zero-shot",
    "L1": "L1 · tự xem lại mọi câu",
    "L2": "L2 · tự xem lại có chọn lọc",
    "L3": "L3 · chỉ báo tín hiệu",
    "L4": "L4 · phản hồi đầy đủ",
}
# Folder tag of each feedback level and the (trigger, rounds) cell of its analysis grid.
# L2 is not a separate run: it is the L1 run cut where an `empty` trigger would stop.
LEVEL_RUNS = {
    "L1": ("always-review-r2", ("always", 2)),
    "L2": ("always-review-r2", ("empty", 2)),
    "L3": ("empty-signal-r2", ("empty", 2)),
    "L4": ("empty-hints-schema-rows0-r2", ("empty", 2)),
}
MODELS = {
    # display name: (output folder, folder suffix, measurement setting)
    "Qwen2.5-Coder-7B": ("qwen2.5-coder-7b", "", "A"),
    "Gemma 4 E4B": ("gemma-4-e4b", "", "A"),
    "Qwen2.5-Coder-7B SFT": ("qwen2.5-coder-7b", "-sft1022-with-descriptions", "B"),
}
SETTINGS = {
    "A": "vLLM bf16 · L4 · không mô tả cột · SQL ≤ 30 s",
    "B": "Transformers NF4 · T4 · có mô tả cột · SQL không giới hạn",
}
MODEL_COLORS = {
    "Qwen2.5-Coder-7B": PALETTE["blue_secondary"],
    "Gemma 4 E4B": PALETTE["green"],
    "Qwen2.5-Coder-7B SFT": PALETTE["blue_main"],
}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_jsonl(path):
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def exact_mcnemar(fixed, broken):
    """Exact two-sided McNemar p-value without rounding."""
    n = fixed + broken
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(fixed, broken) + 1)) / 2**n
    return min(1.0, 2 * tail)


def _run_dir(lang_dir, model, level):
    folder, suffix, _ = MODELS[model]
    tag = LEVEL_RUNS[level][0]
    return lang_dir / folder / f"exec_feedback-{tag}{suffix}"


def _final_sql_rates(directory):
    """Executable and SQL-error rates of the submitted SQL, from results.jsonl."""
    path = directory / "results.jsonl"
    if not path.is_file():
        return None, None
    rows = pd.DataFrame(read_jsonl(path))
    return 100 * rows["pred_executable"].mean(), 100 * rows["pred_error"].notna().mean()


def _zero_shot_row(lang_dir, model):
    """L0 of the historical models comes from their own zero-shot run."""
    folder, _, setting = MODELS[model]
    directory = lang_dir / folder / "zero_shot"
    metrics = read_json(directory / "metrics.json")
    preds = read_jsonl(directory / "predictions.jsonl")
    calls = [c for p in preds for c in p["calls"]]
    n = metrics["n"]
    low, high = wilson(round(metrics["ex"] * n / 100), n)
    executable, error = _final_sql_rates(directory)
    return {
        "EX (%)": metrics["ex"],
        "CI thấp": low,
        "CI cao": high,
        "Sửa đúng": 0,
        "Làm sai": 0,
        "p": None,
        "Lần gọi / câu": len(calls) / n,
        "Token vào / câu": sum(c["prompt_tokens"] or 0 for c in calls) / n,
        "Token ra / câu": sum(c["completion_tokens"] or 0 for c in calls) / n,
        "Giây mô hình / câu": sum(c["seconds"] for c in calls) / n,
        "Chạy được (%)": executable,
        "SQL lỗi (%)": error,
        "EX trần (%)": None,
        "Token / câu sửa đúng ròng": None,
    }


def _grid_row(analysis, cell, directory):
    row = next(r for r in analysis["grid"] if (r["trigger"], r["rounds"]) == cell)
    if cell[1] > 0:
        executable, error = _final_sql_rates(directory)
    else:  # L0 = first attempt of the run, whose SQL is the zero-shot SQL
        first = [a for a in read_jsonl(directory / "attempts.jsonl") if a["attempt"] == 0]
        failed = sum(a["status"] in ("error", "timeout") for a in first)
        executable, error = 100 * (1 - failed / len(first)), 100 * failed / len(first)
    return {
        "EX (%)": row["ex"],
        "CI thấp": row["ex_ci95"][0],
        "CI cao": row["ex_ci95"][1],
        "Sửa đúng": row["fixed"],
        "Làm sai": row["broken"],
        "p": exact_mcnemar(row["fixed"], row["broken"]) if cell[1] > 0 else None,
        "Lần gọi / câu": row["calls_per_example"],
        "Token vào / câu": row["prompt_tokens_per_example"],
        "Token ra / câu": row["completion_tokens_per_example"],
        "Giây mô hình / câu": row["llm_seconds_per_example"],
        "Chạy được (%)": executable,
        "SQL lỗi (%)": error,
        "EX trần (%)": analysis["oracle_ex"] if cell[1] > 0 else None,
        "Token / câu sửa đúng ròng": row["tokens_per_net_fix"],
    }


def load_benchmark(outputs_dir):
    """One row per (model, level) found on disk, with every comparable metric."""
    lang_dir = Path(outputs_dir) / "vibird-dev-vi"
    rows = []
    for model, (_, _, setting) in MODELS.items():
        for level in LEVELS:
            if level == "L0" and setting == "A":
                values = _zero_shot_row(lang_dir, model)
            else:
                source = "L4" if level == "L0" else level
                directory = _run_dir(lang_dir, model, source)
                path = directory / "analysis.json"
                if not path.is_file():
                    continue
                cell = ("error", 0) if level == "L0" else LEVEL_RUNS[level][1]
                # L2 is derived, so it has no submitted-SQL file of its own.
                values = _grid_row(read_json(path), cell, directory if level != "L2" else Path())
            values["Token / câu"] = values["Token vào / câu"] + values["Token ra / câu"]
            rows.append({"Mô hình": model, "Mức": level, "Điều kiện": setting, **values})
    table = pd.DataFrame(rows)
    l0 = table[table["Mức"].eq("L0")].set_index("Mô hình")["EX (%)"]
    table["Δ EX so với L0"] = table["EX (%)"] - table["Mô hình"].map(l0)
    return table


def ex_pivot(table):
    pivot = table.pivot(index="Mô hình", columns="Mức", values="EX (%)")
    return pivot.reindex(index=list(MODELS), columns=LEVELS)


def metric_pivot(table, metric):
    return table.pivot(index="Mô hình", columns="Mức", values=metric).reindex(
        index=list(MODELS), columns=LEVELS
    )


def load_language_gap(outputs_dir):
    """Vietnamese vs English questions for the two historical models (L0 and L4)."""
    rows = []
    for model in ("Qwen2.5-Coder-7B", "Gemma 4 E4B"):
        folder = MODELS[model][0]
        for level, run in (
            ("L0", "zero_shot"),
            ("L4", "exec_feedback-empty-hints-schema-rows0-r2"),
        ):
            ex = {
                lang: read_json(
                    Path(outputs_dir) / f"vibird-dev-{lang}" / folder / run / "metrics.json"
                )["ex"]
                for lang in ("vi", "en")
            }
            rows.append(
                {"Mô hình": model, "Mức": level, "Tiếng Việt": ex["vi"], "Tiếng Anh": ex["en"]}
            )
    table = pd.DataFrame(rows)
    table["Chênh lệch (Anh − Việt)"] = table["Tiếng Anh"] - table["Tiếng Việt"]
    return table


def load_l4_details(outputs_dir):
    """Per-model L4 analysis: difficulty breakdown, repair transitions, stop reasons."""
    lang_dir = Path(outputs_dir) / "vibird-dev-vi"
    details = {}
    for model in MODELS:
        path = _run_dir(lang_dir, model, "L4") / "analysis.json"
        if path.is_file():
            details[model] = read_json(path)
    return details


def difficulty_table(details):
    rows = []
    for model, analysis in details.items():
        for group, counts in analysis["by_metadata"]["difficulty"].items():
            rows.append(
                {
                    "Mô hình": model,
                    "Độ khó": group,
                    "Số câu": counts["n"],
                    "EX L0 (%)": 100 * counts["initial"] / counts["n"],
                    "EX L4 (%)": 100 * counts["final"] / counts["n"],
                }
            )
    table = pd.DataFrame(rows)
    table["Δ (điểm)"] = table["EX L4 (%)"] - table["EX L0 (%)"]
    order = {"simple": 0, "moderate": 1, "challenging": 2, **{m: i for i, m in enumerate(MODELS)}}
    table = table.sort_values(["Mô hình", "Độ khó"], key=lambda col: col.map(order))
    return table.reset_index(drop=True)


STATUS_NAMES = {
    "error": "SQL lỗi",
    "timeout": "Quá thời gian",
    "empty": "Trả về rỗng",
    "null": "Toàn NULL",
    "ok": "Có dữ liệu",
}


def repair_table(details):
    """How many questions L4 turned from wrong to right, by status of the first SQL."""
    rows = []
    for model, analysis in details.items():
        for status, moves in analysis["transitions_by_first_status"].items():
            wrong = moves.get("wrong>right", 0) + moves.get("wrong>wrong", 0)
            rows.append(
                {
                    "Mô hình": model,
                    "Trạng thái lần đầu": STATUS_NAMES.get(status, status),
                    "Sai lúc đầu": wrong,
                    "Sửa đúng": moves.get("wrong>right", 0),
                    "Đúng → sai": moves.get("right>wrong", 0),
                }
            )
    table = pd.DataFrame(rows)
    table["Tỷ lệ sửa được (%)"] = (
        100 * table["Sửa đúng"] / table["Sai lúc đầu"].where(table["Sai lúc đầu"] > 0)
    )
    return table


# --- charts ---------------------------------------------------------------------------------


def _grouped_bars(ax, pivot, value_format="{:.1f}", inside=False):
    models = [m for m in pivot.index if pivot.loc[m].notna().any()]
    width = 0.8 / len(models)
    x = np.arange(len(pivot.columns))
    for i, model in enumerate(models):
        values = pivot.loc[model].to_numpy(dtype=float)
        bars = ax.bar(
            x - 0.4 + width * (i + 0.5),
            np.nan_to_num(values),
            width=width,
            color=MODEL_COLORS[model],
            edgecolor="#4D4D4D",
            linewidth=1,
            label=model,
        )
        labels = ["" if np.isnan(v) else value_format.format(v) for v in values]
        if inside:  # keeps the labels clear of the error bars
            ax.bar_label(bars, labels=labels, label_type="center", fontsize=9, color="white")
        else:
            ax.bar_label(bars, labels=labels, padding=3, fontsize=9)
    ax.set_xticks(x, [LEVEL_NAMES[level].replace(" · ", "\n") for level in pivot.columns])


def plot_ex_levels(
    table, *, figure_dir, figsize=(14, 6.2), name="ex_all_levels", ylabel="EX trên ViBIRD dev (%)"
):
    """EX of every model at every feedback level, with 95% intervals."""
    pivot = ex_pivot(table)
    fig, ax = plt.subplots(figsize=figsize)
    _grouped_bars(ax, pivot, inside=True)
    models = [m for m in pivot.index if pivot.loc[m].notna().any()]
    width = 0.8 / len(models)
    for i, model in enumerate(models):
        rows = table[table["Mô hình"].eq(model)].set_index("Mức").reindex(LEVELS)
        x = np.arange(len(LEVELS)) - 0.4 + width * (i + 0.5)
        ok = rows["EX (%)"].notna().to_numpy()
        ax.errorbar(
            x[ok],
            rows["EX (%)"][ok],
            yerr=[
                (rows["EX (%)"] - rows["CI thấp"])[ok],
                (rows["CI cao"] - rows["EX (%)"])[ok],
            ],
            fmt="none",
            ecolor="#1A1A1A",
            capsize=4,
            linewidth=1,
        )
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, 75)
    ax.legend(loc="upper left", ncol=3, fontsize=11)
    finalize_figure(fig, name, figure_dir=figure_dir)


def plot_metric_levels(table, metric, ylabel, filename, *, figure_dir, value_format="{:.0f}"):
    pivot = metric_pivot(table, metric)
    fig, ax = plt.subplots(figsize=(14, 5.8))
    _grouped_bars(ax, pivot, value_format)
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, np.nanmax(pivot.to_numpy(dtype=float)) * 1.2)
    ax.legend(loc="upper left", ncol=3, fontsize=11)
    finalize_figure(fig, filename, figure_dir=figure_dir)


# The SFT model's L2 and L3 land on the same point; keep both labels readable.
LABEL_OFFSETS = {("Qwen2.5-Coder-7B SFT", "L2"): (7, -15), ("Qwen2.5-Coder-7B SFT", "L3"): (7, 6)}


def plot_gain_vs_tokens(table, *, figure_dir):
    """EX gained over L0 against extra tokens per question, one point per (model, level)."""
    fig, ax = plt.subplots(figsize=(11, 6.2))
    l0_tokens = table[table["Mức"].eq("L0")].set_index("Mô hình")["Token / câu"]
    for model in MODELS:
        rows = table[table["Mô hình"].eq(model) & table["Mức"].ne("L0")]
        if rows.empty:
            continue
        extra = rows["Token / câu"] - l0_tokens[model]
        ax.scatter(
            extra,
            rows["Δ EX so với L0"],
            s=110,
            color=MODEL_COLORS[model],
            edgecolor="#1A1A1A",
            label=model,
            zorder=3,
        )
        for x, y, level in zip(extra, rows["Δ EX so với L0"], rows["Mức"], strict=True):
            ax.annotate(
                level,
                (x, y),
                textcoords="offset points",
                xytext=LABEL_OFFSETS.get((model, level), (7, 5)),
                fontsize=10,
            )
    ax.axhline(0, color="#767676", linewidth=1, linestyle="--")
    ax.set_xlabel("Token tăng thêm / câu so với L0 (vào + ra, mọi lần gọi)")
    ax.set_ylabel("EX tăng thêm so với L0 (điểm %)")
    ax.set_xlim(left=0)
    ax.legend(loc="lower right", fontsize=11)
    finalize_figure(fig, "gain_vs_tokens", figure_dir=figure_dir)


def plot_oracle(table, *, figure_dir):
    """Submitted EX against the 'any attempt was right' upper bound, at L1 and L4.

    At L1 the model often had a right query and then rewrote it; at L4 nothing is lost."""
    by = table.set_index(["Mô hình", "Mức"])
    models = [m for m in MODELS if (m, "L1") in by.index and (m, "L4") in by.index]
    series = [
        ("L0", [by.loc[(m, "L0"), "EX (%)"] for m in models], PALETTE["neutral"]),
        ("L1 · nộp", [by.loc[(m, "L1"), "EX (%)"] for m in models], PALETTE["red"]),
        ("L1 · trần", [by.loc[(m, "L1"), "EX trần (%)"] for m in models], "#E8A6A6"),
        ("L4 · nộp (= trần)", [by.loc[(m, "L4"), "EX (%)"] for m in models], PALETTE["blue_main"]),
    ]
    x = np.arange(len(models))
    width = 0.2
    fig, ax = plt.subplots(figsize=(13, 5.8))
    for k, (label, values, color) in enumerate(series):
        bars = ax.bar(
            x + (k - 1.5) * width,
            values,
            width=width,
            color=color,
            edgecolor="#4D4D4D",
            linewidth=1,
            label=label,
        )
        ax.bar_label(bars, labels=[f"{v:.1f}" for v in values], padding=3, fontsize=9)
    ax.set_xticks(x, models)
    ax.set_ylabel("EX trên ViBIRD dev (%)")
    ax.set_ylim(0, 75)
    ax.legend(loc="upper left", ncol=4, fontsize=10)
    finalize_figure(fig, "oracle_l1_l4", figure_dir=figure_dir)


def plot_difficulty(
    table, *, figure_dir, figsize=None, name="difficulty_l0_l4", labels=("EX L0", "EX L4")
):
    """EX at L0 and L4 per difficulty group, one panel per model."""
    models = list(dict.fromkeys(table["Mô hình"]))
    figsize = figsize or (5.6 * len(models), 5.4)
    fig, axes = plt.subplots(1, len(models), figsize=figsize, sharey=True)
    for ax, model in zip(np.atleast_1d(axes), models, strict=True):
        rows = table[table["Mô hình"].eq(model)]
        x = np.arange(len(rows))
        for offset, column, color, label in [
            (-0.2, "EX L0 (%)", PALETTE["neutral"], labels[0]),
            (0.2, "EX L4 (%)", MODEL_COLORS[model], labels[1]),
        ]:
            bars = ax.bar(
                x + offset,
                rows[column],
                width=0.38,
                color=color,
                edgecolor="#4D4D4D",
                linewidth=1,
                label=label,
            )
            ax.bar_label(bars, labels=[f"{v:.1f}" for v in rows[column]], padding=3, fontsize=9)
        ax.set_xticks(
            x, [f"{d}\n(n={n})" for d, n in zip(rows["Độ khó"], rows["Số câu"], strict=True)]
        )
        ax.set_title(model, fontsize=13)
        ax.set_ylim(0, 80)
        ax.legend(loc="upper right", fontsize=10)
    np.atleast_1d(axes)[0].set_ylabel("EX (%)")
    finalize_figure(fig, name, figure_dir=figure_dir)


def plot_repairs(
    table, *, figure_dir, figsize=(13, 5.6), name="repairs_by_status", show_counts=True
):
    """Share of initially wrong questions fixed by feedback, by status of the first SQL.

    Bars are drawn for the statuses that trigger feedback; a table from repair_table_d also
    has the suspect results (ok status flagged by a suspect check).
    """
    reacted = {STATUS_NAMES[s] for s in ("error", "empty", "null")} | {SUSPECT_NAME}
    order = [s for s in [*STATUS_NAMES.values(), SUSPECT_NAME] if s in reacted]
    order = [s for s in order if s in set(table["Trạng thái lần đầu"])]
    table = table[table["Trạng thái lần đầu"].isin(reacted)]
    pivot = table.pivot(index="Mô hình", columns="Trạng thái lần đầu", values="Tỷ lệ sửa được (%)")
    pivot = pivot.reindex(index=[m for m in MODELS if m in pivot.index], columns=order)
    fig, ax = plt.subplots(figsize=figsize)
    width = 0.8 / len(pivot.index)
    x = np.arange(len(order))
    for i, model in enumerate(pivot.index):
        values = pivot.loc[model].to_numpy(dtype=float)
        bars = ax.bar(
            x - 0.4 + width * (i + 0.5),
            np.nan_to_num(values),
            width=width,
            color=MODEL_COLORS[model],
            edgecolor="#4D4D4D",
            linewidth=1,
            label=model,
        )
        ax.bar_label(
            bars, labels=["" if np.isnan(v) else f"{v:.0f}" for v in values], padding=3, fontsize=9
        )
    counts = table.groupby("Trạng thái lần đầu")["Sai lúc đầu"].sum().reindex(order)
    if show_counts:
        ax.set_xticks(x, [f"{s}\n({int(c)} câu sai)" for s, c in counts.items()])
    else:
        ax.set_xticks(x, order)
    ax.set_ylabel("Câu sai được sửa đúng (%)")
    ax.set_ylim(0, 100)
    ax.legend(loc="upper right", fontsize=11)
    finalize_figure(fig, name, figure_dir=figure_dir)


def plot_language_gap(
    table, *, figure_dir, figsize=(12, 5.6), name="language_gap", ylabel="EX trên ViBIRD dev (%)"
):
    """EX on Vietnamese and English questions (same databases and gold SQL)."""
    labels = [f"{m}\n{level}" for m, level in zip(table["Mô hình"], table["Mức"], strict=True)]
    x = np.arange(len(table))
    fig, ax = plt.subplots(figsize=figsize)
    for offset, column, color in [
        (-0.2, "Tiếng Việt", PALETTE["blue_main"]),
        (0.2, "Tiếng Anh", PALETTE["neutral"]),
    ]:
        bars = ax.bar(
            x + offset,
            table[column],
            width=0.38,
            color=color,
            edgecolor="#4D4D4D",
            linewidth=1,
            label=column,
        )
        ax.bar_label(bars, labels=[f"{v:.2f}" for v in table[column]], padding=3, fontsize=10)
    ax.set_xticks(x, labels)
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, 75)
    ax.legend(loc="upper left", fontsize=11)
    finalize_figure(fig, name, figure_dir=figure_dir)


# --- paper-style figures (figures4papers figure_RNAGenScape) -------------------------------

# Headline configurations: soft colours for the comparisons, dark blue for the proposed one.
HEADLINE = [
    ("Qwen2.5-Coder-7B", "L0", "Qwen2.5-Coder-7B · zero-shot", "#c6d6ec"),
    ("Qwen2.5-Coder-7B", "L4", "Qwen2.5-Coder-7B + phản hồi", "#8ab4e8"),
    ("Gemma 4 E4B", "L0", "Gemma 4 E4B · zero-shot", "#d4ecd4"),
    ("Gemma 4 E4B", "L4", "Gemma 4 E4B + phản hồi", "#8bcf8b"),
    ("Qwen2.5-Coder-7B SFT", "L0", "Qwen2.5-Coder-7B SFT · zero-shot", "#babbc6"),
    ("Qwen2.5-Coder-7B SFT", "L4", "Qwen2.5-Coder-7B SFT + phản hồi (đề xuất)", "#0f4d92"),
]


def plot_headline(
    table, metric, ylabel, filename, *, figure_dir, value_format="{:.2f}", ci=False, ylim=None
):
    """One bar per headline configuration, no axis ticks, legend names the bars."""
    by = table.set_index(["Mô hình", "Mức"])
    rows = [
        (label, color, by.loc[(model, level)])
        for model, level, label, color in HEADLINE
        if (model, level) in by.index
    ]
    values = np.array([row[metric] for _, _, row in rows], dtype=float)
    error = None
    if ci:
        error = [
            values - np.array([r["CI thấp"] for _, _, r in rows]),
            np.array([r["CI cao"] for _, _, r in rows]) - values,
        ]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    x = np.arange(len(rows))
    for i, (label, color, _) in enumerate(rows):
        ax.bar(
            x[i],
            values[i],
            color=color,
            label=label,
            width=0.8,
            yerr=None if error is None else [[error[0][i]], [error[1][i]]],
            capsize=10,
            error_kw={"elinewidth": 1.5, "capthick": 1.5, "ecolor": "black"},
        )
        top = values[i] + (0 if error is None else error[1][i])
        ax.text(
            x[i],
            top + (ylim[1] if ylim else values.max()) * 0.015,
            value_format.format(values[i]),
            ha="center",
            va="bottom",
            fontsize=14,
        )
    ax.set_xlim(-1, len(rows))
    ax.set_xticks([])
    ax.set_ylabel(ylabel, fontsize=16)
    ax.set_ylim(*(ylim or (0, values.max() * 1.9)))
    legend = ax.legend(loc="upper left", frameon=False, fontsize=11.5, ncol=2)
    legend.get_texts()[-1].set_fontweight("bold")
    finalize_figure(fig, filename, figure_dir=figure_dir)


def plot_heatmap_tables(table, *, figure_dir):
    """Two heatmap tables (EX and tokens per question): rows are feedback levels, columns
    are models, darker means larger; the last row is the L4 − L0 change."""
    panels = [
        ("EX (%) ↑", ex_pivot(table), "Reds", "{:.2f}", True),
        ("Token / câu ↓", metric_pivot(table, "Token / câu"), "Blues", "{:,.0f}", False),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(17, 6.6))
    for ax, (title, pivot, cmap, fmt, higher_better) in zip(axes, panels, strict=True):
        data = pivot.T  # rows = levels, columns = models
        values = data.to_numpy(dtype=float)
        ax.imshow(
            values,
            cmap=cmap,
            aspect="auto",
            vmin=np.nanmin(values) - 0.15 * np.ptp(values[~np.isnan(values)]),
            vmax=np.nanmax(values),
        )
        norm = (values - np.nanmin(values)) / np.ptp(values[~np.isnan(values)])
        for r in range(values.shape[0]):
            for c in range(values.shape[1]):
                if np.isnan(values[r, c]):
                    continue
                ax.text(
                    c,
                    r,
                    fmt.format(values[r, c]).replace(",", "."),
                    ha="center",
                    va="center",
                    fontsize=13,
                    color="white" if norm[r, c] > 0.6 else "black",
                )
        change = data.loc["L4"] - data.loc["L0"]
        for c, delta in enumerate(change):
            good = delta > 0 if higher_better else delta < 0
            text = f"{delta:+.2f}" if higher_better else f"{delta:+,.0f}".replace(",", ".")
            ax.text(
                c,
                len(data) - 0.5 + 0.45,
                text,
                ha="center",
                va="center",
                fontsize=13,
                color="#1a7f1a" if good else PALETTE["red"],
            )
        ax.set_xticks(range(len(data.columns)), data.columns, fontsize=13)
        ax.set_yticks(
            range(len(data.index))
            if ax is axes[1]
            else list(range(len(data.index))) + [len(data) - 0.05],
            [] if ax is axes[1] else [LEVEL_NAMES[lv] for lv in data.index] + ["L4 − L0"],
            fontsize=13,
        )
        if ax is axes[0]:
            labels = ax.get_yticklabels()
            labels[-2].set_fontweight("bold")
            labels[-1].set_fontstyle("italic")
        ax.set_ylim(len(data) - 0.5 + 0.9, -0.5)
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title(title, fontsize=20, pad=14)
    finalize_figure(fig, "heatmap_ex_tokens", figure_dir=figure_dir)


# --- radar chart (figures4papers figure_VIGIL/plot_comparison_radar.py) ---------------------

RADAR_LEVELS = [  # (level, label, colour); the last one is the proposed configuration
    ("L0", "L0 · zero-shot", "#CFCECE"),
    ("L1", "L1 · tự xem lại mọi câu", "#D88F8A"),
    ("L3", "L3 · chỉ báo tín hiệu", "#8BCF8B"),
    ("L4", "L4 · phản hồi đầy đủ (đề xuất)", "#0F4D92"),
]
RADAR_GROUPS = ["Tổng", "simple", "moderate", "challenging"]


def radar_table(outputs_dir):
    """EX per (model, difficulty group) for L0, L1, L3, L4, from each run's analysis.

    L0 is the first attempt of the L4 run, so every curve shares one zero-shot pass."""
    lang_dir = Path(outputs_dir) / "vibird-dev-vi"
    rows = []
    for model in MODELS:
        runs = {}
        for level in ("L1", "L3", "L4"):
            path = _run_dir(lang_dir, model, level) / "analysis.json"
            if path.is_file():
                runs[level] = read_json(path)["by_metadata"]["difficulty"]
        if "L4" not in runs:
            continue
        sources = {"L0": (runs["L4"], "initial"), **{lv: (runs[lv], "final") for lv in runs}}
        for level, (groups, key) in sources.items():
            total_n = sum(g["n"] for g in groups.values())
            values = {"Tổng": 100 * sum(g[key] for g in groups.values()) / total_n}
            values |= {name: 100 * g[key] / g["n"] for name, g in groups.items()}
            for group, ex in values.items():
                rows.append({"Mô hình": model, "Nhóm": group, "Mức": level, "EX (%)": ex})
    return pd.DataFrame(rows)


def plot_radar(radar, *, figure_dir, radii=None):
    """One spoke per (model, difficulty group), one closed curve per feedback level.

    Each difficulty group has its own scale (radii list); values map to display 45-90."""
    radii = radii or {
        "Tổng": [40, 45, 50, 58],
        "simple": [45, 50, 55, 64],
        "moderate": [30, 37, 44, 53],
        "challenging": [20, 28, 36, 46],
    }
    spokes = [
        (m, g)
        for m in MODELS
        for g in RADAR_GROUPS
        if ((radar["Mô hình"] == m) & (radar["Nhóm"] == g)).any()
    ]
    n = len(spokes)
    angles = np.linspace(2 * np.pi, 0, n, endpoint=False)
    closed = np.append(angles, angles[0])

    def display(value, group):
        lo, hi = min(radii[group]), max(radii[group])
        return 45 + 45 * np.clip((value - lo) / (hi - lo), 0, 1)

    fig = plt.figure(figsize=(12, 10.5))
    ax = fig.add_subplot(111, projection="polar")
    pivot = radar.set_index(["Mô hình", "Nhóm", "Mức"])["EX (%)"]
    for level, label, color in RADAR_LEVELS:
        vals = np.array([display(pivot.get((m, g, level), np.nan), g) for m, g in spokes])
        if np.isnan(vals).all():
            continue
        loop = np.append(vals, vals[0])
        ax.plot(closed, loop, color=color, linewidth=2.6 if level == "L4" else 2, label=label)
        ax.fill(closed, loop, color=color, alpha=0.05)
        ax.scatter(angles, vals, color=color, s=18, zorder=5, edgecolors="none")
    ax.set_ylim(45, 90)
    ax.set_theta_zero_location("N")
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.plot(closed, np.full_like(closed, 90), color="k", linewidth=0.8, zorder=4)
    for a in angles:
        ax.plot([a, a], [45, 90], color="gray", linewidth=0.5, zorder=4)
    for k in range(4):  # contour k joins the k-th tick of every spoke's own scale
        ring = np.array([display(radii[g][k], g) for _, g in spokes])
        ax.plot(closed, np.append(ring, ring[0]), color="k", linewidth=0.6, zorder=4)
    ax.set_yticks([90])
    ax.set_yticklabels([])
    ax.set_xticks(angles)
    ax.set_xticklabels([])
    for angle, (_, group) in zip(angles, spokes, strict=True):
        for tick in radii[group][1:]:
            ax.text(
                angle,
                display(tick, group) + 1,
                f"{tick}",
                fontsize=10,
                ha="center",
                va="center",
                rotation=np.degrees(angle),
                rotation_mode="anchor",
            )
    short = {
        "Qwen2.5-Coder-7B": "Qwen2.5-Coder-7B",
        "Gemma 4 E4B": "Gemma 4 E4B",
        "Qwen2.5-Coder-7B SFT": "Qwen2.5-Coder-7B SFT",
    }
    for angle, (model, group) in zip(angles, spokes, strict=True):
        ax.text(
            angle,
            90 + 8 + 9 * abs(np.sin(angle)),
            f"{short[model]}\n{group}",
            fontsize=11.5,
            ha="center",
            va="center",
            clip_on=False,
        )
    legend = ax.legend(
        loc="upper center", bbox_to_anchor=(0.5, -0.1), fontsize=13, frameon=False, ncol=2
    )
    legend.get_texts()[-1].set_fontweight("bold")
    finalize_figure(fig, "radar_difficulty", figure_dir=figure_dir)


# --- report figures: model selection, feedback design, dev ablations ----------------------

# Zero-shot candidates on the tune subset: display name -> output folder.
CANDIDATES = {
    "Qwen2.5-Coder-7B": "qwen2.5-coder-7b",
    "Gemma 4 E4B": "gemma-4-e4b",
    "Qwen3.5-9B": "qwen3.5-9b",
    "Qwen3-8B": "qwen3-8b",
    "Seed-Coder-8B": "seed-coder-8b",
    "Gemma 2 9B": "gemma-2-9b",
    "Ministral 3 8B": "ministral-3-8b",
    "Granite 4.2 8B": "granite-4.2-8b",
    "Nemotron Nano 9B v2": "nemotron-nano-9b-v2",
    "EXAONE 3.5 7.8B": "exaone-3.5-7.8b",
    "Olmo 3 7B": "olmo-3-7b",
    "Phi-4-mini": "phi-4-mini",
}
CHOSEN_COLORS = {"Qwen2.5-Coder-7B": PALETTE["blue_main"], "Gemma 4 E4B": PALETTE["green"]}


def load_model_selection(outputs_dir):
    """Zero-shot EX and executable rate of every candidate on the final tune subset (551)."""
    from vitext2sql.data import subset_ids

    tune = subset_ids("vibird", "train", "tune")
    rows = []
    for name, folder in CANDIDATES.items():
        results = [
            r
            for r in read_jsonl(
                Path(outputs_dir) / "vibird-train.tune-vi" / folder / "zero_shot" / "results.jsonl"
            )
            if r["id"] in tune
        ]
        assert len(results) == len(tune), (name, len(results))
        rows.append(
            {
                "Mô hình": name,
                "EX (%)": round(100 * sum(r["correct"] for r in results) / len(tune), 2),
                "Chạy được (%)": round(
                    100 * sum(r["pred_executable"] for r in results) / len(tune), 1
                ),
            }
        )
    return pd.DataFrame(rows).sort_values("EX (%)", ascending=False, ignore_index=True)


def plot_model_selection(table, *, figure_dir, figsize=(9, 5.6), name="model_selection_tune"):
    """Horizontal EX bars; the two chosen models in colour, the rest neutral."""
    table = table.iloc[::-1]
    fig, ax = plt.subplots(figsize=figsize)
    colors = [CHOSEN_COLORS.get(m, PALETTE["neutral"]) for m in table["Mô hình"]]
    bars = ax.barh(
        table["Mô hình"], table["EX (%)"], color=colors, edgecolor="#4D4D4D", linewidth=1
    )
    ax.bar_label(bars, labels=[f"{v:.2f}" for v in table["EX (%)"]], padding=4, fontsize=12)
    ax.set_xlabel("EX trên tập kiểm định (%)")
    ax.set_xlim(0, 70)
    finalize_figure(fig, name, figure_dir=figure_dir)


def load_feedback_design(outputs_dir):
    """Tune EX of each trigger / value-hint setting (2 rounds) and EX by round, on 551 questions.

    Weaker settings are derived from the widest runs (always, 5 rows, 4 rounds) with
    vitext2sql.analyze.variant_row, the same derivation vits-analyze uses; the schema-hint
    row (L4) is its own run.
    """
    from collections import defaultdict

    from vitext2sql.analyze import variant_row
    from vitext2sql.data import select_examples

    base = Path(outputs_dir) / "vibird-train.tune-vi"
    settings, rounds = [], []
    for model, folder in [("Qwen2.5-Coder-7B", "qwen2.5-coder-7b"), ("Gemma 4 E4B", "gemma-4-e4b")]:
        grids = {}
        for hints in ("hints", "nohints"):
            run_dir = base / folder / f"exec_feedback-always-{hints}-rows5-r4"
            run = read_json(run_dir / "run_config.json")
            examples = select_examples(run)
            ids = {ex.id for ex in examples}
            preds = {
                p["id"]: p for p in read_jsonl(run_dir / "predictions.jsonl") if p["id"] in ids
            }
            correct = defaultdict(dict)
            for attempt in read_jsonl(run_dir / "attempts.jsonl"):
                correct[attempt["id"]][attempt["attempt"]] = attempt["correct"]
            grids[hints] = {
                (t, r): variant_row(examples, preds, correct, t, r, run.get("fb_content", "full"))
                for t in ("error", "empty", "always")
                for r in range(run["fb_rounds"] + 1)
            }
        l4 = read_json(base / folder / "exec_feedback-empty-hints-schema-rows0-r2" / "metrics.json")
        hinted = grids["hints"]
        for label, ex in [
            ("Lần thử\nđầu", hinted[("error", 0)]["ex"]),
            ("Khi lỗi", hinted[("error", 2)]["ex"]),
            ("Rỗng/\nNULL", grids["nohints"][("empty", 2)]["ex"]),
            ("Rỗng/NULL\n+ giá trị", hinted[("empty", 2)]["ex"]),
            ("Mọi câu\n+ giá trị", hinted[("always", 2)]["ex"]),
            ("L4\n(+ lược đồ)", l4["ex"]),
        ]:
            settings.append({"Mô hình": model, "Cấu hình": label, "EX (%)": ex})
        for r in range(5):
            rounds.append({"Mô hình": model, "Số vòng": r, "EX (%)": hinted[("empty", r)]["ex"]})
    return pd.DataFrame(settings), pd.DataFrame(rounds)


def _model_bars(ax, pivot, colors, value_format="{:.1f}", fontsize=10):
    width = 0.8 / len(pivot.index)
    x = np.arange(len(pivot.columns))
    for i, model in enumerate(pivot.index):
        values = pivot.loc[model].to_numpy(dtype=float)
        bars = ax.bar(
            x - 0.4 + width * (i + 0.5),
            values,
            width=width,
            color=colors[model],
            edgecolor="#4D4D4D",
            linewidth=1,
            label=model,
        )
        ax.bar_label(
            bars, labels=[value_format.format(v) for v in values], padding=3, fontsize=fontsize
        )
    ax.set_xticks(x, pivot.columns)


def plot_feedback_design(
    settings, rounds, *, figure_dir, figsize=(10.5, 4.6), name="feedback_design_tune"
):
    """(a) EX by trigger and hints at 2 rounds; (b) EX by maximum number of rounds."""
    fig, axes = plt.subplots(1, 2, figsize=figsize, gridspec_kw={"width_ratios": [2.2, 1]})
    order = list(dict.fromkeys(settings["Cấu hình"]))
    pivot = settings.pivot(index="Mô hình", columns="Cấu hình", values="EX (%)").reindex(
        index=["Qwen2.5-Coder-7B", "Gemma 4 E4B"], columns=order
    )
    colors = {"Qwen2.5-Coder-7B": PALETTE["blue_main"], "Gemma 4 E4B": PALETTE["green"]}
    _model_bars(axes[0], pivot, colors, fontsize=10)
    axes[0].set_ylabel("EX trên tập kiểm định (%)")
    axes[0].set_ylim(0, 75)
    axes[0].legend(loc="upper left", ncol=2, fontsize=11)
    axes[0].tick_params(axis="x", labelsize=11)
    for model, color in colors.items():
        rows = rounds[rounds["Mô hình"].eq(model)]
        axes[1].plot(
            rows["Số vòng"], rows["EX (%)"], marker="o", color=color, linewidth=2.5, label=model
        )
    axes[1].set_xlabel("Số vòng sửa tối đa")
    axes[1].set_ylabel("EX trên tập kiểm định (%)")
    axes[1].set_xticks(range(5))
    axes[1].set_ylim(0, 75)
    finalize_figure(fig, name, figure_dir=figure_dir)


def load_dev_ablations(outputs_dir):
    """Few-shot comparison and feedback-message ablation on ViBIRD dev (Điều kiện A)."""
    names = {"qwen2.5-coder-7b": "Qwen2.5-Coder-7B", "gemma-4-e4b": "Gemma 4 E4B"}

    def on_dev(rows):
        return [r for r in rows if r["dataset"] == "vibird" and r["split"] == "dev"]

    fewshot = pd.DataFrame(
        [
            {"Mô hình": names[r["model"]], "Cấu hình": label, "EX (%)": r[key]["ex"]}
            for r in on_dev(read_json(Path(outputs_dir) / "fewshot" / "report.json")["final"])
            for key, label in [
                ("ZS", "Zero-shot"),
                ("FS", "Few-shot"),
                ("FB", "L4"),
                ("FS+FB", "Few-shot + L4"),
            ]
        ]
    )
    hints = pd.DataFrame(
        [
            {"Mô hình": names[r["model"]], "Cấu hình": label, "EX (%)": r[key]["ex"]}
            for r in on_dev(read_json(Path(outputs_dir) / "hint_ablation" / "report.json"))
            for key, label in [
                ("ZS", "Zero-shot"),
                ("none", "Chỉ báo\nlỗi/rỗng"),
                ("schema", "+ lược đồ"),
                ("value", "+ giá trị"),
                ("both", "Cả hai\ngợi ý"),
            ]
        ]
    )
    return fewshot, hints


def plot_dev_ablation(table, *, figure_dir, name, figsize=(9, 4.6)):
    """Grouped EX bars for the two base models over the configurations in `table`."""
    order = list(dict.fromkeys(table["Cấu hình"]))
    pivot = table.pivot(index="Mô hình", columns="Cấu hình", values="EX (%)").reindex(
        index=["Qwen2.5-Coder-7B", "Gemma 4 E4B"], columns=order
    )
    fig, ax = plt.subplots(figsize=figsize)
    _model_bars(
        ax,
        pivot,
        {"Qwen2.5-Coder-7B": PALETTE["blue_main"], "Gemma 4 E4B": PALETTE["green"]},
        "{:.2f}",
    )
    ax.set_ylabel("EX trên tập kiểm tra (%)")
    ax.set_ylim(0, 75)
    ax.legend(loc="upper left", ncol=2, fontsize=11)
    finalize_figure(fig, name, figure_dir=figure_dir)


# --- how questions move between attempts (alluvial / Sankey) --------------------------------

FLOW_STATES = {  # state of one attempt -> colour; a right answer counts as right whatever its rows
    "Đúng": "#8BCF8B",
    "Sai · có dữ liệu": "#CFCECE",
    "Rỗng / NULL": "#E9A6A1",
    "Lỗi / quá giờ": "#B64342",
}
FLOW_COLUMNS = ["Lần đầu", "Sau lượt sửa 1", "Nộp"]


def _flow_state(attempt):
    if attempt["correct"]:
        return "Đúng"
    if attempt["status"] in ("empty", "null"):
        return "Rỗng / NULL"
    if attempt["status"] in ("error", "timeout"):
        return "Lỗi / quá giờ"
    return "Sai · có dữ liệu"


def load_attempt_flows(outputs_dir, level="L4"):
    """State of every question at the first attempt, after repair round 1 and as submitted.

    A question that was not repaired keeps its state; the submitted state is the attempt the
    method chose (it can be an earlier one when a repair repeated itself)."""
    lang_dir = Path(outputs_dir) / "vibird-dev-vi"
    flows = {}
    for model in MODELS:
        directory = _run_dir(lang_dir, model, level)
        if not (directory / "attempts.jsonl").is_file():
            continue
        attempts = {}
        for attempt in read_jsonl(directory / "attempts.jsonl"):
            attempts.setdefault(attempt["id"], {})[attempt["attempt"]] = attempt
        rows = []
        for pred in read_jsonl(directory / "predictions.jsonl"):
            tries = attempts[pred["id"]]
            first = _flow_state(tries[0])
            rows.append(
                {
                    "id": pred["id"],
                    FLOW_COLUMNS[0]: first,
                    FLOW_COLUMNS[1]: _flow_state(tries[1]) if 1 in tries else first,
                    FLOW_COLUMNS[2]: _flow_state(tries[pred["chosen_attempt"]]),
                }
            )
        flows[model] = pd.DataFrame(rows).set_index("id")
    return flows


def _band(ax, x0, x1, top0, bottom0, top1, bottom1, color, alpha):
    """Smooth band from a slice of one column to a slice of the next."""
    t = np.linspace(0, 1, 60)
    s = 3 * t**2 - 2 * t**3
    xs = x0 + (x1 - x0) * t
    ax.fill_between(
        xs,
        top0 + (top1 - top0) * s,
        bottom0 + (bottom1 - bottom0) * s,
        color=color,
        alpha=alpha,
        linewidth=0,
    )


def plot_attempt_flow(flows, *, figure_dir, filename="attempt_flow_l4"):
    """Alluvial chart: one panel per model, columns are attempts, bands are questions."""
    states = list(FLOW_STATES)
    width, gap_share = 0.07, 0.025
    fig, axes = plt.subplots(1, len(flows), figsize=(6.4 * len(flows), 7.4))
    for ax, (model, frame) in zip(np.atleast_1d(axes), flows.items(), strict=True):
        total = len(frame)
        gap = gap_share * total
        # vertical slot of every node: states stacked top to bottom with a gap between them
        nodes = []
        for column in FLOW_COLUMNS:
            counts = frame[column].value_counts().reindex(states, fill_value=0)
            top, slots = 0.0, {}
            for state in states:
                slots[state] = (top, top + counts[state])
                top += counts[state] + gap
            nodes.append(slots)
        for k in range(len(FLOW_COLUMNS) - 1):
            moves = frame.groupby([FLOW_COLUMNS[k], FLOW_COLUMNS[k + 1]]).size()
            out_used = {s: nodes[k][s][0] for s in states}
            in_used = {s: nodes[k + 1][s][0] for s in states}
            for src in states:
                for dst in states:
                    n = moves.get((src, dst), 0)
                    if n == 0:
                        continue
                    _band(
                        ax,
                        k + width / 2,
                        k + 1 - width / 2,
                        out_used[src],
                        out_used[src] + n,
                        in_used[dst],
                        in_used[dst] + n,
                        FLOW_STATES[src],
                        0.28 if src == dst else 0.75,
                    )
                    out_used[src] += n
                    in_used[dst] += n
        for k, slots in enumerate(nodes):
            for state, (top, bottom) in slots.items():
                if bottom <= top:
                    continue
                ax.add_patch(
                    plt.Rectangle(
                        (k - width / 2, top),
                        width,
                        bottom - top,
                        facecolor=FLOW_STATES[state],
                        edgecolor="#4D4D4D",
                        linewidth=1,
                        zorder=3,
                    )
                )
                if k != 1:
                    ax.text(
                        k + (-1 if k == 0 else 1) * (width / 2 + 0.04),
                        (top + bottom) / 2,
                        f"{round(bottom - top)}",
                        ha="right" if k == 0 else "left",
                        va="center",
                        fontsize=12,
                    )
        ex0 = 100 * frame[FLOW_COLUMNS[0]].eq("Đúng").mean()
        ex1 = 100 * frame[FLOW_COLUMNS[-1]].eq("Đúng").mean()
        ax.set_title(f"{model}\nEX {ex0:.2f} → {ex1:.2f}", fontsize=15, pad=12)
        ax.set_xlim(-0.45, len(FLOW_COLUMNS) - 0.55)
        ax.set_ylim(total + 4 * gap, -0.5 * gap)
        ax.set_xticks(range(len(FLOW_COLUMNS)), FLOW_COLUMNS, fontsize=13)
        ax.set_yticks([])
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    handles = [
        plt.Rectangle((0, 0), 1, 1, facecolor=c, edgecolor="#4D4D4D") for c in FLOW_STATES.values()
    ]
    fig.legend(
        handles,
        list(FLOW_STATES),
        loc="lower center",
        ncol=len(FLOW_STATES),
        fontsize=13,
        frameon=False,
        bbox_to_anchor=(0.5, -0.02),
    )
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    finalize_figure(fig, filename, figure_dir=figure_dir)


# --- change in result (figures4papers figure_Brainteaser/plot_rewriting.py) ------------------

CHANGE_HATCHES = {"Sửa đúng": "//", "Làm sai": "\\\\"}


def plot_change_in_result(table, *, figure_dir):
    """Questions turned right and turned wrong at each level, colour = model, hatch = direction.

    Counts are against the first attempt of the same run, so every level starts from one
    zero-shot pass; the questions whose result did not change are left out."""
    levels = [lv for lv in LEVELS if lv != "L0"]
    models = [m for m in MODELS if (table["Mô hình"] == m).any()]
    by = table.set_index(["Mô hình", "Mức"])
    peak = table.loc[table["Mức"].ne("L0"), ["Sửa đúng", "Làm sai"]].to_numpy().max()
    fig, axes = plt.subplots(1, len(levels), figsize=(5.2 * len(levels), 5.6), sharey=True)
    width = 0.38
    for ax, level in zip(axes, levels, strict=True):
        for i, model in enumerate(models):
            if (model, level) not in by.index:
                continue
            row = by.loc[(model, level)]
            for j, (kind, hatch) in enumerate(CHANGE_HATCHES.items()):
                value = row[kind]
                bar = ax.bar(
                    i + (j - 0.5) * width * 1.08,
                    value,
                    width=width,
                    color=MODEL_COLORS[model],
                    edgecolor="black",
                    linewidth=1.5,
                    hatch=hatch,
                )
                ax.bar_label(bar, labels=[f"{int(value)}"], padding=3, fontsize=11)
            net = int(row["Sửa đúng"] - row["Làm sai"])
            ax.text(
                i,
                -0.04 * peak,
                f"{net:+d}",
                ha="center",
                va="top",
                fontsize=13,
                fontweight="bold",
                color="#1a7f1a" if net > 0 else PALETTE["red"] if net < 0 else "#4D4D4D",
            )
        ax.set_title(LEVEL_NAMES[level], fontsize=15, pad=10)
        ax.set_xticks([])
        ax.set_ylim(0, peak * 1.15)
    axes[0].set_ylabel("Số câu thay đổi kết quả")
    model_handles = [
        plt.Rectangle((0, 0), 1, 1, facecolor=MODEL_COLORS[m], edgecolor="black") for m in models
    ]
    hatch_handles = [
        plt.Rectangle((0, 0), 1, 1, facecolor="white", edgecolor="black", hatch=h)
        for h in CHANGE_HATCHES.values()
    ]
    fig.legend(
        model_handles + hatch_handles,
        models + ["Sai → đúng (sửa đúng)", "Đúng → sai (làm sai)"],
        loc="lower center",
        ncol=5,
        fontsize=12,
        frameon=False,
        bbox_to_anchor=(0.5, -0.03),
    )
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    finalize_figure(fig, "change_in_result", figure_dir=figure_dir)


# --- ablation bars (figures4papers figure_ImmunoStruct/plot_bars.py) --------------------------

ABLATION_METRICS = [  # (column, axis label, value format)
    ("EX (%)", "EX (%) ↑", "{:.2f}"),
    ("Token / câu", "Token / câu ↓", "{:,.0f}"),
    ("Giây mô hình / câu", "Giây mô hình / câu ↓", "{:.1f}"),
]


def plot_ablation_bars(table, model="Qwen2.5-Coder-7B SFT", *, figure_dir):
    """Horizontal bars for one model: rows are feedback levels, the fullest one on top and
    darkest; panels are EX (with 95% interval), tokens and model seconds per question."""
    rows = table[table["Mô hình"].eq(model)].set_index("Mức").reindex(LEVELS).dropna(how="all")
    rows = rows.iloc[::-1]  # L4 on top
    shades = plt.get_cmap("Blues")(np.linspace(0.85, 0.3, len(rows)))
    y = np.arange(len(rows))[::-1]
    fig, axes = plt.subplots(1, len(ABLATION_METRICS), figsize=(18, 0.9 * len(rows) + 2.2))
    for ax, (column, label, fmt) in zip(axes, ABLATION_METRICS, strict=True):
        values = rows[column].to_numpy(dtype=float)
        error = None
        if column == "EX (%)":
            error = [values - rows["CI thấp"].to_numpy(), rows["CI cao"].to_numpy() - values]
            low = 5 * math.floor((rows["CI thấp"].min() - 2) / 5)
            ax.set_xlim(low, 5 * math.ceil((rows["CI cao"].max() + 3) / 5))
        else:
            ax.set_xlim(0, values.max() * 1.28)
        ax.barh(
            y,
            values,
            color=shades,
            height=0.75,
            xerr=error,
            capsize=5,
            error_kw={"elinewidth": 1.2, "capthick": 1.2, "ecolor": "black"},
        )
        ends = values if error is None else values + error[1]
        span = np.diff(ax.get_xlim())[0]
        for yy, end, value in zip(y, ends, values, strict=True):
            text = fmt.format(value).replace(",", ".")
            ax.text(end + 0.012 * span, yy, text, va="center", fontsize=12)
        ax.set_xlabel(label, fontsize=17)
        names = [LEVEL_NAMES[lv] for lv in rows.index]
        ax.set_yticks(y, names if ax is axes[0] else [])
        ax.tick_params(axis="y", length=0)
    axes[0].get_yticklabels()[0].set_fontweight("bold")
    axes[1].set_title(model, fontsize=16, pad=12)
    finalize_figure(fig, "ablation_bars_sft", figure_dir=figure_dir)


# --- which configurations solve which questions (UpSet plot) -------------------------------


def load_correct_sets(outputs_dir, level="L4"):
    """True/False per (question, model) for the submitted SQL at one feedback level."""
    lang_dir = Path(outputs_dir) / "vibird-dev-vi"
    columns = {}
    for model in MODELS:
        path = _run_dir(lang_dir, model, level) / "results.jsonl"
        if path.is_file():
            columns[model] = pd.DataFrame(read_jsonl(path)).set_index("id")["correct"]
    return pd.DataFrame(columns).fillna(False).astype(bool)


def upset_table(sets):
    """Size of every exact combination of models that answer a question right."""
    combos = sets.apply(lambda row: tuple(row.to_numpy()), axis=1).value_counts()
    rows = [
        {**dict(zip(sets.columns, key, strict=True)), "Số câu": int(n)} for key, n in combos.items()
    ]
    table = pd.DataFrame(rows).sort_values("Số câu", ascending=False).reset_index(drop=True)
    table["Số mô hình đúng"] = table[list(sets.columns)].sum(axis=1)
    return table


def plot_upset(sets, *, figure_dir, level="L4"):
    """UpSet plot: bars are exact combinations of models that solve a question, the dot
    matrix below says which models are in the combination, side bars are each model's total."""
    table = upset_table(sets)
    models = list(sets.columns)
    fig = plt.figure(figsize=(15, 7.6))
    grid = fig.add_gridspec(
        2, 2, width_ratios=[1, 3.2], height_ratios=[3, 1.25], hspace=0.05, wspace=0.62
    )
    ax_bars = fig.add_subplot(grid[0, 1])
    ax_dots = fig.add_subplot(grid[1, 1], sharex=ax_bars)
    ax_size = fig.add_subplot(grid[1, 0], sharey=ax_dots)
    x = np.arange(len(table))
    colors = []
    for _, row in table.iterrows():
        members = [m for m in models if row[m]]
        if not members:
            colors.append(PALETTE["neutral"])
        elif len(members) == 1:
            colors.append(MODEL_COLORS[members[0]])
        else:
            colors.append("#4D4D4D")
    bars = ax_bars.bar(x, table["Số câu"], color=colors, width=0.65)
    ax_bars.bar_label(bars, padding=3, fontsize=12)
    ax_bars.set_ylabel("Số câu hỏi")
    ax_bars.set_ylim(0, table["Số câu"].max() * 1.15)
    ax_bars.tick_params(axis="x", bottom=False, labelbottom=False)
    union = sets.any(axis=1)
    ax_bars.text(
        0.98,
        0.95,
        f"Ít nhất một mô hình đúng: {union.sum()} câu ({100 * union.mean():.2f}%)\n"
        f"Không mô hình nào đúng: {(~union).sum()} câu",
        transform=ax_bars.transAxes,
        ha="right",
        va="top",
        fontsize=13,
    )
    y = np.arange(len(models))[::-1]
    for xi, (_, row) in zip(x, table.iterrows(), strict=True):
        member = np.array([row[m] for m in models])
        ax_dots.scatter(np.full(len(models), xi), y, s=130, color="#E6E6E6", zorder=2)
        ax_dots.scatter(np.full(member.sum(), xi), y[member], s=130, color="#1A1A1A", zorder=3)
        if member.sum() > 1:
            ax_dots.plot([xi, xi], [y[member].min(), y[member].max()], color="#1A1A1A", lw=2.5)
    ax_dots.set_ylim(-0.6, len(models) - 0.4)
    ax_dots.set_yticks(y, models, fontsize=13)
    ax_dots.tick_params(length=0, labelbottom=False, labelleft=True)
    for spine in ax_dots.spines.values():
        spine.set_visible(False)
    totals = sets.sum()
    ax_size.barh(y, totals[models], color=[MODEL_COLORS[m] for m in models], height=0.6)
    for yy, m in zip(y, models, strict=True):
        ax_size.text(totals[m], yy, f"{totals[m]} ", ha="right", va="center", fontsize=12)
    ax_size.set_xlim(totals.max() * 1.4, 0)
    ax_size.set_xlabel(f"Câu đúng ở {level}")
    ax_size.spines["left"].set_visible(False)
    ax_size.spines["right"].set_visible(True)
    ax_size.tick_params(axis="y", length=0, labelleft=False, labelright=False)
    finalize_figure(fig, f"upset_{level.lower()}", figure_dir=figure_dir)


# --- Input D (every column description in the prompt): the report's final table ----------------

D_CONFIGS = [  # (column of the final table, folder tag; None = first attempt of the PHTT run)
    ("Zero-shot", None),
    ("+ Báo lỗi/rỗng", "empty-nohints-rows0-r2"),
    ("+ Gợi ý giá trị", "empty-hints-rows0-r2"),
    ("+ Gợi ý lược đồ", "empty-hints-schema-rows0-r2"),
    ("+ Kết quả đáng ngờ", "empty-hints-schema-sus-zero+vi-rows0-r2"),
    ("PHTT", "empty-hints-schema-diag-sus-zero+vi-rows0-r2"),
    ("Tự xem lại", "always-review-r2"),
]
D_MODELS = {  # display name: (output folder, tag suffix); all served by vLLM on Modal
    "Qwen2.5-Coder-7B": ("qwen2.5-coder-7b", ""),
    "Gemma 4 E4B": ("gemma-4-e4b", ""),
}
# SFT + PHTT (final PHTT flags) on the LoRA adapters picked on tune: checkpoint 511 alpha 32 for
# Qwen, checkpoint 1022 alpha 16 for Gemma. Their first attempt is the SFT zero-shot answer.
D_SFT = {  # model: (display name, run tag)
    "Qwen2.5-Coder-7B": ("Qwen-SFT", "sft-cp511-a32"),
    "Gemma 4 E4B": ("Gemma-SFT", "sft-cp1022-a16"),
}
D_FULL = "empty-hints-schema-diag-sus-zero+vi-rows0-r2"  # PHTT, the final configuration
# PHTT without suspect checks and diagnosis ("+ Gợi ý lược đồ"): the only feedback configuration
# also run with English questions and with few-shot prompts.
D_BASE = "empty-hints-schema-rows0-r2"


def d_run_dir(outputs_dir, model, tag, lang="vi", method="exec_feedback"):
    folder, suffix = D_MODELS[model]
    name = f"{method}-{tag}{suffix}-with-descriptions"
    return Path(outputs_dir) / f"vibird-dev-{lang}" / folder / name


def load_final_table(outputs_dir):
    """One row per (model, configuration) of the final table, with in-run fixed/broken."""
    rows = []
    for model in D_MODELS:
        full = d_run_dir(outputs_dir, model, D_FULL) / "analysis.json"
        if not full.is_file():
            continue
        zero = read_json(full)["grid"][0]  # rounds 0 of the full run = its first attempt
        for config, tag in D_CONFIGS:
            if tag is None:
                cell = zero | {"fixed": 0, "broken": 0, "p_value": 1.0, "calls_per_example": 1.0}
            else:
                path = d_run_dir(outputs_dir, model, tag) / "analysis.json"
                if not path.is_file():
                    continue
                cell = read_json(path)["grid"][-1]  # the last row is the run itself
            rows.append(
                {
                    "Mô hình": model,
                    "Cấu hình": config,
                    "EX (%)": cell["ex"],
                    "CI thấp": cell["ex_ci95"][0],
                    "CI cao": cell["ex_ci95"][1],
                    "Lần thử đầu (%)": cell["ex_initial"],
                    "Sửa đúng": cell["fixed"],
                    "Làm sai": cell["broken"],
                    "p": cell["p_value"],
                    "Lần gọi / câu": cell["calls_per_example"],
                    "Token / câu": cell["prompt_tokens_per_example"]
                    + cell["completion_tokens_per_example"],
                }
            )
    return pd.DataFrame(rows)


METHODS = ("Zero-shot", "PHTT", "SFT", "SFT + PHTT")
# (row, reference): what each comparison isolates.
METHOD_PAIRS = (
    ("PHTT", "Zero-shot"),  # feedback on the base model
    ("SFT", "Zero-shot"),  # fine-tuning alone
    ("SFT + PHTT", "SFT"),  # feedback on top of fine-tuning
    ("SFT + PHTT", "PHTT"),  # fine-tuning on top of feedback
)


def _method_answers(outputs_dir, model):
    """Per-question correctness of the four methods: two runs, first attempt and final answer."""
    answers = {}
    for (first, final), tag in (
        (("Zero-shot", "PHTT"), D_FULL),
        (("SFT", "SFT + PHTT"), D_SFT[model][1]),
    ):
        run = d_run_dir(outputs_dir, model, tag)
        if not (run / "attempts.jsonl").is_file():
            return None
        answers[first] = {
            a["id"]: a["correct"] for a in read_jsonl(run / "attempts.jsonl") if a["attempt"] == 0
        }
        answers[final] = {r["id"]: r["correct"] for r in read_jsonl(run / "results.jsonl")}
        calls = read_json(run / "analysis.json")["grid"][-1]["calls_per_example"]
        answers[f"{final} calls"] = calls
    return answers


def load_method_table(outputs_dir):
    """EX of zero-shot, PHTT, SFT and SFT + PHTT per model, with paired McNemar tests.

    Zero-shot and SFT are the first attempts of the PHTT and SFT + PHTT runs, so each
    method's answer and its feedback-repaired answer come from one run. Returns the EX
    table and the comparison table (fixed / broken questions, exact McNemar p).
    """
    ex_rows, pair_rows = [], []
    for model in D_MODELS:
        answers = _method_answers(outputs_dir, model)
        if answers is None:
            continue
        for method in METHODS:
            ok = answers[method]
            k, n = sum(ok.values()), len(ok)
            low, high = wilson(k, n)
            calls = answers.get(f"{method} calls", 1.0)
            ex_rows.append(
                {
                    "Mô hình": model,
                    "Cấu hình": method,
                    "EX (%)": round(100 * k / n, 2),
                    "CI thấp": low,
                    "CI cao": high,
                    "Lần gọi / câu": calls,
                }
            )
        for row, ref in METHOD_PAIRS:
            new, old = answers[row], answers[ref]
            fixed = sum(new[q] and not old[q] for q in old)
            broken = sum(old[q] and not new[q] for q in old)
            pair_rows.append(
                {
                    "Mô hình": model,
                    "So sánh": f"{row} so với {ref}",
                    "Chênh EX (điểm)": round(100 * (fixed - broken) / len(old), 2),
                    "Sửa đúng": fixed,
                    "Làm sai": broken,
                    "p": mcnemar(fixed, broken),
                }
            )
    return pd.DataFrame(ex_rows), pd.DataFrame(pair_rows)


def plot_final_table(table, *, figure_dir, figsize=(13, 5.2), name="final_table_d"):
    """EX of every model under every configuration of the final table, with 95% intervals."""
    configs = [c for c, _ in D_CONFIGS]
    models = [m for m in D_MODELS if m in set(table["Mô hình"])]
    fig, ax = plt.subplots(figsize=figsize)
    width = 0.8 / len(models)
    x = np.arange(len(configs))
    for i, model in enumerate(models):
        rows = table[table["Mô hình"].eq(model)].set_index("Cấu hình").reindex(configs)
        values = rows["EX (%)"].to_numpy(dtype=float)
        position = x - 0.4 + width * (i + 0.5)
        bars = ax.bar(
            position,
            np.nan_to_num(values),
            width=width,
            color=MODEL_COLORS[model],
            edgecolor="#4D4D4D",
            linewidth=1,
            label=model,
        )
        ax.bar_label(
            bars,
            labels=["" if np.isnan(v) else f"{v:.1f}" for v in values],
            label_type="center",
            fontsize=9,
            color="white",
        )
        ok = ~np.isnan(values)
        ax.errorbar(
            position[ok],
            values[ok],
            yerr=[(rows["EX (%)"] - rows["CI thấp"])[ok], (rows["CI cao"] - rows["EX (%)"])[ok]],
            fmt="none",
            ecolor="#1A1A1A",
            capsize=4,
            linewidth=1,
        )
        for config, pos, top in zip(configs, position, rows["CI cao"], strict=True):
            row = rows.loc[config]
            if config == "Zero-shot" or np.isnan(top):
                continue
            ax.text(
                pos,
                top + 1.2,
                f"+{int(row['Sửa đúng'])}/−{int(row['Làm sai'])}",
                ha="center",
                va="bottom",
                fontsize=9,
                color="#333333",
            )
    ax.set_xticks(x, configs)
    ax.tick_params(axis="x", labelsize=11)
    ax.set_ylabel("EX trên tập kiểm tra (%)")
    ax.set_ylim(0, 75)
    ax.legend(loc="upper left", ncol=3, fontsize=11)
    finalize_figure(fig, name, figure_dir=figure_dir)


SUSPECT_NAME = "Kết quả đáng ngờ"


def repair_table_d(outputs_dir):
    """Like repair_table, for the PHTT run of each model, with suspect results as their own group.

    Read from the per-question logs: analysis.json groups first attempts by execution status
    only, and a suspect result has status ok.
    """
    rows = []
    for model in D_MODELS:
        run = d_run_dir(outputs_dir, model, D_FULL)
        if not (run / "attempts.jsonl").is_file():
            continue
        first = {}
        for line in (run / "attempts.jsonl").read_text(encoding="utf-8").splitlines():
            attempt = json.loads(line)
            if attempt["attempt"] == 0:
                first[attempt["id"]] = attempt["correct"]
        results = (run / "results.jsonl").read_text(encoding="utf-8").splitlines()
        final = {r["id"]: r["correct"] for r in map(json.loads, results)}
        groups = {}
        for line in (run / "predictions.jsonl").read_text(encoding="utf-8").splitlines():
            pred = json.loads(line)
            step = pred["trace"][0]
            name = SUSPECT_NAME if step.get("suspect") else STATUS_NAMES[step["status"]]
            g = groups.setdefault(name, {"Sai lúc đầu": 0, "Sửa đúng": 0, "Đúng → sai": 0})
            before, after = first[pred["id"]], final[pred["id"]]
            g["Sai lúc đầu"] += not before
            g["Sửa đúng"] += after and not before
            g["Đúng → sai"] += before and not after
        rows += [{"Mô hình": model, "Trạng thái lần đầu": k, **v} for k, v in groups.items()]
    table = pd.DataFrame(rows)
    table["Tỷ lệ sửa được (%)"] = (
        100 * table["Sửa đúng"] / table["Sai lúc đầu"].where(table["Sai lúc đầu"] > 0)
    )
    return table


def load_d_details(outputs_dir):
    """Analysis of the full-feedback run of each model, for the difficulty and repair charts."""
    details = {}
    for model in D_MODELS:
        path = d_run_dir(outputs_dir, model, D_FULL) / "analysis.json"
        if path.is_file():
            details[model] = read_json(path)
    return details


def load_language_gap_d(outputs_dir):
    """Zero-shot and basic PHTT with Vietnamese and original English questions (input D)."""
    rows = []
    for model in ("Qwen2.5-Coder-7B", "Gemma 4 E4B"):
        grids = {}
        for lang in ("vi", "en"):
            path = d_run_dir(outputs_dir, model, D_BASE, lang=lang) / "analysis.json"
            if path.is_file():
                grids[lang] = read_json(path)["grid"]
        if len(grids) < 2:
            continue
        for level, index in (("Zero-shot", 0), ("PHTT cơ bản", -1)):
            rows.append(
                {
                    "Mô hình": model,
                    "Mức": level,
                    "Tiếng Việt": grids["vi"][index]["ex"],
                    "Tiếng Anh": grids["en"][index]["ex"],
                }
            )
    table = pd.DataFrame(rows)
    if not table.empty:
        table["Chênh lệch (Anh − Việt)"] = table["Tiếng Anh"] - table["Tiếng Việt"]
    return table


def load_fewshot_d(outputs_dir):
    """Few-shot (3 random examples) against zero-shot and basic PHTT, input D."""
    rows = []
    for model in ("Qwen2.5-Coder-7B", "Gemma 4 E4B"):
        full = d_run_dir(outputs_dir, model, D_BASE) / "analysis.json"
        few = d_run_dir(outputs_dir, model, "random-k3", method="few_shot") / "metrics.json"
        both = d_run_dir(outputs_dir, model, f"{D_BASE}-fs-random-k3") / "metrics.json"
        if not (full.is_file() and few.is_file()):
            continue
        grid = read_json(full)["grid"]
        # Zero-shot = first attempt of the PHTT run, as in the final table.
        zero = read_json(d_run_dir(outputs_dir, model, D_FULL) / "analysis.json")["grid"][0]
        configs = [
            ("Zero-shot", zero["ex"]),
            ("Few-shot", read_json(few)["ex"]),
            ("PHTT\ncơ bản", grid[-1]["ex"]),
        ]
        if both.is_file():  # few-shot + PHTT was run for Qwen only
            configs.append(("Few-shot +\nPHTT cơ bản", read_json(both)["ex"]))
        for config, ex in configs:
            rows.append({"Mô hình": model, "Cấu hình": config, "EX (%)": ex})
    return pd.DataFrame(rows)


def plot_cost_d(table, *, figure_dir, figsize=(10, 5.2), name="cost_d"):
    """EX against tokens per question: zero-shot, full feedback and the self-review control."""
    shown = {"Zero-shot": ("o", 110), "PHTT": ("*", 320), "Tự xem lại": ("X", 130)}
    fig, ax = plt.subplots(figsize=figsize)
    for model in [m for m in D_MODELS if m in set(table["Mô hình"])]:
        rows = table[table["Mô hình"].eq(model)].set_index("Cấu hình")
        start = rows.loc["Zero-shot"]
        for target in ("PHTT", "Tự xem lại"):
            end = rows.loc[target]
            ax.annotate(
                "",
                xy=(end["Token / câu"], end["EX (%)"]),
                xytext=(start["Token / câu"], start["EX (%)"]),
                arrowprops={
                    "arrowstyle": "->",
                    "color": MODEL_COLORS[model],
                    "lw": 1.6,
                    "shrinkA": 9,
                    "shrinkB": 11,
                },
            )
        for config, (marker, size) in shown.items():
            row = rows.loc[config]
            ax.scatter(
                row["Token / câu"],
                row["EX (%)"],
                marker=marker,
                s=size,
                color=MODEL_COLORS[model],
                edgecolor="#333333",
                linewidth=0.8,
                zorder=3,
            )
            below = model == "Qwen2.5-Coder-7B"  # the lower series: labels under its points
            ax.annotate(
                f"{row['EX (%)']:.1f}",
                (row["Token / câu"], row["EX (%)"]),
                textcoords="offset points",
                xytext=(0, -13 if below else 11),
                ha="center",
                va="top" if below else "bottom",
                fontsize=10,
            )
    model_handles = [
        plt.Line2D(
            [],
            [],
            marker="s",
            linestyle="",
            color=MODEL_COLORS[m],
            markersize=10,
            markeredgecolor="#333333",
            label=m,
        )
        for m in D_MODELS
        if m in set(table["Mô hình"])
    ]
    config_handles = [
        plt.Line2D(
            [],
            [],
            marker=marker,
            linestyle="",
            color="#BDBDBD",
            markeredgecolor="#333333",
            markersize=13 if config == "PHTT" else 9,
            label=config,
        )
        for config, (marker, _) in shown.items()
    ]
    ax.legend(handles=model_handles + config_handles, loc="lower right", fontsize=10, ncol=2)
    ax.set_xlabel("Token mô hình xử lý (token / câu)")
    ax.set_ylabel("EX trên tập kiểm tra (%)")
    ax.set_xlim(0, 5600)
    ax.set_ylim(0, 70)
    finalize_figure(fig, name, figure_dir=figure_dir)


def _hbar_panel(ax, labels, values, colors, texts, errors=None, xmax=75):
    """Horizontal bars, first label on top, with a value label at the end of each bar."""
    y = np.arange(len(labels))[::-1]
    ax.barh(y, values, height=0.68, color=colors, edgecolor="#4D4D4D", linewidth=1)
    if errors is not None:
        ax.errorbar(values, y, xerr=errors, fmt="none", ecolor="#1A1A1A", capsize=3, linewidth=1)
    right = values if errors is None else values + errors[1]
    for yi, xi, text in zip(y, right, texts, strict=True):
        ax.text(xi + 1, yi, text, va="center", fontsize=11)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, xmax)


def plot_final_table_h(table, *, figure_dir, figsize=(14, 4.8), name="final_table_d_h"):
    """Final table as horizontal bars, one panel per model; full feedback highlighted."""
    configs = [c for c, _ in D_CONFIGS]
    models = [m for m in D_MODELS if m in set(table["Mô hình"])]
    fig, axes = plt.subplots(1, len(models), figsize=figsize, sharey=True)
    for ax, model in zip(np.atleast_1d(axes), models, strict=True):
        rows = table[table["Mô hình"].eq(model)].set_index("Cấu hình").reindex(configs)
        values = rows["EX (%)"].to_numpy(dtype=float)
        errors = np.vstack([values - rows["CI thấp"], rows["CI cao"] - values])
        colors = [PALETTE["blue_main"] if c == "PHTT" else PALETTE["neutral"] for c in configs]
        texts = [
            f"{v:.2f}" if c == "Zero-shot" else f"{v:.2f}  (+{int(f)}/−{int(b)})"
            for c, v, f, b in zip(configs, values, rows["Sửa đúng"], rows["Làm sai"], strict=True)
        ]
        _hbar_panel(ax, configs, values, colors, texts, errors=errors, xmax=80)
        ax.set_title(model, fontsize=13)
        ax.set_xlabel("EX trên tập kiểm tra (%)")
    finalize_figure(fig, name, figure_dir=figure_dir)


def plot_difficulty_h(table, *, figure_dir, figsize=(14, 4.2), name="difficulty_d_h"):
    """Zero-shot and full feedback per difficulty group as grouped horizontal bars."""
    models = list(dict.fromkeys(table["Mô hình"]))
    fig, axes = plt.subplots(1, len(models), figsize=figsize, sharey=True)
    for ax, model in zip(np.atleast_1d(axes), models, strict=True):
        rows = table[table["Mô hình"].eq(model)].reset_index(drop=True)
        y = np.arange(len(rows))[::-1]
        for offset, column, color, label in [
            (0.19, "EX L0 (%)", PALETTE["neutral"], "Zero-shot"),
            (-0.19, "EX L4 (%)", PALETTE["blue_main"], "PHTT"),
        ]:
            values = rows[column].to_numpy(dtype=float)
            ax.barh(
                y + offset,
                values,
                height=0.36,
                color=color,
                edgecolor="#4D4D4D",
                linewidth=1,
                label=label,
            )
            for yi, v in zip(y + offset, values, strict=True):
                ax.text(v + 1, yi, f"{v:.2f}", va="center", fontsize=11)
        ax.set_yticks(
            y, [f"{d}\n(n={n})" for d, n in zip(rows["Độ khó"], rows["Số câu"], strict=True)]
        )
        ax.set_xlim(0, 75)
        ax.set_title(model, fontsize=13)
        ax.set_xlabel("EX trên tập kiểm tra (%)")
    np.atleast_1d(axes)[0].legend(loc="lower right", fontsize=11)
    finalize_figure(fig, name, figure_dir=figure_dir)


# Error budget: every test question falls in exactly one part, from the left.
BUDGET_PARTS = (
    ("Đúng ngay lần đầu", PALETTE["blue_main"], "white"),
    ("PHTT sửa đúng", PALETTE["green"], "black"),
    ("PHTT kích hoạt, sửa trượt", "#E9A6A1", "black"),
    ("Lỗi im lặng", PALETTE["red"], "white"),
)


def budget_parts(run):
    """The BUDGET_PARTS name of every question of one PHTT run (None if not analyzed)."""
    run = Path(run)
    if not (run / "attempts.jsonl").is_file():
        return None
    attempts = read_jsonl(run / "attempts.jsonl")
    first = {a["id"]: a["correct"] for a in attempts if a["attempt"] == 0}
    final = {r["id"]: r["correct"] for r in read_jsonl(run / "results.jsonl")}
    parts = {}
    for pred in read_jsonl(run / "predictions.jsonl"):
        qid = pred["id"]
        if first[qid]:
            if not final[qid]:
                raise ValueError(f"{run}: PHTT broke {qid}; the budget assumes it never does")
            parts[qid] = "Đúng ngay lần đầu"
        elif not pred["trace"][0].get("feedback"):
            parts[qid] = "Lỗi im lặng"
        elif final[qid]:
            parts[qid] = "PHTT sửa đúng"
        else:
            parts[qid] = "PHTT kích hoạt, sửa trượt"
    return parts


def load_budget_transitions(outputs_dir):
    """Questions per (base part, SFT part): where SFT moves each question of the error budget.

    One table per model, rows = part under the base model, columns = part after SFT.
    """
    names = [name for name, _, _ in BUDGET_PARTS]
    tables = {}
    for model in D_MODELS:
        base = budget_parts(d_run_dir(outputs_dir, model, D_FULL))
        sft = budget_parts(d_run_dir(outputs_dir, model, D_SFT[model][1]))
        if base is None or sft is None:
            continue
        table = pd.crosstab(
            pd.Series([base[q] for q in base], name="Mô hình gốc"),
            pd.Series([sft[q] for q in base], name=D_SFT[model][0]),
        )
        tables[model] = table.reindex(index=names, columns=names, fill_value=0)
    return tables


def load_error_budget(outputs_dir, runs=None):
    """Split each model's test questions by what execution feedback could do for them.

    Read from the final PHTT run: its first attempt is the zero-shot answer, and the
    feedback fired on a question when that answer failed, came back empty or NULL, or
    looked suspicious. A wrong first answer that fired nothing is a silent error. Only the
    first two parts are correct after PHTT; the first three are the most it could reach.
    ``runs`` maps a display name to a run directory (default: each model of D_MODELS from its
    final PHTT run, followed by its SFT + PHTT run from D_SFT).
    """
    if runs is None:
        runs = {}
        for model in D_MODELS:
            runs[model] = d_run_dir(outputs_dir, model, D_FULL)
            name, tag = D_SFT[model]
            runs[name] = d_run_dir(outputs_dir, model, tag)
    rows = []
    for model, run in runs.items():
        parts = budget_parts(run)
        if parts is None:
            continue
        counts = dict.fromkeys((name for name, _, _ in BUDGET_PARTS), 0)
        for part in parts.values():
            counts[part] += 1
        n = sum(counts.values())
        row = {"Mô hình": model, "Số câu": n}
        for name, count in counts.items():
            row[name] = count
            row[f"{name} (%)"] = round(100 * count / n, 2)
        row["Trần PHTT (%)"] = round(100 * (n - counts["Lỗi im lặng"]) / n, 2)
        rows.append(row)
    return pd.DataFrame(rows)


def plot_error_budget(table, *, figure_dir, name="error_budget_d", figsize=None):
    """One horizontal bar per model, split into the BUDGET_PARTS."""
    fig, ax = plt.subplots(figsize=figsize or (11, 1.4 + 0.8 * len(table)))
    models = list(table["Mô hình"])
    y = np.arange(len(models))[::-1]
    left = np.zeros(len(models))
    for part, color, text in BUDGET_PARTS:
        widths = table[f"{part} (%)"].to_numpy(dtype=float)
        bars = ax.barh(y, widths, left=left, height=0.6, color=color, edgecolor="white",
                       linewidth=1.5, label=part)  # fmt: skip
        ax.bar_label(
            bars,
            labels=[f"{w:.1f}" if w >= 4 else "" for w in widths],
            label_type="center",
            fontsize=12,
            color=text,
        )
        left += widths
    ax.set_yticks(y, models)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Câu hỏi (%)")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=4, fontsize=12)
    finalize_figure(fig, name, figure_dir=figure_dir)


# ---------------------------------------------------------------------------
# Chapter 5 (input D, test set): one figure per question, every configuration in it.
# ---------------------------------------------------------------------------
CH5_MODEL_COLORS = {"Qwen2.5-Coder-7B": PALETTE["blue_main"], "Gemma 4 E4B": PALETTE["green"]}
CH5_METHODS = ("Zero-shot", "PHTT", "SFT", "SFT + PHTT")
CH5_TABLE_ROWS = ("Zero-shot", "Few-shot", "Tự xem lại", "PHTT", "SFT", "SFT + PHTT")
# figures4papers ablation shading: the base model is gray, each method alone a light tint of
# the model colour (SFT also hatched), the combination the full colour. (source, alpha, hatch)
CH5_SHADES = {
    "Zero-shot": ("neutral", 1.0, ""),
    "PHTT": ("model", 0.5, ""),
    "SFT": ("model", 0.5, "///"),
    "SFT + PHTT": ("model", 1.0, ""),
}
CH5_EDGE = "#4D4D4D"
CH5_BROKEN = "#E9A6A1"
CH5_TRANSITIONS = (
    ("Zero-shot", "PHTT"),
    ("Zero-shot", "SFT"),
    ("SFT", "SFT + PHTT"),
    ("PHTT", "SFT + PHTT"),
    ("Zero-shot", "SFT + PHTT"),
)
CH5_DIFFICULTY = (("simple", "Dễ"), ("moderate", "Trung bình"), ("challenging", "Khó"))


def _ch5_face(model, method):
    source, alpha, hatch = CH5_SHADES[method]
    color = PALETTE["neutral"] if source == "neutral" else CH5_MODEL_COLORS[model]
    return mcolors.to_rgba(color, alpha), hatch


def _ch5_legend_handles(methods, models):
    """One legend entry per method; each patch shows the method's shade for every model."""
    handles = []
    for method in methods:
        parts = []
        for model in models:
            face, hatch = _ch5_face(model, method)
            parts.append(
                mpatches.Patch(facecolor=face, edgecolor=CH5_EDGE, hatch=hatch, linewidth=1)
            )
        handles.append(tuple(parts))
    return handles


def _tokens(cell):
    return cell["prompt_tokens_per_example"] + cell["completion_tokens_per_example"]


def _feedback_run(run):
    """First attempt, chosen answer, analysis grid and analysis of one feedback run."""
    first = {a["id"]: a for a in read_jsonl(run / "attempts.jsonl") if a["attempt"] == 0}
    final = {r["id"]: r for r in read_jsonl(run / "results.jsonl")}
    analysis = read_json(run / "analysis.json")
    return first, final, analysis["grid"], analysis


def load_ch5_runs(outputs_dir):
    """Per-question rows, calls and tokens of every configuration compared on the test set.

    Zero-shot and SFT are the first attempts of the PHTT and SFT + PHTT runs (one run each);
    few-shot (3 random examples) and self-review are their own runs.
    """
    runs = {}
    for model in D_MODELS:
        base = d_run_dir(outputs_dir, model, D_FULL)
        sft = d_run_dir(outputs_dir, model, D_SFT[model][1])
        review = d_run_dir(outputs_dir, model, "always-review-r2")
        few = d_run_dir(outputs_dir, model, "random-k3", method="few_shot")
        if not all((r / "results.jsonl").is_file() for r in (base, sft, review, few)):
            continue
        b_first, b_final, b_grid, b_analysis = _feedback_run(base)
        s_first, s_final, s_grid, s_analysis = _feedback_run(sft)
        r_grid = read_json(review / "analysis.json")["grid"]
        predictions = read_jsonl(few / "predictions.jsonl")
        few_tokens = sum(
            c["prompt_tokens"] + c["completion_tokens"] for p in predictions for c in p["calls"]
        ) / len(predictions)
        runs[model] = {
            "Zero-shot": (b_first, 1.0, _tokens(b_grid[0])),
            "Few-shot": (
                {r["id"]: r for r in read_jsonl(few / "results.jsonl")},
                1.0,
                few_tokens,
            ),
            "Tự xem lại": (
                {r["id"]: r for r in read_jsonl(review / "results.jsonl")},
                r_grid[-1]["calls_per_example"],
                _tokens(r_grid[-1]),
            ),
            "PHTT": (b_final, b_grid[-1]["calls_per_example"], _tokens(b_grid[-1])),
            "SFT": (s_first, 1.0, _tokens(s_grid[0])),
            "SFT + PHTT": (s_final, s_grid[-1]["calls_per_example"], _tokens(s_grid[-1])),
            "difficulty": (
                b_analysis["by_metadata"]["difficulty"],
                s_analysis["by_metadata"]["difficulty"],
            ),
        }
    return runs


def ch5_main_table(runs):
    """EX with Wilson interval, Soft F1, executable rate, calls and tokens per configuration."""
    rows = []
    for model, configs in runs.items():
        for config in CH5_TABLE_ROWS:
            answers, calls, tokens = configs[config]
            n = len(answers)
            k = sum(bool(r["correct"]) for r in answers.values())
            low, high = wilson(k, n)
            rows.append(
                {
                    "Mô hình": model,
                    "Cấu hình": config,
                    "Số câu đúng": k,
                    "EX (%)": 100 * k / n,
                    "CI thấp": low,
                    "CI cao": high,
                    # Older runs (Qwen few-shot) were scored before Soft F1 was stored.
                    "Soft F1 (%)": 100 * sum(r["soft_f1"] for r in answers.values()) / n
                    if all("soft_f1" in r for r in answers.values())
                    else float("nan"),
                    "Thực thi thành công (%)": 100
                    * sum(bool(r["pred_executable"]) for r in answers.values())
                    / n,
                    "Lần gọi / câu": calls,
                    "Token / câu": tokens,
                }
            )
    return pd.DataFrame(rows)


def ch5_transitions(runs):
    """Questions fixed and broken by each step between the four methods, exact McNemar p."""
    rows = []
    for model, configs in runs.items():
        for old, new in CH5_TRANSITIONS:
            before, after = configs[old][0], configs[new][0]
            fixed = sum(after[q]["correct"] and not before[q]["correct"] for q in before)
            broken = sum(before[q]["correct"] and not after[q]["correct"] for q in before)
            rows.append(
                {
                    "Mô hình": model,
                    "Bước": f"{old} → {new}",
                    "Sửa đúng": fixed,
                    "Làm sai": broken,
                    "Chênh EX (điểm)": 100 * (fixed - broken) / len(before),
                    "p": exact_mcnemar(fixed, broken),
                }
            )
    return pd.DataFrame(rows)


def ch5_difficulty(runs):
    """EX of the four methods per BIRD difficulty group."""
    rows = []
    for model, configs in runs.items():
        base, sft = configs["difficulty"]
        for key, label in CH5_DIFFICULTY:
            n = base[key]["n"]
            values = {
                "Zero-shot": base[key]["initial"],
                "PHTT": base[key]["final"],
                "SFT": sft[key]["initial"],
                "SFT + PHTT": sft[key]["final"],
            }
            for method, k in values.items():
                rows.append(
                    {
                        "Mô hình": model,
                        "Độ khó": label,
                        "Số câu": n,
                        "Cấu hình": method,
                        "Số câu đúng": k,
                        "EX (%)": 100 * k / n,
                    }
                )
    return pd.DataFrame(rows)


def plot_ch5_transitions(table, *, figure_dir, figsize=(12.5, 4.6), name="ch5_transitions"):
    """Questions fixed (right, model colour) and broken (left, red) by each step."""
    models = list(dict.fromkeys(table["Mô hình"]))
    steps = [f"{old} → {new}" for old, new in CH5_TRANSITIONS]
    y = np.arange(len(steps))[::-1]
    right = 1.3 * table["Sửa đúng"].max()
    left = max(1.6 * table["Làm sai"].max(), 0.35 * right)
    fig, axes = plt.subplots(1, len(models), figsize=figsize, sharey=True)
    for ax, model in zip(np.atleast_1d(axes), models, strict=True):
        rows = table[table["Mô hình"].eq(model)].set_index("Bước").reindex(steps)
        fixed = rows["Sửa đúng"].to_numpy(dtype=int)
        broken = rows["Làm sai"].to_numpy(dtype=int)
        bar = {"height": 0.62, "edgecolor": CH5_EDGE, "linewidth": 1}
        ax.barh(y, fixed, color=CH5_MODEL_COLORS[model], **bar)
        ax.barh(y, -broken, color=CH5_BROKEN, **bar)
        pad = 0.02 * (left + right)
        for yi, f, b in zip(y, fixed, broken, strict=True):
            ax.text(f + pad, yi, f"{f}", va="center", fontsize=12)
            ax.text(-b - pad, yi, f"{b}", va="center", ha="right", fontsize=12)
        ax.axvline(0, color="black", linewidth=1.5)
        ax.set_xlim(-left, right)
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{abs(v):.0f}"))
        ax.set_title(model, fontsize=15)
        ax.set_xlabel("Số câu")
        ax.tick_params(axis="y", length=0)
    np.atleast_1d(axes)[0].set_yticks(y, steps)
    fixed_patch = tuple(
        mpatches.Patch(facecolor=CH5_MODEL_COLORS[m], edgecolor=CH5_EDGE) for m in models
    )
    broken_patch = mpatches.Patch(facecolor=CH5_BROKEN, edgecolor=CH5_EDGE)
    fig.legend(
        [fixed_patch, broken_patch],
        ["Sai → đúng", "Đúng → sai"],
        handler_map={tuple: mlegend_handler.HandlerTuple(ndivide=None, pad=0)},
        loc="lower center",
        bbox_to_anchor=(0.55, -0.06),
        ncol=2,
        fontsize=13,
        handlelength=2.6,
    )
    finalize_figure(fig, name, figure_dir=figure_dir)


def plot_ch5_difficulty(table, *, figure_dir, figsize=(12.5, 6.2), name="ch5_difficulty"):
    """EX of the four methods per difficulty group, horizontal bars, one panel per model."""
    models = list(dict.fromkeys(table["Mô hình"]))
    groups = [label for _, label in CH5_DIFFICULTY]
    height = 0.2
    fig, axes = plt.subplots(1, len(models), figsize=figsize, sharey=True)
    for ax, model in zip(np.atleast_1d(axes), models, strict=True):
        rows = table[table["Mô hình"].eq(model)]
        centers = np.arange(len(groups))[::-1].astype(float)
        for i, method in enumerate(CH5_METHODS):
            part = rows[rows["Cấu hình"].eq(method)].set_index("Độ khó").reindex(groups)
            values = part["EX (%)"].to_numpy(dtype=float)
            ys = centers + (1.5 - i) * height
            face, hatch = _ch5_face(model, method)
            ax.barh(ys, values, height=height * 0.92, color=face, hatch=hatch,
                    edgecolor=CH5_EDGE, linewidth=1)  # fmt: skip
            for yi, v in zip(ys, values, strict=True):
                ax.text(v + 0.8, yi, f"{v:.2f}", va="center", fontsize=10.5)
        counts = rows.drop_duplicates("Độ khó").set_index("Độ khó").reindex(groups)["Số câu"]
        ax.set_yticks(centers, [f"{g} (n={n})" for g, n in zip(groups, counts, strict=True)])
        ax.tick_params(axis="y", length=0)
        ax.set_xlim(0, 80)
        ax.set_title(model, fontsize=15)
        ax.set_xlabel("EX trên tập kiểm tra (%)")
    fig.legend(
        _ch5_legend_handles(CH5_METHODS, models),
        list(CH5_METHODS),
        handler_map={tuple: mlegend_handler.HandlerTuple(ndivide=None, pad=0)},
        loc="lower center",
        bbox_to_anchor=(0.55, -0.05),
        ncol=4,
        fontsize=13,
        handlelength=2.6,
    )
    finalize_figure(fig, name, figure_dir=figure_dir)


# Marker, face ("neutral", "white", tint alpha) and label offset (points, ha, va) per config.
CH5_POINTS = {
    "Zero-shot": ("o", "neutral", (-12, 0, "right", "center")),
    "Few-shot": ("v", "white", (12, -2, "left", "center")),
    "Tự xem lại": ("X", "white", (0, 12, "center", "bottom")),
    "PHTT": ("s", 0.5, (12, 0, "left", "center")),
    "SFT": ("D", 0.5, (-12, 0, "right", "center")),
    "SFT + PHTT": ("^", 1.0, (0, 12, "center", "bottom")),
}


def plot_ch5_cost(table, *, figure_dir, figsize=(12.5, 5.2), name="ch5_cost"):
    """EX against tokens per question for every configuration, one panel per model."""
    models = list(dict.fromkeys(table["Mô hình"]))
    fig, axes = plt.subplots(1, len(models), figsize=figsize, sharey=True)
    for ax, model in zip(np.atleast_1d(axes), models, strict=True):
        rows = table[table["Mô hình"].eq(model)].set_index("Cấu hình")
        color = CH5_MODEL_COLORS[model]
        for config, (marker, face, (dx, dy, ha, va)) in CH5_POINTS.items():
            row = rows.loc[config]
            if face == "neutral":
                fill, edge = PALETTE["neutral"], CH5_EDGE
            elif face == "white":
                fill, edge = "white", color
            else:
                fill, edge = mcolors.to_rgba(color, face), CH5_EDGE
            width = 2 if face == "white" else 1.2
            ax.scatter(row["Token / câu"], row["EX (%)"], marker=marker, s=190, color=fill,
                       edgecolor=edge, linewidth=width, zorder=3)  # fmt: skip
            ax.annotate(
                f"{row['EX (%)']:.2f}",
                (row["Token / câu"], row["EX (%)"]),
                textcoords="offset points",
                xytext=(dx, dy),
                ha=ha,
                va=va,
                fontsize=11.5,
            )
        ax.set_xlim(0, 5800)
        ax.set_ylim(40, 70)  # EX is a rate, not a count: zoom on the points
        ax.set_title(model, fontsize=15)
        ax.set_xlabel("Token / câu hỏi")
    np.atleast_1d(axes)[0].set_ylabel("EX trên tập kiểm tra (%)")
    handles = [
        plt.Line2D([], [], marker=marker, linestyle="", markersize=11, color="#BDBDBD",
                   markeredgecolor=CH5_EDGE, label=config)  # fmt: skip
        for config, (marker, _, _) in CH5_POINTS.items()
    ]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, -0.06), ncol=6,
               fontsize=13)  # fmt: skip
    finalize_figure(fig, name, figure_dir=figure_dir)


# ---------------------------------------------------------------------------
# Appendix C: the SFT moves between error-budget parts, as a figure.
# ---------------------------------------------------------------------------
def plot_budget_transitions(tables, *, figure_dir, figsize=(13, 5.4), name="appc_sft_transitions"):
    """Questions per (base part, SFT part) as annotated heatmaps, one panel per model."""
    short = {
        "Đúng ngay lần đầu": "Đúng ngay",
        "PHTT sửa đúng": "PHTT sửa đúng",
        "PHTT kích hoạt, sửa trượt": "Sửa trượt",
        "Lỗi im lặng": "Lỗi im lặng",
    }
    fig, axes = plt.subplots(1, len(tables), figsize=figsize)
    for ax, (model, table) in zip(np.atleast_1d(axes), tables.items(), strict=True):
        values = table.to_numpy(dtype=float)
        cmap = mcolors.LinearSegmentedColormap.from_list("m", ["white", CH5_MODEL_COLORS[model]])
        ax.imshow(np.log1p(values), cmap=cmap, aspect="auto")
        for (r, c), v in np.ndenumerate(values):
            dark = np.log1p(v) > 0.6 * np.log1p(values.max())
            color = "white" if dark and model == "Qwen2.5-Coder-7B" else "black"
            ax.text(c, r, f"{int(v)}", ha="center", va="center", fontsize=13, color=color)
        labels = [short[name] for name in table.index]
        ax.set_xticks(range(len(labels)), labels, rotation=20, ha="right", fontsize=12)
        ax.set_yticks(range(len(labels)), labels, fontsize=12)
        ax.set_xlabel("Sau SFT")
        ax.set_ylabel("Mô hình gốc")
        ax.set_title(model, fontsize=15)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(length=0)
    finalize_figure(fig, name, figure_dir=figure_dir)
