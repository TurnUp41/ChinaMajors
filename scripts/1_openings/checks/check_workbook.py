"""Is china_majors.xlsx right? Three questions:

1. Is the sheet Events the same as the CSV, cell by cell?
2. Do the fixed counts on the sheet Majors add up to the table?
3. Does LibreOffice get the same results for all formulas on the sheet By year?
"""
import sys
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
import office
from files import DATA, RESULTS, read_csv, write_log

WORKBOOK = RESULTS / "china_majors.xlsx"
TABLE = read_csv(DATA / "china_majors_events.csv")
LINES = []


def test(what, ours, theirs):
    LINES.append(f"{'ok       ' if ours == theirs else 'DIFFERENT'} {what}: {ours} and {theirs}")


workbook = openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)
rows = workbook["Events"].iter_rows(values_only=True)
columns = next(rows)
different = compared = 0
for wanted, row in zip(TABLE, rows):
    compared += 1
    different += sum(("" if value is None else str(value)) != wanted[name] for name, value in zip(columns, row))
test("rows on the sheet Events and in the CSV", compared + sum(1 for _ in rows), len(TABLE))
test("cells that differ", different, 0)

columns, *majors = workbook["Majors"].iter_rows(values_only=True)
counted_once = [row for row in TABLE if not row["repeat_of"]]
for title, event, second_degree in (("new (first degree)", "new", False), ("new second degrees", "new", True),
                                    ("changed", "changed", None), ("closed", "closed", None),
                                    ("refused", "refused", None), ("registered late", "registered late", False)):
    on_sheet = sum(row[columns.index(title)] or 0 for row in majors)
    in_table = sum(row["event"] == event and second_degree in (None, bool(row["second_degree"]))
                   for row in counted_once)
    test(f"sheet Majors, {title}", on_sheet, in_table)
test("majors in the CSV that are not on the sheet", len({row["major_zh"] for row in TABLE} - {row[0] for row in majors}), 0)

stored = office.stored_values(WORKBOOK, ["By year"])["By year"]
calculated = office.calculated_values(WORKBOOK, ["By year"])["By year"]
formulas = [cell.coordinate for row in openpyxl.load_workbook(WORKBOOK, read_only=True)["By year"].iter_rows()
            for cell in row if str(cell.value).startswith("=")]
same = sum(abs(stored[cell] - calculated.get(cell, float("inf"))) < 1e-9 for cell in formulas)
test("formulas on the sheet By year with the same result in LibreOffice", same, len(formulas))

write_log("check_workbook.txt", LINES)
print("\n".join(LINES))
