"""Step 3: did we read everything? Compare every list with the totals the ministry printed itself, and look for holes.

Reads data/china_majors_as_printed.csv, writes logs/check_lists.txt.
"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
from files import DATA, read_csv, write_log

ROWS = [row for row in read_csv(DATA / "china_majors_as_printed.csv") if row["list"] == "main"]

# What the ministry says in the notice of that year. Rounds that are missing here came without totals.
MINISTRY_SAYS = {
    2005: {"new or changed": 2594, "refused": 317},
    2006: {"new or changed": 2187, "refused": 434, "closed": 7},
    2007: {"new or changed": 1711, "refused": 428, "closed": 3},
    2008: {"new or changed": 1662, "refused": 412},
    2009: {"new or changed": 1733, "refused": 292, "closed": 21},
    2010: {"new or changed": 1887, "refused": 616, "closed": 25},
    2011: {"new or changed": 1850, "refused": 401, "closed": 32},
    2012: {"filed": 2610, "approved": 60, "refused": 258},
    2019: {"filed": 1672, "approved": 181, "changed": 47, "closed": 367},
    2020: {"filed": 2046, "approved": 177, "changed": 93, "closed": 518},
    2021: {"filed": 1773, "approved": 188, "changed": 48, "closed": 804},
    2022: {"filed": 1641, "approved": 176, "changed": 62, "closed": 925},
    2023: {"new": 1673, "changed": 46},
    2024: {"new": 1839, "changed": 157},
}
# In 2004 the ministry only gives one number for new, changed and closed majors together
ONE_NUMBER_IN_2004 = 2442


def totals():
    read = collections.Counter((int(row["round"]), row["section"]) for row in ROWS)
    told = {(year, section): number for year, parts in MINISTRY_SAYS.items() for section, number in parts.items()}
    read[2004, "all together"] = sum(number for (year, _section), number in read.items() if year == 2004)
    told[2004, "all together"] = ONE_NUMBER_IN_2004
    lines = []
    for year, section in sorted(set(read) | set(told)):
        ours, theirs = read[year, section], told.get((year, section))
        if theirs is None:
            result = ""
        elif ours == theirs:
            result = "ok"
        else:
            result = f"DIFFERENT by {ours - theirs}"
        lines.append(f"{year} {section:<16} read {ours:>5}   "
                     f"ministry {theirs if theirs is not None else 'not stated':>10}   {result}")
    return lines


def empty_fields():
    lines = ["", "EMPTY FIELDS (main lists)"]
    for field in ("authority", "university", "code_printed", "major_printed", "degree", "years"):
        empty = collections.Counter((row["round"], row["section"]) for row in ROWS if not row[field])
        where = ", ".join(f"{round_} {section}: {number}" for (round_, section), number in sorted(empty.items()))
        lines.append(f"  {field}: {where or 'none'}")
    return lines


def show(row, *fields):
    return "  " + " | ".join(row[field] for field in ("round", "section", *fields))


def strange_codes():
    normal = r"\d{6}([*WYS]{0,2}|T?K?H?)"
    return ["", "CODES that are not six digits plus letters"] + [
        show(row, "university", "code_printed", "major_printed") for row in ROWS
        if row["code_printed"] and not re.fullmatch(normal, row["code_printed"])]


def running_numbers():
    """The lists number their rows. A jump would mean that we lost a row."""
    lines = ["", "RUNNING NUMBERS: jumps inside a list"]
    numbers = collections.defaultdict(list)
    for row in ROWS:
        if row["no"].isdigit():
            # in 2019 and 2020 every part of the list starts again at 1
            part = row["section"] if row["round"] in ("2019", "2020") else ""
            numbers[row["source_file"], part].append(int(row["no"]))
    for (file, part), found in numbers.items():
        jumps = [(a, b) for a, b in zip(found, found[1:]) if b != a + 1]
        lines.append(f"  {file} {part}: {found[0]}..{found[-1]}, {len(found)} numbers, jumps {jumps[:6]}")
    return lines


def odd_names():
    lines = ["", "LONG or ODD names"]
    for row in ROWS:
        major, university = row["major_printed"], row["university"]
        if len(major) > 22 or len(university) > 26 or re.search(r"\d", major + university):
            lines.append(show(row, "university", "code_printed", "major_printed", "remark")[:170])
    return lines


def same_line_twice():
    fields = ("round", "section", "university", "code_printed", "major_printed", "degree", "remark", "years")
    lines = collections.Counter(tuple(row[field] for field in fields) for row in ROWS)
    double = [line for line, number in lines.items() if number > 1]
    return ["", f"SAME LINE TWICE: {len(double)}"] + ["  " + " | ".join(line) for line in double[:40]]


compared = totals()
write_log("check_lists.txt", compared + empty_fields() + strange_codes() + running_numbers()
          + odd_names() + same_line_twice())
print(sum(line.endswith("ok") for line in compared), "totals are the same as the ministry's,",
      sum("DIFFERENT" in line for line in compared), "are different. Details in logs/check_lists.txt")
