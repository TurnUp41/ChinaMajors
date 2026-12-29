"""Step 5: pay and number of graduates per major, typed off public pages and linked to our table of openings.

Reads scripts/lookup/pay_2025_graduates.txt and graduates_per_major.txt, the sources stand in there.
Writes data/pay_2025_graduates_top30.csv and data/graduates_per_major_29.csv.

Only the 30 best-paid majors are public. A new major with low pay cannot be seen anywhere.
"""
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import lookup
from codes import CATALOGUE_2026
from files import DATA, read_csv, write_csv

NAMES = lookup.major_names()
YEARS_ADDED = {row["major_zh"]: row for row in read_csv(DATA / "years_added.csv")}
CLASS_NAMES = {code[:4]: major["class"] for code, major in CATALOGUE_2026.items()}


def since(major):
    """The round in which the major joined the national list."""
    added = YEARS_ADDED[major]["round_added"]
    return added if added.isdigit() else "2012 or before"


def class_code(major):
    return YEARS_ADDED[major]["code"][:4]


events = collections.Counter((row["event"], row["major_today_zh"]) for row in read_csv(DATA / "china_majors_events.csv")
                             if not row["second_degree"])

best_paid = lookup.read("pay_2025_graduates.txt")
pay = []
for place, (major, yuan) in enumerate(best_paid, 1):
    same_class = [other for other, _ in best_paid if class_code(other) == class_code(major)]
    pay.append({
        "place": place, "major_zh": major, "major_en": NAMES[major]["en"], "yuan_per_month": yuan,
        "in_national_list_since": since(major), "new_since_2012": "yes" if since(major).isdigit() else "",
        "openings_in_our_table": events["new", major], "closings_in_our_table": events["closed", major],
        "class_zh": CLASS_NAMES[class_code(major)],
        "place_in_class": f"{same_class.index(major) + 1} of {len(same_class)}"})
write_csv(DATA / "pay_2025_graduates_top30.csv", pay, list(pay[0]))

graduates = [{"code": code, "major_zh": major, "major_en": NAMES[major]["en"], "graduates_nationwide_range": number,
              "share_of_men_percent": men, "in_national_list_since": since(major)}
             for code, major, number, men in sorted(lookup.read("graduates_per_major.txt"))]
write_csv(DATA / "graduates_per_major_29.csv", graduates, list(graduates[0]))

print(len(pay), "best-paid majors, new ones among them:")
for row in pay:
    if row["new_since_2012"]:
        print(f"  {row['major_zh']} ({row['major_en']}): {row['yuan_per_month']} yuan, place {row['place']}, "
              f"in its class {row['place_in_class']}")
print(len(graduates), "majors with a number of graduates")
