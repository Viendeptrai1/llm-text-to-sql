"""Draw the two ViSQL diagrams of chapter 4 (architecture and processing flow).

    uv run --group eda python report2/scripts/ve_hinh_chuong_4.py

Writes hinh-4-visql-kien-truc.png and hinh-4-visql-luong-xu-ly.png (300 DPI) to
report2/hinh/. Colours and typeface follow the chapter 2 diagrams: blue for data and
application steps, yellow for calls to the model, orange for LoRA, gray for SQL
execution, green for what the user receives.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon  # noqa: E402
from matplotlib.transforms import Bbox  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "hinh"
WORD_FONTS = Path("/Applications/Microsoft Word.app/Contents/Resources/DFonts")
NAVY, ARROW, MUTED = "#1B2F55", "#0B7ABF", "#4D4D4D"
BLUE, PALE, YELLOW, ORANGE = "#DCEAF7", "#F3F8FD", "#FFE699", "#FFB27A"
GRAY, GREEN, GREEN_EDGE = "#E8E8E8", "#E3F1DA", "#1F6B45"


def use_cambria():
    """Same typeface as the chapter 2 diagrams; Times New Roman when Word is absent."""
    for name in ("Cambria.ttc", "Cambriab.ttf", "Cambriai.ttf"):
        if (WORD_FONTS / name).exists():
            font_manager.fontManager.addfont(WORD_FONTS / name)
    plt.rcParams["font.family"] = ["Cambria", "Times New Roman"]


def canvas(width, height):
    fig, ax = plt.subplots(figsize=(width, height))
    ax.set(xlim=(0, width), ylim=(0, height))
    ax.set_axis_off()
    return fig, ax


def save(fig, name):
    """Write the PNG cropped to what is drawn."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    ax = fig.axes[0]
    boxes = [a.get_window_extent(renderer) for a in [*ax.patches, *ax.texts, *ax.lines]]
    content = Bbox.union(boxes).transformed(fig.dpi_scale_trans.inverted()).padded(0.08)
    fig.savefig(OUT / f"{name}.png", dpi=300, bbox_inches=content, facecolor="white")
    plt.close(fig)


def box(ax, x, y, w, h, title, detail="", fill=PALE, edge=NAVY, dashed=False, size=12):
    """Box with its centre at (x, y): a bold title and an optional detail below it."""
    ax.add_patch(
        FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle="round,pad=0,rounding_size=0.08",
            facecolor=fill,
            edgecolor=edge,
            linewidth=1.2,
            linestyle=(0, (5, 3)) if dashed else "-",
        )
    )
    if not detail:
        ax.text(x, y, title, ha="center", va="center", fontsize=size, weight="bold")
        return
    lines = detail.count("\n") + 1
    shift = 0.1 * lines
    ax.text(x, y + shift, title, ha="center", va="center", fontsize=size, weight="bold")
    ax.text(
        x, y + shift - 0.15, detail, ha="center", va="top", fontsize=size - 1.5, linespacing=1.2
    )


def group(ax, x0, y0, x1, y1, title, subtitle):
    """Dashed frame with a bold title and a muted subtitle inside its top edge."""
    ax.add_patch(
        FancyBboxPatch(
            (x0, y0),
            x1 - x0,
            y1 - y0,
            boxstyle="round,pad=0,rounding_size=0.14",
            facecolor="white",
            edgecolor=NAVY,
            linewidth=1.2,
            linestyle=(0, (6, 3)),
        )
    )
    mid = (x0 + x1) / 2
    ax.text(mid, y1 - 0.27, title, ha="center", va="center", fontsize=13.5, weight="bold")
    ax.text(mid, y1 - 0.54, subtitle, ha="center", va="center", fontsize=10.5, color=MUTED)


def arrow(ax, points, both=False, color=ARROW):
    """Orthogonal connector through the points, with a head at the end (or both ends)."""
    xs, ys = zip(*points, strict=True)
    ax.plot(xs, ys, color=color, linewidth=1.7, solid_capstyle="butt", solid_joinstyle="miter")
    ends = [(points[-2], points[-1])] + ([(points[1], points[0])] if both else [])
    for start, end in ends:
        ax.add_patch(
            FancyArrowPatch(
                start, end, arrowstyle="-|>", mutation_scale=13, color=color, linewidth=0,
                shrinkA=0, shrinkB=0,
            )
        )


def label(ax, x, y, text, ha="center", size=10.5):
    ax.text(x, y, text, ha=ha, va="center", fontsize=size, style="italic", linespacing=1.15)


