"""Build report/bao-cao-hoan-chinh.docx from the chapter content modules in this folder.

Run from the repo root: `python3 report/scripts/build_docx.py` (stdlib only; needs git, and pandoc for the
LaTeX equations).

The front matter (covers, review sheets, Lời cảm ơn, abbreviation list) and the page setup come from the
full-length DOCX at commit f1f2482 (before the 28/11/2026 shortening). Every chapter body, the abstract, the
reference list, the cached table of contents and the lists of figures and tables are replaced with what the
content modules produce. Word refreshes the table of contents and page numbers when the file is opened.
Chapter 4 uses the figures checked in under report/hinh/.
"""

import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import appendix_content  # noqa: E402
import ch1_content  # noqa: E402
import ch2_content  # noqa: E402
import ch3_content  # noqa: E402
import ch4_content  # noqa: E402
import ch5_content  # noqa: E402
import kl_content  # noqa: E402
import mo_dau_content  # noqa: E402
import references_content  # noqa: E402
from doc import Media  # noqa: E402
from wx import TNR, WEB_LINKS, ref_bookmark, runs  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
BASE_COMMIT = "f1f2482"
WORK = Path(tempfile.mkdtemp(prefix="build_docx_"))
UN = WORK / "un"
PARA = re.compile(r"<w:p>(?:(?!</w:p>).)*?</w:p>", re.S)

# 0. Base DOCX (full-length version, for front matter and styles) ------------
original = WORK / "base.docx"
original.write_bytes(subprocess.run(
    ["git", "-C", str(REPO), "show", f"{BASE_COMMIT}:report/bao-cao-hoan-chinh.docx"],
    check=True, capture_output=True).stdout)
zipfile.ZipFile(original).extractall(UN)
W = UN / "word"
x = (W / "document.xml").read_text(encoding="utf8")

# Front-matter wording fixed after the base was frozen: the university's current name
# and the lecturer titles.
RENAMES = {
    "SƯ PHẠM KỸ THUẬT": "CÔNG NGHỆ KỸ THUẬT",
    "Sư phạm Kỹ thuật": "Công nghệ Kỹ thuật",
    "GIÁO VIÊN": "GIẢNG VIÊN",
    "Giáo viên": "Giảng viên",
}
for old, new in RENAMES.items():
    x = x.replace(old, new)
# Acknowledgements and the references intro: plain sentences like the chapters.
for old, new in {
    "thiếu sót nhất định; nhóm rất mong": "thiếu sót nhất định. Nhóm rất mong",
    " — giảng viên hướng dẫn trực tiếp của đề tài.": ", giảng viên hướng dẫn trực tiếp của đề tài.",
    "góp ý sắc bén về phương pháp thực nghiệm, kiểm định thống kê cũng như cấu trúc trình bày khoa học, "
    "giúp nhóm hoàn thiện công trình một cách chặt chẽ và trung thực nhất.":
        "góp ý cho nhóm về phương pháp thực nghiệm, kiểm định thống kê và cách trình bày báo cáo.",
    "các công cụ huấn luyện, suy luận giúp thực nghiệm có thể tái lập minh bạch.":
        "các công cụ huấn luyện và suy luận mà đề tài sử dụng.",
    "Các tài liệu dưới đây được sắp xếp theo thứ tự bảng chữ cái theo họ tác giả đầu tiên và đã được "
    "đối chiếu thông tin xuất bản với bản gốc.":
        "@@DROP_PARAGRAPH@@",
}.items():
    assert x.count(old) == 1, old
    x = x.replace(old, new)
# The references need no intro line: drop the paragraph that held it.
x, n_drop = re.subn(r"<w:p>(?:(?!</w:p>).)*@@DROP_PARAGRAPH@@(?:(?!</w:p>).)*</w:p>", "", x, flags=re.S)
assert n_drop == 1, n_drop
core = UN / "docProps" / "core.xml"
text = core.read_text(encoding="utf8")
for old, new in RENAMES.items():
    text = text.replace(old, new)
