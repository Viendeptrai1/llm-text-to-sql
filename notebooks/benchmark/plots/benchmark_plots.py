"""Loaders and charts for the benchmark summary notebook (all models x feedback levels)."""

import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from notebooks.common.figure_style import PALETTE, apply_figure_style, finalize_figure  # noqa: F401
from vitext2sql.statistics import wilson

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


def plot_ex_levels(table, *, figure_dir, figsize=(14, 6.2), name="ex_all_levels"):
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
    ax.set_ylabel("EX trên ViBIRD dev (%)")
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


def plot_difficulty(table, *, figure_dir, figsize=None, name="difficulty_l0_l4"):
    """EX at L0 and L4 per difficulty group, one panel per model."""
    models = list(dict.fromkeys(table["Mô hình"]))
    figsize = figsize or (5.6 * len(models), 5.4)
    fig, axes = plt.subplots(1, len(models), figsize=figsize, sharey=True)
    for ax, model in zip(np.atleast_1d(axes), models, strict=True):
        rows = table[table["Mô hình"].eq(model)]
        x = np.arange(len(rows))
        for offset, column, color in [
            (-0.2, "EX L0 (%)", PALETTE["neutral"]),
            (0.2, "EX L4 (%)", MODEL_COLORS[model]),
        ]:
            bars = ax.bar(
                x + offset,
                rows[column],
                width=0.38,
                color=color,
                edgecolor="#4D4D4D",
                linewidth=1,
                label=column.replace(" (%)", ""),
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


def plot_repairs(table, *, figure_dir, figsize=(13, 5.6), name="repairs_by_status"):
    """Share of initially wrong questions fixed by L4, by status of the first SQL."""
    reacted = {STATUS_NAMES[s] for s in ("error", "empty", "null")}  # what L4 reacts to
    order = [s for s in STATUS_NAMES.values() if s in reacted]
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
    ax.set_xticks(x, [f"{s}\n({int(c)} câu sai)" for s, c in counts.items()])
    ax.set_ylabel("Câu sai được sửa đúng (%)")
    ax.set_ylim(0, 100)
    ax.legend(loc="upper right", fontsize=11)
    finalize_figure(fig, name, figure_dir=figure_dir)


def plot_language_gap(table, *, figure_dir, figsize=(12, 5.6), name="language_gap"):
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
    ax.set_ylabel("EX trên ViBIRD dev (%)")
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
    ax.set_xlabel("EX trên tune (%)")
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
            ("L4\n(+ schema)", l4["ex"]),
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
    axes[0].set_ylabel("EX trên tune (%)")
    axes[0].set_ylim(0, 75)
    axes[0].legend(loc="upper left", ncol=2, fontsize=11)
    axes[0].tick_params(axis="x", labelsize=11)
    for model, color in colors.items():
        rows = rounds[rounds["Mô hình"].eq(model)]
        axes[1].plot(
            rows["Số vòng"], rows["EX (%)"], marker="o", color=color, linewidth=2.5, label=model
        )
    axes[1].set_xlabel("Số vòng sửa tối đa")
    axes[1].set_ylabel("EX trên tune (%)")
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
                ("schema", "+ schema"),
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
    ax.set_ylabel("EX trên ViBIRD dev (%)")
    ax.set_ylim(0, 75)
    ax.legend(loc="upper left", ncol=2, fontsize=11)
    finalize_figure(fig, name, figure_dir=figure_dir)
