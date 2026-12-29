"""Test of the 2019 list: the text comes from a news portal, the ministry only published a scan.

Two pages of the scan (numbered 25 and 61) were typed off by eye, 78 rows. This compares them with our table.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
from files import DATA, read_csv, write_log

ROWS = {row["id"]: row for row in read_csv(DATA / "china_majors_events.csv") if row["round"] == "2019"}
typed = [line.split("|") for line in (Path(__file__).parent / "typed_off_the_2019_scan.txt")
         .read_text(encoding="utf-8").splitlines() if not line.startswith("#")]

different = []
for part, number, *scan in typed:
    row = ROWS[f"2019-{part}-{int(number):04d}"]
    ours = [row[name] for name in ("university", "major_zh", "code_printed", "degree_zh", "remark_zh")]
    if scan != ours:
        different.append(f"DIFFERENT {part} {number}: scan {scan}, table {ours}")

result = f"{len(typed)} rows compared with the scan, {len(different)} different"
write_log("check_2019_scan.txt", [result, *different])
print("\n".join([result, *different]))
