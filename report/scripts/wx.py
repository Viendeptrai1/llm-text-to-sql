"""Tiny WordprocessingML builders that copy the thesis DOCX's direct formatting."""

import functools
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import references_content

TNR = '<w:rFonts w:ascii="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman" w:hAnsi="Times New Roman"/>'
BODY_SZ = 26      # 13 pt body text
TABLE_SZ = 22     # 11 pt table text
CAPTION_SZ = 24   # 12 pt captions
NOTE_SZ = 22      # 11 pt notes under tables
TEXT_WIDTH = 9071  # dxa, from the document's page setup
EMU_TEXT_WIDTH = 5760000


def rpr(sz, bold=False, italic=False, vert=None):
    out = TNR
    if bold:
        out += "<w:b/><w:bCs/>"
    if italic:
        out += "<w:i/><w:iCs/>"
    out += f'<w:color w:val="000000"/><w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
    if vert:
        out += f'<w:vertAlign w:val="{vert}"/>'
    return f"<w:rPr>{out}</w:rPr>"


def run(text, sz, bold=False, italic=False, vert=None):
    return f'<w:r>{rpr(sz, bold, italic, vert)}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def _ref_keys():
    """(first-author surname, year) -> 1-based index into REFERENCES."""
    keys = {}
    for i, ref in enumerate(references_content.REFERENCES, 1):
        surname = re.split(r",|\. \(", ref, maxsplit=1)[0]
        year = re.search(r"\((\d{4})\)", ref).group(1)
        keys[(surname, year)] = i
    return keys


REF_KEYS = _ref_keys()
# System names used as citations in the related-work tables.
SYSTEMS = {"Spider": "Yu", "BIRD": "Li", "ViText2SQL": "Nguyen", "CHESS": "Talaei", "CodeS": "Li",
           "DAIL-SQL": "Gao", "DIN-SQL": "Pourreza", "MAC-SQL": "Wang", "MBR-Exec": "Shi", "SQL-R1": "Ma",
           "Self-Debugging": "Chen", "ViR²": "Dinh"}
CITE = re.compile(
    r"(?P<name>(?:Gemma Team|[A-Z][\w²'-]*(?:-[A-Za-z0-9]+)*))"
    r"(?P<etal> et al\.| & [A-Z][\w-]+| và cộng sự| và [A-Z][\w-]+)?"
    r"(?:(?P<comma>, )|(?P<paren> \())(?P<year>(?:19|20)\d{2})(?(paren)\))"
)


def ref_index(match):
    name, year = match["name"], match["year"]
    if match["comma"] is None and not match["etal"] and name in SYSTEMS:
        name = SYSTEMS[name]
    return REF_KEYS.get((name, year))


def ref_bookmark(i):
    return f"ref_{i}"


def _cited(text, make_run):
    """Plain text with each author-year citation wrapped in a link to its reference."""
    out, pos = [], 0
    for m in CITE.finditer(text):
        i = ref_index(m)
        if i is None:
            continue
        if m.start() > pos:
            out.append(make_run(text[pos:m.start()]))
        out.append(f'<w:hyperlink w:anchor="{ref_bookmark(i)}" w:history="1">{make_run(m.group(0))}</w:hyperlink>')
        pos = m.end()
    if pos < len(text):
        out.append(make_run(text[pos:]))
    return "".join(out)


TOKEN = re.compile(r"(\$[^$\n]+\$|\[[^\]\n]+\]\(https?://[^)\s]+\)|\*\*.+?\*\*|\*.+?\*|_\{.+?\}|\^\{.+?\}"
                   r"|(?<!`)`[^`]+`(?!`))")
LINK = re.compile(r"\[([^\]\n]+)\]\((https?://[^)\s]+)\)")
WEB_LINKS = []  # (rId, url) of links in the body text; build_docx adds them to the relationships