def architecture():
    fig, ax = canvas(10.4, 5.4)
    top, base = 5.2, 1.65
    group(ax, 0.1, base, 2.7, top, "Trình duyệt", "HTML, CSS, JavaScript")
    box(ax, 1.4, 4.1, 2.3, 0.62, "Chế độ người dùng", fill=BLUE, size=11.5)
    box(ax, 1.4, 3.27, 2.3, 0.62, "Chế độ nhà phát triển", fill=BLUE, size=11.5)
    box(ax, 1.4, 2.34, 2.3, 0.82, "localStorage", "Các cuộc trò chuyện", fill="white")

    group(ax, 3.75, base, 6.65, top, "Máy chủ ViSQL", "Python, 127.0.0.1")
    box(ax, 5.2, 4.22, 2.5, 0.48, "Bộ định tuyến", fill=BLUE)
    box(ax, 5.2, 3.57, 2.5, 0.48, "Tạo prompt và PHTT", fill=BLUE)
    box(ax, 5.2, 2.92, 2.5, 0.48, "Viết câu trả lời", fill=BLUE)
    box(ax, 5.2, 2.14, 2.5, 0.66, "Thực thi SQL", "Chỉ đọc, 5 giây, 100 dòng", fill=GRAY)

    group(ax, 7.7, base, 10.3, top, "Máy chủ suy luận", "vLLM trên GPU")
    box(ax, 9.0, 3.95, 2.2, 0.82, "LoRA", "Checkpoint 1.022, α = 16", fill=ORANGE)
    box(ax, 9.0, 2.72, 2.2, 1.2, "Gemma 4 E4B", "Trọng số gốc\nở định dạng bf16", fill=YELLOW)

    arrow(ax, [(2.72, 3.5), (3.73, 3.5)], both=True)
    label(ax, 3.22, 3.72, "JSON")
    arrow(ax, [(6.67, 3.5), (7.68, 3.5)], both=True)
    label(ax, 7.17, 3.82, "API kiểu\nOpenAI")

    box(ax, 4.0, 0.5, 2.3, 0.82, "80 tệp SQLite", "Dữ liệu và lược đồ", fill="white")
    box(ax, 6.6, 0.5, 2.3, 0.82, "Mô tả cột", "Tiếng Anh, theo ViBIRD", fill="white")
    arrow(ax, [(4.45, 0.93), (4.45, base - 0.02)], both=True)
    arrow(ax, [(6.1, 0.93), (6.1, base - 0.02)])
    save(fig, "hinh-4-visql-kien-truc")


def flow():
    fig, ax = canvas(10.6, 5.3)
    # Upper row: message, router, prompt, generation.
    box(ax, 1.15, 4.5, 2.0, 0.95, "Tin nhắn", "Kèm kiến thức ngoài\nnếu có", fill=BLUE)
    box(ax, 3.95, 4.5, 2.1, 0.95, "Định tuyến", "Nhận ý định,\nviết lại câu hỏi", fill=YELLOW)
    box(ax, 6.75, 4.5, 2.1, 0.95, "Tạo prompt", "Lược đồ, mô tả cột,\ncâu hỏi", fill=BLUE)
    box(ax, 9.45, 4.5, 1.9, 0.95, "Sinh SQL", "Gemma-SFT", fill=YELLOW)
    arrow(ax, [(2.17, 4.5), (2.88, 4.5)])
    arrow(ax, [(5.02, 4.5), (5.68, 4.5)])
    label(ax, 5.34, 4.72, "dữ liệu")
    arrow(ax, [(7.82, 4.5), (8.48, 4.5)])
    # Right column and the repair loop.
    box(ax, 9.45, 2.75, 1.9, 0.95, "Chạy SQL", "SQLite, chỉ đọc", fill=GRAY)
    arrow(ax, [(9.75, 4.0), (9.75, 3.25)])
    ax.add_patch(
        Polygon(
            [(5.75, 2.75), (6.75, 3.3), (7.75, 2.75), (6.75, 2.2)],
            closed=True, facecolor="white", edgecolor=NAVY, linewidth=1.2,
        )
    )
    ax.text(6.75, 2.75, "Cần sửa?", ha="center", va="center", fontsize=12, weight="bold")
    arrow(ax, [(8.48, 2.75), (7.78, 2.75)])
    arrow(ax, [(6.75, 3.32), (6.75, 3.65), (9.1, 3.65), (9.1, 4.0)])
    label(ax, 7.9, 3.83, "có, tối đa 2 lượt")
    # Lower row: answer and the conversational branch.
    box(ax, 6.75, 0.95, 2.1, 0.95, "Viết câu trả lời", "Từ các dòng\nkết quả", fill=YELLOW)
    arrow(ax, [(6.75, 2.18), (6.75, 1.45)])
    label(ax, 6.87, 1.83, "không", ha="left")
    box(ax, 3.95, 2.75, 2.1, 0.95, "Trả lời hội thoại", "Từ lược đồ và\nlịch sử", fill=YELLOW)
    arrow(ax, [(3.95, 4.0), (3.95, 3.25)])
    label(ax, 4.07, 3.63, "trò chuyện", ha="left")
    box(
        ax, 1.75, 0.95, 3.2, 1.15, "Hiển thị",
        "Câu trả lời, bảng kết quả,\ncâu SQL và cảnh báo", fill=GREEN, edge=GREEN_EDGE,
    )
    arrow(ax, [(5.68, 0.95), (3.38, 0.95)])
    arrow(ax, [(2.88, 2.75), (1.75, 2.75), (1.75, 1.55)])
    save(fig, "hinh-4-visql-luong-xu-ly")


if __name__ == "__main__":
    use_cambria()
    architecture()
    flow()
