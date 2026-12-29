"""Test of the readers: the list of 2000 exists twice, and both versions must say the same.

The Word file is sorted by university, the bulletin on the web by major.
"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
from files import write_log
from list_readers import ROWS, read_aligned_lines, read_by_major


def pairs(rows):
    """University (without brackets and signs) and code, counted."""
    return collections.Counter((re.sub(r"[（(〈].*", "", row["university"]).replace("※", ""),
                                re.sub(r"\D", "", row["code_printed"]))
                               for row in rows if row["section"] != "refused")     # the bulletin has no refused majors


read_aligned_lines("2000__list.docx", 2000)
word_file = pairs(ROWS)
ROWS.clear()
read_by_major("2000_ministry_bulletin.html", 2000)
web_page = pairs(ROWS)

only_word, only_page = sorted(word_file - web_page), sorted(web_page - word_file)
lines = [f"Word file {word_file.total()} rows, web page {web_page.total()} rows, "
         f"in both {(word_file & web_page).total()}", "", "only in the Word file:"]
lines += [f"  {university} {code}" for university, code in only_word]
lines += ["", "only on the web page:"] + [f"  {university} {code}" for university, code in only_page]
write_log("check_2000_twice.txt", lines)
print(lines[0])
print(f"{len(only_word)} rows only in the Word file, {len(only_page)} only on the page, see logs/check_2000_twice.txt")
