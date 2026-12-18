"""Vẽ biểu đồ Chương 5 từ nhật ký ViBIRD theo mẫu Hình 5.1.

Chạy trực tiếp để cập nhật PNG trong report/hinh. Dùng --output để xuất bản thử.
"""
import argparse
import csv
import json
import sys
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D
from matplotlib.legend_handler import HandlerTuple

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from vitext2sql.statistics import wilson

DEST = ROOT / "report/hinh"
RUN = "exec_feedback-empty-hints-schema-diag-sus-zero+vi-rows0-r2-with-descriptions"
MODELS = {"Qwen": ("qwen2.5-coder-7b", "cp511-a32"),
          "Gemma": ("gemma-4-e4b", "cp1022-a16")}
LABELS = ["Zero-shot", "PHTT", "SFT", "SFT + PHTT"]
KEYS = ["goc", "phtt", "sft", "ket-hop"]
LEVELS = ["simple", "moderate", "challenging"]
NAMES = ["Qwen2.5-Coder-7B", "Gemma 4 E4B"]
BLUE, GREEN, GRAY, EDGE = "#0F4D92", "#8BCF8B", "#CFCECE", "#4D4D4D"
COLORS = (BLUE, GREEN)
STYLE = {
    "font.family": ["DejaVu Sans", "sans-serif"], "font.size": 16,
    "axes.spines.right": False, "axes.spines.top": False, "axes.linewidth": 2,
    "axes.grid": False, "legend.frameon": False, "legend.fontsize": 13,
    "axes.titlesize": 16, "xtick.labelsize": 14, "ytick.labelsize": 14,
    "savefig.facecolor": "white", "savefig.dpi": 300, "svg.fonttype": "none",
}


def load_run(folder):
    def records(name):
        with (folder / f"{name}.jsonl").open(encoding="utf-8") as stream:
            yield from map(json.loads, stream)

    initial = {r["id"]: r for r in records("attempts") if r["attempt"] == 0}
    final = {r["id"]: r for r in records("results")}
    prompts = {}
    for r in records("predictions"):
        q = r["id"]
        prompts[q] = r["prompt_sha"]
        costs = [c["prompt_tokens"] + c["completion_tokens"] for c in r["calls"]]
        assert len(costs) == r["llm_calls"]
        initial[q]["tokens"] = costs[0]
        initial[q]["repair"] = len(costs) > 1
        final[q]["tokens"] = sum(costs)
    assert initial.keys() == final.keys() == prompts.keys()
    return initial, final, prompts


def aggregate():
    with (ROOT / "data/vibird/vibird_dev.json").open(encoding="utf-8") as stream:
        levels = {r["id"]: r["difficulty"] for r in json.load(stream)}
    assert [list(levels.values()).count(k) for k in LEVELS] == [925, 464, 145]
    out = {}
    for name, (model, ckpt) in MODELS.items():
        folder = ROOT / "outputs/vibird-dev-vi" / model
        z, p, base = load_run(folder / RUN)
        s, c, tuned = load_run(folder / f"exec_feedback-sft-{ckpt}-with-descriptions")
        assert base == tuned and levels.keys() == base.keys() and len(z) == 1534
        out[name] = []
        for run in (z, p, s, c):
            scores = [100 * mean(r[k] for r in run.values())
                      for k in ("correct", "soft_f1", "pred_executable")]
            by_level = [100 * mean(run[i]["correct"] for i in levels if levels[i] == k)
                        for k in LEVELS]
            changes = np.zeros((2, 2), dtype=int)
            for i in z:
                changes[int(not z[i]["correct"]), int(not run[i]["correct"])] += 1
            cost = round(mean(r["tokens"] for r in run.values()))
            out[name].append(dict(scores=scores, levels=by_level, changes=changes, cost=cost))
    return out


def save(fig, file):
    fig.savefig(DEST / file, bbox_inches="tight", pad_inches=.09)
    plt.close(fig)


def save_panel(fig, method, kind):
    save(fig, f"ch5-{KEYS[method]}-{kind}.png")


def panels(height=4.4, share=False):
    fig, axes = plt.subplots(1, 2, figsize=(11.7, height), sharey=share)
    for ax, name in zip(axes, NAMES):
        ax.set_title(name, pad=10)
    return fig, axes


