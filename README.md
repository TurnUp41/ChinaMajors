# ChinaMajors
New Chinese Majors by year and their attractiveness

Every year China's Ministry of Education publishes which university may open, rename or close which major. The lists come in different formats, and in 2012 all majors got new numbers, so it is hard to follow one major over time. This project puts the lists from 1999 to 2024 into one table. Then it looks at how the new majors are doing: how many places they have, how much students want them and what their graduates earn.

![Line chart: new majors stay between about 1,400 and 2,700 a year, closed majors rise from 26 in 2013 to 1,670 in 2023](results/new_and_closed_majors.png)

New and closed majors in each yearly list. Where a point is hollow, the list is missing and only the ministry's total is known. If you have one of these lists, [please get in touch](#can-you-fill-a-gap).

## Start here

- [china_majors.xlsx](results/china_majors.xlsx) has all 63,572 decisions, one per row: the university, the major, the year, and whether the major was new, changed, closed or refused. Another sheet has one line for each of the 1,372 majors.
- [majors_pay_and_demand.xlsx](results/majors_pay_and_demand.xlsx) compares new majors with older ones for 2020 to 2026. It only contains totals from the first file, so both are needed.
- [china_majors_note.docx](results/china_majors_note.docx) explains the first file on two pages.
- [what-we-found.md](results/what-we-found.md) explains the second file, with all links.
- [translations.xlsx](results/translations.xlsx) is a simple list of all 1,372 Chinese majors with their English names next to them. The same list as [translations.csv](data/translations.csv) opens right here in the browser.

GitHub cannot show the Excel files. Click on one and download it.

The year is always the one in the title of the ministry's list. The list itself comes out in the next spring, and the first students start in the autumn after that. A major from the list of 2024 took its first students in autumn 2025.

## What came out

- Closing a major has become normal. 26 majors were closed in 2013 and 925 in 2022. For 2023 the ministry counted 1,670 closed and 1,673 new ones.
- 人工智能 (Artificial Intelligence) appears for the first time in the list of 2018. By 2024 universities had opened it 621 times.
- 国际经济与贸易 (International Economics and Trade) was opened 54 times in 2001, 3 times in 2021 and never in 2022 to 2024. 跨境电子商务 (Cross-Border E-Commerce) was opened 126 times from 2019 to 2024.
- Students want new majors a little less than older majors of the same class at the same university. The new major wins 35% of 6,702 such comparisons. Older majors against each other win 50%.
- That depends a lot on the major. 大数据管理与应用 (Business Analytics) wins 87%, 数字经济 (Digital Economics) 8%.
- New majors had 4% of all places in 2020 and 16% in 2025.
- Pay is only public for the 30 best-paid majors. Three new majors are among them, all in the middle of their class.

In the last four points "new" means that the major joined the national list after its 2012 edition. The numbers on demand and places come from one province, Shandong.

## The names

The Chinese name always comes first. The English name next to it is the closest degree at a Western university, so it is often different from the literal translation. 信息管理与信息系统 is Business Information Systems here (Wirtschaftsinformatik in German), while word for word it would be Information Management and Information Systems.

Some majors carry a mark because the name misleads or the content is different. One example is 金融学 (Finance). In China it is an economics degree about money, banks and markets. The business side is a separate major, 财务管理 (Corporate Finance).

If you speak Chinese, please have a look at the [list of names](data/translations.csv). The most common majors come first, and the first 200 names already cover 80% of all rows in the table. If a name is wrong, open an issue here on GitHub. You can also fill in the yellow columns of [translations.xlsx](results/translations.xlsx) and attach the file to the issue.

## How it was made

1. Most lists were downloaded from the ministry. Some of its files could not be found any more, so reprints were used instead: from an exam portal for 2004, from the news portal Sina for 2005, from the education offices of Fujian and Beijing for 2006 to 2008, and from the ministry's admissions portal and Sina for the refused and closed majors of 2009. The ministry has the list of 2019 only as a scan, so its text comes from a news portal and was checked against the scan.
2. Every line of a list became one row. The code and the remark stay as they were printed.
3. The old codes were linked to today's codes with the ministry's own table from 2012. Some old majors were split into several new ones, and the lists do not say which of them a university has today. These 2,054 rows are marked "split, unclear".
4. The groups are extra columns: the official class and field, the UNESCO field, and five themes (chips, AI and data, robots and smart factories, new energy, new materials). No majors were merged.
5. For the demand, the exam office of Shandong prints the rank of the last student who got into each major at each university. A new major wins a comparison if this rank is better than that of the middle older major of the same class, at the same university, in the same year.

