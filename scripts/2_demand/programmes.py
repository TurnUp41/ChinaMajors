"""From printed rows to programmes, and the comparison of new with older majors. Used by the steps that follow.

A programme is one major at one university in one year. "New" means that the major joined the national list
after its edition of 2012. How wanted a programme is, we read from the rank of the last student who got in:
the smaller the rank, the more wanted the programme.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import csv_tables

PROGRAMME = ["year", "university_code", "major_zh"]
NEIGHBOURS = ["year", "university_code", "class"]       # who is compared with whom
WAVES = ("2012-2016", "2017-2020", "2021-2025")         # when a new major joined the national list


def load(kinds=("ordinary",), of_several_rows="max"):
    """Returns all printed rows, and the programmes of the wanted kinds that have a rank.

    A few majors are printed in several rows. Normally the last student of all these rows counts ("max").
    """
    rows = csv_tables.read("shandong_2020_2026.csv")
    rows["year"] = rows.year.astype(int)
    rows["rank"] = pd.to_numeric(rows.rank_last_admitted, errors="coerce")
    rows["places"] = pd.to_numeric(rows.places, errors="coerce")

    programmes = rows[rows.kind.isin(kinds) & rows["rank"].notna()].groupby(PROGRAMME, as_index=False).agg(**{
        "rank": ("rank", of_several_rows),
        "places": ("places", lambda places: places.sum(min_count=1)),
        "rows": ("rank", "size"),
        "class": ("compared_in_class", "first"),
        "since": ("in_national_list_since_round", "first"),
        "opened": ("opened_here_in_rounds", "first"),
        "in_our_table": ("university_in_our_table", "first"),
        "university": ("university_latest_name", "first"),
        "major_en": ("major_en", "first"),
        "subjects": ("subjects_required_2026", lambda subjects: " / ".join(sorted(set(subjects)))),
    })
    programmes["new"] = programmes.since.str.isdigit()
    joined = pd.to_numeric(programmes.since.where(programmes.new))
    programmes["wave"] = pd.cut(joined, [2011, 2016, 2020, 2025], labels=WAVES).astype(object).where(programmes.new, "older")
    return rows, programmes


def with_openings(programmes):
    """Only programmes at universities that we know from part 1, with their openings in the rounds since 2012.

    first_students is the autumn after the latest opening. 0 means that part 1 has no opening for this programme.
    """
    known = programmes[programmes.in_our_table == "yes"].copy()
    rounds = [[int(round_) for round_ in opened.split(";") if round_ and int(round_) >= 2012] for opened in known.opened]
    known["openings"] = [len(found) for found in rounds]
    known["first_students"] = [max(found, default=-1) + 1 for found in rounds]
    return known


def compare(programmes, same_subjects=False, similar_places=False):
    """Every new major against the middle one of the older majors of its class, at the same university and in the same year.

    New majors without an older neighbour are left out. The two switches make the comparison stricter: only
    neighbours that ask for the same school subjects, or only those with a similar number of places.
    """
    key = NEIGHBOURS + (["subjects"] if same_subjects else [])
    new, older = programmes[programmes.new], programmes[~programmes.new]
    if similar_places:
        both = new.merge(older[key + ["rank", "places", "major_zh"]], on=key, suffixes=("", "_older"))
        both = both[(both.places_older / both.places).between(2 / 3, 1.5)]
        middle = both.groupby(PROGRAMME).agg(older=("rank_older", "median"), n_older=("rank_older", "size"))
        found = new.merge(middle.reset_index(), on=PROGRAMME)
    else:
        middle = older.groupby(key).agg(older=("rank", "median"), n_older=("rank", "size"),
                                        older_places=("places", "median"))
        found = new.merge(middle.reset_index(), on=key)
    found["more_wanted"] = found["rank"] < found.older
    found["ratio"] = found["rank"] / found.older
    return found


def in_every_year(compared):
    """1 for programmes that can be compared in all six years from 2021 to 2026, otherwise 0."""
    years = compared[compared.year >= 2021].groupby(["university_code", "major_zh"]).year.nunique()
    return [int(years.get(programme, 0) == 6) for programme in zip(compared.university_code, compared.major_zh)]


def summary(compared, by):
    return compared.groupby(by, observed=True).agg(
        comparisons=("more_wanted", "size"), universities=("university_code", "nunique"),
        more_wanted=("more_wanted", "sum"), share=("more_wanted", "mean"), ratio=("ratio", "median")).round(3)


def regression(programmes, with_places=False):
    """The same question as a regression: logarithm of the rank on "new", with one constant for every group of neighbours.

    The standard errors allow that programmes of the same university move together. The effect is a share:
    0.04 means that the last student of a new major has a rank that is 4 percent worse.
    """
    used = programmes[programmes.groupby(NEIGHBOURS).new.transform("nunique") == 2]     # groups with new and older majors
    data = pd.DataFrame({"rank": np.log(used["rank"]), "new": used.new.astype(float)})
    if with_places:
        data["places"] = np.log(used.places)
    data -= data.groupby([used[column] for column in NEIGHBOURS]).transform("mean")     # takes out the constants
    y, x = data["rank"].values, data.drop(columns="rank").values

    slope = np.linalg.solve(x.T @ x, x.T @ y)
    left_over = y - x @ slope
    per_university = pd.DataFrame(x * left_over[:, None]).groupby(used.university_code.values).sum().values
    universities = len(per_university)
    inverse = np.linalg.inv(x.T @ x)
    spread = inverse @ (per_university.T @ per_university) @ inverse * universities / (universities - 1)
    error = np.sqrt(spread[0, 0])
    effect, low, high = (np.exp(slope[0] + step * error) - 1 for step in (0, -1.96, 1.96))
    return {"effect": effect, "low": low, "high": high, "programmes": len(used), "universities": universities}
