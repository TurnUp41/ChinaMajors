"""Step 4: what happens to a programme in the years after a university has opened it?

Takes the openings of the rounds 2019 to 2024 (first students in autumn 2020 to 2025) from part 1 and follows them
in the Shandong tables until 2026. The neighbours are majors of the same class at the same university that are at
least four years older.

Writes data/after_opening_by_cohort.csv, data/after_opening_programmes.csv, data/after_opening_first_year.csv
and logs/after_opening.txt.
"""
import numpy as np
import pandas as pd

from programmes import load, with_openings
import csv_tables
from files import write_log

LAST_YEAR = 2026
AUTUMNS = range(2020, 2026)
PLACE = ["university_code", "class", "major_zh"]

rows, programmes = load()
known = with_openings(programmes)
known["log_rank"] = np.log(known["rank"])


def follow(autumn, last_year):
    """Programmes that opened in this autumn, and how far they are from their neighbours in every year since then.

    The distance is in logarithms, below zero means more wanted. Only programmes and neighbours that are printed in
    every single year count. So a change cannot come from programmes that appear or disappear.
    """
    years = list(range(autumn, last_year + 1))

    def by_year(part):
        table = part[part.year.isin(years)].pivot_table(index=PLACE, columns="year", values="log_rank")
        return table.reindex(columns=years).dropna()

    started = by_year(known[(known.first_students == autumn) & (known.openings == 1)])
    # A major that is new in the country, but without an opening in part 1, could be young as well. Do not use it.
    unclear = known.new & (known.first_students == 0)
    neighbours = by_year(known[(known.first_students <= autumn - 4) & ~unclear])
    middle = neighbours.groupby(["university_code", "class"]).median()
    middle = middle.reindex(started.index.droplevel("major_zh"))
    return (started - middle.to_numpy()).dropna()


# ---- The same programmes year after year ---------------------------------------------------------------------

cohorts, details = [], []
for autumn in AUTUMNS:
    distance = follow(autumn, LAST_YEAR)
    for year in distance.columns:
        cohorts.append({
            "first_students": autumn, "year": year, "age": year - autumn, "programmes": len(distance),
            "universities": distance.index.get_level_values("university_code").nunique(),
            "share_more_wanted": (distance[year] < 0).mean(),
            "mean_gap": np.exp(distance[year].mean()) - 1, "median_gap": np.exp(distance[year].median()) - 1})
    details.append(distance.assign(first_students=autumn).reset_index())
cohorts = pd.DataFrame(cohorts)
csv_tables.save(cohorts, "after_opening_by_cohort.csv")
csv_tables.save(pd.concat(details).rename(columns={"class": "compared_in_class"}), "after_opening_programmes.csv")


def by_age(value, digits):
    return cohorts.pivot_table(index="first_students", columns="age", values=value).round(digits).to_string()


LINES = ["Number of programmes per autumn: " + str(cohorts.groupby("first_students").programmes.first().to_dict()),
         "", "Share that is more wanted than the older neighbours, by age in years", by_age("share_more_wanted", 2),
         "", "Average distance to the neighbours (0.03 = rank 3 percent worse)", by_age("mean_gap", 3)]


# ---- Only the first year: is the major new in the whole country, or only at this university? -----------------

new_in_country = dict(zip(programmes.major_zh, programmes.new))
first_years = []
for autumn in AUTUMNS:
    distance = follow(autumn, autumn).rename(columns={autumn: "distance"}).reset_index()
    first_years.append(distance.assign(first_students=autumn, new_in_country=distance.major_zh.map(new_in_country)))
first_years = pd.concat(first_years)
csv_tables.save(first_years.rename(columns={"class": "compared_in_class"}), "after_opening_first_year.csv")

LINES += ["", "First year only: more wanted than the older neighbours"]
for autumn, group in first_years.groupby("first_students"):
    new, older = (group[group.new_in_country == state].distance for state in (True, False))
    LINES.append(f"  {autumn}: major new in the country {(new < 0).mean():.0%} of {len(new)}, "
                 f"older major {(older < 0).mean():.0%} of {len(older)}")


# ---- How many openings can we see at all? --------------------------------------------------------------------

def plain_name(name):
    return name.replace("（", "(").replace("）", ")").replace(" ", "")


events = csv_tables.read("china_majors_events.csv")
events = events[(events.event == "new") & (events.second_degree == "")]
code_of = {plain_name(name): code for code, name in
           rows.drop_duplicates(["university_code", "university"])[["university_code", "university"]].itertuples(index=False)
           if not code.startswith("Y")}

LINES += ["", "Openings that can be seen in the table of their first year"]
sentence = "  {}: {} openings, {} at universities that take students from Shandong, {} printed as an ordinary programme"
numbers = []
for autumn in AUTUMNS:
    opened = events[events["round"] == str(autumn - 1)]
    here = [(code_of[plain_name(university)], major)
            for university, major in zip(opened.university, opened.major_today_zh) if plain_name(university) in code_of]
    printed = rows[(rows.year == autumn) & (rows.kind == "ordinary")]
    seen = set(zip(printed.university_code, printed.major_zh))
    numbers.append((len(opened), len(here), sum(programme in seen for programme in here)))
    LINES.append(sentence.format(autumn, *numbers[-1]))
LINES.append(sentence.format("all years", *map(sum, zip(*numbers))))

write_log("after_opening.txt", LINES)
print("\n".join(LINES[:5]))
print("Details in logs/after_opening.txt")