def web_link(url, inner):
    rid = f"rIdBodyWeb{len(WEB_LINKS) + 1}"
    WEB_LINKS.append((rid, url))
    return f'<w:hyperlink r:id="{rid}" w:history="1">{inner}</w:hyperlink>'


@functools.cache
def latex_omml(tex):
    """LaTeX math -> the inner XML of one <m:oMath>, converted by pandoc (texmath)."""
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / "m.md", Path(tmp) / "m.docx"
        src.write_text("$" + " ".join(tex.split()) + "$\n", encoding="utf8")
        subprocess.run(["pandoc", str(src), "-o", str(out)], check=True)
        xml = zipfile.ZipFile(out).read("word/document.xml").decode("utf8")
    found = re.findall(r"<m:oMath>(.*?)</m:oMath>", xml, re.S)
    assert len(found) == 1, tex
    return found[0]


def runs(text, sz=BODY_SZ, bold=False, italic=False, cite=True):
    """Inline markup: **bold**, *italic*, _{sub}, ^{sup}; author-year citations link to the references."""
    out = []
    for part in TOKEN.split(text):
        if not part:
            continue
        if part.startswith("$"):
            out.append(f"<m:oMath>{latex_omml(part[1:-1])}</m:oMath>")
        elif part.startswith("[") and LINK.fullmatch(part):
            m = LINK.fullmatch(part)
            out.append(web_link(m[2], runs(m[1], sz, bold, italic, cite=False)))
        elif part.startswith("**"):
            out.append(runs(part[2:-2], sz, True, italic, cite))
        elif part.startswith("*"):
            out.append(runs(part[1:-1], sz, bold, True, cite))
        elif part.startswith("`"):
            mono = ('<w:rFonts w:ascii="Courier New" w:cs="Courier New" w:eastAsia="Courier New" '
                    'w:hAnsi="Courier New"/>')
            out.append(f'<w:r>{rpr(sz - 2, bold, italic).replace(TNR, mono)}'
                       f'<w:t xml:space="preserve">{escape(part[1:-1])}</w:t></w:r>')
        elif part.startswith("_{"):
            out.append(run(part[2:-1], sz, bold, italic, "subscript"))
        elif part.startswith("^{"):
            out.append(run(part[2:-1], sz, bold, italic, "superscript"))
        elif cite:
            out.append(_cited(part, lambda t: run(t, sz, bold, italic)))
        else:
            out.append(run(part, sz, bold, italic))
    return "".join(out)


class Bookmarks:
    def __init__(self, names):
        self.names = list(names)

    def take(self):
        name = self.names.pop(0)
        return name, int(name.replace("_Toc", ""))


def heading(level, text, bm):
    name, bid = bm.take()
    if level == 1:
        ppr = ('<w:pStyle w:val="Heading1"/><w:keepNext/><w:pageBreakBefore/>'
               '<w:spacing w:after="240" w:before="60" w:line="300"/><w:jc w:val="center"/>')
        sz = 28
    elif level == 2:
        ppr = ('<w:pStyle w:val="Heading2"/><w:keepNext/>'
               '<w:spacing w:after="120" w:before="240" w:line="320"/><w:jc w:val="left"/>')
        sz = 26
    else:
        ppr = ('<w:pStyle w:val="Heading3"/><w:keepNext/>'
               '<w:spacing w:after="90" w:before="180" w:line="320"/><w:jc w:val="left"/>')
        sz = 26
    body = (f'<w:p><w:pPr>{ppr}</w:pPr><w:bookmarkStart w:name="{name}" w:id="{bid}"/>'
            f"{run(text, sz, bold=True)}<w:bookmarkEnd w:id=\"{bid}\"/></w:p>")
    return body, (level, text, name)


def para(text, indent=True, keep_next=False):
    ind = '<w:ind w:firstLine="425"/>' if indent else ""
    kn = "<w:keepNext/>" if keep_next else ""
    return (f'<w:p><w:pPr>{kn}<w:spacing w:after="120" w:before="0" w:line="360"/>{ind}'
            f'<w:jc w:val="both"/></w:pPr>{runs(text)}</w:p>')


