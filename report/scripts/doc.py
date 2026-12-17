"""Chapter builder with automatic table/figure numbering and {T:key}/{F:key} references."""

import re
import struct
from pathlib import Path

from wx import (
    SPACER,
    TABLE_SZ,
    Bookmarks,
    algorithm,
    bullets,
    caption,
    codebox,
    equation,
    equation_latex,
    figure,
    heading,
    note,
    para,
    quote,
    table,
)


def png_size(path):
    data = Path(path).read_bytes()[16:24]
    return struct.unpack(">II", data)


class Media:
    """Shared across chapters: hands out rIds, docPr ids and media file names."""

    def __init__(self, first_rid=40, first_docpr=140, first_image=12):
        self.rid, self.docpr, self.image = first_rid, first_docpr, first_image
        self.files = []  # (rId, target, source path)

    def add(self, source):
        rid, target = f"rId{self.rid}", f"media/image{self.image}.png"
        self.files.append((rid, target, Path(source)))
        self.rid += 1
        self.image += 1
        self.docpr += 1
        return rid, self.docpr - 1


class Chapter:
    def __init__(self, number, bookmark_names, media):
        self.number = number
        self.bm = Bookmarks(bookmark_names)
        self.media = media
        self.out, self.toc, self.tables, self.figures = [], [], [], []
        self.labels = {}

    # structure -----------------------------------------------------------
    def H(self, level, text):
        xml, entry = heading(level, text, self.bm)
        self.out.append(xml)
        self.toc.append(entry)

    def P(self, text, **kw):
        self.out.append(para(text, **kw))

    def B(self, *items):
        self.out.append(bullets(items))

    def Q(self, text):
        self.out.append(quote(text))

    def EQ(self, omml):
        self.out.append(equation(omml))

    def EQL(self, tex):
        self.out.append(equation_latex(tex))

    def NOTE(self, text):
        self.out.append(note(text))

    def CODE(self, text, lang="text"):
        self.out.append(codebox(text))
        self.out.append(SPACER)

    def ALG(self, title, inputs, lines):
        self.out.append(algorithm(title, inputs, lines))
        self.out.append(SPACER)

    def T(self, key, title, header, rows, widths, align, notes=None, bold_rows=(), num=None, sz=TABLE_SZ):
        num = num or f"{self.number}.{len(self.tables) + 1}"
        self.labels[f"T:{key}"] = num
        self.out.append(caption(f"Bảng {num}.", title, above=True))
        self.out.append(table(header, rows, widths, align, bold_rows, sz))
        self.out.append(note(notes) if notes else SPACER)
        self.tables.append((num, title))

    def F(self, key, source, title, width_cm=16.0):
        num = f"{self.number}.{len(self.figures) + 1}"
        self.labels[f"F:{key}"] = num
        rid, docpr = self.media.add(source)
        w, h = png_size(source)
        emu = round(width_cm * 360000)
        self.out.append(figure(rid, docpr, f"hinh-{num.replace('.', '-')}.png", title, w, h, emu))
        self.out.append(caption(f"Hình {num}.", title, above=False))
        self.figures.append((num, title))

    # output ----------------------------------------------------------------
    def xml(self):
        text = "".join(self.out)

        def sub(match):
            key = match.group(1)
            if key not in self.labels:
                raise KeyError(f"unresolved reference {key}")
            return self.labels[key]

        return re.sub(r"\{([TF]:[a-z0-9_]+)\}", sub, text)
