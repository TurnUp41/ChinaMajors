"""Step 4: in which round did each of today's majors join the national catalogue?

The catalogue of 2024 prints a year behind every major that came after 2012. Newer majors are found by
comparing it with the catalogues of 2025 and 2026. Writes data/years_added.csv.
"""
import collections
import re
import sys
from pathlib import Path

import fitz                     # PyMuPDF, reads PDF files

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
from codes import CATALOGUE_2025, CATALOGUE_2026, NAMES_2012
from files import DATA, MINISTRY, write_csv

FIRST_EDITION = "first edition 2012"


def read_catalogue_2024():
    """Code -> (name, what is printed in the column for the year)."""
    majors, numbers = {}, []
    for page in fitz.open(MINISTRY / "cat2024" / "catalogue.pdf"):
        for table in page.find_tables().tables:
            for row in table.extract():
                row = [re.sub(r"\s", "", cell or "") for cell in row]
                if len(row) >= 7 and re.match(r"\d{6}", row[2]):
                    numbers.append(int(row[0]))
                    majors[re.match(r"\d+", row[2]).group(0)] = (row[3], row[6])
    print("majors in the catalogue of 2024:", len(majors),
          "| numbered without a hole:", numbers == list(range(1, len(numbers) + 1)))
    return majors


CATALOGUE_2024 = read_catalogue_2024()
rows = []
for code, major in CATALOGUE_2025.items():
    _name, printed = CATALOGUE_2024.get(code, ("", ""))
    # "2024年起调整为国控" is no year of birth. It says that the state controls this major since 2024.
    year = re.match(r"(20\d\d)(?!年起)", printed)
    if year:
        added, how = year.group(1), "printed in the 2024 catalogue"
    elif code not in CATALOGUE_2024:
        added, how = "2024", "new in the 2025 catalogue"
    else:
        added, how = FIRST_EDITION, "no year printed: in the catalogue from the start"
    rows.append({"code": code, "major_zh": major["name"], "round_added": added, "how_known": how})

names_2025 = {major["name"] for major in CATALOGUE_2025.values()}
for code, major in CATALOGUE_2026.items():
    if major["name"] not in names_2025:
        rows.append({"code": code, "major_zh": major["name"], "round_added": "2025",
                     "how_known": "new in the 2026 catalogue"})

write_csv(DATA / "years_added.csv", rows, ["code", "major_zh", "round_added", "how_known"])

unclear = [row["major_zh"] for row in rows
           if row["round_added"] == FIRST_EDITION and row["major_zh"] not in NAMES_2012.values()]
print("no year printed, but not in the table of 2012 either:", unclear)
print("majors per round:", sorted(collections.Counter(row["round_added"] for row in rows).items()))
