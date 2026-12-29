"""The main results calculated a second time, straight from the seven official files.

This script uses no code of steps 1 to 7, only the helper that opens old Excel files. It finds the columns by
their titles, matches majors by name, and works with plain dictionaries. At the end it compares its numbers with
six tables on the sheet "Results" of majors_pay_and_demand.xlsx.
"""
import collections
import math
import re
import statistics
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
import office
from files import DATA, RESULTS, SHANDONG, read_csv, write_log

YEARS = range(2020, 2027)


def tidy(text):
    return re.sub(r"\s", "", text.replace("（", "(").replace("）", ")"))


def without_commas(name):
    return re.sub("[、，,]", "", name)


# ---- Read the official files ---------------------------------------------------------------------------------

def read(year):
    """Gives (university code, university, major with number and note, rank, places) for every printed row."""
    with tempfile.TemporaryDirectory() as folder:
        workbook = openpyxl.load_workbook(
            office.convert(SHANDONG / str(year) / f"shandong_{year}_round1.xls", "xlsx", folder), read_only=True)
        lines = [["" if cell is None else str(cell).strip() for cell in line]
                 for line in workbook.worksheets[0].iter_rows(values_only=True)]
        workbook.close()

    def line_with(*words):
        return next(line for line in lines if all(any(word in cell for cell in line) for word in words))

    # Some tables have their titles in two rows, so the lower title goes first
    titles = [below or above for above, below in zip(line_with("专业", "校"), line_with("位次"))]

    def column(word):
        return next((place for place, title in enumerate(titles) if word in title), None)

    major, university, rank, places = column("专业"), column("校"), column("位次"), column("投档计划")
    found = []
    for line in lines:
        if re.match(r"[A-Z]\d{3}.", line[university]):
            last_rank = int(float(line[rank])) if re.fullmatch(r"\d+(\.0)?", line[rank]) else None
            offered = int(float(line[places])) if places is not None and line[places] else 0
            found.append((line[university][:4], tidy(line[university][4:]), tidy(line[major]), last_rank, offered))
    return found


