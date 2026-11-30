"""Write report/chuong/*.md, bao-cao-hoan-chinh.md and muc-luc.md from the same content modules that built the DOCX.

A Markdown `Chapter` replaces doc.Chapter before the content modules are imported, so the prose, tables and
numbering are exactly those of the Word file. Front matter that is not in the content modules (Lời cảm ơn, the
abbreviation list) is read back from the committed DOCX with pandoc; the references come from
references_content.py.

Run from the repo root: `python3 report/scripts/build_markdown.py` (needs pandoc on PATH; no other dependency).
Chapter 4 charts are copied from notebooks/benchmark/figures/report/ when that folder exists (notebook 14);
otherwise the copies already in report/hinh/ are used.
"""

import re
import shutil
import subprocess
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REPORT = REPO / "report"
HINH = REPORT / "hinh"
sys.path.insert(0, str(HERE))

EQUATIONS = {
    2: [
        r"P\left(x_1,\ldots,x_T\right) = \prod_{t=1}^{T} P_\theta\left(x_t \mid x_{<t}\right)",
        r"\hat{x}_t = \operatorname*{arg\,max}_{v \in V} P_\theta\left(v \mid x_{<t}\right)",
        r"W = W_0 + \frac{\alpha}{r} BA",
        r"\mathcal{L}(\varphi) = -\frac{1}{\sum_{i \in \mathcal{B}} |T_i|} \sum_{i \in \mathcal{B}} \sum_{t \in T_i}"
        r" \log P_{\theta_0,\varphi}\left(y_{i,t} \mid x_i, y_{i,<t}\right)",
        r"\mathrm{EX}(\hat{y}, y, D) = \mathbb{1}\left[\mathrm{exec}(\hat{y}, D)\ \text{chạy được} \wedge"
        r" \mathrm{set}(\mathrm{exec}(\hat{y}, D)) = \mathrm{set}(\mathrm{exec}(y, D))\right]",
        r"\text{Soft F1} = \frac{2PR}{P + R}",
        r"\frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}",
        r"p = \min\left(1;\ 2\sum_{i=0}^{\min(b,c)} \binom{b+c}{i}\, 0{,}5^{\,b+c}\right)",
    ],
    4: [r"d_{\mathrm{TV}}(P,Q) = \frac{1}{2}\sum_{c} \left|P(c) - Q(c)\right|"],
}

# Figure files copied into report/hinh so the Markdown is self-contained (chapter 4 charts live in a gitignored
# notebook folder, the loss curve in the scratchpad).
FIGURE_NAMES = {
    "model_selection_tune.png": "hinh-4-1-chon-mo-hinh-tune.png",
    "feedback_design_tune.png": "hinh-4-2-thiet-ke-phan-hoi-tune.png",
    "final_table_d_h.png": "hinh-4-3-bang-cuoi-dev.png",
    "fewshot_d.png": "hinh-4-4-fewshot-dev.png",
    "repairs_by_status_d.png": "hinh-4-6-sua-theo-trang-thai.png",
    "difficulty_d_h.png": "hinh-4-7-do-kho.png",
    "language_gap_d.png": "hinh-4-8-viet-anh.png",
    "cost_d.png": "hinh-4-9-chi-phi.png",
}


def inline(text):
    """Convert the DOCX builder markup to Markdown: _{sub} and ^{sup} become HTML; the rest is already Markdown."""
    text = re.sub(r"_\{([^}]*)\}", r"<sub>\1</sub>", text)
    return re.sub(r"\^\{([^}]*)\}", r"<sup>\1</sup>", text)


def cell(text, bold=False):
    text = inline(str(text)).replace("|", r"\|").replace("\n", "<br>")
    return f"**{text}**" if bold and text.strip() else text


class Chapter:
    def __init__(self, number, bookmark_names, media):
        self.number = number
        self.out, self.toc, self.tables, self.figures = [], [], [], []
        self.labels = {}
        self.eqs = list(EQUATIONS.get(number, []))

    def H(self, level, text):
        self.out.append("#" * level + " " + text)
        self.toc.append((level, text))

    def P(self, text, **kw):
        self.out.append(inline(text))

    def B(self, *items):
        self.out.append("\n".join("- " + inline(i) for i in items))

    def Q(self, text):
        self.out.append("> " + inline(text))

    def EQ(self, omml):
        self.out.append("$$\n" + self.eqs.pop(0) + "\n$$")

    def CODE(self, text):
        self.out.append("```text\n" + text.rstrip() + "\n```")

    def ALG(self, title, inputs, lines):
        self.out.append(f"**{title}**\n\n{inputs}\n\n```text\n" + "\n".join(lines) + "\n```")

    def T(self, key, title, header, rows, widths, align, notes=None, bold_rows=(), num=None, sz=None):
        num = num or f"{self.number}.{len(self.tables) + 1}"
        self.labels[f"T:{key}"] = num
        marks = {"l": ":---", "c": ":---:", "r": "---:"}
        lines = [f"**Bảng {num}.** {inline(title)}", "",
                 "| " + " | ".join(cell(h) for h in header) + " |",
                 "|" + "|".join(marks[a] for a in align) + "|"]
        for k, row in enumerate(rows):
            lines.append("| " + " | ".join(cell(v, k in bold_rows) for v in row) + " |")
        if notes:
            lines += ["", f"*{inline(notes)}*"]
        self.out.append("\n".join(lines))
        self.tables.append((num, title))

    def F(self, key, source, title, width_cm=16.0):
        num = f"{self.number}.{len(self.figures) + 1}"
        self.labels[f"F:{key}"] = num
        source = Path(source)
        name = FIGURE_NAMES.get(source.name, source.name)
        target = HINH / name
        if source.parent != HINH and source.exists():
            shutil.copyfile(source, target)
        elif not target.exists():
            raise FileNotFoundError(f"{source} (run notebook 14 to draw the chapter 4 charts)")
        self.out.append(f"![Hình {num}. {title}](HINH/{name})\n\n*Hình {num}. {inline(title)}*")
        self.figures.append((num, title))

    def md(self, hinh_prefix):
        text = "\n\n".join(self.out)

        def sub(match):
            return self.labels[match.group(1)]

        text = re.sub(r"\{([TF]:[a-z0-9_]+)\}", sub, text)
        return text.replace("](HINH/", f"]({hinh_prefix}") + "\n"


