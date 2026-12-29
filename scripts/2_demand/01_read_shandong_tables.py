"""Step 1: read Shandong's seven official admission tables (2020 to 2026) into one CSV, row by row, as printed.

Reads sources/shandong, writes data/shandong_2020_2026_as_printed.csv and logs/read_shandong_tables.txt.
Needs LibreOffice, because the tables are old .xls files.

One printed row is one major at one university in the first admission round. It shows the rank of the last
student who got in. Rank 1 is the best student of the province, so a small number means a wanted major.
"""
import re
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import office
from files import DATA, SHANDONG, write_csv, write_log

YEARS = range(2020, 2027)
FIELDS = ["year", "row_in_file", "major_printed", "university_printed", "places", "rank_last_admitted", "rank_note",
          "subjects_required_2026", "places_offered_2020", "students_sent_2020", "lowest_score_2020"]

# The columns behind major and university. They were not the same in every year.
COLUMNS = {year: ["places", "rank"] for year in YEARS}
COLUMNS[2020] = ["places", "places_offered_2020", "students_sent_2020", "lowest_score_2020", "rank"]
COLUMNS[2026] = ["subjects_required_2026", "rank"]

# Rows, places and universities as newspapers printed them. None = they did not print this number.
PRESS = {2022: (18286, 230738, None), 2023: (19230, 236967, None), 2024: (20300, 247832, None),
         2025: (21381, 261089, None), 2026: (23853, None, 1184)}


def read(year):
    source = SHANDONG / str(year) / f"shandong_{year}_round1.xls"
    with tempfile.TemporaryDirectory() as folder:
        workbook = openpyxl.load_workbook(office.convert(source, "xlsx", folder), read_only=True)
        lines = [list(line) for line in workbook.worksheets[0].iter_rows(values_only=True)]
        workbook.close()

    # The title row begins with 专业 (major). Some tables have an empty column in front of it.
    title = next(line for line in lines[:5] if any(str(cell or "").startswith("专业") for cell in line))
    start = next(place for place, cell in enumerate(title) if str(cell or "").startswith("专业"))

    rows, other_lines = [], []
    for number, line in enumerate(lines, 1):
        major, university, *values = line[start:] + [None] * 8
        if not (major and university and re.match(r"[A-Z]\d{3}", str(university))):     # every university has a code
            if any(cell is not None for cell in line):
                other_lines.append(number)
            continue
        row = dict.fromkeys(FIELDS, "")
        row.update(year=year, row_in_file=number, major_printed=str(major).strip(),
                   university_printed=str(university).strip())
        row.update(zip(COLUMNS[year], values))
        rank = row.pop("rank")
        if isinstance(rank, int):
            row["rank_last_admitted"] = rank
        elif rank is None:
            row["rank_note"] = "empty in the official table"
        else:                                   # 前50名 = among the first 50. The province does not name these ranks.
            assert str(rank).startswith("前50"), (year, number, rank)
            row["rank_note"] = "among the first 50"
        rows.append(row)
    return rows, other_lines


def report(year, rows, other_lines):
    counted = (len(rows), None if year == 2026 else sum(int(row["places"]) for row in rows),
               len({row["university_printed"] for row in rows}))
    if year not in PRESS:
        result = "no press total"
    elif all(told in (None, ours) for told, ours in zip(PRESS[year], counted)):
        result = "same as press"
    else:
        result = f"DIFFERENT, press {PRESS[year]}"
    notes = [row["rank_note"] for row in rows]
    return (f"{year} rows, places, universities {counted} | {result} | title and header lines {other_lines} | "
            f"rank empty {notes.count('empty in the official table')} | first 50 {notes.count('among the first 50')} | "
            f"rank 0 {sum(row['rank_last_admitted'] == 0 for row in rows)}")


if __name__ == "__main__":                      # needed because the seven files are read in several processes
    with ProcessPoolExecutor(4) as pool:
        tables = dict(zip(YEARS, pool.map(read, YEARS)))
    write_csv(DATA / "shandong_2020_2026_as_printed.csv", [row for rows, _ in tables.values() for row in rows], FIELDS)
    lines = [report(year, *table) for year, table in tables.items()]
    write_log("read_shandong_tables.txt", lines)
    print("\n".join(lines))
