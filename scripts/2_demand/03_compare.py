"""Step 3: are new majors more wanted than older majors of the same class, at the same university, in the same year?

Reads data/shandong_2020_2026.csv, writes data/new_against_older.csv and logs/compare.txt.
How the comparison works is explained in programmes.py.
"""
from programmes import WAVES, compare, in_every_year, load, regression, summary
import csv_tables
from files import write_log

_, programmes = load()
compared = compare(programmes)
compared["every_year"] = in_every_year(compared)

NAMES_IN_FILE = {
    "year": "year", "university": "university", "major_zh": "major_zh", "major_en": "major_en",
    "class": "compared_in_class", "since": "in_national_list_since_round", "wave": "wave",
    "rank": "rank_last_admitted", "older": "middle_rank_of_older_majors", "n_older": "number_of_older_majors",
    "more_wanted": "more_wanted", "places": "places", "older_places": "middle_places_of_older_majors",
    "opened": "opened_here_in_rounds", "university_code": "university_code",
    "every_year": "compared_every_year_2021_2026",
}
csv_tables.save(compared[list(NAMES_IN_FILE)].rename(columns=NAMES_IN_FILE), "new_against_older.csv")

LINES = [f"{len(programmes)} programmes, {programmes.new.sum()} of them new majors",
         f"{len(compared)} new ones have an older major of the same class next to them, "
         f"{programmes.new.sum() - len(compared)} have none and are left out"]


def show(title, text):
    LINES.extend(["", title, text])


show("By year", summary(compared, "year").to_string())
show("By the years in which the major joined the national list: share that is more wanted",
     compared.pivot_table(index="wave", columns="year", values="more_wanted", aggfunc="mean").round(2).to_string())
show("The same, number of comparisons",
     compared.pivot_table(index="wave", columns="year", values="more_wanted", aggfunc="size").to_string())


# ---- Does the result hold if we compare in another way? ------------------------------------------------------

def shares(table):
    return ", ".join(f"{year}: {share:.1%}" for year, share in table.groupby("year").more_wanted.mean().items())


years_present = programmes.groupby("university_code").year.nunique()
always_there = years_present[years_present == 7].index
show(f"Only the {len(always_there)} universities that are in all seven tables",
     shares(compared[compared.university_code.isin(always_there)]))

before_2026 = programmes[programmes.year < 2026]            # the table of 2026 prints no places
show("Only older majors with a similar number of places (two thirds to one and a half times)",
     shares(compare(before_2026, similar_places=True)))

same_subjects = compare(programmes[programmes.year == 2026], same_subjects=True)
show("2026, only older majors that ask for the same school subjects",
     f"{len(same_subjects)} comparisons, {same_subjects.more_wanted.mean():.1%} more wanted, "
     f"without this rule {compared[compared.year == 2026].more_wanted.mean():.1%}")

show("With programmes for future teachers",
     shares(compare(load(("ordinary", "teacher training"))[1])))


def regression_line(label, part, **options):
    result = regression(part, **options)
    return (f"  {label}: {result['effect']:+.1%} (95% range {result['low']:+.1%} to {result['high']:+.1%}), "
            f"{result['programmes']} programmes, {result['universities']} universities")


show("As a regression: how much worse (plus) the last rank of a new major is", "\n".join([
    regression_line("all years", programmes),
    regression_line("2020 to 2025", before_2026),
    regression_line("2020 to 2025, same number of places", before_2026, with_places=True),
    *(regression_line(f"joined the list {wave}", programmes[programmes.wave.isin([wave, "older"])]) for wave in WAVES)]))

write_log("compare.txt", LINES)
print("\n".join(LINES[:2]))
print(f"more wanted than the older ones: {compared.more_wanted.mean():.1%}. Details in logs/compare.txt")
