"""Draw the method diagrams of chapter 3 as plain flowcharts in the thesis typeface.

    uv run --group eda python report/hinh/ve_so_do.py

Writes hinh-3-1-kien-truc-he-thong.png, hinh-3-2-vong-lap-phan-hoi.png and
hinh-3-3-chan-doan-phan-hoi.png (300 DPI) next to this file.

All three share one visual language: black outlines on white, square boxes for steps,
diamonds for decisions, rounded boxes for start and end, dashed boxes for annotations,
light gray only for the steps that call the model. Text uses the report's terms
(Bảng 3.1 state names, đầu vào D, gợi ý giá trị, gợi ý lược đồ).
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parent


def canvas(width, height):
    fig, ax = plt.subplots(figsize=(width, height))
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.set_axis_off()
    return fig, ax


def save(fig, name):
    """Write the PNG cropped to what is drawn (the empty axes area is not kept)."""
    from matplotlib.transforms import Bbox

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    ax = fig.axes[0]
    boxes = [a.get_window_extent(renderer) for a in [*ax.patches, *ax.texts, *ax.lines]]
    content = Bbox.union(boxes).transformed(fig.dpi_scale_trans.inverted()).padded(0.08)
    fig.savefig(OUT / f"{name}.png", dpi=300, bbox_inches=content, facecolor="white")
    plt.close(fig)


SERIF = "Times New Roman"
MONO = "Courier New"
INK = "#000000"
SHADE = "#E6E6E6"
LW = 0.9


def _rect(ax, x, y, w, h, text, fill="white", size=11, rounded=False):
    style = "round,pad=0,rounding_size=0.18" if rounded else "square,pad=0"
    ax.add_patch(
        FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle=style,
            facecolor=fill,
            edgecolor=INK,
            linewidth=LW,
        )
    )
    ax.text(x, y, text, ha="center", va="center", fontsize=size, family=SERIF, linespacing=1.25)


def _diamond(ax, x, y, hw, hh, text, size=11):
    ax.add_patch(
        plt.Polygon(
            [(x - hw, y), (x, y + hh), (x + hw, y), (x, y - hh)],
            closed=True,
            facecolor="white",
            edgecolor=INK,
            linewidth=LW,
        )
    )
    ax.text(x, y, text, ha="center", va="center", fontsize=size, family=SERIF, linespacing=1.2)


def _line(ax, xs, ys, head=True, dotted=False):
    """Orthogonal connector through the given points, with an arrowhead at the end."""
    style = (0, (1.5, 2)) if dotted else "-"
    ax.plot(xs[:-1] + [xs[-1]], ys, color=INK, linewidth=LW, linestyle=style, solid_capstyle="butt")
    if head:
        ax.add_patch(
            FancyArrowPatch(
                (xs[-2], ys[-2]),
                (xs[-1], ys[-1]),
                arrowstyle="-|>",
                mutation_scale=11,
                color=INK,
                linewidth=0,
                shrinkA=0,
                shrinkB=0,
            )
        )


def _label(ax, x, y, text, ha="left", size=10, italic=False):
    ax.text(
        x,
        y,
        text,
        ha=ha,
        va="center",
        fontsize=size,
        family=SERIF,
        style="italic" if italic else "normal",
        linespacing=1.2,
    )


def _note(ax, x, y, w, h, title, rows, size=10):
    """Dashed annotation box: a title line, then (code, text) rows."""
    ax.add_patch(
        FancyBboxPatch(
            (x, y - h),
            w,
            h,
            boxstyle="square,pad=0",
            facecolor="white",
            edgecolor=INK,
            linewidth=0.7,
            linestyle=(0, (4, 2)),
        )
    )
    ax.text(
        x + 0.12,
        y - 0.2,
        title,
        ha="left",
        va="center",
        fontsize=size,
        family=SERIF,
        style="italic",
    )
    yy = y - 0.4
    for code, text in rows:
        if code:
            ax.text(x + 0.12, yy, code, ha="left", va="top", fontsize=size - 0.5, family=MONO)
        ax.text(
            x + (0.95 if code else 0.12),
            yy,
            text,
            ha="left",
            va="top",
            fontsize=size,
            family=SERIF,
            linespacing=1.2,
        )
        yy -= 0.2 + 0.19 * text.count("\n") + 0.12


INPUT = "Đầu vào D: câu hỏi, kiến thức ngoài,\nlược đồ, mô tả cột"
MESSAGE = "Tạo thông điệp phản hồi (kết quả,\nbằng chứng, gợi ý giá trị và lược đồ)"


def _frame(ax, x0, y0, x1, y1, title):
    """Light dashed group frame with an italic title above its top-left corner."""
    ax.add_patch(
        FancyBboxPatch(
            (x0, y0),
            x1 - x0,
            y1 - y0,
            boxstyle="square,pad=0",
            facecolor="none",
            edgecolor="#777777",
            linewidth=0.6,
            linestyle=(0, (5, 3)),
        )
    )
    _label(ax, x0 + 0.05, y1 + 0.17, title, size=11, italic=True)


def _listbox(ax, x, y, w, h, title, items, size=10.5):
    """Solid box with a centered title and left-aligned items."""
    ax.add_patch(
        FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle="square,pad=0",
            facecolor="white",
            edgecolor=INK,
            linewidth=LW,
        )
    )
    ax.text(
        x,
        y + h / 2 - 0.3,
        title,
        ha="center",
        va="center",
        fontsize=11,
        family=SERIF,
        linespacing=1.2,
    )
    yy = y + h / 2 - 0.72
    for item in items:
        ax.text(
            x - w / 2 + 0.15, yy, "– " + item, ha="left", va="center", fontsize=size, family=SERIF
        )
        yy -= 0.29


def architecture():
    """Hình 3.1: data, inference with execution feedback, SFT, and evaluation."""
    fig, ax = canvas(11.4, 12.9)
    cx, w = 3.8, 3.6  # inference column
    right = cx + w / 2

    # Data.
    _frame(ax, 0.15, 11.15, 8.8, 12.2, "Dữ liệu")
    _rect(ax, 1.45, 11.67, 2.3, 0.75, "CSDL SQLite của BIRD")
    _rect(ax, 4.0, 11.67, 2.3, 0.75, "Mô tả cột\n(tệp CSV của BIRD)")
    _rect(ax, 7.2, 11.67, 2.9, 0.75, "ViBIRD: câu hỏi tiếng Việt,\nkiến thức ngoài, SQL chuẩn")

    # Inference.
    _rect(
        ax,
        cx,
        10.2,
        w,
        1.0,
        "Dựng prompt (đầu vào D)\nlược đồ CREATE TABLE, mô tả cột,\nkiến thức ngoài, câu hỏi",
    )
    _line(ax, [4.0, 4.0], [11.295, 10.7])
    _line(ax, [6.3, 6.3, right], [11.295, 10.35, 10.35])
    _label(ax, 6.4, 10.85, "câu hỏi, kiến thức ngoài", size=9.5)
    _line(ax, [cx, cx], [9.7, 9.25])
    _rect(
        ax,
        cx,
        8.75,
        w,
        1.0,
        "LLM mở, phục vụ qua vLLM\nQwen2.5-Coder-7B, Gemma 4 E4B\n(giải mã tham lam)",
        fill=SHADE,
    )
    _line(ax, [cx, cx], [8.25, 7.875])
    _rect(ax, cx, 7.6, w, 0.55, "Tách câu SQL từ câu trả lời")
    _line(ax, [cx, cx], [7.325, 6.975])
    _rect(ax, cx, 6.6, w, 0.75, "Thực thi trên SQLite\n(chỉ đọc, giới hạn 30 s)")
    _line(ax, [cx, cx], [6.225, 5.225])
    _rect(
        ax,
        cx,
        4.85,
        w,
        0.75,
        "Chọn câu SQL nộp\n(lần chạy được gần nhất nếu lần cuối lỗi)",
        size=10.5,
    )

    # Direction 1: execution feedback.
    px, py, pw, ph = 7.2, 6.45, 2.5, 2.1
    _listbox(
        ax,
        px,
        py,
        pw,
        ph,
        "Hướng 1: phản hồi\nthực thi (PHTT)",
        [
            "phân loại trạng thái",
            "kiểm tra kết quả đáng ngờ",
            "chẩn đoán nguyên nhân",
            "gợi ý giá trị, gợi ý lược đồ",
            "tạo thông điệp phản hồi",
        ],
    )
    _line(ax, [right, px - pw / 2], [6.6, 6.6])
    _line(ax, [px, px, right], [py + ph / 2, 8.5, 8.5])
    _label(ax, (right + px) / 2, 8.62, "thông điệp", ha="center", size=9.5)
    _label(ax, px + 0.1, 7.95, "tối đa $R$ = 2 vòng", size=9.5)
    _line(ax, [px, px, right], [py - ph / 2, 4.85, 4.85])
    _label(ax, px - 0.1, 5.0, "dừng", ha="right", size=9.5)

    # Direction 2: supervised fine-tuning.
    sx, sw = 9.9, 2.45
    _frame(ax, 8.55, 7.75, 11.25, 10.9, "Hướng 2: SFT")
    _line(ax, [8.65, 10.8, 10.8], [11.67, 11.67, 10.725])
    _rect(ax, sx, 10.15, sw, 1.15, "Dữ liệu SFT\n8.162 mẫu huấn luyện\n551 mẫu kiểm định")
    _line(ax, [sx, sx], [9.575, 9.2])
    _rect(
        ax,
        sx,
        8.55,
        sw,
        1.3,
        "Huấn luyện QLoRA\nNF4, hạng LoRA 16,\n2 epoch; chọn checkpoint\n"
        "theo EX trên tập kiểm định",
        fill=SHADE,
        size=10.5,
    )
    _line(ax, [sx - sw / 2, right], [9.0, 9.0])
    _label(ax, (right + sx - sw / 2) / 2, 9.12, "nạp adapter", ha="center", size=9.5)

    # Databases feed the prompt (schema), the executor and the scorer.
    bus = 1.45
    _line(ax, [bus, bus, cx - w / 2], [11.295, 10.2, 10.2])
    _line(ax, [bus, bus, cx - w / 2], [10.2, 6.6, 6.6])
    _line(ax, [bus, bus, cx - w / 2], [6.6, 3.6, 3.6])
    for yy in (10.2, 6.6):
        ax.plot([bus], [yy], marker="o", markersize=3.2, color=INK)
    _label(ax, bus - 0.1, 10.35, "lược đồ", ha="right", size=9.5)

    # Evaluation.
    _frame(ax, 1.85, 2.05, 8.65, 4.12, "Đánh giá")
    _line(ax, [cx, cx], [4.475, 4.0])
    _rect(
        ax,
        cx,
        3.6,
        w,
        0.8,
        "Chấm EX: so tập dòng của SQL dự đoán\nvà SQL chuẩn (cùng hàm thực thi)",
        size=10.5,
    )
    _line(ax, [cx, cx], [3.2, 2.88])
    _rect(ax, cx, 2.55, w, 0.6, "Khoảng tin cậy Wilson 95%, McNemar", size=10.5)
    _rect(
        ax,
        7.2,
        3.1,
        2.5,
        0.95,
        "Nhật ký thô: prompt,\ncâu trả lời, token,\ntrạng thái, gợi ý",
        size=10.5,
    )
    _line(ax, [8.1, 8.1], [py - ph / 2, 3.575], head=False, dotted=True)
    save(fig, "hinh-3-1-kien-truc-he-thong")


def feedback_loop():
    """Hình 3.2: the repair loop of Thuật toán 3.1."""
    fig, ax = canvas(10, 9.6)
    cx, w = 3.0, 3.6
    loop_x, bus_x = 0.55, 9.0

    _rect(ax, cx, 9.15, w, 0.7, INPUT, rounded=True)
    _line(ax, [cx, cx], [8.8, 8.38])
    _rect(ax, cx, 8.1, w, 0.55, "Mô hình sinh câu SQL", fill=SHADE)
    _line(ax, [cx, cx], [7.82, 7.43])
    _rect(ax, cx, 7.15, w, 0.55, "Thực thi trên SQLite (chỉ đọc, 30 s)")
    _line(ax, [cx, cx], [6.87, 6.42])

    _diamond(ax, cx, 5.8, 1.45, 0.62, "Trạng thái\nthực thi?")
    _line(ax, [cx + 1.45, bus_x, bus_x], [5.8, 5.8, 1.375])
    _label(ax, cx + 1.6, 5.95, "ok", size=9.5)
    _label(ax, cx - 0.12, 4.95, "error, timeout,\nempty, null", ha="right", size=9.5)
    d3y = 4.3
    _line(ax, [cx, cx], [5.18, d3y + 0.47])
    _diamond(ax, cx, d3y, 1.0, 0.47, "$r < R$ ?", size=11.5)
    _line(ax, [cx + 1.0, bus_x], [d3y, d3y], head=False)
    ax.plot([bus_x], [d3y], marker="o", markersize=3.2, color=INK)
    _label(ax, cx + 1.12, d3y + 0.15, "không", size=9.5)

    _line(ax, [cx, cx], [d3y - 0.47, 3.53])
    _label(ax, cx + 0.1, 3.67, "có", size=9.5)
    _rect(
        ax,
        cx,
        3.15,
        w,
        0.75,
        "Tạo thông điệp phản hồi (kết quả,\ngợi ý giá trị và lược đồ)",
        size=10.5,
    )
    _line(ax, [cx, cx], [2.77, 2.38])
    _rect(ax, cx, 2.1, w, 0.55, "Mô hình sửa câu SQL", fill=SHADE)
    _line(ax, [cx, cx], [1.82, 1.42])
    _diamond(ax, cx, 0.9, 1.35, 0.52, "SQL mới,\nchưa từng thử?", size=10.5)
    _line(ax, [cx - 1.35, loop_x, loop_x, cx - w / 2], [0.9, 0.9, 7.15, 7.15])
    _label(ax, cx - 1.47, 1.05, "có", ha="right", size=9.5)
    _label(ax, loop_x + 0.1, d3y, "$r \\leftarrow r + 1$", size=11)
    _line(ax, [cx + 1.35, 7.1], [0.9, 0.9])
    _label(ax, cx + 1.47, 1.05, "không", size=9.5)
    _rect(
        ax,
        8.2,
        0.9,
        2.2,
        0.95,
        "Nộp câu SQL\n(lần chạy được gần nhất\nnếu lần cuối lỗi)",
        size=10.5,
        rounded=True,
    )

    _line(ax, [cx + w / 2, 4.95], [3.15, 3.15], head=False, dotted=True)
    _note(
        ax,
        4.95,
        3.95,
        3.95,
        1.72,
        "Nội dung thông điệp:",
        [
            ("error", "lỗi SQLite nguyên văn, gợi ý lược đồ"),
            ("timeout", "báo vượt giới hạn thời gian"),
            ("empty", "báo 0 dòng, gợi ý giá trị"),
            ("null", "báo toàn NULL, gợi ý giá trị"),
        ],
    )
    save(fig, "hinh-3-2-vong-lap-phan-hoi")


def diagnostic_loop():
    """Hình 3.3: execution feedback with cause diagnosis and suspect-result checks."""
    fig, ax = canvas(10, 11.2)
    cx, w = 3.0, 3.6  # main column
    loop_x, bus_x = 0.55, 9.0

    _rect(
        ax,
        cx,
        10.75,
        w,
        0.7,
        "Đầu vào D: câu hỏi, kiến thức ngoài,\nlược đồ, mô tả cột",
        rounded=True,
    )
    _line(ax, [cx, cx], [10.4, 9.98])
    _rect(ax, cx, 9.7, w, 0.55, "Mô hình sinh câu SQL", fill=SHADE)
    _line(ax, [cx, cx], [9.42, 9.03])
    _rect(ax, cx, 8.75, w, 0.55, "Thực thi trên SQLite (chỉ đọc, 30 s)")
    _line(ax, [cx, cx], [8.47, 8.02])

    # D1: execution state (Bảng 3.1).
    _diamond(ax, cx, 7.4, 1.45, 0.62, "Trạng thái\nthực thi?")
    d2x = 6.6
    _line(ax, [cx + 1.45, d2x - 1.3], [7.4, 7.4])
    _label(ax, cx + 1.6, 7.55, "ok", size=9.5)
    _diamond(ax, d2x, 7.4, 1.3, 0.62, "Kết quả\nđáng ngờ?")
    _label(ax, cx - 0.12, 6.47, "error, timeout,\nempty, null", ha="right", size=9.5)

    # D3: rounds left?  Reached from D1 (failing state) and from D2 ("có").
    d3y = 5.55
    _line(ax, [cx, cx], [6.78, d3y + 0.47])
    _line(ax, [d2x, d2x, cx], [6.78, 6.3, 6.3], head=False)
    ax.plot([cx], [6.3], marker="o", markersize=3.2, color=INK)
    _label(ax, d2x + 0.1, 6.55, "có", size=9.5)
    _diamond(ax, cx, d3y, 1.0, 0.47, "$r < R$ ?", size=11.5)

    # Stop paths join one bus on the right and end at the submission.
    _line(ax, [d2x + 1.3, bus_x, bus_x], [7.4, 7.4, 1.675])
    _label(ax, d2x + 1.42, 7.55, "không", size=9.5)
    _line(ax, [cx + 1.0, bus_x], [d3y, d3y], head=False)
    ax.plot([bus_x], [d3y], marker="o", markersize=3.2, color=INK)
    _label(ax, cx + 1.12, d3y + 0.15, "không", size=9.5)

    # Repair round.
    _line(ax, [cx, cx], [d3y - 0.47, 4.83])
    _label(ax, cx + 0.1, 4.97, "có", size=9.5)
    _rect(ax, cx, 4.55, w, 0.55, "Chẩn đoán nguyên nhân")
    _line(ax, [cx, cx], [4.27, 3.88])
    _rect(ax, cx, 3.5, w, 0.75, MESSAGE, size=10.5)
    _line(ax, [cx, cx], [3.12, 2.73])
    _rect(ax, cx, 2.45, w, 0.55, "Mô hình sửa câu SQL", fill=SHADE)
    _line(ax, [cx, cx], [2.17, 1.72])
    _diamond(ax, cx, 1.2, 1.35, 0.52, "SQL mới,\nchưa từng thử?", size=10.5)
    _line(ax, [cx - 1.35, loop_x, loop_x, cx - w / 2], [1.2, 1.2, 8.75, 8.75])
    _label(ax, cx - 1.47, 1.35, "có", ha="right", size=9.5)
    _label(ax, loop_x + 0.1, d3y, "$r \\leftarrow r + 1$", size=11)
    _line(ax, [cx + 1.35, 7.1], [1.2, 1.2])
    _label(ax, cx + 1.47, 1.35, "không", size=9.5)
    _rect(
        ax,
        8.2,
        1.2,
        2.2,
        0.95,
        "Nộp câu SQL\n(lần chạy được gần nhất\nnếu lần cuối lỗi)",
        size=10.5,
        rounded=True,
    )

    # Annotations: what each check looks for.
    _line(ax, [d2x, d2x], [8.02, 8.42], head=False, dotted=True)
    _note(
        ax,
        5.0,
        9.5,
        3.25,
        1.0,
        "Đáng ngờ khi:",
        [
            (
                "",
                "(i) kết quả chỉ là một số 0, hoặc\n(ii) lọc theo hằng chuỗi tiếng Việt\n"
                "     không có trong cột",
            ),
        ],
    )
    _line(ax, [cx + w / 2, 5.0], [4.55, 4.55], head=False, dotted=True)
    _note(
        ax,
        5.0,
        5.0,
        3.75,
        2.25,
        "Nguyên nhân được chẩn đoán:",
        [
            ("error", "hàm không có trong SQLite, tên có\nkhoảng trắng, cú pháp của hệ khác"),
            ("timeout", "phép nối thiếu điều kiện,\ntruy vấn con tương quan"),
            ("empty", "phép nối hoặc điều kiện lọc\nloại hết mọi dòng"),
            ("null", "hàm gộp trên 0 dòng, chia cho 0"),
        ],
    )
    save(fig, "hinh-3-3-chan-doan-phan-hoi")


if __name__ == "__main__":
    plt.rcParams["mathtext.fontset"] = "stix"  # Times-like italic r, R
    architecture()
    feedback_loop()
    diagnostic_loop()