def paired_legend(fig, method, y):
    colors = tuple(Patch(facecolor=c, edgecolor=EDGE) for c in COLORS)
    fig.legend([Patch(facecolor=GRAY, edgecolor=EDGE), colors],
               ["Zero-shot", LABELS[method]], handler_map={tuple: HandlerTuple(ndivide=None, pad=.08)},
               loc="lower center", bbox_to_anchor=(.5, y), ncol=2, borderaxespad=0)


def bars(data, method, detail=False):
    fig, axes = panels(4.7, share=True)
    labels = (["Dễ (n=925)", "Trung bình (n=464)", "Khó (n=145)"] if detail
              else ["EX", "Soft F1", "Thực thi\nthành công"])
    key = "levels" if detail else "scores"
    for ax, runs, color in zip(axes, data.values(), COLORS):
        for k, dy, fill in [(0, -.195, GRAY), (method, .195, color)]:
            b = ax.barh(np.arange(3)+dy, runs[k][key], height=.37, color=fill,
                        edgecolor=EDGE, linewidth=1)
            ax.bar_label(b, fmt="%.2f", padding=4, fontsize=12)
        ax.set_yticks(range(3), labels)
        ax.set_ylim(2.52, -.52)
        ax.set_xlim(0, 84 if detail else 122)
        ax.set_xticks(range(0, 81 if detail else 101, 20))
        ax.set_xlabel("EX trên tập kiểm tra (%)" if detail else "Tỷ lệ (%)", fontsize=14)
    fig.tight_layout(pad=.7, w_pad=1.2, rect=(0, .07, 1, 1))
    paired_legend(fig, method, .005)
    save_panel(fig, method, "c-do-kho" if detail else "a-chi-so")


def matrix(data, method):
    fig, axes = panels(3.7)
    # Màu ở ma trận biểu thị chiều thay đổi đúng/sai, không mã hóa mô hình.
    cells = ((GRAY, "#F6CFCB"), ("#AADCA9", "#EFEFEF"))
    for ax, runs in zip(axes, data.values()):
        ax.set_frame_on(False)
        ax.set(xlim=(0, 2), ylim=(2, 0), xticks=[.5, 1.5], yticks=[.5, 1.5],
               xticklabels=["Đúng", "Sai"], yticklabels=["Đúng", "Sai"])
        ax.tick_params(length=0, pad=6)
        ax.set_ylabel("Zero-shot", labelpad=8)
        ax.set_xlabel(LABELS[method], labelpad=7)
        for (row, col), n in np.ndenumerate(runs[method]["changes"]):
            ax.add_patch(Rectangle((col, row), 1, 1, facecolor=cells[row][col],
                                   edgecolor=EDGE, linewidth=1.1, clip_on=False))
            ax.text(col+.5, row+.5, str(n), ha="center", va="center", fontsize=20)
    fig.tight_layout(pad=.8, w_pad=2)
    save_panel(fig, method, "b-chuyen-doi")


def cost_plot(data, method, review=None):
    """Giữ cùng trục cho ba hình D, mở rộng miền token khi vẽ thêm tự xem lại."""
    fig, axes = panels(4.6)
    indices = [0, 1, 4] if review else ([0, 1, 2, 3] if method == 3 else [0, method])
    labels = LABELS + ["Tự xem lại"]
    markers = "osD^X"
    for i, (ax, runs, color) in enumerate(zip(axes, data.values(), COLORS)):
        if review:
            ax.set_xlim(1450, 5570)
            ax.set_xticks([2000, 3000, 4000, 5000])
        else:
            ax.set_xlim(1770, 3030)
            ax.set_xticks([1800, 2100, 2400, 2700, 3000])
        ax.set_ylim(42, 68)
        ax.set_yticks([45, 50, 55, 60, 65])
        ax.set_xlabel("Token / câu hỏi", fontsize=14)
        ax.set_ylabel("EX trên tập kiểm tra (%)", fontsize=14)
        for k in indices:
            if k == 4:
                y, _, _, _, x = review[i][0][-1]
            else:
                x, y = runs[k]["cost"], runs[k]["scores"][0]
            ax.scatter(x, y, s=150, c=color if k else GRAY, marker=markers[k],
                       edgecolors=EDGE, linewidths=1, zorder=3)
            dx, dy = [(12, 0), (-12, -5), (13, 0), (-12, 6), (-12, 0)][k]
            if review and k == 1:
                dx, dy = 11, 0
            ax.annotate(f"{x} ({y:.2f}%)", (x, y), (dx, dy), textcoords="offset points",
                        ha="left" if dx > 0 else "right", va="center", fontsize=12)
    handles = [Line2D([], [], marker=markers[k], ms=10, ls="none", mec=EDGE,
                      mfc="white" if k else GRAY, label=labels[k]) for k in indices]
    fig.tight_layout(pad=.8, w_pad=1.55, rect=(0, .07, 1, 1))
    fig.legend(handles=handles, loc="lower center", ncol=len(indices), handlelength=1,
               columnspacing=1.7, borderaxespad=.1)
    if review:
        save(fig, "hinh-4-9-chi-phi.png")
    else:
        save_panel(fig, method, "d-chi-phi")


