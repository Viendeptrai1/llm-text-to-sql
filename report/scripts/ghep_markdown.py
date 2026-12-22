"""Join report/chuong/*.md and tai-lieu-tham-khao.md into report/bao-cao-hoan-chinh.md.

The chapter files are the source: edit them, then run `python3 report/scripts/ghep_markdown.py`.
`--check` only reports whether the combined file is up to date. The Word file is not touched.
"""

import sys
from pathlib import Path

REPORT = Path(__file__).resolve().parents[1]
TARGET = REPORT / "bao-cao-hoan-chinh.md"
PARTS = [
    "chuong/00a-phan-dau.md",
    "chuong/00-mo-dau.md",
    "chuong/01-tong-quan.md",
    "chuong/02-co-so-ly-thuyet.md",
    "chuong/03-du-lieu.md",
    "chuong/04-phuong-phap.md",
    "chuong/05-thuc-nghiem.md",
    "chuong/06-ung-dung.md",
    "chuong/07-ket-luan.md",
    "tai-lieu-tham-khao.md",
    "chuong/phu-luc.md",
]


def combined():
    texts = [(REPORT / name).read_text(encoding="utf-8").strip() for name in PARTS]
    text = "\n\n---\n\n".join(texts) + "\n"
    # Chapter files sit one folder deeper, so their figure paths start with ../
    return text.replace("](../hinh/", "](hinh/").replace('src="../hinh/', 'src="hinh/')


if __name__ == "__main__":
    text = combined()
    if "--check" in sys.argv[1:]:
        if text != TARGET.read_text(encoding="utf-8"):
            sys.exit("bao-cao-hoan-chinh.md khác với các tệp con")
        print("khớp")
    else:
        TARGET.write_text(text, encoding="utf-8")
        print("đã ghép", len(PARTS), "tệp")
