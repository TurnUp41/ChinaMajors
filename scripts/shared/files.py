"""All folders of the project in one place, and two helpers for CSV files."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

MINISTRY = ROOT / "sources" / "ministry"    # the ministry's lists, one folder per year
READABLE = MINISTRY / "readable"            # old .doc and .xls files, converted so that Python can open them
PAGES = MINISTRY / "pages"                  # lists that only exist as a web page
SHANDONG = ROOT / "sources" / "shandong"    # Shandong's admission tables, one folder per year

LOOKUP = ROOT / "scripts" / "lookup"        # our own word lists: English names, themes, classes
DATA = ROOT / "data"
RESULTS = ROOT / "results"
LOGS = ROOT / "logs"


# The CSV files start with a byte order mark ("utf-8-sig").
# Without it Excel shows Chinese characters as rubbish.

def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows, columns):
    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, columns)
        writer.writeheader()
        writer.writerows(rows)


def write_log(name, lines):
    LOGS.mkdir(exist_ok=True)
    (LOGS / name).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
