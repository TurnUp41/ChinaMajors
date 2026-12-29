"""Read the PDF lists of 2021 to 2024 a second time, in a different way, and compare.

Step 2 reads the tables of the PDF. This check does not look at the tables at all.
It takes every single word on the page and gives it to the code that is nearest in height.
"""
import collections
import re
import sys
from pathlib import Path

import fitz                     # PyMuPDF, reads PDF files

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
from files import DATA, MINISTRY, read_csv, write_log

ROWS = read_csv(DATA / "china_majors_as_printed.csv")
LINES = []


def squeeze(text):
    return re.sub(r"\s", "", text)


def middle(word):
    return (word[1] + word[3]) / 2                      # a word is (left, top, right, bottom, text, ...)


def read_word_by_word(path):
    """One entry per code: (code, text left of it, text right of it)."""
    found = []
    for page in fitz.open(path):
        words = [word for word in page.get_text("words") if word[4].strip()]
        codes = sorted((word for word in words if re.fullmatch(r"\d{6,7}[TKH]*", word[4])), key=middle)
        lines = collections.defaultdict(list)
        for word in words:
            if codes and word not in codes:
                nearest = min(range(len(codes)), key=lambda number: abs(middle(codes[number]) - middle(word)))
                lines[nearest].append(word)
        for number, code in enumerate(codes):
            line = sorted(lines[number], key=lambda word: (word[0] // 30, word[1], word[0]))
            left = "".join(word[4] for word in line if word[2] <= code[0] + 1)
            right = "".join(word[4] for word in line if word[0] >= code[2] - 1)
            found.append((code[4], squeeze(left), squeeze(right)))
    return found


def leave_out_missing(rows, found):
    """Some codes are printed in two pieces and are not found the second way. Leave these rows out, but name them."""
    missing = collections.Counter(row["code_printed"] for row in rows) - collections.Counter(line[0] for line in found)
    LINES.append(f"   not found the second way: {dict(missing)}")
    kept = []
    for row in rows:
        fits = len(kept) < len(found) and found[len(kept)][0] == row["code_printed"]
        if not fits and missing[row["code_printed"]] > 0:
            missing[row["code_printed"]] -= 1
        else:
            kept.append(row)
    return kept


def is_in(text, printed):
    """Long names are broken into two lines, so the order of the characters can differ."""
    return text in printed or all(sign in printed for sign in text)


for year in ("2021", "2022", "2023", "2024"):
    rows = [row for row in ROWS if row["source_file"] == f"{year}/list.pdf"]
    found = read_word_by_word(MINISTRY / year / "list.pdf")
    LINES.append(f"{year}: rows {len(rows)}, codes found the second way {len(found)}")
    if len(found) < len(rows):
        rows = leave_out_missing(rows, found)
    same = 0
    for row, (code, left, right) in zip(rows, found):
        university, major = squeeze(row["university"]), squeeze(row["major_printed"])
        if code == row["code_printed"] and is_in(university, left) and is_in(major, left + right):
            same += 1
        else:
            LINES.append(f"   look: {row['no']} {university} {row['code_printed']} {major} | {code} {left} {right}")
    LINES.append(f"   same place, same university, same code, same major: {same} of {len(rows)}")

write_log("check_pdf_twice.txt", LINES)
print("\n".join(LINES))
