"""The texts of the sheet "Read me" in majors_pay_and_demand.xlsx. Used by step 7."""

EXAM_OFFICE = "https://www.sdzk.cn/NewsInfo.aspx?NewsID="
TABLE_PAGES = {2020: 4996, 2021: 5509, 2022: 5846, 2023: 6279, 2024: 6656, 2025: 6996, 2026: 7312}

# heading -> lines under it
SECTIONS = {
    "": [
        ("What this is", "Do students want China's new university majors as much as the older ones, and what do graduates "
                         "earn? Continues our table of openings and closings (china_majors.xlsx)."),
        ("Where it comes from", "The seven official admission tables of the Shandong exam office, first round, 2020 to "
                                "2026: 136,914 printed rows. Pay: the 30 best-paid majors of the 麦可思 (MyCOS) survey. "
                                "Only public data."),
        ("How admission works", "Shandong ranks its students by exam points. Each student lists up to 96 wishes, each one "
                                "a major at a university. Places go strictly by rank. The table prints the rank of the "
                                "last student admitted."),
        ("How to read the ranks", "A small rank is a good rank. The smaller the rank of the last student admitted, the "
                                  "more wanted the major. The number of applications per major is not public."),
        ("New and older", "New = the major joined the ministry's national list after the edition of 2012. Older = it was "
                          "already in that edition."),
        ("How we compare", "Every new major is set against the older majors of the same class (计算机类 and so on), at the "
                           "same university, in the same year. More wanted = its last admitted student has a better rank "
                           "than the middle one of these older majors."),
        ("Round", "The yearly list of the ministry. Round 2024 was published in spring 2025, its first students started in "
                  "autumn 2025. So a major of round 2024 is a major created in 2025."),
        ("Names", "The Chinese name comes first. The English name is the closest Western degree, not a word-for-word "
                  "translation. The column meaning marks majors whose name misleads, whose content differs or that exist "
                  "only in China."),
    ],
    "Sheets": [
        ("Results", "All results, as live formulas. Start here."),
        ("By major", "All 883 majors of the 2026 list: universities, places, demand and, where public, pay. 230 of them "
                     "have no ordinary row in the Shandong tables, so their columns are empty or 0."),
        ("Newest majors", "The 29 majors that were new in 2025 and the 38 that were new in 2026."),
        ("Newest rows", "Every printed row of these 67 majors, with places (2025) and rank."),
        ("New against older", "All single comparisons behind the results."),
        ("After opening", "Programmes opened by a university in the rounds 2019 to 2024, year by year. Distance = how much "
                          "worse (plus) or better (minus) the rank is than that of the older neighbours."),
        ("Pay", "The 30 best-paid majors of the 2025 graduates, next to demand."),
    ],
    "What is missing": [
        ("Places in 2026", "The official table of 2026 does not print the number of places. It prints the required exam "
                           "subjects instead."),
        ("Applications", "In 2020 the table also prints how many students were sent to each major: only 5 of 16,714 rows "
                         "were not filled. So places show what is offered, and the rank shows what is wanted."),
        ("One province", "Shandong is one of 31 provinces. Other provinces can look different."),
        ("Broad classes", "Many strong universities admit into a whole class (such as 计算机类) and let students choose "
                          "later. New majors inside such a class cannot be seen."),
        ("Left out of the comparison", "Broad classes, partner programmes with higher fees, teacher training, places for "
                                       "special groups, elite classes, vocational universities. They stay in "
                                       "data/shandong_2020_2026.csv with their kind."),
        ("Pay of badly paid majors", "Only the best-paid 30 majors are public. A new major that pays badly is invisible, "
                                     "so an average of new against older pay is not possible."),
        ("Round 2025", "The ministry has not published which university opened what in that round."),
        ("Round 2003", "The ministry's main list of that year could not be found. So the columns that count openings are "
                       "a little too low."),
    ],
    "How it was checked": [
        ("Totals", "Rows and places of 2022 to 2025 and the rows of 2026 are the same as in the press. For 2020 and 2021 "
                   "no total was found in the press."),
        ("Single rows", "6,953 rows copied by a private website for 2023 and 2025 are all the same as in the official "
                        "tables. That copy is not part of this project."),
        ("Link to our openings", "For 98 to 99 % of the new-major programmes from 2020 to 2025 we also have the opening in "
                                 "our own table, and none is printed before the year it could start."),
        ("Not checked by a person", "The sorting into kinds, the matching and the English names were made by a program and "
                                    "by Claude, an AI."),
    ],
    "Sources": [
        *((f"Shandong exam office, {year}", f"{EXAM_OFFICE}{page}") for year, page in TABLE_PAGES.items()),
        ("Pay, 2025 graduates", "https://news.qq.com/rain/a/20260722A05MBT00"),
        ("National lists of majors", "The ministry's lists, see the sources in china_majors.xlsx"),
        ("Made on", "30 December 2026"),
    ],
}
