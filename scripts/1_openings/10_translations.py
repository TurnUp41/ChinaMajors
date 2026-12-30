"""Step 10: a simple list of all translations, made for people who speak Chinese and want to check them.

Reads the word lists in scripts/lookup. Writes results/translations.xlsx, and the majors also to data/translations.csv,
because GitHub shows a CSV file as a table.
To correct a name, change it in scripts/lookup/names and run everything again.
"""
import collections
import datetime
import sys
from pathlib import Path

import xlsxwriter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import lookup
from files import DATA, RESULTS, read_csv, write_csv

NAMES = lookup.major_names()

# The majors with the most rows in our table come first.
# So whoever checks the list can stop at any point and has still seen the names that are used most.
ROWS_WITH = collections.Counter(row["major_zh"] for row in read_csv(DATA / "china_majors_events.csv"))
ORDER = sorted(NAMES, key=lambda zh: (-ROWS_WITH[zh], zh))


def note(name):
    """The mark and the note in one text: "Name misleads. Rooms and outdoor spaces." """
    mark = name["mark"][:1].upper() + name["mark"][1:]
    return ". ".join(part for part in (mark, name["note"]) if part)


MAJORS = [(zh, NAMES[zh]["en"], NAMES[zh]["literal"] if NAMES[zh]["literal"] != NAMES[zh]["en"] else "", note(NAMES[zh]))
          for zh in ORDER]
CLASSES = [(zh, en, "field 学科门类" if len(code) == 2 else "class 专业类") for code, (zh, en) in
           sorted(lookup.classes().items())]


# ---- The Excel file ------------------------------------------------------------------------------------------

book = xlsxwriter.Workbook(RESULTS / "translations.xlsx", {"strings_to_urls": False})
book.set_properties({"title": "Chinese university majors and their English names",
                     "created": datetime.datetime(2026, 12, 30)})   # a fixed date keeps the file the same in every run


def style(**settings):
    return book.add_format({"font_name": "Arial", "font_size": 10, "valign": "top", "text_wrap": True, **settings})


line = {"bottom": 1, "bottom_color": "#D9D9D9"}         # a thin line under every name, so that rows are easy to follow
chinese, plain = style(bold=True, font_size=11, **line), style(**line)
header = style(bold=True, font_color="#FFFFFF", bg_color="#1F3864", valign="vcenter", border=1, border_color="#8EA9DB")
explanation = style(valign="vcenter")
to_fill_in = style(bg_color="#FFF2CC", border=1, border_color="#BFBFBF")

RIGHT = ("Right?\n对吗？", 12)
BETTER = ("Better name or comment\n更好的名称或意见", 36)
ANSWERS = ["yes 对", "no 不对", "not sure 不确定"]


def write_sheet(name, how_to, columns, rows):
    """The explanation in English and Chinese, the header, then one line per name with two yellow cells to fill in."""
    sheet = book.add_worksheet(name)
    columns = [*columns, RIGHT, BETTER]
    for row, text in enumerate(how_to):
        sheet.merge_range(row, 0, row, len(columns) - 1, text, explanation)
        sheet.set_row(row, 32)
    top = len(how_to)
    for place, (text, width) in enumerate(columns):
        sheet.write(top, place, text, header)
        sheet.set_column(place, place, width)
    sheet.set_row(top, 32)

    for row, values in enumerate(rows, top + 1):
        for place, text in enumerate(values):
            sheet.write_string(row, place, text, plain if place else chinese)
        sheet.write_blank(row, len(columns) - 2, None, to_fill_in)
        sheet.write_blank(row, len(columns) - 1, None, to_fill_in)
    last = top + len(rows)
    sheet.data_validation(top + 1, len(columns) - 2, last, len(columns) - 2, {"validate": "list", "source": ANSWERS})

    sheet.autofilter(top, 0, last, len(columns) - 1)
    sheet.freeze_panes(top + 1, 1)
    sheet.set_landscape()                               # for a printout: all columns on one page, header on every page
    sheet.set_paper(9)
    sheet.fit_to_pages(1, 0)
    sheet.repeat_rows(top)


write_sheet("Majors 专业", [
    "Please check: is the English name what this major is called at a Western university? It is often not the literal "
    "translation, which stands next to it. Only fill in the two yellow columns. The most common majors come first, so "
    "you can stop at any point. Claude, an AI, wrote the names, and no Chinese speaker has checked them yet.",
    "请检查：英文名称是否就是西方大学里对应专业的名称？它往往不是逐字翻译，逐字翻译写在旁边一栏。只需填写两个黄色的栏目。"
    "最常见的专业排在最前面，所以可以随时停下来。这些英文名称由人工智能 Claude 撰写，尚未经过懂中文的人核对。",
], [("Chinese name\n中文名称", 24), ("English name\n英文名称", 38), ("Word for word, if different\n逐字翻译（如有不同）", 34),
    ("Note\n说明", 42)], MAJORS)

write_sheet("Fields and classes 学科门类", [
    "The official groups that the majors belong to. Please fill in the two yellow columns here as well.",
    "专业所属的学科门类和专业类。请同样填写两个黄色的栏目。",
], [("Chinese name\n中文名称", 28), ("English name\n英文名称", 42), ("Kind\n类别", 16)], CLASSES)

book.close()


# ---- The same majors for GitHub ------------------------------------------------------------------------------

COLUMNS = ["Chinese name", "English name", "word for word, if different", "note"]
write_csv(DATA / "translations.csv", [dict(zip(COLUMNS, major)) for major in MAJORS], COLUMNS)

ALL_ROWS = sum(ROWS_WITH.values())
covered = {many: sum(ROWS_WITH[zh] for zh in ORDER[:many]) / ALL_ROWS for many in (100, 200, 500)}
print(f"{len(MAJORS):,} majors and {len(CLASSES)} fields and classes written.")
print("The most common", ", ".join(f"{many} names cover {share:.0%}" for many, share in covered.items()), "of all rows.")