sys.modules["doc"] = types.SimpleNamespace(Chapter=Chapter, Media=lambda *a, **k: None)

import appendix_content  # noqa: E402
import ch1_content  # noqa: E402
import ch2_content  # noqa: E402
import ch3_content  # noqa: E402
import ch4_content  # noqa: E402
import ch5_content  # noqa: E402
import kl_content  # noqa: E402
import mo_dau_content  # noqa: E402
import references_content  # noqa: E402

mo_dau_content.para = lambda text, **kw: inline(text) + "\n\n"

# Front matter read back from the DOCX.
gfm = subprocess.run(["pandoc", "-t", "gfm", "--wrap=none", str(REPORT / "bao-cao-hoan-chinh.docx")],
                     capture_output=True, text=True, check=True).stdout


def section(start, end):
    i = gfm.index(start)
    j = gfm.index(end, i + len(start))
    return gfm[i + len(start):j].strip()


thanks = section("**LỜI CẢM ƠN**", "**TÓM TẮT**")
abbrev = section("**DANH MỤC KÝ HIỆU VÀ CHỮ VIẾT TẮT**", "# **PHẦN 1: MỞ ĐẦU**")


def clean(md):
    md = re.sub(r"<span[^>]*>|</span>", "", md)
    md = re.sub(r"^(#+\s*)", "", md, flags=re.M)
    md = re.sub(r"\\\n", "\n", md)
    md = md.replace(r"\[", "[").replace(r"\]", "]")
    return re.sub(r"\n{3,}", "\n\n", md).strip()


thanks, abbrev = clean(thanks), clean(abbrev)

FILES = [
    ("00-mo-dau.md", mo_dau_content.build(None)),
    ("01-tong-quan.md", ch1_content.build(None)),
    ("02-co-so-ly-thuyet.md", ch2_content.build(None)),
    ("03-phuong-phap.md", ch3_content.build(None)),
    ("04-thuc-nghiem.md", ch4_content.build(None)),
    ("05-ung-dung.md", ch5_content.build(None)),
    ("06-ket-luan.md", kl_content.build(None)),
    ("phu-luc.md", appendix_content.build(None)),
]

front = ("# LỜI CẢM ƠN\n\n" + thanks + "\n\n# TÓM TẮT\n\n" + mo_dau_content.build_abstract().strip()
         + "\n\n# DANH MỤC KÝ HIỆU VÀ CHỮ VIẾT TẮT\n\n" + abbrev + "\n")
references = ("# DANH MỤC TÀI LIỆU THAM KHẢO\n\n" + references_content.INTRO + "\n\n"
              + "\n\n".join(f"[{i}] {r}" for i, r in enumerate(references_content.REFERENCES, 1)) + "\n")

chuong = REPORT / "chuong"
(chuong / "00a-phan-dau.md").write_text(front, encoding="utf-8")
for name, c in FILES:
    (chuong / name).write_text(c.md("../hinh/"), encoding="utf-8")
(REPORT / "tai-lieu-tham-khao.md").write_text(references, encoding="utf-8")

# Combined file: chapters in DOCX order, references before the appendix.
parts = [front] + [c.md("hinh/") for name, c in FILES if name != "phu-luc.md"] + [references, FILES[-1][1].md("hinh/")]
(REPORT / "bao-cao-hoan-chinh.md").write_text("\n\n---\n\n".join(p.strip() for p in parts) + "\n", encoding="utf-8")

# Table of contents with links to the chapter files.
toc = ["# Mục lục báo cáo", "",
       "Mục lục của [bao-cao-hoan-chinh.docx](bao-cao-hoan-chinh.docx). Mỗi chương có bản Markdown trong "
       "[chuong/](chuong/), sinh từ cùng nội dung với bản Word; bản ghép đủ ở "
       "[bao-cao-hoan-chinh.md](bao-cao-hoan-chinh.md).", "",
       "- [Lời cảm ơn, Tóm tắt, Danh mục ký hiệu và chữ viết tắt](chuong/00a-phan-dau.md)"]
n_tables = n_figures = 0
for name, c in FILES:
    for level, text in c.toc:
        indent = "  " * (level - 1)
        toc.append(f"{indent}- [{text}](chuong/{name})" if level == 1 else f"{indent}- " + re.sub(r"^(\d+)\. ", r"\1\\. ", text))
    n_tables += len(c.tables)
    n_figures += len(c.figures)
    if name == "06-ket-luan.md":
        toc.append("- [Danh mục tài liệu tham khảo](tai-lieu-tham-khao.md)")
toc += ["", "## Danh mục bảng", ""]
toc += [f"- Bảng {num}. {title}" for _, c in FILES for num, title in c.tables]
toc += ["", "## Danh mục hình", ""]
toc += [f"- Hình {num}. {title}" for _, c in FILES for num, title in c.figures]
(REPORT / "muc-luc.md").write_text("\n".join(toc) + "\n", encoding="utf-8")
print("tables", n_tables, "figures", n_figures)
