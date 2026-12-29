"""Step 6: one line for every major of the national list of 2026, and all printed rows of the newest majors.

Writes data/by_major.csv, data/newest_majors_rows.csv and logs/by_major.txt.
"""
import collections
import statistics
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from programmes import PROGRAMME, load

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import csv_tables
import lookup
from codes import CATALOGUE_2026
from files import write_log

rows, programmes = load()


# ---- How wanted is every single programme? -------------------------------------------------------------------

def middle_of_the_others():
    """For every programme the middle rank of the OTHER older majors of its class, at its university in that year."""
    older = collections.defaultdict(dict)
    keys = list(zip(programmes.year, programmes.university_code, programmes["class"]))
    for key, major, rank, new in zip(keys, programmes.major_zh, programmes["rank"], programmes.new):
        if not new:
            older[key][major] = rank
    middle = []
    for key, major in zip(keys, programmes.major_zh):
        others = [rank for name, rank in older[key].items() if name != major]
        middle.append(statistics.median(others) if others else np.nan)
    return middle


programmes["others"] = middle_of_the_others()
programmes["better"] = (programmes["rank"] < programmes.others).where(programmes.others.notna())

at_university = programmes.groupby(["year", "university_code"])["rank"]
programmes["place"] = at_university.rank(method="min")
programmes["of"] = at_university.transform("size")
# 0 = the most wanted major of the university, 100 = the least wanted. With fewer than 5 majors this says nothing.
position = (programmes.place - 1) / (programmes.of - 1) * 100
programmes["position"] = position.where(programmes.of >= 5)


# ---- One line per major --------------------------------------------------------------------------------------

names = lookup.major_names()
events = csv_tables.read("china_majors_events.csv")
years_added = csv_tables.read("years_added.csv").set_index("major_zh").round_added
pay = csv_tables.read("pay_2025_graduates_top30.csv").set_index("major_zh").yuan_per_month
graduates = csv_tables.read("graduates_per_major_29.csv").set_index("major_zh").graduates_nationwide_range

INTERDISCIPLINARY = {"交叉学科": "Interdisciplinary Studies"}      # a new field without classes
class_en = dict(zip(events.class_zh, events.class_en)) | INTERDISCIPLINARY
field_en = dict(zip(events.field_zh, events.field_en)) | INTERDISCIPLINARY
code_of = {major["name"]: code[:6] for code, major in CATALOGUE_2026.items()}
group_of = {major["name"]: major for major in CATALOGUE_2026.values()}

majors = pd.DataFrame(index=pd.Index(sorted(code_of, key=code_of.get), name="major_zh"))


def add(name, values):
    """Numbers per major. A major that does not appear gets a 0."""
    majors[name] = values.reindex(majors.index).fillna(0).astype(int)


majors["major_en"] = [names[major]["en"] for major in majors.index]
majors["meaning"] = [names[major]["mark"] for major in majors.index]
majors["code_2026"] = [code_of[major] for major in majors.index]
majors["class_zh"] = [group_of[major]["class"] or group_of[major]["field"] for major in majors.index]
majors["class_en"] = [class_en.get(name) or field_en.get(name, "") for name in majors.class_zh]
majors["field_zh"] = [group_of[major]["field"] for major in majors.index]
majors["field_en"] = majors.field_zh.map(field_en)
majors["in_national_list_since_round"] = [int(added) if added.isdigit() else "2012 or before"
                                          for added in years_added[majors.index]]

first_degrees = events[events.second_degree == ""]
add("openings_1999_2024", first_degrees[first_degrees.event == "new"].major_today_zh.value_counts())
add("closings_in_our_table", first_degrees[first_degrees.event == "closed"].major_today_zh.value_counts())
by_year = {year: group.groupby("major_zh") for year, group in programmes.groupby("year")}
for year, group in by_year.items():
    add(f"universities_{year}", group.size())
for year, group in by_year.items():
    if year < 2026:                                             # the table of 2026 prints no places
        add(f"places_{year}", group.places.sum())
compared = programmes[programmes.better.notna()].groupby("major_zh").better
add("compared", compared.size())
add("more_wanted", compared.sum())
for year, group in by_year.items():
    majors[f"position_{year}"] = group.position.mean().round(0).reindex(majors.index)
