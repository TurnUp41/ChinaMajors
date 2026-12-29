"""Reads Word files straight from their XML.

The usual library hides merged cells, and in these lists a merged cell often means "same university as above".
"""
import re
import zipfile

from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SAME_AS_ABOVE = "\u2191"        # stands in for a cell that is merged with the one above it


def squeeze(text):
    """Take out all spaces. The lists only use them to line things up."""
    return re.sub(r"\s+", "", (text or "").replace("\u3000", " "))


def blocks(path):
    """Go through a Word file from top to bottom.

    Gives ("line", text) for a paragraph and ("table", rows) for a table.
    """
    document = etree.fromstring(zipfile.ZipFile(path).read("word/document.xml"))
    for element in document.find(W + "body"):
        if element.tag == W + "p":
            parts = element.iter(W + "t", W + "tab")
            text = "".join((part.text or "") if part.tag == W + "t" else "\t" for part in parts)
            if text.strip():
                yield "line", text
        elif element.tag == W + "tbl":
            yield "table", [read_row(row) for row in element.iter(W + "tr")]


def read_row(row):
    """One table row as a list of (text, number of columns the cell covers)."""
    cells = []
    for cell in row.findall(W + "tc"):
        text = squeeze("".join(part.text or "" for part in cell.iter(W + "t")))
        width = 1
        settings = cell.find(W + "tcPr")
        if settings is not None:
            span = settings.find(W + "gridSpan")
            merged = settings.find(W + "vMerge")
            if span is not None:
                width = int(span.get(W + "val"))
            # "restart" is the top cell of a merged block, the others only continue it
            if merged is not None and merged.get(W + "val") != "restart" and not text:
                text = SAME_AS_ABOVE
        cells.append((text, width))
    return cells


def expand(row):
    """Give every column its own place. A wide cell keeps its text in the first one."""
    places = []
    for text, width in row:
        places += [text] + [""] * (width - 1)
    return places
