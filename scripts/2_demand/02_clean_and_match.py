"""Step 2: add clean names, English names, groups and our own openings to every printed row. No row is dropped.

Reads data/shandong_2020_2026_as_printed.csv and the results of part 1.
Writes data/shandong_2020_2026.csv and logs/clean_and_match.txt.
"""
import collections
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import csv_tables
import lookup
from codes import CATALOGUE_2025, CATALOGUE_2026
from files import write_log


def tidy(text):
    """No spaces, and Western brackets everywhere."""
    return re.sub(r"\s+", "", text.replace("（", "(").replace("）", ")"))


rows = csv_tables.read("shandong_2020_2026_as_printed.csv")
events = csv_tables.read("china_majors_events.csv")


# ---- 1. Take the printed text apart --------------------------------------------------------------------------

# "01经济学(中外合作办学)" = number in the university's list, major, note
parts = rows.major_printed.map(tidy).str.extract(r"^([0-9A-Z]{2})([^(]+)(.*)$")
assert parts.notna().all().all()
rows["list_code"], rows["major_zh"], rows["note"] = parts[0], parts[1], parts[2]
rows["university_code"] = rows.university_printed.str[:4]
rows["university"] = rows.university_printed.str[4:].map(tidy)


# ---- 2. What we know about the major -------------------------------------------------------------------------

years_added = csv_tables.read("years_added.csv")
CODE = {major["name"]: code[:6] for code, major in CATALOGUE_2026.items()}
assert set(CODE) == set(years_added.major_zh)


def without_commas(name):
    return re.sub("[、，,]", "", name)          # they are printed differently from list to list


official_name = {without_commas(name): name for name in years_added.major_zh}
rows["major_zh"] = [official_name.get(without_commas(name), name) for name in rows.major_zh]

names = lookup.major_names()
in_2026 = {major["name"]: major for major in CATALOGUE_2026.values()}
# The list of 2026 moved 11 new majors into a class of their own (交叉, interdisciplinary).
# For the comparison they stay in their class of 2025, because their older neighbours are there.
in_2025_or_2026 = in_2026 | {major["name"]: major for major in CATALOGUE_2025.values()}

class_en = dict(zip(events.class_zh, events.class_en)) | {"交叉学科": "Interdisciplinary Studies"}
field_en = dict(zip(events.field_zh, events.field_en)) | {"交叉学科": "Interdisciplinary Studies"}
since = {name: round_ if round_.isdigit() else "2012 or before"
         for name, round_ in zip(years_added.major_zh, years_added.round_added)}


def fact(function):
    """Apply a function to every official major. All other rows stay empty."""
    known = {name: function(name) for name in CODE}
    return [known.get(name, "") for name in rows.major_zh]


rows["major_en"] = fact(lambda name: names[name]["en"])
rows["meaning"] = fact(lambda name: names[name]["mark"])
rows["code_2026"] = fact(CODE.get)
rows["class_zh"] = fact(lambda name: in_2026[name]["class"] or in_2026[name]["field"])
rows["class_en"] = rows.class_zh.map(class_en).fillna("")
rows["compared_in_class"] = fact(lambda name: in_2025_or_2026[name]["class"])
rows["field_zh"] = fact(lambda name: in_2026[name]["field"])
rows["field_en"] = rows.field_zh.map(field_en).fillna("")
rows["in_national_list_since_round"] = fact(since.get)


# ---- 3. What kind of row is it? Only "ordinary" rows are compared later --------------------------------------

# 职业 = vocational, 师范 = teacher training. A university with both words trains teachers and is an ordinary one.
vocational = set(rows[rows.university.str.contains("职业") & ~rows.university.str.contains("师范")].university_code)

BROAD_CLASS = "试验班|实验班|基地班|英才班|创新班|拔尖|学院$"           # experimental and elite classes, whole schools
TEACHERS = r"\((师范类?|师范生|师范专业)\)"
PARTNER = ("合作|联合培养|产教融合|校企|订单|嵌入式|外包|国际班|交流计划|分校招生|文凭项目|ACCA|AISEC|产业学院|"
           r"2加2|3加1|4加0|2\+2|3\+1|4\+0|海外|国外|境外")             # with a company or a foreign university
RESTRICTED = "专项|定向|公费|预科|民族|就业班|全科|走读|面向|边防|退役"      # only for some applicants, or with a contract


def kind(major, note, university):
    if university in vocational:
        return "vocational university"
    if university.startswith("Y"):
        return "special programme code (Y)"
    if major not in CODE:
        if "预科" in major:
            return "preparatory course"
        return "broad class" if major.endswith("类") or re.search(BROAD_CLASS, major) else "vocational major"
    if note == "":
        return "ordinary"
    if re.fullmatch(TEACHERS, note):
        return "teacher training"
    if re.search(PARTNER, note):
        return "partner or abroad"
    return "restricted pool" if re.search(RESTRICTED, note) else "other note"


rows["kind"] = [kind(*row) for row in zip(rows.major_zh, rows.note, rows.university_code)]


# ---- 4. When did this university open this major? ------------------------------------------------------------

# 青岛大学(原...) = the name now and, behind 原 (formerly), an older one.
# The province keeps the code when a university changes its name, so we collect all names of a code.
def name_now(name):
    return re.sub(r"\(原.*?\)", "", name)


all_names = collections.defaultdict(set)
for code, name in zip(rows.university_code, rows.university):
    all_names[code] |= {name_now(name), *re.findall(r"\(原(.*?)\)", name)}
latest = rows.sort_values("year").groupby("university_code").university.last().map(name_now)
rows["university_latest_name"] = rows.university_code.map(latest)

our_universities = set(events.university.map(tidy))
rows["university_in_our_table"] = ["yes" if all_names[code] & our_universities else "" for code in rows.university_code]

openings = collections.defaultdict(set)
new = events[(events.event == "new") & (events.second_degree == "")]
for university, major, round_ in zip(new.university.map(tidy), new.major_today_zh, new["round"]):
    openings[university, major].add(int(round_))


def opened(code, major):
    rounds = {round_ for name in all_names[code] for round_ in openings.get((name, major), ())}
    return ";".join(map(str, sorted(rounds)))


rows["opened_here_in_rounds"] = [opened(code, major) if major in CODE else ""
                                 for code, major in zip(rows.university_code, rows.major_zh)]


# ---- 5. Places -----------------------------------------------------------------------------------------------

# The table of 2020 prints two numbers. The second one is what the later tables print too.
rows["places"] = rows.places.where(rows.year != "2020", rows.places_offered_2020)

COLUMNS = ["year", "row_in_file", "university_code", "university", "university_latest_name", "major_zh", "major_en",
           "meaning", "note", "kind", "places", "rank_last_admitted", "rank_note", "subjects_required_2026",
           "in_national_list_since_round", "opened_here_in_rounds", "university_in_our_table", "code_2026",
           "class_zh", "class_en", "compared_in_class", "field_zh", "field_en", "list_code", "major_printed",
           "university_printed"]
csv_tables.save(rows[COLUMNS], "shandong_2020_2026.csv")

official = rows[rows.major_zh.isin(CODE)]
LINES = [f"{len(rows)} rows, {official.major_zh.nunique()} of the {len(CODE)} official majors are in the tables",
         pd.crosstab(rows.kind, rows.year, margins=True, margins_name="all").to_string()]
write_log("clean_and_match.txt", LINES)
print("\n".join(LINES))
