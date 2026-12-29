"""Does the link between Shandong's tables and our own openings from part 1 hold?

Every programme of a new major should have an opening in part 1, and no programme should take students
before the autumn that follows its opening. Also counts how many places stayed empty in 2020.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from programmes import load, with_openings
from files import DATA, read_csv, write_log

_, programmes = load()
new = with_openings(programmes[programmes.new])
found = new.first_students > 0

lines = ["Programmes of new majors for which part 1 has the opening. The list of round 2025 is not public, so 2026 is lower:"]
for year, group in new.groupby("year"):
    lines.append(f"  {year}: {(group.first_students > 0).mean():.1%} of {len(group)}")
lines.append(f"Printed before their first students could start: {(new[found].year < new[found].first_students).sum()}")

# Only the table of 2020 also prints how many students were sent to each major
in_2020 = [row for row in read_csv(DATA / "shandong_2020_2026_as_printed.csv") if row["year"] == "2020"]
not_full = [row for row in in_2020 if int(row["students_sent_2020"]) < int(row["places_offered_2020"])]
lines.append(f"Rows of 2020 with fewer students than places: {len(not_full)} of {len(in_2020)}")

write_log("check_matching.txt", lines)
print("\n".join(lines))