majors["pay_2025_graduates_yuan"] = pd.to_numeric(pay.reindex(majors.index))
majors["graduates_nationwide"] = graduates.reindex(majors.index)
csv_tables.save(majors, "by_major.csv", index=True)


# ---- All printed rows of the majors that were new in the whole country in 2025 and 2026 -----------------------

NEWEST = {round_: set(years_added.index[years_added == round_]) for round_ in ("2024", "2025")}
measures = ["place", "of", "others", "better"]
newest = rows[rows.major_zh.isin(NEWEST["2024"] | NEWEST["2025"])].merge(
    programmes[PROGRAMME + measures], on=PROGRAMME, how="left")
newest.loc[newest.kind != "ordinary", measures] = np.nan        # these numbers only belong to the ordinary rows
csv_tables.save(newest[["year", "major_zh", "major_en", "note", "university", "kind", "places", "rank_last_admitted",
                        *measures, "in_national_list_since_round", "class_zh", "subjects_required_2026",
                        "university_code"]], "newest_majors_rows.csv")


# ---- The numbers for the text --------------------------------------------------------------------------------

comparable = programmes[programmes.better.notna()]
LINES = [f"{len(majors)} majors in the list of 2026, "
         f"{majors.filter(like='universities_').any(axis=1).sum()} of them have an ordinary row in the tables"]
for name, group in (("older majors against the other older ones", comparable[~comparable.new]),
                    ("new majors against the older ones", comparable[comparable.new])):
    LINES.append(f"{name}: more wanted in {int(group.better.sum())} of {len(group)} cases = {group.better.mean():.1%}")

for name in ("programmes", "places"):
    per_group = programmes[programmes.year < (2027 if name == "programmes" else 2026)].groupby(["year", "new"])
    table = (per_group.size() if name == "programmes" else per_group.places.sum()).unstack()
    share = table[True] / table.sum(axis=1)
    LINES.append(f"share of new majors in all {name}: " + ", ".join(f"{year} {value:.1%}" for year, value in share.items()))

for round_, new_majors in NEWEST.items():
    year = int(round_) + 1
    printed = newest[(newest.year == year) & newest.major_zh.isin(new_majors)]
    ordinary = printed[printed.kind == "ordinary"]
    LINES.append(f"new in the country in {year}: {printed.major_zh.nunique()} of {len(new_majors)} majors are printed, "
                 f"{len(printed)} rows, {len(ordinary)} of them ordinary, "
                 f"{int((ordinary.place / ordinary.of <= 0.5).sum())} in the better half of their university")


# ---- Other single numbers for results/what-we-found.md -------------------------------------------------------

LINES.append("")
usual = np.log(comparable["rank"] / comparable.others)[~comparable.new].abs().median()
LINES.append(f"usual distance of an older major to the other older ones: {np.exp(usual) - 1:.1%} up or down")
average = programmes.groupby("new").position.mean()
LINES.append(f"average position inside the university: new majors {average[True]:.0f}, older majors {average[False]:.0f}")


def same_universities(major, start):
    """How a major did in an earlier year and in 2026, only at universities that print it in every year between."""
    here = programmes[programmes.major_zh == major].assign(distance=lambda table: table["rank"] / table.others - 1)
    parts = []
    for measure, form in (("position", ".0f"), ("distance", "+.1%")):
        always = here.pivot(index="university_code", columns="year", values=measure)[list(range(start, 2027))].dropna()
        middle = always.mean() if measure == "position" else always.median()
        parts.append(f"{measure} {middle[start]:{form}} -> {middle[2026]:{form}} at {len(always)} universities")
    return f"{major} from {start} to 2026: {', '.join(parts)}"


LINES += [same_universities("土木工程", 2020), same_universities("智能制造工程", 2021), same_universities("机器人工程", 2021)]

# 低空技术与工程 = low-altitude flight, 具身智能 = embodied AI, 数字贸易 = digital trade
for major in ("低空技术与工程", "具身智能", "数字贸易"):
    here = newest[(newest.major_zh == major) & (newest.year == 2026) & (newest.kind == "ordinary")]
    places = ", ".join(f"{university} {place:.0f} of {of:.0f}" for university, place, of in
                       here[["university", "place", "of"]].sort_values("place").itertuples(index=False))
    LINES.append(f"{major} 2026: better half at {(here.place / here.of <= 0.5).sum()} of {len(here)} universities ({places})")

write_log("by_major.txt", LINES)
print("\n".join(LINES))