def loss_plot():
    """Lưu đường gốc và trung bình trượt 25 bước, giữ đủ các lần kiểm định."""
    fig, axes = plt.subplots(1, 2, figsize=(11.7, 4.55))
    for i, (model, _) in enumerate(MODELS.values()):
        folder = ROOT / "outputs/training/notebook_sessions" / model
        paths = list(folder.glob("20261202T*/attempts/*/train_metrics.csv"))
        if len(paths) != 1:
            raise ValueError(f"Cần xác định phiên huấn luyện của {model}")
        with paths[0].open(encoding="utf-8") as stream:
            train = list(csv.DictReader(stream))
        with paths[0].with_name("tune_loss.csv").open(encoding="utf-8") as stream:
            tune = list(csv.DictReader(stream))
        x = np.array([int(r["global_step"]) for r in train])
        assert np.array_equal(x, np.arange(1, 1023))
        y = np.array([float(r["train_loss"]) for r in train])
        accum = np.r_[0, np.cumsum(y)]
        smooth = (accum[x] - accum[np.maximum(0, x-25)]) / np.minimum(x, 25)
        axes[0].plot(x, y, lw=.8, alpha=.25, color=COLORS[i])
        axes[0].plot(x, smooth, lw=2.3, color=COLORS[i], label=NAMES[i])
        axes[1].plot([int(r["global_step"]) for r in tune],
                     [float(r["eval_loss"]) for r in tune],
                     color=COLORS[i], lw=2.3, marker="os"[i], ms=5,
                     markeredgecolor=EDGE, markeredgewidth=.55)
    axes[0].legend(loc="upper right")
    for ax, title in zip(axes, ["Tập huấn luyện", "Tập kiểm định"]):
        ax.set_title(title, pad=9)
        ax.set_xlabel("Bước cập nhật", fontsize=14)
        ax.set_ylabel("NLL / token đáp án", fontsize=14)
        ax.set_xlim(0, 1035)
        ax.set_ylim(0, .84)
        ax.set_xticks([0, 250, 511, 750, 1022])
        ax.axvline(511, color=GRAY, linewidth=1.25, ls="--", zorder=0)
    fig.tight_layout(pad=.8, w_pad=1)
    save(fig, "hinh-4-5-loss-sft.png")


def comparisons():
    """Cùng mốc zero-shot với các hình A–D. Lượt so sánh Anh–Việt dùng PHTT cơ bản."""
    result = []
    basic = "exec_feedback-empty-hints-schema-rows0-r2-with-descriptions"
    review = "exec_feedback-always-review-r2-with-descriptions"
    for model, _ in MODELS.values():
        path = ROOT / "outputs/vibird-dev-vi" / model
        zero, final, _ = load_run(path / RUN)
        series = [(zero, zero)]
        for run in ["nohints", "hints", "hints-schema", "hints-schema-sus-zero+vi"]:
            series.append(load_run(path / f"exec_feedback-empty-{run}-rows0-r2-with-descriptions")[:2])
        series.extend([(zero, final), load_run(path / review)[:2]])
        steps = []
        for before, after in series:
            assert zero.keys() == before.keys() == after.keys()
            correct = sum(r["correct"] for r in after.values())
            fixed = sum(not before[q]["correct"] and after[q]["correct"] for q in zero)
            broken = sum(before[q]["correct"] and not after[q]["correct"] for q in zero)
            steps.append((100*correct/len(zero), wilson(correct, len(zero)), fixed, broken,
                          round(mean(v["tokens"] for v in after.values()))))
        rates = []
        for status in ["error", "empty", "null", "ok"]:
            ids = [q for q, r in zero.items()
                   if not r["correct"] and r["repair"] and r["status"] == status]
            rates.append(100*mean(final[q]["correct"] for q in ids))
        english = load_run(ROOT / "outputs/vibird-dev-en" / model / basic)
        vi0, vi1 = series[3]
        languages = []
        for run in (vi0, english[0], vi1, english[1]):
            assert run.keys() == zero.keys()
            languages.append(100 * mean(r["correct"] for r in run.values()))
        result.append((steps, rates, languages))
    return result


