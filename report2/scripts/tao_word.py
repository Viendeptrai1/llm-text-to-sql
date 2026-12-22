"""Build report2/bao-cao-hoan-chinh.docx from report2/bao-cao-hoan-chinh.md.

Run: uv run --no-project --with python-docx python report2/scripts/tao_word.py
Needs pandoc. The cover, review forms, styles, headers and page setup come from khung-bao-cao.docx
(front matter of the previous Word version). Everything else is generated, so edit the Markdown,
not the Word file. The tables of contents are Word fields: after saving, the script opens the file in
Microsoft Word (AppleScript), updates them, saves and closes only that file. If Word is missing or
the report itself is open in Word, it skips that step; then press Cmd+A then F9 in Word, and save.
"""

import copy
import json
import re
import subprocess
import tempfile
from pathlib import Path

import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Emu

HERE = Path(__file__).resolve().parent
REPORT = HERE.parent
SOURCE = REPORT / "bao-cao-hoan-chinh.md"
FRAME = HERE / "khung-bao-cao.docx"
TARGET = REPORT / "bao-cao-hoan-chinh.docx"

TEXT_WIDTH = 9071  # dxa
IMAGE_WIDTH = 5760000  # EMU, 16 cm
BULLET_NUM = "22"
NS = nsdecls("w", "r", "m")
MONO = '<w:rFonts w:ascii="Consolas" w:eastAsia="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'
CAPTION = re.compile(r"(Hình|Bảng|Thuật toán) ([A-E]|\d)\.\d+\.")


# Tall tables that may run over two pages (the header row repeats); others under 16 rows stay whole.
SPLIT_TABLES = ("Bảng 1.4.",)


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def nest_html(inlines):
    """Turn the raw <sub>/<sup>/<br> tags of GitHub Markdown into proper nodes."""
    out, stack = [], []
    for x in inlines:
        tag = x["c"][1].strip() if x["t"] == "RawInline" else None
        if tag in ("<sub>", "<sup>"):
            stack.append((tag, out))
            out = []
        elif tag in ("</sub>", "</sup>"):
            opened, outer = stack.pop()
            outer.append({"t": "Subscript" if opened == "<sub>" else "Superscript", "c": out})
            out = outer
        elif tag == "<br>":
            out.append({"t": "LineBreak"})
        else:
            out.append(x)
    return out


def plain(inlines):
    out = []
    for x in nest_html(inlines):
        kind, c = x["t"], x.get("c")
        if kind == "Str":
            out.append(c)
        elif kind in ("Space", "SoftBreak", "LineBreak"):
            out.append(" ")
        elif kind in ("Code", "Math"):
            out.append(c[1])
        elif kind == "Quoted":
            out.append(plain(c[1]))
        elif kind in ("Link", "Span", "Image"):
            out.append(plain(c[1]))
        elif isinstance(c, list):
            out.append(plain(c))
    return "".join(out)