core.write_text(text, encoding="utf8")

# The reviewer's name on the review sheet (the base left a dotted blank after the label).
REVIEWER = "PGS.TS. Hoàng Văn Dũng"
label = "Họ và tên Giảng viên phản biện: </w:t></w:r>"
blank = re.compile(r"(<w:t xml:space=\"preserve\">)\.{10,}(</w:t>)")
at = x.index(label) + len(label)
x = x[:at] + blank.sub(rf"\g<1>{REVIEWER}\g<2>", x[at:], count=1)

# Instructions to the reader about Word fields do not belong in the report.
x = re.sub(r"<w:p>(?:(?!</w:p>).)*?Khi mở bằng Microsoft Word(?:(?!</w:p>).)*?</w:p>", "", x, flags=re.S)

# Abbreviations the chapters no longer use (QLoRA itself is still cited).
for abbr in ("NF4", "FP16", "KTC 95%"):
    hit = x.find(f">{abbr}<")
    row_a = max(x.rfind("<w:tr ", 0, hit), x.rfind("<w:tr>", 0, hit))
    x = x[:row_a] + x[x.find("</w:tr>", hit) + len("</w:tr>"):]

# vLLM is a library name, not an acronym.
for old, new in {
    ">Virtual Large Language Model<": ">(tên riêng, không viết tắt)<",
    ">Động cơ phục vụ suy luận LLM hiệu năng cao (PagedAttention)<":
        ">Thư viện phục vụ suy luận LLM hiệu năng cao (PagedAttention)<",
}.items():
    assert x.count(old) == 1, old
    x = x.replace(old, new)

media = Media()
chapters = {
    "md": mo_dau_content.build(media),
    1: ch1_content.build(media),
    2: ch2_content.build(media),
    3: ch3_content.build(media),
    4: ch4_content.build(media),
    5: ch5_content.build(media),
    "kl": kl_content.build(media),
    "pl": appendix_content.build(media),
}
# (start heading, next heading) of each replaced part
TITLES = {
    "md": ("PHẦN 1: MỞ ĐẦU", "CHƯƠNG 1: TỔNG QUAN"),
    1: ("CHƯƠNG 1: TỔNG QUAN", "CHƯƠNG 2: CƠ SỞ"),
    2: ("CHƯƠNG 2: CƠ SỞ", "CHƯƠNG 3: PHƯƠNG PHÁP"),
    3: ("CHƯƠNG 3: PHƯƠNG PHÁP", "CHƯƠNG 4: THỰC NGHIỆM"),
    4: ("CHƯƠNG 4: THỰC NGHIỆM", "CHƯƠNG 5: ỨNG DỤNG"),
    5: ("CHƯƠNG 5: ỨNG DỤNG", "KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN"),
    "kl": ("KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", "DANH MỤC TÀI LIỆU THAM KHẢO"),
    "pl": (">PHỤ LỤC<", None),
}


def body_start(doc, title):
    pos = [m.start() for m in re.finditer(re.escape(title), doc)][-1]  # last hit = the heading, not the TOC
    return doc.rfind("<w:p>", 0, pos)


# 1. Bodies, last part first so earlier positions stay valid ---------------
old_bookmarks = {}
for n in ("pl", "kl", 5, 4, 3, 2, 1, "md"):
    a = body_start(x, TITLES[n][0])
    b = body_start(x, TITLES[n][1]) if TITLES[n][1] else x.rfind("<w:sectPr")
    assert "<w:sectPr" not in x[a:b], n
    old_bookmarks[n] = re.findall(r'w:bookmarkStart w:name="(_Toc\d+)"', x[a:b])
    x = x[:a] + chapters[n].xml() + x[b:]

