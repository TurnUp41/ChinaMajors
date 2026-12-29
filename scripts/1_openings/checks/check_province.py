"""Does a university stay with the same province or ministry from list to list? Jumps can be reading errors.

Real changes exist too: some universities moved from a ministry to a province. So this only lists cases to look at.
"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
from files import DATA, read_csv, write_log

# The same office under another name
SAME = {"黑龙江": "黑龙江省", "国家民委": "国家民族事务委员会", "交通运输部（中国民用航空局）": "中国民用航空局",
        "中国民用航空总局": "中国民用航空局", "交通部": "交通运输部", "国防科学技术工业委员会": "工业和信息化部"}

years = collections.defaultdict(lambda: collections.defaultdict(list))
for row in read_csv(DATA / "china_majors_as_printed.csv"):
    if row["authority"]:
        university = re.sub("[※＊*]", "", row["university"]).replace("(", "（").replace(")", "）")
        years[university][SAME.get(row["authority"], row["authority"])].append(int(row["round"]))

lines = []
for university, authorities in sorted(years.items()):
    # Around 2000 hundreds of universities were handed over to the provinces, so only look at the time after that
    since_2003 = {name: [year for year in found if year >= 2003] for name, found in authorities.items()}
    since_2003 = {name: found for name, found in since_2003.items() if found}
    if len(since_2003) > 1:
        parts = [f"{name} {len(found)}x {min(found)}-{max(found)}"
                 for name, found in sorted(since_2003.items(), key=lambda entry: -len(entry[1]))]
        lines.append(f"{university}: " + " / ".join(parts))
write_log("check_province.txt", lines)
print(len(years), "universities,", len(lines), "with more than one province or ministry since 2003, "
      "see logs/check_province.txt")
