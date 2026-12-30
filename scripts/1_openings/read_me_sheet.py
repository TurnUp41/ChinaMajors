"""The texts of the sheet "Read me" in china_majors.xlsx. Used by step 8."""


def introduction(events):
    universities = len({row["university"] for row in events})
    majors = len({row["major_zh"] for row in events})
    return [
        ("What this is", "One row = one decision of China's Ministry of Education about one major at one university in "
                         f"one year. {len(events):,} rows, {universities:,} university names, {majors:,} different majors."),
        ("Where it comes from", "The ministry's own yearly lists. Where its file could not be found, a reprint was used: "
                                "from a province (2006 to 2008) or from a news or exam portal (2004, 2005, parts of 2009, "
                                "the text of 2019). Every row names its file; the sheet Sources has the addresses and says "
                                "who published each copy."),
    ]


SHEETS = [
    ("By year", "Start here. How many majors were opened, closed, changed and refused per year, what is missing, and how "
                "that compares with the ministry's own totals."),
    ("Events", "The table itself. Filter by major, university, province or year."),
    ("Majors", "Every major once: Chinese name, Western name, what the mark means for it, its UNESCO field, how often it "
               "was opened and closed."),
    ("Themes", "Which majors count as chips, AI and data, robots and smart factories, new energy, new materials, and why. "
               "This grouping is our own, not official."),
    ("Old to new codes", "In 2012 China renumbered all majors. This is the ministry's own table from old to new."),
    ("Sources", "All original files with address, date and fingerprint."),
    ("50 rows to check", "Still open: 50 random rows that somebody should compare with the originals by hand."),
]

MISSING = [
    ("2003", "The main list was not found, neither from the ministry nor as a reprint. The ministry's totals: 2,521 new or "
             "changed majors and 326 refused. Only the small notice and the second degrees of this year are in."),
    ("Closed majors 2023 and 2024", "The ministry only gave totals: 1,670 and 1,428 closed, and 2,220 paused in 2024."),
    ("Closed majors 2005", "Two majors, their names were not found."),
    ("Refused majors", "Published only until round 2012, and not found for 2001 to 2004. In 2004 there were 317."),
    ("2025", "No national list was found. In 2026 the ministry published only the new catalogue; provinces and single "
             "universities reported their own results."),
    ("Before 1999", "Only in printed bulletins."),
]

KEEP_IN_MIND = [
    ("Openings, not students", "The lists say that a major may start. They do not say how many students it has, or if it "
                               "really started."),
    ("English names", "Claude, an AI, wrote them; no official English list of today's majors was found. The name is the "
                      "closest Western degree, not a word-for-word translation. No person has checked them yet. "
                      "translations.xlsx is a simple list for checking them."),
    ("Live and fixed numbers", "Only the sheet By year counts live. The counts on the sheets Majors and Themes are fixed "
                               "numbers from the day this file was built, because thousands of formulas would make Excel "
                               "slow."),
    ("Second degrees", "Two-year add-on degrees are marked in second_degree. Leave them out when you count normal majors, "
                       "above all in 2020."),
    ("Majors that were split in 2012", "If an old major went to several new ones, there is no code_today and code_match "
                                       "says so. The possible codes are in code_options."),
    ("University names", "As printed in that year. A university that changed its name appears under both names."),
    ("Province", "authority shows who runs the university: a province or a ministry. It is not always the place. The lists "
                 "of 2001, 2002 and 2004 name no province; it was filled in from other years where that was clear."),
    ("Repeats", "Twelve decisions were printed in two lists, half of them second degrees. repeat_of points to the other "
                "row, so that nobody counts them twice."),
]

MARKS = [
    ("name misleads", "The word-for-word name makes you think of the wrong subject. Example: 新能源汽车工程 is word "
                      "for word New Energy Vehicle Engineering, but it is about electric cars."),
    ("different content", "The same name exists in the West, but the content is not the same. Example: 金融学 "
                          "(Finance) is an economics degree about money, banks and markets."),
    ("China only", "There is no Western degree like it. Example: 中医学 (Traditional Chinese Medicine)."),
    ("same", "Close enough. The note may still add something."),
]


def columns(technical):
    return [
        ("id", "Fixed number of the row: year, part of the list, running number in the list."),
        ("round", "Year in the title of the list. Round 2019 was published in March 2020."),
        ("event", "new, changed, closed, refused. Also: registered late (the major already had students), to be inspected "
                  "(medical majors, decision open)."),
        ("university", "Chinese name of that year."),
        ("major_zh, major_en", "Chinese name as printed, and our Western name."),
        ("meaning, note", "The mark from above, and a short explanation where needed."),
        ("event_detail", "What exactly was changed, or a special case."),
        ("students_from", "First autumn with new students, from the text of the notices. Empty where no notice says it."),
        ("second_degree", "yes = two-year degree for people who already have a bachelor."),
        ("authority_zh, authority_en", "Province or ministry that runs the university."),
        ("class_\u2026, field_\u2026", "The official group (93 classes) and field (12 fields) of today's catalogue."),
        ("theme_\u2026", "1 = belongs to this theme."),
        ("code_today, major_today_\u2026", "The same major in the catalogue of 2025."),
        ("code_match", "How we got from the printed code to today's code. \u201csplit, unclear\u201d = several successors."),
        ("eu_field_code, eu_field", "UNESCO field of study (ISCED-F 2013), the system Eurostat uses."),
        ("degree_zh, degree_en, years", "Degree field and length of study, if printed."),
        ("joint_programme", "yes = together with a foreign university."),
        ("independent_college", "yes = semi-private college attached to a public university, if marked in the list."),
        ("brand_new_major", "yes = the ministry marked the major as completely new in China. Not marked in every year."),
        ("controlled", "yes = needs special approval by the state, for example medicine, law or police."),
        ("code_printed, remark_zh", "As in the list. In round 2019 the letter A stands for the sign \u25b3 in the "
                                    "ministry's scan: the reviewers had comments."),
        ("list, list_no", "main = yearly list, small notice, or second degree; running number in it."),
        ("repeat_of", "id of the same event in another list."),
        ("source_file, source_row", "The original file in the folder sources/ministry, and the row in it."),
        ("Only in the CSV", "data/china_majors_events.csv has the same rows and eight more technical columns: "
                            + ", ".join(technical) + "."),
    ]