# Tóm tắt: keep its title paragraph, replace the body up to the MỤC LỤC title.
abs_title = x.find(">TÓM TẮT<")
abs_a = x.find("</w:p>", abs_title) + len("</w:p>")
abs_b = x.rfind("<w:p>", 0, x.find(">MỤC LỤC<"))
x = x[:abs_a] + mo_dau_content.build_abstract() + x[abs_b:]

# 2. Table of contents (cached field result; Word refreshes it on open) -----
toc_s = x.find("<w:sdt>")
toc_e = x.find("</w:sdt>", toc_s)
block = x[toc_s:toc_e]
paras = PARA.findall(block)
anchor = {re.search(r'w:anchor="(_Toc\d+)"', p).group(1): p for p in paras if "w:anchor" in p}
templates = {1: anchor["_Toc37"], 2: anchor["_Toc38"], 3: anchor["_Toc39"]}
for n in ("md", 1, 2, 3, 4, 5, "kl", "pl"):
    old = [anchor[name] for name in old_bookmarks[n]]
    new = []
    for level, text, name in chapters[n].toc:
        t = re.sub(r'w:anchor="_Toc\d+"', f'w:anchor="{name}"', templates[level])
        t = re.sub(r"PAGEREF _Toc\d+", f"PAGEREF {name}", t)
        t = re.sub(r'(w:anchor="[^"]+"><w:r>(?:<w:rPr>.*?</w:rPr>)?<w:t xml:space="preserve">)[^<]*',
                   r"\g<1>" + text, t, count=1)
        new.append(t)
    # The first TOC line also opens the TOC field: carry that run over.
    field = re.search(r'<w:r><w:fldChar w:fldCharType="begin"[^>]*/><w:instrText[^>]*>TOC .*?</w:r>', old[0])
    if field:
        new[0] = new[0].replace("</w:pPr>", "</w:pPr>" + field.group(0), 1)
    i0 = block.find(old[0])
    i1 = block.find(old[-1]) + len(old[-1])
    block = block[:i0] + "".join(new) + block[i1:]
x = x[:toc_s] + block + x[toc_e:]


# 3. Lists of figures and tables --------------------------------------------
def list_entry(label, title):
    return ('<w:p><w:pPr><w:spacing w:after="80" w:before="40" w:line="320"/><w:ind w:left="1080" w:hanging="1080"/>'
            f'<w:jc w:val="both"/></w:pPr><w:r><w:rPr>{TNR}<w:b/><w:bCs/><w:color w:val="000000"/><w:sz w:val="24"/>'
            f'<w:szCs w:val="24"/></w:rPr><w:t xml:space="preserve">{label}  </w:t></w:r><w:r><w:rPr>{TNR}'
            '<w:color w:val="000000"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
            f'<w:t xml:space="preserve">{title}.</w:t></w:r></w:p>')


def replace_list(doc, head, next_head, prefix, chapter, numbers=None):
    s, e = doc.find(head), doc.find(next_head)
    region = doc[s:e]
    numbers = numbers or [str(chapter.number)]
    ps = [p for p in PARA.findall(region) if any(f">{prefix} {n}." in p for n in numbers)]
    if ps:
        i0, i1 = region.find(ps[0]), region.find(ps[-1]) + len(ps[-1])
    else:  # chapter had no entries: insert after the previous chapter's entries
        prev = [p for p in PARA.findall(region) if f">{prefix} {int(numbers[0]) - 1}." in p]
        if prev:
            i0 = i1 = region.find(prev[-1]) + len(prev[-1])
        else:  # no earlier chapter either: insert before the first entry
            i0 = i1 = region.find([p for p in PARA.findall(region) if f">{prefix} " in p][0])
    entries = chapter.figures if prefix == "Hình" else chapter.tables
    region = region[:i0] + "".join(list_entry(f"{prefix} {n}.", t) for n, t in entries) + region[i1:]
    return doc[:s] + region + doc[e:]


for n in (1, 2, 3, 4, 5):
    if chapters[n].figures:
        x = replace_list(x, "DANH MỤC HÌNH VẼ", "DANH MỤC BẢNG BIỂU", "Hình", chapters[n])
    x = replace_list(x, "DANH MỤC BẢNG BIỂU", "DANH MỤC KÝ HIỆU", "Bảng", chapters[n])