def bullets(items, num_id=2):
    out = []
    for item in items:
        out.append(
            f'<w:p><w:pPr><w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/>'
            f'<w:numId w:val="{num_id}"/></w:numPr><w:spacing w:after="80" w:before="30" w:line="360"/>'
            f'<w:jc w:val="both"/></w:pPr>{runs(item)}</w:p>')
    return "".join(out)


def caption(label, text, above):
    kn = "<w:keepNext/>" if above else ""
    spacing = '<w:spacing w:after="80" w:before="200" w:line="276"/>' if above else \
        '<w:spacing w:after="200" w:before="60" w:line="276"/>'
    return (f'<w:p><w:pPr>{kn}{spacing}<w:jc w:val="center"/></w:pPr>'
            f"{run(label + ' ', CAPTION_SZ, bold=True)}{runs(text, CAPTION_SZ, bold=True)}</w:p>")


def note(text):
    return (f'<w:p><w:pPr><w:spacing w:after="160" w:before="60" w:line="276"/><w:jc w:val="both"/></w:pPr>'
            f"{runs(text, NOTE_SZ, italic=True)}</w:p>")


SPACER = '<w:p><w:pPr><w:spacing w:after="0" w:before="0" w:line="160" w:lineRule="exact"/></w:pPr></w:p>'


def table(header, rows, widths, align, bold_rows=(), sz=TABLE_SZ):
    """align: string of l/c/r per column. widths in dxa, scaled to text width."""
    total = sum(widths)
    widths = [round(w * TEXT_WIDTH / total) for w in widths]
    widths[-1] += TEXT_WIDTH - sum(widths)
    jc = {"l": "left", "c": "center", "r": "right"}

    def cell(text, w, a, head=False, bold=False, keep=True):
        shade = '<w:shd w:fill="EAEAEA" w:val="clear"/>' if head else ""
        mar = ('<w:tcMar><w:top w:type="dxa" w:w="50"/><w:left w:type="dxa" w:w="70"/>'
               '<w:bottom w:type="dxa" w:w="50"/><w:right w:type="dxa" w:w="70"/></w:tcMar>')
        align_ = "center" if head else jc[a]
        paras = "".join(
            f'<w:p><w:pPr>{"<w:keepNext/>" if keep else ""}<w:spacing w:after="0" w:before="0" w:line="252"/><w:jc w:val="{align_}"/></w:pPr>'
            f"{runs(line, sz, bold=head or bold)}</w:p>"
            for line in text.split("\n"))
        return (f'<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{w}"/>{shade}{mar}<w:vAlign w:val="center"/>'
                f"</w:tcPr>{paras}</w:tc>")

    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    out = [
        f'<w:tbl><w:tblPr><w:tblW w:type="dxa" w:w="{TEXT_WIDTH}"/><w:jc w:val="center"/><w:tblBorders>'
        '<w:top w:val="single" w:color="000000" w:sz="6"/><w:left w:val="single" w:color="000000" w:sz="4"/>'
        '<w:bottom w:val="single" w:color="000000" w:sz="6"/><w:right w:val="single" w:color="000000" w:sz="4"/>'
        '<w:insideH w:val="single" w:color="000000" w:sz="4"/><w:insideV w:val="single" w:color="000000" w:sz="4"/>'
        f'</w:tblBorders><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>']
    out.append('<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>'
               + "".join(cell(h, w, "c", head=True) for h, w in zip(header, widths, strict=True)) + "</w:tr>")
    for i, row in enumerate(rows):
        out.append('<w:tr><w:trPr><w:cantSplit/></w:trPr>'
                   + "".join(cell(c, w, a, bold=i in bold_rows, keep=i < len(rows) - 1)
                           for c, w, a in zip(row, widths, align, strict=True))
                   + "</w:tr>")
    out.append("</w:tbl>")
    return "".join(out)


