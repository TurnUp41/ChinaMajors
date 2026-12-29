"""Are the ranks in our table the same as in the press? Compares 46 values from two newspaper articles."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
from files import DATA, read_csv, write_log


def western_brackets(text):
    return text.replace("（", "(").replace("）", ")")


table = [(row["year"], row["university_printed"][4:], western_brackets(row["major_printed"])[2:], row["rank_last_admitted"])
         for row in read_csv(DATA / "shandong_2020_2026_as_printed.csv")]
text = Path(__file__).with_name("printed_in_newspapers.txt").read_text(encoding="utf-8")
printed = [line.split("|") for line in text.splitlines() if not line.startswith("#")]

missing = []
for year, university, major, rank in printed:
    # The newspapers shorten long names, so the beginning has to be enough
    if not any(row[0] == year and row[1] == university and row[2].startswith(major) and row[3] == rank for row in table):
        missing.append(f"  not found: {year} {university} {major} {rank}")

lines = [f"{len(printed) - len(missing)} of {len(printed)} values are the same", *missing]
write_log("check_newspapers.txt", lines)
print("\n".join(lines))
