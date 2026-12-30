"""Step 2: read all lists from 1999 to 2024 into one plain table, exactly as printed.

Writes data/china_majors_as_printed.csv and logs/read_lists.txt.

"Round" is the year in the title of a list. Round 2024 was published in spring 2025,
and its first students started in autumn 2025.
"""
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
from files import DATA, MINISTRY, write_csv, write_log
from list_readers import (FIELDS, LOG, ROWS, SKIPPED, read_aligned_lines, read_by_major,
                          read_excel, read_pdf, read_web_table, read_word)


def main_lists():
    read_aligned_lines("1999__list.docx", 1999)
    read_aligned_lines("2000__list.docx", 2000)
    read_by_major("2001_ministry_bulletin.html", 2001)
    read_by_major("2002_ministry_bulletin.html", 2002)
    # The main list of 2003 was not found. The next ones are reprints, see sources.txt.
    read_by_major("2004_gaokao_zhitongche.html", 2004)

    # 2005 to 2011: one table mixes new and changed majors. The remark in the row tells them apart later.
    read_word("2005__att1.docx", 2005, "main", ["new or changed"])
    read_word("2005__att3_refused.docx", 2005, "main", ["refused"])
    for year in (2006, 2007):
        read_word(f"{year}__att1.docx", year, "main", ["new or changed"])
        read_word(f"{year}__att3.docx", year, "main", ["refused"])
        read_word(f"{year}__att6.docx", year, "main", ["closed"])
    read_word("2008__beijing_all.docx", 2008, "main", ["new or changed", None, "refused", None, None, "closed"])
    read_word("2009__att1.docx", 2009, "main", ["new or changed"])
    read_web_table("2009_refused_sunshine_gaokao.html", 2009, "main", "refused")
    read_web_table("2009_closed_sina.html", 2009, "main", "closed")
    read_word("2010__att1.docx", 2010, "main", ["new or changed"])
    read_word("2010__att3_refused.docx", 2010, "main", ["refused"])
    read_word("2010__att6_closed.docx", 2010, "main", ["closed"])
    read_word("2011__att1.docx", 2011, "main", ["new or changed"])
    read_word("2011__att2_refused.docx", 2011, "main", ["refused"])
    read_word("2011__att4_closed.docx", 2011, "main", ["closed"])

    # Since 2012 universities open most majors on their own and only file them.
    # Some majors (medicine, law, police ...) still need an approval.
    read_word("2012__a_filed.docx", 2012, "main", ["filed"])
    read_word("2012__b_approved_controlled.docx", 2012, "main", ["approved"])
    read_word("2012__c_approved_new.docx", 2012, "main", ["approved"])
    read_word("2012__d_refused.docx", 2012, "main", ["refused"])
    read_word("list.docx", 2013, "main", ["filed", "approved", "closed"], MINISTRY / "2013")
    read_word("list.docx", 2014, "main", ["new", "changed", "closed"], MINISTRY / "2014")
    for year in (2015, 2016, 2017, 2018):
        read_word("list.docx", year, "main", ["filed", "approved", "changed", "closed"], MINISTRY / str(year))

    read_web_table("2019_china_education_online.html", 2019, "main", "by heading")
    read_excel("2020__list.xlsx", 2020)

    # The PDFs of 2021 and 2022 are one long table. The ministry's totals say where each part ends.
    read_pdf(2021, parts_ending_at(filed=1773, approved=1961, changed=2009))
    read_pdf(2022, parts_ending_at(filed=1641, approved=1817, changed=1879))
    read_pdf(2023, by_remark)
    read_pdf(2024, by_remark)


def parts_ending_at(filed, approved, changed):
    def section_of(_row, number):
        if number <= filed:
            return "filed"
        if number <= approved:
            return "approved"
        return "changed" if number <= changed else "closed"
    return section_of


def by_remark(row, _number):
    if "撤销" in row["remark"]:         # closed
        return "closed"
    if "调整" in row["remark"]:         # changed
        return "changed"
    return "new"


def smaller_notices():
    """Notices that came out between the yearly lists."""
    # Second degrees: two more years for people who already have a bachelor
    read_web_table("2001_second_degree.html", 2001, "second degree", "new")
    read_word("2002second__list.docx", 2002, "second degree", ["new"])
    read_word("2003second__list.docx", 2003, "second degree", ["new"])
    read_web_table("2004_second_degree.html", 2004, "second degree", "new")
    read_word("2005second__list.docx", 2005, "second degree", ["new"])
    read_word("list.docx", 2020, "second degree", ["filed"], MINISTRY / "2020second")

    # Single groups of universities, such as army colleges or colleges founded that year
    for name, year in (("2003mid", 2003), ("2004mid", 2004), ("2005mid", 2005)):
        read_word(f"{name}__list.docx", year, "small notice", ["new or changed"])
    read_web_table("2005_army_colleges.html", 2005, "small notice", "new or changed")
    read_web_table("2006_new_colleges.html", 2006, "small notice", "new or changed")
    read_web_table("2008_new_colleges.html", 2008, "small notice", "new or changed")
    for letter in "abc":
        read_word(f"2006mid_{letter}__list.docx", 2006, "small notice", ["new or changed"])
    read_word("2010industry__list.docx", 2010, "small notice", ["new"])

    read_word("2005second_refused__list.docx", 2005, "second degree", ["refused"])
    read_word("2010inspect__list.docx", 2010, "main", ["to be inspected"])
    read_word("2011inspect__list.docx", 2011, "main", ["to be inspected"])


def report():
    counts = collections.Counter((row["round"], row["list"], row["section"]) for row in ROWS)
    lines = [f"rows read: {len(ROWS)}"]
    for (round_, list_, section), number in sorted(counts.items(), key=lambda x: (x[0][1] != "main", x[0])):
        lines.append(f"{round_} {list_:<14}{section:<16}{number}")
    lines += ["", "THINGS TO LOOK AT", *LOG]
    lines += [f"  skipped inside a table: {round_} {what} x{number}"
              for (round_, what), number in sorted(SKIPPED.items())]
    return lines


main_lists()
smaller_notices()
write_csv(DATA / "china_majors_as_printed.csv", ROWS, FIELDS)
write_log("read_lists.txt", report())
print(len(ROWS), "rows read,", len(LOG) + len(SKIPPED), "things to look at in logs/read_lists.txt")