def figure(rid, docpr_id, name, descr, px_w, px_h, width_emu=EMU_TEXT_WIDTH):
    cx = width_emu
    cy = round(cx * px_h / px_w)
    return (
        '<w:p><w:pPr><w:keepNext/><w:spacing w:after="60" w:before="200"/><w:jc w:val="center"/></w:pPr>'
        f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
        '<wp:effectExtent t="0" r="0" b="0" l="0"/>'
        f'<wp:docPr id="{docpr_id}" name="{escape(name)}" descr="{escape(descr)}" title="{escape(descr)}"/>'
        '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:nvPicPr><pic:cNvPr id="0" name="{escape(name)}" descr=""/><pic:cNvPicPr><a:picLocks noChangeAspect="1" noChangeArrowheads="1"/></pic:cNvPicPr></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}" cstate="none"/><a:srcRect/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr bwMode="auto"><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
        '</wp:inline></w:drawing></w:r></w:p>')


# --- Office Math (OMML) ---------------------------------------------------
def mr(text, plain=False):
    sty = '<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else ""
    return f'<m:r>{sty}<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr><m:t xml:space="preserve">{escape(text)}</m:t></m:r>'


def msub(base, sub):
    return f"<m:sSub><m:e>{base}</m:e><m:sub>{sub}</m:sub></m:sSub>"


def mfrac(num, den):
    return f"<m:f><m:num>{num}</m:num><m:den>{den}</m:den></m:f>"


def mdelim(inner, beg="(", end=")"):
    return (f'<m:d><m:dPr><m:begChr m:val="{escape(beg)}"/><m:endChr m:val="{escape(end)}"/></m:dPr>'
            f"<m:e>{inner}</m:e></m:d>")


def msum(sub, body):
    return ('<m:nary><m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="undOvr"/><m:supHide m:val="1"/></m:naryPr>'
            f"<m:sub>{sub}</m:sub><m:sup/><m:e>{body}</m:e></m:nary>")


def equation(omml):
    """Display (non-inline) Word equation, centred."""
    return ('<w:p><w:pPr><w:spacing w:after="160" w:before="160"/><w:jc w:val="center"/></w:pPr>'
            '<m:oMathPara><m:oMathParaPr><m:jc m:val="center"/></m:oMathParaPr>'
            f"<m:oMath>{omml}</m:oMath></m:oMathPara></w:p>")


def equation_latex(tex):
    """Display equation written in LaTeX."""
    return equation(latex_omml(tex))


def quote(text):
    """An English prompt quoted as-is: indented, italic, 12 pt."""
    return ('<w:p><w:pPr><w:spacing w:after="120" w:before="60" w:line="300"/>'
            '<w:ind w:left="567" w:right="567"/><w:jc w:val="both"/></w:pPr>'
            f"{runs(text, 24, italic=True)}</w:p>")


MONO = '<w:rFonts w:ascii="Courier New" w:cs="Courier New" w:eastAsia="Courier New" w:hAnsi="Courier New"/>'


