"""Step 6: check the finished table against numbers that do not come from us, and check that its columns fit together.

Reads data/china_majors_events.csv, writes logs/check_table.txt.
"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import lookup
from codes import CATALOGUE_1998, CATALOGUE_2025, OLD_NAMES, SUCCESSORS, successors
from files import DATA, read_csv, write_log

ROWS = read_csv(DATA / "china_majors_events.csv")
LINES = []


def test(what, ours, theirs):
    LINES.append(f"{'ok       ' if ours == theirs else 'DIFFERENT'} {what}: ours {ours}, theirs {theirs}")


def ministry_totals():
    LINES.append("1. TOTALS PRINTED IN THE MINISTRY'S OWN NOTICES")
    count = collections.Counter((int(row["round"]), row["event"]) for row in ROWS if row["list"] == "main")

    for year, (both, new, changed, refused, closed, _paused, _address) in lookup.totals().items():
        if year == 2003:                                    # we have the total, but not the list
            continue
        if year == 2004:                                    # one number for everything except the refused majors
            together = count[year, "new"] + count[year, "changed"] + count[year, "closed"]
            test("2004 new, changed or closed", together, int(both))
            continue
        if both:
            test(f"{year} new or changed", count[year, "new"] + count[year, "changed"], int(both))
        if new:
            test(f"{year} new", count[year, "new"], int(new))
        if changed:
            test(f"{year} changed", count[year, "changed"], int(changed))
        if refused:
            test(f"{year} refused", count[year, "refused"], int(refused))
        if closed and year not in (2005, 2023, 2024):       # here the closed majors exist only as a total
            test(f"{year} closed", count[year, "closed"], int(closed))

    # These lists were never published, so there must be no rows
    never_published = [(2012, "changed"), (2012, "closed"), (2023, "closed"), (2024, "closed")]
    never_published += [(year, "refused") for year in range(2013, 2025)]
    for year, event in never_published:
        test(f"{year} {event}, no such list exists, so no rows", count[year, event], 0)

    second = collections.Counter((row["round"], row["event"]) for row in ROWS if row["list"] == "second degree")
    test("2005 second degrees, new", second["2005", "new"], 21)
    test("2005 second degrees, refused", second["2005", "refused"], 30)
    test("2010 July notice, strategic industries", sum("2010industry" in row["source_file"] for row in ROWS), 140)


# How many universities got a major, as newspapers wrote at that time
NEWS_REPORTS = [
    ("2015", "数据科学与大数据技术", 3),         # data science
    ("2016", "数据科学与大数据技术", 32),
    ("2017", "数据科学与大数据技术", 248),
    ("2017", "机器人工程", 60),                 # robotics
    ("2018", "人工智能", 35),                   # artificial intelligence
    ("2018", "智能科学与技术", 96),              # intelligence science
    ("2018", "机器人工程", 101),
    ("2019", "人工智能", 180),
    ("2019", "数据科学与大数据技术", 138),
]


# How many majors one province got. 2004: newspapers in March 2005. 2005: the list of Shandong's education department.
# The second name is a university that has another authority in our table, but that the report counts too.
PROVINCES = [
    ("2004", "天津市", "南开大学", 42),  # Tianjin, and Nankai University
    ("2004", "广西壮族自治区", "桂林电子工业学院", 78),  # Guangxi, and the electronics college in Guilin
    ("2005", "山东省", "", 248),  # Shandong
]


def news_reports():
    LINES.append("\n2. NUMBERS FROM NEWS REPORTS AND PROVINCES")
    for year, major, reported in NEWS_REPORTS:
        universities = {row["university"] for row in ROWS
                        if row["round"] == year and row["major_zh"] == major
                        and row["event"] == "new" and not row["second_degree"]}
        test(f"{year} universities that got {major}", len(universities), reported)

    for year, province, one_more, reported in PROVINCES:
        majors = [row for row in ROWS if row["round"] == year and row["list"] == "main"
                  and row["event"] in ("new", "changed")
                  and (row["authority_zh"] == province or row["university"] == one_more)]
        test(f"{year} new or changed majors in {province}", len(majors), reported)


def years_in_the_catalogue():
    """The catalogue prints the year in which a major was added. Our table should see its first opening in that year."""
    first = {}
    for row in sorted(ROWS, key=lambda row: int(row["round"])):
        if row["event"] == "new" and not row["second_degree"]:
            first.setdefault(row["major_zh"], row["round"])

    # These three existed before 2012, were merged into others then and came back later
    came_back = {"系统科学与工程", "电机电器智能化", "应急管理"}
    majors = [row for row in read_csv(DATA / "years_added.csv")
              if "2013" <= row["round_added"] <= "2024" and row["major_zh"] not in came_back]
    odd = [(row["major_zh"], row["round_added"], first.get(row["major_zh"], "never")) for row in majors
           if first.get(row["major_zh"]) != row["round_added"]]
    test("majors whose first opening in our table is not the year printed in the ministry's catalogue "
         f"(of {len(majors)})", len(odd), 0)
    LINES.extend(f"      {major}" for major in odd)


# Looked at one by one: the same major, only printed a little differently
OTHER_SPELLING = {"视光学", "信息管理与电子商务", "电子商务管理", "康复医学", "中西医全科医学", "僧伽罗语",
                  "希伯来语", "计算机软件"}


def old_code(row):
    return re.match(r"\d*", row["code_printed"]).group(0)


def old_name(row):
    code = old_code(row)
    return OLD_NAMES.get(code) or CATALOGUE_1998.get(code, {}).get("name", "")


def columns_fit():
    LINES.append("\n3. DOES EVERY COLUMN FIT THE OTHERS")

    def none(what, is_wrong):
        test(what, sum(bool(is_wrong(row)) for row in ROWS), 0)

    test("ids that occur twice", len(ROWS) - len({row["id"] for row in ROWS}), 0)
    needed = ("major_zh", "major_en", "university", "event", "round")
    none("rows without Chinese name, English name, university, event or round",
         lambda row: not all(row[column] for column in needed))

    none("code today not in the 2025 catalogue",
         lambda row: row["code_today"] and row["code_today"] not in CATALOGUE_2025)
    none("name of today's code differs from the catalogue",
         lambda row: row["code_today"] and CATALOGUE_2025[row["code_today"]]["name"] != row["major_today_zh"])
    none("class or field does not fit the code",
         lambda row: row["code_today"]
         and (row["class_code"], row["field_code"]) != (row["code_today"][:4], row["code_today"][:2]))

    none("lists since 2012: same code, but another name than the catalogue",
         lambda row: int(row["round"]) >= 2012 and row["code_match"] == "same"
         and row["major_zh"] != row["major_today_zh"])
    none("lists before 2012: code and name do not belong together",
         lambda row: int(row["round"]) < 2012 and old_name(row) and old_name(row) != row["major_zh"]
         and row["major_zh"] not in OTHER_SPELLING and row["code_match"] != "by name")
    none("split majors that got one code anyway",
         lambda row: int(row["round"]) < 2012 and old_code(row) in SUCCESSORS
         and len(successors(old_code(row))) > 1 and row["code_today"])

    none("refused majors with a first year of students",
         lambda row: row["event"] in ("refused", "closed", "to be inspected") and row["students_from"])
    none("themes on rows without a clear code",
         lambda row: not row["code_today"] and not row["code_options"]
         and any(row[column] for column in row if column.startswith("theme_")))


ministry_totals()
news_reports()
years_in_the_catalogue()
columns_fit()
write_log("check_table.txt", LINES)

different = [line for line in LINES if line.startswith("DIFFERENT")]
print(sum(line.startswith(("ok", "DIFFERENT")) for line in LINES), "checks,", len(different), "different")
print("\n".join(different))