def main():
    with ProcessPoolExecutor(4) as pool:
        printed = dict(zip(YEARS, pool.map(read, YEARS)))

    # ---- The majors: in the list of 2012 or newer, and their class ----
    since, class_of = {}, {}
    for row in read_csv(DATA / "years_added.csv"):
        since[row["major_zh"]] = int(row["round_added"]) if row["round_added"].isdigit() else None      # None = older
        class_of[row["major_zh"]] = row["code"][:4]
    major_named = {without_commas(name): name for name in since}

    # ---- One rank per programme (university, major) and year ----
    names_of = collections.defaultdict(set)         # all names that were ever printed for a university code
    vocational = set()
    ranks = collections.defaultdict(dict)
    places = collections.Counter()
    for year, rows in printed.items():
        for code, university, major, rank, offered in rows:
            names_of[code] |= {re.sub(r"\(原.*\)", "", university), *re.findall(r"\(原(.*)\)", university)}
            if "职业" in university and "师范" not in university:
                vocational.add(code)
            name = major_named.get(without_commas(major[2:]))       # the first two characters are a number
            if name and rank is not None and not code.startswith("Y"):
                programme = code, name
                ranks[programme][year] = max(rank, ranks[programme].get(year, 0))
                places[programme, year] += offered
    ranks = {programme: by_year for programme, by_year in ranks.items() if programme[0] not in vocational}

    # ---- When did the university open the major? First students come one year after the round ----
    openings, universities = collections.defaultdict(set), set()
    for event in read_csv(DATA / "china_majors_events.csv"):
        university = tidy(event["university"])
        universities.add(university)
        if event["event"] == "new" and not event["second_degree"] and int(event["round"]) >= 2012:
            openings[university, event["major_today_zh"]].add(int(event["round"]) + 1)
    starts = {(code, major): set().union(*(openings.get((name, major), set()) for name in names_of[code]))
              for code, major in ranks}
    in_part_1 = {code for code, names in names_of.items() if names & universities}

    # ---- Compare every new major with the middle one of its older neighbours ----
    neighbours = collections.defaultdict(list)
    for (code, major), by_year in ranks.items():
        if since[major] is None:
            for year, rank in by_year.items():
                neighbours[year, code, class_of[major]].append(rank)
    compared, better, counted = collections.Counter(), collections.Counter(), collections.Counter()
    for (code, major), by_year in ranks.items():
        for year, rank in by_year.items():
            group = "older" if since[major] is None else "new"
            counted["programmes", group, year] += 1
            counted["places", group, year] += places[(code, major), year]
            around = neighbours.get((year, code, class_of[major]))
            if group == "new" and around:
                wave = "2012-2016" if since[major] <= 2016 else "2017-2020" if since[major] <= 2020 else "2021-2025"
                for key in (year, major, (wave, "all"), (wave, year)):
                    compared[key] += 1
                    better[key] += rank < statistics.median(around)

    def follow(autumn, years):
        """Distance (in logarithms) to neighbours that are at least four years older, for programmes seen in all years."""
        older = collections.defaultdict(list)
        for (code, major), by_year in ranks.items():
            latest = max(starts[code, major], default=None)
            old_enough = latest <= autumn - 4 if latest else since[major] is None
            if code in in_part_1 and old_enough and all(year in by_year for year in years):
                older[code, class_of[major]].append(by_year)
        found = []
        for (code, major), by_year in ranks.items():
            around = older.get((code, class_of[major]))
            if code in in_part_1 and starts[code, major] == {autumn} and around and all(year in by_year for year in years):
                found.append((major, [math.log(by_year[year]) - statistics.median(math.log(other[year]) for other in around)
                                      for year in years]))
        return found

    # ---- Now the workbook ----
    results = openpyxl.load_workbook(RESULTS / "majors_pay_and_demand.xlsx", data_only=True)["Results"]

    def table(number):
        """The rows of one table on the sheet Results, without its title rows."""
        lines = iter(results.iter_rows(max_col=11, values_only=True))
        next(line for line in lines if str(line[0]).startswith(f"{number}. "))
        next(line for line in lines if line[1] is not None)
        found = []
        for line in lines:
            if line[0] is None:
                return found
            found.append(line)
        return found

    checks = []         # (what, this script, workbook)
    for year, times, wanted, *_ in table(1)[:7]:
        checks += [(f"compared {year}", compared[year], times), (f"more wanted {year}", better[year], wanted)]
    for wave, times, *shares in table(2):
        checks.append((wave, compared[wave, "all"], times))
        checks += [(f"{wave} in {year}", better[wave, year] / compared[wave, year], share)
                   for year, share in zip(YEARS, shares) if compared[wave, year]]
    for text, times, share, *_ in table(3):
        major = text.split(",")[0]
        checks += [(major, compared[major], times), (f"share {major}", better[major] / compared[major], share)]
    for year, older_places, new_places, _, older, new, *_ in table(5):
        checks += [(f"programmes {year}", counted["programmes", "older", year], older),
                   (f"new programmes {year}", counted["programmes", "new", year], new)]
        if year < 2026:                             # no places in the table of 2026
            checks += [(f"places {year}", counted["places", "older", year], older_places),
                       (f"new places {year}", counted["places", "new", year], new_places)]
    first_years = []
    for autumn, number, *shares in table(6):
        followed = follow(autumn, range(autumn, 2027))
        checks.append((f"opened {autumn}", len(followed), number))
        checks += [(f"opened {autumn}, year {age + 1}", sum(gaps[age] < 0 for _, gaps in followed) / len(followed), share)
                   for age, share in enumerate(shares[:2027 - autumn])]
        first_years += follow(autumn, [autumn])
    for is_new, (text, number, wanted, share, distance, *_) in zip((True, False), table(7)):
        gaps = [gap for major, (gap,) in first_years if (since[major] is not None) == is_new]
        checks += [(text, len(gaps), number), (text, sum(gap < 0 for gap in gaps), wanted),
                   (text, sum(gap < 0 for gap in gaps) / len(gaps), share),
                   (text, math.exp(statistics.fmean(gaps)) - 1, distance)]

    different = [check for check in checks if abs(check[1] - check[2]) > 1e-9]
    lines = [f"{sum(map(len, printed.values()))} rows read from the official files",
             f"{len(checks)} numbers compared with the workbook, {len(different)} different",
             *(f"  {what}: here {here}, workbook {there}" for what, here, there in different)]
    write_log("check_second_calculation.txt", lines)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
