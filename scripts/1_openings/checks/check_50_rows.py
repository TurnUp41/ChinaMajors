"""Trial run for the sheet "50 rows to check": is every row really in the original file that the sheet names?

This reads the originals in its own, simpler way and not with the readers of step 2, so a mistake there would show.
It only looks for a line with the same university, major and code. The scan of 2019 has no text, so its rows can
only be checked by eye.
"""
import functools
import re
import sys
from pathlib import Path

import docx                     # python-docx, reads Word files
import fitz                     # PyMuPDF, reads PDF files
import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
from files import MINISTRY, READABLE, RESULTS, write_log


# Rows this simple way cannot find. They were looked up in the original.
KNOWN = {"2002-new-2314": "it is there, but the next major follows directly behind the university, without a line break"}


def squeeze(text):
    return re.sub(r"\s", "", str(text or "")).replace("（", "(").replace("）", ")")


def without_tags(source):
    return re.sub(r"<[^>]+>", "", source)


def readable_copy(file, ending):
    return READABLE / (file.replace("/", "__").rsplit(".", 1)[0] + ending)


def read_pdf(file):
    return [[squeeze(cell) for cell in row] for page in fitz.open(MINISTRY / file)
            for table in page.find_tables().tables for row in table.extract()]


def read_text_lists(file):
    """1999 and 2000: the university stands once, its majors below it."""
    lines, university = [], ""
    for paragraph in docx.Document(readable_copy(file, ".docx")).paragraphs:
        found = re.match(r"^\s*(?:(\S.*?)\s{2,})?(\d{6}\S*)\s+(\S+)", paragraph.text)
        if found:
            university = found.group(1) or university
            lines.append([squeeze(university), found.group(2), squeeze(found.group(3))])
    return lines


def read_by_major(file):
    """2001, 2002 and 2004: major(code): university, university, ..."""
    text = without_tags((MINISTRY / file).read_text(encoding="utf-8", errors="ignore"))
    text = re.sub(r"\s|&nbsp;", "", text)
    major = r"[^、：:()（）]{2,30}[(（]\d{6}"
    entries = re.finditer(r"([^、：:()（）]{2,30})[(（](\d{6}[^)）]{0,3})[)）][：:](.*?)(?=" + major + "|$)", text)
    return [[university, entry.group(1), entry.group(2)]
            for entry in entries for university in entry.group(3).split("、")]


def read_web_table(file):
    source = (MINISTRY / file).read_text(encoding="utf-8", errors="ignore")
    return [[squeeze(without_tags(cell)) for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S | re.I)]
            for row in re.findall(r"<tr.*?</tr>", source, re.S | re.I)]


def read_excel(file):
    workbook = openpyxl.load_workbook(readable_copy(file, ".xlsx"), read_only=True, data_only=True)
    return [[squeeze(cell) for cell in row] for sheet in workbook for row in sheet.iter_rows(values_only=True)]


def read_word(file):
    path = MINISTRY / file if file.endswith(".docx") else readable_copy(file, ".docx")
    return [[squeeze("".join(cell.itertext())) for cell in row.tc_lst]
            for table in docx.Document(path).tables for row in table._tbl.tr_lst]


@functools.cache
def lines_of(file):
    if file in ("1999/list.doc", "2000/list.doc"):
        return read_text_lists(file)
    if "ministry_bulletin" in file or "gaokao_zhitongche" in file:
        return read_by_major(file)
    readers = {".pdf": read_pdf, ".html": read_web_table, ".xls": read_excel, ".xlsx": read_excel}
    return readers.get(Path(file).suffix, read_word)(file)


sheet = openpyxl.load_workbook(RESULTS / "china_majors.xlsx", read_only=True, data_only=True)["50 rows to check"]
rows = list(sheet.iter_rows(min_row=9, max_row=58, values_only=True))
found, by_eye, not_found = 0, [], []
for number, id_, _round, _event, university, major, _english, code, _remark, file, where, *_ in rows:
    lines = lines_of(file)
    if not lines:
        by_eye.append(f"scan, only by eye: {number} {id_} {university} {major} ({where})")
        continue

    def in_line(text, line):
        return any(squeeze(text) in cell for cell in line)

    if any(in_line(university, line) and in_line(major, line) and (not code or in_line(code[:6], line))
           for line in lines):
        found += 1
    elif id_ in KNOWN:
        by_eye.append(f"not found this way: {number} {id_} {university} {major}: {KNOWN[id_]}")
    else:
        not_found.append(f"NOT FOUND: {number} {id_} {university} {major} {code} in {file}")

result = f"{found} of {len(rows)} rows found with university, major and code in one line"
write_log("check_50_rows.txt", [result, *by_eye, *not_found])
print("\n".join([result, *by_eye, *not_found]))