class Builder:
    def __init__(self, doc, ast):
        self.doc, self.ast = doc, ast
        self.math = self.convert_math(ast)
        self.out = []
        self.first_heading = True
        self.images = 100

    # ---- math -----------------------------------------------------------
    def convert_math(self, ast):
        """Let pandoc turn each formula into OMML, in one document with one formula per paragraph."""
        found = []

        def walk(node):
            if isinstance(node, dict):
                if node.get("t") == "Math":
                    found.append((node["c"][0]["t"], node["c"][1]))
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)

        walk(ast["blocks"])
        found = list(dict.fromkeys(found))
        blocks = [{"t": "Para", "c": [{"t": "Math", "c": [{"t": kind}, tex]}]} for kind, tex in found]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "math.docx"
            run = subprocess.run(
                ["pandoc", "-f", "json", "-t", "docx", "-o", str(path)], text=True, capture_output=True,
                check=True, input=json.dumps({**ast, "meta": {}, "blocks": blocks}))
            if run.stderr:
                raise SystemExit("pandoc không đổi được công thức: " + run.stderr)
            paras = docx.Document(str(path)).element.body.findall(qn("w:p"))
        if len(paras) != len(found):
            raise SystemExit("số công thức không khớp")
        result = {}
        for key, p in zip(found, paras, strict=True):
            node = p.find(qn("m:oMathPara"))
            result[key] = node if node is not None else p.find(qn("m:oMath"))
            if result[key] is None:
                raise SystemExit(f"thiếu công thức: {key[1]}")
        return result

    # ---- inline ---------------------------------------------------------
    def runs(self, inlines, fmt=(), mono_size=None):
        """Return a list of OOXML elements for the inline nodes; fmt is a tuple of raw rPr pieces."""
        out, buf = [], []

        def flush():
            if buf:
                out.append(self.run("".join(buf), fmt))
                buf.clear()

        for x in nest_html(inlines):
            kind, c = x["t"], x.get("c")
            if kind == "Str":
                buf.append(c)
                continue
            if kind in ("Space", "SoftBreak"):
                buf.append(" ")
                continue
            if kind == "Quoted":
                flush()
                marks = "“”" if c[0]["t"] == "DoubleQuote" else "‘’"
                out += [self.run(marks[0], fmt), *self.runs(c[1], fmt, mono_size), self.run(marks[1], fmt)]
                continue
            flush()
            if kind == "Strong":
                out += self.runs(c, (*fmt, "<w:b/><w:bCs/>"), mono_size)
            elif kind == "Emph":
                out += self.runs(c, (*fmt, "<w:i/><w:iCs/>"), mono_size)
            elif kind == "Superscript":
                out += self.runs(c, (*fmt, '<w:vertAlign w:val="superscript"/>'), mono_size)
            elif kind == "Subscript":
                out += self.runs(c, (*fmt, '<w:vertAlign w:val="subscript"/>'), mono_size)
            elif kind == "Code":
                size = f'<w:sz w:val="{mono_size}"/>' if mono_size else ""
                out.append(self.run(c[1], (MONO, *fmt, size)))
            elif kind == "LineBreak":
                out.append(parse_xml(f"<w:r {NS}><w:br/></w:r>"))
            elif kind == "Math":
                node = copy.deepcopy(self.math[(c[0]["t"], c[1])])
                if "<w:b/><w:bCs/>" in fmt:
                    self.bold_math(node)
                out.append(node)
            elif kind == "Link":
                url, _, anchor = c[2][0].partition("#")
                rid = self.doc.part.relate_to(
                    url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                    is_external=True)
                link = parse_xml(f'<w:hyperlink {NS} r:id="{rid}"' + (f' w:anchor="{anchor}"' if anchor else "") + "/>")
                for r in self.runs(c[1], ('<w:rStyle w:val="Hyperlink"/>', *fmt), mono_size):
                    link.append(r)
                out.append(link)
            elif kind == "Span":
                out += self.runs(c[1], fmt, mono_size)
            else:
                raise SystemExit(f"chưa hỗ trợ: {kind} {str(c)[:80]}")
        flush()
        return out

    @staticmethod
    def bold_math(node):
        for r in node.iter(qn("m:r")):
            for old in (r.find(qn("m:rPr")), r.find(qn("w:rPr"))):
                if old is not None:
                    r.remove(old)
            r.insert(0, parse_xml(f'<m:rPr {NS}><m:sty m:val="bi"/></m:rPr>'))
            r.insert(1, parse_xml(f'<w:rPr {NS}><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/><w:b/><w:i/></w:rPr>'))

    def run(self, text, fmt=()):
        # rPr children have a fixed order in the schema.
        order = ["<w:rStyle", "<w:rFonts", "<w:b/>", "<w:i", "<w:sz", "<w:vertAlign"]
        pieces = sorted((f for f in dict.fromkeys(fmt) if f),
                        key=lambda f: next(i for i, o in enumerate(order) if f.startswith(o)))
        props = f"<w:rPr>{''.join(pieces)}</w:rPr>" if pieces else ""
        return parse_xml(f'<w:r {NS}>{props}<w:t xml:space="preserve">{esc(text)}</w:t></w:r>')

    def para(self, style, children, extra=""):
        p = parse_xml(f'<w:p {NS}><w:pPr>' + (f'<w:pStyle w:val="{style}"/>' if style else "") + f"{extra}</w:pPr></w:p>")
        for child in children:
            p.append(child)
        return p

    def add(self, style, children, extra=""):
        self.out.append(self.para(style, children, extra))

    # ---- blocks ---------------------------------------------------------
    def title(self, text):
        """Unnumbered front-matter title; kept out of the table of contents like the original."""
        size = '<w:sz w:val="28"/><w:szCs w:val="28"/>'
        self.add(None, [self.run(text, ("<w:b/><w:bCs/>", size))],
                 '<w:keepNext/><w:pageBreakBefore/><w:spacing w:before="60" w:after="240" w:line="300" '
                 'w:lineRule="auto"/><w:jc w:val="center"/>')

    def field(self, code):
        self.out.append(parse_xml(
            f'<w:p {NS}><w:pPr><w:pStyle w:val="TOC1"/></w:pPr><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r><w:instrText xml:space="preserve"> {code} </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>Cập nhật trường để hiện danh mục.</w:t></w:r>'
            '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'))

    def image(self, src, alt, width=IMAGE_WIDTH):
        self.images += 1
        shape = self.doc.part.new_pic_inline(str(REPORT / src), width=Emu(width))
        shape.docPr.set("id", str(self.images))
        shape.docPr.set("descr", alt)
        r = parse_xml(f"<w:r {NS}><w:drawing/></w:r>")
        r[0].append(shape)
        self.add("BaocaoAnh", [r])

    def code(self, text):
        fmt = ('<w:rFonts w:eastAsia="Consolas" w:cs="Consolas"/>',)
        children = []
        for i, line in enumerate(text.split("\n")):
            if i:
                children.append(parse_xml(f"<w:r {NS}><w:br/></w:r>"))
            if line:
                children.append(self.run(line, fmt))
        # Short blocks stay on one page; long ones never leave a single line behind.
        keep = "<w:keepLines/>" if text.count("\n") < 14 else ""
        self.add("BaocaoMaSQL", children, keep + '<w:widowControl/><w:shd w:val="clear" w:color="auto" w:fill="F5F5F5"/>')

    def algorithm(self, title, text):
        """Pseudocode in a one-cell box, like the earlier Word version: bold title, the "Đầu vào"/"Đầu ra"
        lines in body font, then the numbered lines in Courier New. The head is everything before the
        first blank line; its indented lines continue the line above."""
        lines = text.split("\n")
        cut = lines.index("") if "" in lines else 0
        head = []
        for line in lines[:cut]:
            if line.startswith(" ") and head:
                head[-1] += " " + line.strip()
            else:
                head.append(" ".join(line.split()))
        body = [line.rstrip() for line in lines[cut:] if line.strip()]
        if not head or not body:
            raise SystemExit("thuật toán thiếu dòng Đầu vào/Đầu ra hoặc thân: " + plain(title)[:60])

        serif = '<w:sz w:val="24"/><w:szCs w:val="24"/>'
        mono = ('<w:rFonts w:ascii="Courier New" w:eastAsia="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/>'
                '<w:sz w:val="21"/><w:szCs w:val="21"/>')
        keep = "<w:keepNext/><w:keepLines/>"
        box = '<w:ind w:firstLine="0"/><w:jc w:val="left"/>'
        paras = [self.para(None, self.runs(title[0]["c"], ("<w:b/><w:bCs/>", serif)) + self.runs(title[1:], ("<w:b/><w:bCs/>", serif)),
                           keep + '<w:spacing w:before="0" w:after="60" w:line="252" w:lineRule="auto"/>' + box)]
        for i, line in enumerate(head):
            after = 80 if i == len(head) - 1 else 0
            paras.append(self.para(None, [self.run(line, (serif,))],
                                   keep + f'<w:spacing w:before="0" w:after="{after}" w:line="252" w:lineRule="auto"/>' + box))
        for i, line in enumerate(body):
            nxt = keep if len(body) < 40 and i < len(body) - 1 else ""
            paras.append(self.para(None, [self.run(line, (mono,))],
                                   nxt + '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
                                   '<w:ind w:firstLine="0"/><w:jc w:val="left"/>'))
        tbl = parse_xml(
            f'<w:tbl {NS}><w:tblPr><w:tblW w:w="{TEXT_WIDTH}" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>'
            '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/></w:tblBorders>'
            '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="80" w:type="dxa"/><w:left w:w="140" w:type="dxa"/>'
            '<w:bottom w:w="80" w:type="dxa"/><w:right w:w="140" w:type="dxa"/></w:tblCellMar></w:tblPr>'
            f'<w:tblGrid><w:gridCol w:w="{TEXT_WIDTH}"/></w:tblGrid></w:tbl>')
        tr = parse_xml(f'<w:tr {NS}><w:trPr><w:jc w:val="center"/></w:trPr></w:tr>')
        tc = parse_xml(f'<w:tc {NS}><w:tcPr><w:tcW w:w="{TEXT_WIDTH}" w:type="dxa"/></w:tcPr></w:tc>')
        for para in paras:
            tc.append(para)
        tr.append(tc)
        tbl.append(tr)
        self.out.append(tbl)

    def table(self, c):
        aligns = [spec[0]["t"] for spec in c[2]]
        rows = [(True, row) for row in c[3][1]]
        for body in c[4]:
            rows += [(False, row) for row in [*body[2], *body[3]]]

        def cells(row):
            return [[b["c"] for b in cell[4]] for cell in row[1]]

        texts = [[" ".join(plain(p) for p in cell) for cell in cells(row)] for _, row in rows]
        n = len(aligns)
        # Column width: room for the longest word, the rest shared by how much text each column holds.
        def word_width(w):
            return sum(160 if ch.isupper() or ch in "mw" else 124 for ch in w)

        need = [max(max(word_width(w) for w in re.split(r"[ \t\n-]+", t[j]) or [""]) for t in texts) + 150 for j in range(n)]
        load = [max(len(t[j]) for t in texts) ** 0.75 + 4 for j in range(n)]
        if sum(need) >= TEXT_WIDTH:
            widths = [int(TEXT_WIDTH * w / sum(need)) for w in need]
        else:
            spare = TEXT_WIDTH - sum(need)
            target = [TEXT_WIDTH * w / sum(load) for w in load]
            lack = [max(0, t - m) for t, m in zip(target, need, strict=True)]
            widths = [int(m + spare * (k / sum(lack) if sum(lack) else 1 / n)) for m, k in zip(need, lack, strict=True)]
        widths[-1] += TEXT_WIDTH - sum(widths)
        border = "".join(f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="B5B5B5"/>'
                         for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
        tbl = parse_xml(
            f'<w:tbl {NS}><w:tblPr><w:tblW w:w="{TEXT_WIDTH}" w:type="dxa"/><w:jc w:val="center"/>'
            f'<w:tblBorders>{border}</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar>'
            '<w:top w:w="52" w:type="dxa"/><w:left w:w="65" w:type="dxa"/><w:bottom w:w="52" w:type="dxa"/>'
            '<w:right w:w="65" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'
            + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + "</w:tblGrid></w:tbl>")
        caption = "".join(self.out[-1].itertext()) if self.out else ""
        whole = len(rows) <= 15 and not caption.startswith(SPLIT_TABLES)
        for i, (head, row) in enumerate(rows):
            tr = parse_xml(f'<w:tr {NS}><w:trPr><w:cantSplit/>' + ("<w:tblHeader/>" if head else "")
                           + '<w:jc w:val="center"/></w:trPr></w:tr>')
            # Keep short tables on one page with their caption; let long ones break after row 5.
            keep = "<w:keepNext/>" if i < 5 < len(rows) or head or (whole and i < len(rows) - 1) else ""
            for j, cell in enumerate(cells(row)):
                shade = '<w:shd w:val="clear" w:color="auto" w:fill="EFEFEF"/>' if head else ""
                tc = parse_xml(f'<w:tc {NS}><w:tcPr><w:tcW w:w="{widths[j]}" w:type="dxa"/>{shade}'
                               '<w:vAlign w:val="center"/></w:tcPr></w:tc>')
                align = {"AlignCenter": '<w:jc w:val="center"/>', "AlignRight": '<w:jc w:val="right"/>'}.get(aligns[j], "")
                for p in cell or [[]]:
                    if len(p) == 1 and p[0]["t"] == "Math":
                        p = [*p, {"t": "Str", "c": "\u200b"}]  # Word centres a formula that stands alone
                    tc.append(self.para("BaocaoObang", self.runs(p, ("<w:b/><w:bCs/>",) if head else (), 20), keep + align))
                tr.append(tc)
            tbl.append(tr)
        self.out.append(tbl)

    def gap(self):
        """Extra space above a paragraph that follows a table or a code block."""
        last = self.out[-1] if self.out else None
        if last is None:
            return ""
        style = last.find(qn("w:pPr") + "/" + qn("w:pStyle"))
        code = style is not None and style.get(qn("w:val")) == "BaocaoMaSQL"
        return '<w:spacing w:before="220"/>' if last.tag == qn("w:tbl") or code else ""

    def paragraph(self, c, source_follows=False, keep=False):
        text = plain(c)
        if len(c) == 1 and c[0]["t"] == "Image":
            return self.image(c[0]["c"][2][0], plain(c[0]["c"][1]))
        if len(c) == 1 and c[0]["t"] == "Math" and c[0]["c"][0]["t"] == "DisplayMath":
            return self.add("BaocaoCongthuc", self.runs(c))
        if c[0]["t"] == "Strong" and CAPTION.match(text):
            if text.startswith("Bảng"):
                return self.add("BaocaoTenbang", self.runs(c[0]["c"]) + self.runs(c[1:]))
            upright = '<w:i w:val="0"/>'
            return self.add("BaocaoChuthich", self.runs(c[0]["c"], ("<w:b/><w:bCs/>", upright)) + self.runs(c[1:], (upright,)),
                            "<w:keepNext/>")
        if len(c) == 1 and c[0]["t"] == "Emph":
            if CAPTION.match(text):
                return self.add("BaocaoTenhinh", self.runs(c[0]["c"]), "<w:keepNext/>" if source_follows else "")
            if text.endswith(":"):  # a run-in heading for the list below, not a table note
                return self.add("BaocaoThanbai", self.runs(c, (), 22), "<w:keepNext/>" + self.gap())
            return self.add("BaocaoChuthich", self.runs(c[0]["c"]), '<w:spacing w:before="80"/>')
        if len(c) == 1 and c[0]["t"] == "Strong":
            return self.add("BaocaoThanbai", self.runs(c), f'<w:keepNext/>{self.gap()}<w:ind w:firstLine="0"/>')
        if re.match(r"\[\d+\] ", text):
            return self.add("BaocaoTailieu", self.runs(c))
        if any(x["t"] == "Math" and x["c"][0]["t"] == "DisplayMath" for x in c):
            raise SystemExit("công thức riêng dòng nằm trong đoạn văn: " + text[:80])
        # "trong đó ..." continues the sentence of the formula above it: no first-line indent
        flush = '<w:ind w:firstLine="0"/>' if text[:1].islower() else ""
        self.add("BaocaoThanbai", self.runs(c, (), 22), ("<w:keepNext/>" if keep else "") + self.gap() + flush)

    @staticmethod
    def leads_in(b, following):
        """A paragraph that must stay with what follows: a formula, or the text of an example."""
        if plain(b["c"]).startswith("Ví dụ ") and b["c"][0]["t"] == "Strong":
            return True
        if following is None:
            return False
        c = following.get("c")
        return following["t"] == "Para" and len(c) == 1 and c[0]["t"] == "Math" and c[0]["c"][0]["t"] == "DisplayMath"

    def block(self, b, following=None):
        kind, c = b["t"], b.get("c")
        if kind == "Header":
            level, _, inlines = c
            extra = "<w:pageBreakBefore/>" if level == 1 and not self.first_heading else ""
            self.first_heading = False
            self.add(f"Heading{level}", self.runs(inlines), "<w:keepNext/>" if level == 4 else extra)
        elif kind in ("Para", "Plain") and following is not None and following["t"] == "CodeBlock" \
                and plain(c).startswith("Thuật toán") and CAPTION.match(plain(c)):
            self.algorithm_title = c
        elif kind in ("Para", "Plain"):
            self.paragraph(c, following is not None and following["t"] == "Para" and plain(following["c"]).startswith("Nguồn:"),
                           keep=self.leads_in(b, following))
        elif kind == "BulletList":
            for item in c:
                label = plain(item[0]["c"]).split(" ")[0]
                for i, p in enumerate(item):
                    if i == 0 and re.fullmatch(r"\([a-z0-9]\)", label):
                        # "(a) ..." is its own marker: no dash, text aligned after a tab
                        self.add("BaocaoDanhsach", [*self.runs(p["c"][:1], (), 22), parse_xml(f"<w:r {NS}><w:tab/></w:r>"),
                                                    *self.runs(p["c"][2:], (), 22)],
                                 '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="0"/></w:numPr>'
                                 '<w:tabs><w:tab w:val="left" w:pos="850"/></w:tabs><w:ind w:left="850" w:hanging="425"/>')
                        continue
                    num = f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{BULLET_NUM}"/></w:numPr>' if i == 0 else '<w:ind w:left="720"/>'
                    self.add("BaocaoDanhsach", self.runs(p["c"], (), 22), num)
        elif kind == "CodeBlock" and getattr(self, "algorithm_title", None):
            self.algorithm(self.algorithm_title, c[1])
            self.algorithm_title = None
        elif kind == "CodeBlock":
            self.code(c[1])
        elif kind == "Table":
            self.table(c)
        elif kind == "RawBlock":
            m = re.search(r'<img src="([^"]+)" width="(\d+)" alt="([^"]+)"', c[1])
            if m:
                self.image(m[1], m[3], int(m[2]) * 9525)
            elif c[1].strip() not in ("<p align=\"center\">", "</p>"):
                raise SystemExit("HTML chưa hỗ trợ: " + c[1][:80])
        elif kind in ("Div",):
            for x in c[1]:
                self.block(x)
        elif kind != "HorizontalRule":
            raise SystemExit(f"chưa hỗ trợ khối {kind}")

    def front(self, blocks):
        """LỜI CẢM ƠN, TÓM TẮT, tables of contents, abbreviations (all before MỞ ĐẦU)."""
        for b in blocks:
            if b["t"] == "Header":
                name = plain(b["c"][2])
                if name.startswith("DANH MỤC KÝ HIỆU"):
                    for head, code in (("MỤC LỤC", r'TOC \o "1-3" \h \z'),
                                       ("DANH MỤC HÌNH VẼ", r'TOC \h \z \t "Bao cao Ten hinh,1"'),
                                       ("DANH MỤC BẢNG BIỂU", r'TOC \h \z \t "Bao cao Ten bang,1"')):
                        self.title(head)
                        self.field(code)
                self.title(name)
            elif b["t"] == "Para" and re.match(r"TP\. Hồ Chí Minh, tháng|Nhóm sinh viên thực hiện$|Phan Quốc Viễn –", plain(b["c"])):
                before = 240 if plain(b["c"]).startswith("TP.") else 40
                self.add(None, self.runs(b["c"]),
                         f'<w:spacing w:before="{before}" w:after="40" w:line="300" w:lineRule="auto"/><w:jc w:val="right"/>')
            else:
                self.block(b)


def toc_styles(doc):
    """TOC entries in body size (13 pt) with some air between lines; wrapped entries hang."""
    for level in (1, 2, 3):
        style = doc.styles[f"toc {level}"]
        style.font.size = Emu(13 * 12700)
        fmt = style.paragraph_format
        fmt.line_spacing = 1.3
        fmt.space_after = Emu(4 * 12700)
        fmt.space_before = Emu(0)
    toc1 = doc.styles["toc 1"].paragraph_format
    # wrapped figure or table titles hang by 0.75 cm; wider would swallow the tab after "MỞ ĐẦU"
    toc1.left_indent = Emu(425 * 635)
    toc1.first_line_indent = Emu(-425 * 635)
    # break long titles before the page-number column, so no line holds only dots
    toc1.right_indent = Emu(567 * 635)


def loosen(doc):
    """Air around headings, captions, notes and tables; body text is already 1.5 lines, 6 pt after."""
    for key, values in {
        "Heading2": (240, 120, 340), "Heading3": (200, 100, 340), "Heading4": (160, 80, 340),
        "BaocaoTenbang": (200, 100, 300), "BaocaoTenhinh": (40, 220, 300), "BaocaoChuthich": (80, 180, 290),
        "BaocaoTailieu": (0, 110, 300),
    }.items():
        style = next(s.element for s in doc.styles if s.style_id == key)
        spacing = style.get_or_add_pPr().get_or_add_spacing()
        for name, value in zip(("before", "after", "line"), values, strict=True):
            spacing.set(qn(f"w:{name}"), str(value))
        spacing.set(qn("w:lineRule"), "auto")


def upright_subheadings(doc):
    """"a. ...", "b. ..." headings: bold and upright instead of italic."""
    font = next(s for s in doc.styles if s.style_id == "Heading4").font
    font.italic, font.bold = False, True


def dash_bullets(doc):
    """Use "-" as the list marker, as Vietnamese reports do."""
    root = doc.part.numbering_part.element
    num = next(n for n in root.findall(qn("w:num")) if n.get(qn("w:numId")) == BULLET_NUM)
    key = num.find(qn("w:abstractNumId")).get(qn("w:val"))
    abstract = next(a for a in root.findall(qn("w:abstractNum")) if a.get(qn("w:abstractNumId")) == key)
    level = abstract.find(qn("w:lvl"))
    level.find(qn("w:lvlText")).set(qn("w:val"), "-")
    fonts = level.find(qn("w:rPr") + "/" + qn("w:rFonts"))
    for name in ("ascii", "hAnsi", "cs"):
        fonts.set(qn(f"w:{name}"), "Times New Roman")


def main():
    run = subprocess.run(["pandoc", "-f", "gfm+tex_math_dollars", "-t", "json", str(SOURCE)],
                         text=True, capture_output=True, check=True)
    ast = json.loads(run.stdout)
    doc = docx.Document(str(FRAME))
    body = doc.element.body
    last_sect = body.find(qn("w:sectPr"))
    front_end = [p for p in body.findall(qn("w:p")) if p.find(qn("w:pPr") + "/" + qn("w:sectPr")) is not None][-1]

    blocks = ast["blocks"]
    start = next(i for i, b in enumerate(blocks) if b["t"] == "Header" and plain(b["c"][2]) == "MỞ ĐẦU")
    dash_bullets(doc)
    toc_styles(doc)
    loosen(doc)
    upright_subheadings(doc)
    builder = Builder(doc, ast)
    builder.front(blocks[:start])
    for element in builder.out:
        front_end.addprevious(element)
    builder.out, builder.first_heading = [], True
    for b, following in zip(blocks[start:], [*blocks[start + 1:], None], strict=True):
        builder.block(b, following)
    for element in builder.out:
        last_sect.addprevious(element)

    doc.save(str(TARGET))
    print("đã tạo", TARGET.relative_to(REPORT.parent))
    update_tocs(TARGET)


UPDATE_TOCS = '''
on run argv
  set target to item 1 of argv
  tell application "Microsoft Word"
    set wasRunning to running
    set others to count of documents
    repeat with i from 1 to others
      if POSIX path of (full name of document i as text) is target then error "the report is open in Word; close it first"
    end repeat
    set AppleScript's text item delimiters to "/"
    set shortName to last text item of target
    open (POSIX file target)
    -- address our file by name: "active document" can be another window the user has open
    repeat 40 times
      if exists document shortName then exit repeat
      delay 0.5
    end repeat
    set d to document shortName
    if POSIX path of (full name of d as text) is not target then error "opened the wrong document"
    set n to count of tables of contents of d
    -- twice: the first pass can shift page numbers
    repeat 2 times
      repeat with i from 1 to n
        update table of contents i of d
        -- entries copy the title's character formatting (e.g. code font); use the body font
        set name of font object of text object of table of contents i of d to "Times New Roman"
      end repeat
    end repeat
    save d
    close d saving no
    -- leave Word and the user's own documents alone
    if others = 0 and not wasRunning then quit saving no
  end tell
  return n
end run
'''


def update_tocs(path):
    """Fill the three TOC fields through Microsoft Word; warn instead of failing."""
    try:
        run = subprocess.run(["osascript", "-e", UPDATE_TOCS, str(path)],
                             text=True, capture_output=True, timeout=600)
    except (FileNotFoundError, subprocess.TimeoutExpired) as error:
        print("chưa cập nhật mục lục:", error)
        return
    if run.returncode:
        print("chưa cập nhật mục lục (mở bằng Word, Cmd+A, F9, lưu):", run.stderr.strip())
    else:
        print("đã cập nhật", run.stdout.strip(), "mục lục bằng Word")


if __name__ == "__main__":
    main()