x = replace_list(x, "DANH MỤC BẢNG BIỂU", "DANH MỤC KÝ HIỆU", "Bảng", chapters["pl"], ["A", "B", "C", "D"])

# Abbreviation list: drop administrative and no-longer-used entries; DB becomes CSDL.
DROP = {"API", "CJK", "CNTT", "CPU", "CU", "EDA", "EOS", "GRPO", "GVHD", "GVPB", "JSON / JSONL", "LR", "MSSV",
        "OOM", "RL", "TLCN", "L0–L4"}
# New entries, each inserted after the row whose key is given (cells: key, English, Vietnamese).
ADD_AFTER = {"PEFT": ("PHTT", "Execution Feedback", "Phản hồi thực thi (phương pháp chính của đề tài)")}


def _with_texts(row, texts):
    """Copy of a table row with each cell's text replaced (formatting of the first run kept)."""
    cells = re.findall(r"<w:tc>.*?</w:tc>", row, re.S)
    out = row
    for cell, text in zip(cells, texts, strict=True):
        runs = list(re.finditer(r"(<w:t[^>]*>)([^<]*)(</w:t>)", cell))
        new = cell
        for i, m in enumerate(reversed(runs)):
            value = text if i == len(runs) - 1 else ""
            new = new[: m.start(2)] + escape(value) + new[m.end(2):]
        out = out.replace(cell, new, 1)
    return out
ab_s = x.find("DANH MỤC KÝ HIỆU")
ab_t0 = x.find("<w:tbl>", ab_s)
ab_t1 = x.find("</w:tbl>", ab_t0) + len("</w:tbl>")
ab_tbl = x[ab_t0:ab_t1]
kept = []
for row in re.findall(r"<w:tr[ >].*?</w:tr>", ab_tbl, re.S):
    first = re.search(r"<w:tc>.*?</w:tc>", row, re.S).group(0)
    key = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", first)).strip()
    if key in DROP:
        continue
    if key == "DB":
        row = row.replace(">DB<", ">CSDL<", 1)
    kept.append(row)
    if key in ADD_AFTER:
        kept.append(_with_texts(row, ADD_AFTER[key]))
dropped = len(re.findall(r"<w:tr[ >]", ab_tbl)) - len(kept) + len(ADD_AFTER)
assert dropped == len(DROP), dropped
head = ab_tbl[: ab_tbl.find("<w:tr")]
x = x[:ab_t0] + head + "".join(kept) + "</w:tbl>" + x[ab_t1:]

# References: replace the [n] paragraphs after the intro line.
ref_h = [m.start() for m in re.finditer("DANH MỤC TÀI LIỆU THAM KHẢO", x)][-1]
ref_end = x.rfind("<w:p>", 0, x.find(">PHỤ LỤC<", ref_h))
ref_region = x[ref_h:ref_end]
ref_paras = [p for p in PARA.findall(ref_region) if re.search(r'<w:t xml:space="preserve">\[\d+\] ', p)]
assert len(ref_paras) == 22, len(ref_paras)
r0, r1 = ref_region.find(ref_paras[0]), ref_region.find(ref_paras[-1]) + len(ref_paras[-1])
REF_PPR = ('<w:pPr><w:spacing w:after="100" w:before="40" w:line="300"/><w:ind w:left="480" w:hanging="480"/>'
           '<w:jc w:val="left"/></w:pPr>')
# Each entry carries a bookmark that the in-text citations link to (wx.runs); its arXiv id, DOI or URL
# links to the web.
WEB = re.compile(r"arXiv:(?P<arxiv>\d{4}\.\d{4,5})|DOI: (?P<doi>10\.\S+?)(?=\.?(?:\s|$))|(?P<url>https?://[^\s)]+)")
web_links = []  # (rId, url)


