"""The ministry's official catalogues of majors, and its own table from old to new codes."""
import collections
import re

import fitz                     # PyMuPDF, reads PDF files

from files import MINISTRY, READABLE
from word_tables import blocks, squeeze


def add_groups(majors, classes, fields):
    """The first two digits of a code are the field, the first four the class."""
    for code, major in majors.items():
        major["class"] = classes.get(code[:4], "")
        major["field"] = fields.get(code[:2], "")


def catalogue_1998():
    """The old catalogue, valid until 2011: code -> name, signs, note, class and field."""
    majors, fields, classes = {}, {}, {}
    for kind, content in blocks(READABLE / "cat1998__catalogue.docx"):
        if kind == "line":
            lines = [squeeze(content)]
        else:                   # the tables hold a few extra majors: code in one cell, name in the next
            lines = [squeeze(row[0][0]) + squeeze(row[1][0]) for row in content if len(row) > 1]

        for line in lines:
            field = re.match(r"^(\d{2})学科门类[：:](.+)$", line)            # 学科门类 = field
            if field:
                fields[field.group(1)] = field.group(2)
                continue
            major = re.match(r"^(\d{6})([*＊△WYS]*)(.+)$", line)
            if major:
                name = re.match(r"^(.*?)(?:[（(]注?[：:]?(.*?)[）)])?$", major.group(3))
                majors[major.group(1)] = {"name": name.group(1),
                                          "signs": major.group(2).replace("＊", "*"),
                                          "note": name.group(2) or ""}
                continue
            group = re.match(r"^(\d{4})([^\d].*类)$", line)                  # 类 = class
            if group:
                classes[group.group(1)] = group.group(2)
    add_groups(majors, classes, fields)
    return majors


def names_1998():
    """Old code -> the names it can have."""
    names = collections.defaultdict(set)
    for code, major in catalogue_1998().items():
        names[code].add(major["name"])
    return names


def pdf_lines(path):
    """The PDF prints codes and names in columns. Put words of the same height back into one line."""
    lines = []
    for page in fitz.open(path):
        def middle(word):
            return (word[1] + word[3]) / 2

        line, height = [], None
        for word in sorted(page.get_text("words"), key=lambda w: (round(middle(w)), w[0])):
            if height is not None and abs(middle(word) - height) > 5:
                lines.append(line)
                line = []
            line.append(word)
            if len(line) == 1:
                height = middle(word)
        lines.append(line)
    return [squeeze("".join(word[4] for word in sorted(line, key=lambda w: w[0]))) for line in lines]


def catalogue_since_2012(year):
    """The catalogue of 2025 or 2026: code -> name, signs, note, class and field."""
    majors, fields, classes = {}, {}, {}
    last = None
    for line in pdf_lines(MINISTRY / f"cat{year}" / "catalogue.pdf"):
        if not line or re.match(r"^[—\-]?\d+[—\-]?$", line):                 # empty, or only a page number
            continue
        field = re.match(r"^(\d{2})学科门类[：:](.+)$", line)
        if field:
            fields[field.group(1)] = field.group(2)
            last = None
            continue
        # The letters behind a code: T = special major, K = needs state approval, H = joint programme
        major = re.match(r"^(\d{6,7})(TKH|TK|KH|TH|T|K|H)?(.*)$", line)
        if major:
            last = major.group(1)
            majors[last] = {"name": major.group(3), "signs": major.group(2) or ""}
            continue
        group = re.match(r"^(\d{4})([^\d].*类)$", line)
        if group:
            classes[group.group(1)] = group.group(2)
            last = None
            continue
        if last:                # a long name that goes on in the next line
            majors[last]["name"] += line

    for major in majors.values():
        note = re.match(r"^(.*?)[（(]注[：:]?(.*?)[）)]?$", major["name"])     # 注 = note
        major["note"] = note.group(2) if note else ""
        major["name"] = note.group(1) if note else major["name"]
    add_groups(majors, classes, fields)
    return majors


def old_to_new_tables():
    """The comparison table of 2012. Every row: new code, new name, old code, old name."""
    return [[[squeeze(text) for text, _ in row] for row in content]
            for kind, content in blocks(READABLE / "oldnew__table.docx") if kind == "table"]