def ablation_plot(result):
    labels = ["Zero-shot", "+ Báo lỗi/rỗng", "+ Gợi ý giá trị", "+ Gợi ý lược đồ",
              "+ Cảnh báo", "PHTT đầy đủ", "Tự xem lại"]
    fig, axes = panels(5.05, share=True)
    for ax, (rows, _, _), color in zip(axes, result, COLORS):
        for i, (ex, (lo, hi), fixed, broken, _) in enumerate(rows):
            ax.barh(i, ex, height=.77, color=color if i == 5 else GRAY,
                    edgecolor=EDGE, linewidth=1)
            ax.errorbar(ex, i, xerr=[[ex-lo], [hi-ex]], fmt="none", color=EDGE,
                        capsize=3, lw=1.2)
            ax.text(hi+1.2, i, f"{ex:.2f}", va="center", fontsize=12)
            if i:
                ax.text(92, i, f"+{fixed}/−{broken}", va="center", ha="center", fontsize=11)
        ax.set_yticks(range(len(labels)), labels)
        ax.set_ylim(6.6, -.6)
        ax.set_xlim(0, 105)
        ax.set_xticks(range(0, 81, 20))
        ax.spines["bottom"].set_bounds(0, 80)
        ax.text(92, 0, "Số câu (+/−)", va="center", ha="center", fontsize=11)
        ax.set_xlabel("EX trên tập kiểm tra (%)", fontsize=14)
    fig.tight_layout(pad=.8, w_pad=1.6)
    save(fig, "hinh-4-3-bang-cuoi-dev.png")


def grouped(result, language=False):
    fig, ax = plt.subplots(figsize=(9.5, 4.65))
    if language:
        labels = ["Zero-shot\nTiếng Việt", "Zero-shot\nTiếng Anh",
                  "PHTT cơ bản\nTiếng Việt", "PHTT cơ bản\nTiếng Anh"]
    else:
        labels = ["SQL lỗi", "Trả về rỗng", "Toàn NULL", "Có cảnh báo"]
    for i, (_, rates, lang) in enumerate(result):
        b = ax.bar(np.arange(4) + (i-.5)*.385, lang if language else rates, width=.385,
                   color=COLORS[i], edgecolor=EDGE, lw=1, label=NAMES[i])
        ax.bar_label(b, fmt="%.2f" if language else "%.0f", padding=4, fontsize=12)
    ax.set_xticks(range(4), labels)
    ax.set_ylabel("EX trên tập kiểm tra (%)" if language else "Câu sai được sửa đúng (%)")
    ax.set_ylim(0, 80 if language else 100)
    ax.legend(loc="upper left" if language else "upper right", ncol=2 if language else 1)
    fig.tight_layout(pad=.8)
    save(fig, "hinh-4-8-viet-anh.png" if language else "hinh-4-6-sua-theo-trang-thai.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEST)
    DEST = parser.parse_args().output
    DEST.mkdir(exist_ok=True, parents=True)
    plt.rcParams.update(STYLE)
    dataset = aggregate()
    for idx in (1, 2, 3):
        bars(dataset, idx)
        matrix(dataset, idx)
        bars(dataset, idx, detail=True)
        cost_plot(dataset, idx)
    loss_plot()
    extra = comparisons()
    ablation_plot(extra)
    cost_plot(dataset, 1, review=extra)
    grouped(extra)
    grouped(extra, language=True)
