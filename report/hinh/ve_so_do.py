"""Draw the two method diagrams of chapter 3 (figures4papers palette and style).

    uv run --group eda python report/hinh/ve_so_do.py

Writes hinh-3-1-kien-truc-he-thong.png and hinh-3-2-vong-lap-phan-hoi.png (300 DPI)
next to this file.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from notebooks.common.figure_style import PALETTE, apply_figure_style  # noqa: E402

OUT = Path(__file__).resolve().parent
EDGE = "#4D4D4D"
LIGHT_BLUE = "#DCE7F4"
LIGHT_GREEN = "#DDF3DE"
LIGHT_GRAY = "#EFEFEF"


def box(ax, x, y, w, h, text, fill=LIGHT_GRAY, bold=False, size=12, edge=EDGE, style="round"):
    shape = f"{style},pad=0.02,rounding_size=0.06" if style == "round" else f"{style},pad=0.02"
    ax.add_patch(
        FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle=shape,
            facecolor=fill,
            edgecolor=edge,
            linewidth=1.4,
        )
    )
    ax.text(
        x, y, text, ha="center", va="center", fontsize=size, fontweight="bold" if bold else None
    )


def arrow(ax, start, end, text=None, rad=0.0, color=EDGE, offset=(0, 0.12), size=11, style="-|>"):
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle=style,
            mutation_scale=16,
            color=color,
            linewidth=1.6,
            connectionstyle=f"arc3,rad={rad}",
            shrinkA=2,
            shrinkB=2,
        )
    )
    if text:
        mx, my = (start[0] + end[0]) / 2 + offset[0], (start[1] + end[1]) / 2 + offset[1]
        ax.text(mx, my, text, ha="center", va="center", fontsize=size, color=color)


def canvas(width, height):
    fig, ax = plt.subplots(figsize=(width, height))
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.set_axis_off()
    return fig, ax


def save(fig, name):
    fig.savefig(
        OUT / f"{name}.png", dpi=300, bbox_inches="tight", facecolor="white", pad_inches=0.05
    )
    plt.close(fig)


def architecture():
    """Hình 3.1: one inference pipeline, two independent improvements plugged into it."""
    fig, ax = canvas(11, 4.6)
    y = 2.75
    xs = [1.0, 3.1, 5.3, 7.5, 9.8]
    box(ax, xs[0], y, 1.7, 1.0, "Câu hỏi và\nkiến thức ngoài\n(tiếng Việt)", fill=LIGHT_GRAY)
    box(ax, xs[1], y, 1.7, 1.0, "Prompt\nlược đồ SQLite\n(tiếng Anh)", fill=LIGHT_GRAY)
    box(ax, xs[2], y, 1.7, 1.0, "LLM mở\n≤ 10B", fill=LIGHT_BLUE, bold=True, size=13)
    box(ax, xs[3], y, 1.7, 1.0, "Chạy SQL\nchỉ đọc", fill=LIGHT_GRAY)
    box(ax, xs[4], y, 1.7, 1.0, "Câu SQL nộp\n→ chấm EX", fill=LIGHT_GRAY)
    for a, b in zip(xs, xs[1:], strict=False):
        arrow(ax, (a + 0.87, y), (b - 0.87, y))
    # Method 1: execution feedback loop between the executor and the model.
    arrow(
        ax,
        (xs[3], y + 0.52),
        (xs[2], y + 0.52),
        rad=0.55,
        color=PALETTE["blue_main"],
    )
    ax.text(
        6.4,
        4.35,
        "Hướng 1 · phản hồi thực thi lúc suy luận",
        ha="center",
        fontsize=12,
        fontweight="bold",
        color=PALETTE["blue_main"],
    )
    ax.text(
        6.4,
        4.02,
        "lỗi / rỗng / NULL → thông điệp phản hồi, tối đa 2 vòng",
        ha="center",
        fontsize=11,
        color=PALETTE["blue_main"],
    )
    # Method 2: QLoRA adapter trained offline on the fit split.
    yb = 0.75
    box(ax, 1.9, yb, 2.4, 0.8, "Tập fit đã lọc\n8.162 mẫu", fill=LIGHT_GREEN)
    box(ax, 5.3, yb, 2.4, 0.8, "Huấn luyện QLoRA\n→ adapter", fill=LIGHT_GREEN)
    arrow(ax, (3.12, yb), (4.08, yb))
    arrow(
        ax, (xs[2], yb + 0.42), (xs[2], y - 0.52), "nạp adapter", color="#2E7D32", offset=(0.62, 0)
    )
    ax.text(
        8.75,
        yb,
        "Hướng 2 · tinh chỉnh có giám sát (SFT)",
        ha="center",
        va="center",
        fontsize=12,
        fontweight="bold",
        color="#2E7D32",
    )
    save(fig, "hinh-3-1-kien-truc-he-thong")


def feedback_loop():
    """Hình 3.2: the repair loop of Thuật toán 3.1."""
    fig, ax = canvas(11, 3.9)
    y = 2.75
    box(ax, 1.0, y, 1.6, 0.9, "Sinh SQL\nlần đầu", fill=LIGHT_BLUE)
    box(ax, 3.1, y, 1.8, 0.9, "Chạy SQLite\nchỉ đọc", fill=LIGHT_GRAY)
    box(ax, 5.45, y, 2.1, 0.9, "Trạng thái là lỗi,\nrỗng hoặc NULL?", fill="#FFF6D5")
    box(
        ax,
        9.5,
        y,
        2.9,
        0.9,
        "Nộp câu cuối\n(câu chạy được gần nhất\nnếu câu cuối lỗi)",
        fill=LIGHT_GREEN,
    )
    arrow(ax, (1.82, y), (2.18, y))
    arrow(ax, (4.02, y), (4.38, y))
    arrow(ax, (6.52, y), (8.0, y), "không /\nhết vòng", offset=(0, 0.32), size=11)
    yb = 0.85
    box(
        ax,
        5.45,
        yb,
        3.0,
        0.95,
        "Thông điệp phản hồi\nlỗi SQLite · gợi ý schema\ngợi ý giá trị",
        fill="#FBE3E1",
    )
    box(ax, 2.05, yb, 2.6, 0.95, "Gọi lại mô hình\ntrong cùng hội thoại", fill=LIGHT_BLUE)
    arrow(ax, (5.45, y - 0.47), (5.45, yb + 0.5), "có", offset=(0.25, 0), size=11)
    arrow(ax, (3.93, yb), (3.37, yb))
    arrow(ax, (2.05, yb + 0.5), (3.0, y - 0.47), "SQL mới", offset=(-0.55, 0), size=11)
    ax.text(
        3.75,
        0.1,
        "dừng nếu mô hình trả lại câu cũ hoặc lặp câu đã thử",
        ha="center",
        fontsize=10.5,
        color="#555555",
    )
    save(fig, "hinh-3-2-vong-lap-phan-hoi")


if __name__ == "__main__":
    apply_figure_style()
    architecture()
    feedback_loop()