def algorithm(title, inputs, lines):
    """Single-cell boxed algorithm: bold title, optional inputs line, monospace numbered steps."""
    def mono(text):
        return (f'<w:p><w:pPr><w:spacing w:after="0" w:before="0" w:line="264"/></w:pPr>'
                f'<w:r><w:rPr>{MONO}<w:color w:val="000000"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>'
                f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>')
    body = (f'<w:p><w:pPr><w:keepNext/><w:spacing w:after="60" w:before="0" w:line="276"/></w:pPr>{runs(title, 24, bold=True)}</w:p>'
            + (f'<w:p><w:pPr><w:keepNext/><w:spacing w:after="80" w:before="0" w:line="276"/></w:pPr>{runs(inputs, 24)}</w:p>'
               if inputs else "")
            + "".join(mono(line) for line in lines))
    return (f'<w:tbl><w:tblPr><w:tblW w:type="dxa" w:w="{TEXT_WIDTH}"/><w:jc w:val="center"/><w:tblBorders>'
            '<w:top w:val="single" w:color="000000" w:sz="8"/><w:left w:val="single" w:color="000000" w:sz="4"/>'
            '<w:bottom w:val="single" w:color="000000" w:sz="8"/><w:right w:val="single" w:color="000000" w:sz="4"/>'
            f'</w:tblBorders><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid><w:gridCol w:w="{TEXT_WIDTH}"/></w:tblGrid>'
            f'<w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{TEXT_WIDTH}"/>'
            '<w:shd w:fill="F7F7F7" w:val="clear"/><w:tcMar><w:top w:type="dxa" w:w="100"/><w:left w:type="dxa" w:w="160"/>'
            f'<w:bottom w:type="dxa" w:w="100"/><w:right w:type="dxa" w:w="160"/></w:tcMar></w:tcPr>{body}</w:tc></w:tr></w:tbl>'
            )


def msup(base, sup):
    return f"<m:sSup><m:e>{base}</m:e><m:sup>{sup}</m:sup></m:sSup>"


def msubsup(base, sub, sup):
    return f"<m:sSubSup><m:e>{base}</m:e><m:sub>{sub}</m:sub><m:sup>{sup}</m:sup></m:sSubSup>"


def mnary(char, sub, sup, body):
    hide = '<m:supHide m:val="1"/>' if not sup else ""
    return (f'<m:nary><m:naryPr><m:chr m:val="{char}"/><m:limLoc m:val="undOvr"/>{hide}</m:naryPr>'
            f"<m:sub>{sub}</m:sub><m:sup>{sup}</m:sup><m:e>{body}</m:e></m:nary>")


def mlimlow(base, lim):
    return f"<m:limLow><m:e>{base}</m:e><m:lim>{lim}</m:lim></m:limLow>"


def mhat(base):
    return f'<m:acc><m:accPr><m:chr m:val="\u0302"/></m:accPr><m:e>{base}</m:e></m:acc>'


def msqrt(inner):
    return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{inner}</m:e></m:rad>'


def mbinom(top, bottom):
    return ('<m:d><m:e><m:f><m:fPr><m:type m:val="noBar"/></m:fPr>'
            f"<m:num>{top}</m:num><m:den>{bottom}</m:den></m:f></m:e></m:d>")


def codebox(text, sz=20):
    """Shaded single-cell box with monospace text kept line by line (prompts, SQL, traces)."""
    def line(t):
        return (f'<w:p><w:pPr><w:spacing w:after="0" w:before="0" w:line="252"/></w:pPr>'
                f'<w:r><w:rPr>{MONO}<w:color w:val="000000"/><w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>'
                f'<w:t xml:space="preserve">{escape(t)}</w:t></w:r></w:p>')
    body = "".join(line(t) for t in text.split("\n"))
    return (f'<w:tbl><w:tblPr><w:tblW w:type="dxa" w:w="{TEXT_WIDTH}"/><w:jc w:val="center"/><w:tblBorders>'
            '<w:top w:val="single" w:color="BFBFBF" w:sz="4"/><w:left w:val="single" w:color="BFBFBF" w:sz="4"/>'
            '<w:bottom w:val="single" w:color="BFBFBF" w:sz="4"/><w:right w:val="single" w:color="BFBFBF" w:sz="4"/>'
            f'</w:tblBorders><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid><w:gridCol w:w="{TEXT_WIDTH}"/></w:tblGrid>'
            f'<w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{TEXT_WIDTH}"/>'
            '<w:shd w:fill="F5F5F5" w:val="clear"/><w:tcMar><w:top w:type="dxa" w:w="80"/><w:left w:type="dxa" w:w="140"/>'
            f'<w:bottom w:type="dxa" w:w="80"/><w:right w:type="dxa" w:w="140"/></w:tcMar></w:tcPr>{body}</w:tc></w:tr></w:tbl>'
            )