## What is missing

| Year | Missing | What is known |
|---|---|---|
| before 1999 | everything | there are only printed bulletins |
| 2001, 2002 | refused majors | not found |
| 2003 | the main list and the refused majors | the totals: 2,521 new or changed, 326 refused |
| 2004 | refused majors | the total: 317 |
| 2005 | which majors were closed | the total: 2 |
| since 2013 | refused majors | no longer published |
| 2023, 2024 | which majors were closed | the totals: 1,670 and 1,428 |
| 2025 | the whole list | no national list found |

Not every year has the same kinds of lists, so check the sheet "By year" before you compare years. If you count majors, leave out the second degrees. They are two-year add-on degrees, and one list of 2020 alone has 3,426 of them.

For demand and places there is only Shandong, one of 31 provinces. Many strong universities take students there into a broad class first, and the majors inside such a class cannot be seen.

### Can you fill a gap?

If you have some of this data, or know where to find it, please [open an issue](https://github.com/TurnUp41/ChinaMajors/issues/new) and add the link or the file. These would help the most:

- the full list of 2003
- the names of the majors closed in 2023 and 2024
- the national list of 2025
- the refused majors of 2001, 2002 and 2004
- admission tables like the ones from Shandong, but for other provinces
- pay by major, so far I only have the 30 best-paid ones for the graduates of 2025

A scan, a photo or an old news page is fine too. Please say where it comes from, and only send data that is public.

## What was checked and what was not

Claude, an AI, wrote the English names and the notes about them, and it sorted the majors into themes. Since I am not fluent in Chinese, I can not fully confirm that these names are accurate, the themes or the matching between the lists yet. On 30 December 2026 Claude went through all 1,372 names once more and corrected 64 entries, and in 34 of them the English name itself changed. They still need a look from somebody who speaks Chinese. If you want to test the table, the sheet "50 rows to check" in the first Excel file has 50 random rows with links to the originals.

Scripts checked these things:

- Every total that the ministry printed for one of these lists is the same in the table (2004 to 2012 and 2019 to 2024).
- The lists of 2004 and 2005 are reprints, so they were also compared with other sources. The education department of Shandong has its own list for 2005, and all 248 majors are the same. For 2004 the numbers that newspapers gave for Tianjin and Guangxi fit.
- The lists of 2021 to 2024 were read a second time in a different way. The rows were the same, except for 5 codes of 2023 that the second way did not find.
- A second script calculated 143 of the main numbers on demand and places again, straight from the official files. All are the same. So are the 46 ranks that two newspapers printed.

For the lists of 1999, 2001, 2013 and 2014 there was nothing to compare with.

## What is in the folders

| Folder | Content |
|---|---|
| `results/` | the Excel files, the note, the chart and the text about the findings |
| `data/` | the same tables as CSV files, also the lists exactly as printed |
| `sources/` | the original files of the ministry and of Shandong's exam office, and copies of the old .doc and .xls lists in newer formats |
| `scripts/1_openings/` | the steps that build the first Excel file, the note and the list of names |
| `scripts/2_demand/` | the steps that build the second one |
| `scripts/lookup/` | word lists: English names, classes, themes, where each file comes from |
| `scripts/shared/` | code that several steps use |
| `logs/` | what every step printed on its last run |

## Run it yourself

You need Python (3.13 was used) and LibreOffice (26.2 was used). LibreOffice reads the old Word files and calculates the Excel formulas.

```
pip install -r requirements.txt
python run_all.py
```

This takes one to two minutes. It writes the tables, the Excel files, the note and the chart again. With the same versions they come out exactly the same, so `git status` shows no changes.

`python run_all.py --checks` also runs all checks. One of them is written in R and is left out if R is not installed. `python run_all.py --online` also asks the web whether the original files are still there.

Each step also runs alone, for example `python -X utf8 scripts/2_demand/03_compare.py`. Without `-X utf8` Python may stop on Windows when it prints Chinese.

## Sources and licence

The lists are from the Ministry of Education (教育部), the admission tables from the exam office of Shandong (山东省教育招生考试院). The web address of every file is in [sources.txt](scripts/lookup/sources.txt) and in [SOURCES.md](sources/shandong/SOURCES.md). Where a file is a reprint, the list also names who published it. The files are unchanged, except for four web pages from news, exam and admissions portals (2004, 2009 and 2019). Of these only the list itself was kept. The pay numbers come from the yearly survey of the company 麦可思 (MyCOS). The links are in [what-we-found.md](results/what-we-found.md).

The MIT licence covers the code and the tables made here. It does not cover the original documents in `sources/`.