def ref_runs(text):
    out, pos = [], 0
    for m in WEB.finditer(text):
        url = (f"https://arxiv.org/abs/{m['arxiv']}" if m["arxiv"] else
               f"https://doi.org/{m['doi']}" if m["doi"] else m["url"])
        rid = f"rIdRefWeb{len(web_links) + 1}"
        web_links.append((rid, url))
        out.append(runs(text[pos:m.start()], sz=22, cite=False))
        out.append(f'<w:hyperlink r:id="{rid}" w:history="1">{runs(m.group(0), sz=22, cite=False)}</w:hyperlink>')
        pos = m.end()
    out.append(runs(text[pos:], sz=22, cite=False))
    return "".join(out)


new_refs = "".join(f'<w:p>{REF_PPR}<w:bookmarkStart w:id="{9000 + i}" w:name="{ref_bookmark(i)}"/>'
                   f"{ref_runs(f'[{i}] ' + r.replace('`', ''))}"
                   f'<w:bookmarkEnd w:id="{9000 + i}"/></w:p>'
                   for i, r in enumerate(references_content.REFERENCES, 1))
x = x[:ref_h] + ref_region[:r0] + new_refs + ref_region[r1:] + x[ref_end:]

# Leftover reference to a section that never existed.
x = x.replace(" (mục 4.4.6)", "")
(W / "document.xml").write_text(x, encoding="utf8")

# 4. Bullets: dash at level 1, plus at level 2, everywhere ------------------
num = (W / "numbering.xml").read_text(encoding="utf8")


def dash(match):
    lvl = match.group(0)
    char = "+" if 'w:ilvl="1"' in lvl else "-"
    lvl = re.sub(r'<w:lvlText w:val="[^"]*"/>', f'<w:lvlText w:val="{char}"/>', lvl)
    lvl = re.sub(r"<w:rPr>.*?</w:rPr>", "", lvl)
    return lvl.replace("</w:lvl>", '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" '
                                   'w:cs="Times New Roman" w:hint="default"/></w:rPr></w:lvl>')


num = re.sub(r'<w:lvl [^>]*>(?:(?!</w:lvl>).)*?<w:numFmt w:val="bullet"/>(?:(?!</w:lvl>).)*</w:lvl>', dash, num,
             flags=re.S)
(W / "numbering.xml").write_text(num, encoding="utf8")

# 5. Media and relationships ---------------------------------------------------
rels_path = W / "_rels" / "document.xml.rels"
rels = rels_path.read_text(encoding="utf8")
used = set(re.findall(r'r:embed="(rId\d+)"', x)) | {f[0] for f in media.files}
for rid, target in re.findall(r'Id="(rId\d+)" Type="[^"]+/image" Target="(media/[^"]+)"', rels):
    if rid not in used:
        rels = re.sub(rf'<Relationship Id="{rid}" [^>]*/>', "", rels)
        (W / target).unlink()
for rid, target, source in media.files:
    shutil.copy(source, W / target)
    rels = rels.replace("</Relationships>",
                        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                        f'relationships/image" Target="{target}"/></Relationships>')
for rid, url in web_links + WEB_LINKS:
    rels = rels.replace("</Relationships>",
                        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                        f'relationships/hyperlink" Target="{escape(url)}" TargetMode="External"/></Relationships>')
rels_path.write_text(rels, encoding="utf8")

# 6. Zip -------------------------------------------------------------------
out = REPO / "report" / "bao-cao-hoan-chinh.docx"
out.unlink(missing_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for path in sorted(UN.rglob("*")):
        if path.is_file():
            z.write(path, path.relative_to(UN).as_posix())
shutil.rmtree(WORK)
n_tables = sum(len(c.tables) for c in chapters.values())
n_figures = sum(len(c.figures) for c in chapters.values())
print(f"wrote {out.relative_to(REPO)}: {n_tables} tables, {n_figures} figures, "
      f"{len(references_content.REFERENCES)} references")
