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


def plot_ex_levels(table, *, figure_dir):
    """EX of every model at every feedback level, with 95% intervals."""
    pivot = ex_pivot(table)
    fig, ax = plt.subplots(figsize=(14, 6.2))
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
    finalize_figure(fig, "ex_all_levels", figure_dir=figure_dir)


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


def plot_difficulty(table, *, figure_dir):
    """EX at L0 and L4 per difficulty group, one panel per model."""
    models = list(dict.fromkeys(table["Mô hình"]))
    fig, axes = plt.subplots(1, len(models), figsize=(5.6 * len(models), 5.4), sharey=True)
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
    finalize_figure(fig, "difficulty_l0_l4", figure_dir=figure_dir)


def plot_repairs(table, *, figure_dir):
    """Share of initially wrong questions fixed by L4, by status of the first SQL."""
    reacted = {STATUS_NAMES[s] for s in ("error", "empty", "null")}  # what L4 reacts to
    order = [s for s in STATUS_NAMES.values() if s in reacted]
    table = table[table["Trạng thái lần đầu"].isin(reacted)]
    pivot = table.pivot(index="Mô hình", columns="Trạng thái lần đầu", values="Tỷ lệ sửa được (%)")
    pivot = pivot.reindex(index=[m for m in MODELS if m in pivot.index], columns=order)
    fig, ax = plt.subplots(figsize=(13, 5.6))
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
    finalize_figure(fig, "repairs_by_status", figure_dir=figure_dir)


def plot_language_gap(table, *, figure_dir):
    """EX on Vietnamese and English questions (same databases and gold SQL)."""
    labels = [f"{m}\n{level}" for m, level in zip(table["Mô hình"], table["Mức"], strict=True)]
    x = np.arange(len(table))
    fig, ax = plt.subplots(figsize=(12, 5.6))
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
    finalize_figure(fig, "language_gap", figure_dir=figure_dir)
