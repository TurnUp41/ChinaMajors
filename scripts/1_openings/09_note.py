"""Step 9: the two-page note in Word, with one chart.

Reads data/china_majors_events.csv and the ministry's totals.
Writes results/china_majors_note.docx and results/new_and_closed_majors.png.
All numbers in the text are counted here, so they always fit the table.
"""
import collections
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                   # draw into a file, no window needed
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import lookup
import office
from files import DATA, RESULTS, read_csv

NOTE = RESULTS / "china_majors_note.docx"
CHART = RESULTS / "new_and_closed_majors.png"

ROWS = read_csv(DATA / "china_majors_events.csv")
NAMES = lookup.major_names()
MAIN = collections.Counter((int(row["round"]), row["event"]) for row in ROWS if row["list"] == "main")

# What the ministry says itself, by round. "both" = new and changed majors together
TOLD = {year: {name: int(value) for name, value in
               zip(("both", "new", "changed", "refused", "closed", "paused"), values) if value}
        for year, values in lookup.totals().items()}


# ---- The chart -----------------------------------------------------------------------------------------------

def draw_chart():
    plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.edgecolor": "#BFBFBF", "text.color": "#191919",
                         "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666"})
    figure, axes = plt.subplots(figsize=(6.7, 2.75), dpi=300)

    new = {year: MAIN[year, "new"] for year in range(1999, 2025) if MAIN[year, "new"]}
    new_total_only = {2003: TOLD[2003]["both"]}
    closed = {year: MAIN[year, "closed"] for year in (2002, 2004, *range(2006, 2012), *range(2013, 2023))}
    closed_total_only = {year: TOLD[year]["closed"] for year in (2005, 2023, 2024)}

    for counted, total_only, colour in ((new, new_total_only, "#257de0"), (closed, closed_total_only, "#f47230")):
        both = counted | total_only
        years = range(min(both), max(both) + 1)
        axes.plot(years, [both.get(year, float("nan")) for year in years], color=colour, lw=1.8, zorder=2,
                  solid_capstyle="round")
        # clip_on=False: points close to zero would lose their lower half at the edge of the chart
        axes.scatter(list(counted), list(counted.values()), s=20, color=colour, zorder=3, linewidths=0, clip_on=False)
        # hollow points: we do not have the list, only the ministry's total
        axes.scatter(list(total_only), list(total_only.values()), s=24, facecolor="white", edgecolor=colour,
                     linewidths=1.4, zorder=4, clip_on=False)

    axes.set_ylim(0, 3000)
    axes.set_xlim(1998.4, 2025.2)
    axes.set_xticks(range(2000, 2025, 4))
    axes.set_yticks(range(0, 3001, 1000))
    axes.yaxis.set_major_formatter(lambda value, _: f"{int(value):,}")
    axes.grid(axis="y", color="#E6E6E6", lw=0.7)
    axes.set_axisbelow(True)
    axes.tick_params(length=0)
    for side in ("top", "right", "left"):
        axes.spines[side].set_visible(False)

    axes.annotate("New majors", (2015, new[2015]), (2014.0, 2560), fontsize=9.5, fontweight="bold")
    axes.annotate("Closed majors", (2017, closed[2017]), (2013.0, 560), fontsize=9.5, fontweight="bold")
    axes.annotate(f"2013: {closed[2013]}", (2013, closed[2013]), (2011.9, 170), fontsize=8.5, color="#444444")
    axes.annotate(f"2023: {new[2023]:,} new,\n{closed_total_only[2023]:,} closed", (2023, 1670), (2020.4, 2430),
                  fontsize=8.5, color="#444444",
                  arrowprops={"arrowstyle": "-", "color": "#8C8C8C", "lw": 0.8, "shrinkB": 5})
    figure.tight_layout(pad=0.4)
    figure.savefig(CHART)
    plt.close(figure)


# ---- Word: look and small helpers ------------------------------------------------------------------------------

NAVY = "1F3864"
GREY = RGBColor(0x59, 0x59, 0x59)
note = Document()


def set_font(name, size, bold=False, colour=None):
    style = note.styles[name]
    style.font.name, style.font.size, style.font.bold = "Arial", Pt(size), bold
    if colour:
        style.font.color.rgb = RGBColor.from_string(colour)
    fonts = style.element.get_or_add_rPr().find(qn("w:rFonts"))
    for kind in ("w:ascii", "w:hAnsi", "w:cs"):
        fonts.set(qn(kind), "Arial")
    fonts.set(qn("w:eastAsia"), "Microsoft YaHei")          # the font for the Chinese characters
    for kind in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        fonts.attrib.pop(qn(kind), None)                    # otherwise Word's theme font would win


def set_up_page():
    note.core_properties.title = "New, closed and changed university majors in China, 1999 to 2024"
    note.core_properties.author = note.core_properties.comments = ""
    page = note.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = Cm(2.1)
    page.top_margin = page.bottom_margin = Cm(1.9)

    set_font("Normal", 11)
    normal = note.styles["Normal"].paragraph_format
    normal.space_after, normal.line_spacing = Pt(4), Pt(14.5)   # a fixed height, or lines with Chinese get taller

    set_font("Title", 17, bold=True, colour=NAVY)
    heading = note.styles["Title"].paragraph_format
    heading.space_after, heading.line_spacing = Pt(2), 1.0
    line_below = note.styles["Title"].element.pPr.find(qn("w:pBdr"))
    if line_below is not None:
        note.styles["Title"].element.pPr.remove(line_below)

    set_font("Heading 1", 13, bold=True, colour=NAVY)
    heading = note.styles["Heading 1"].paragraph_format
    heading.space_before, heading.space_after, heading.line_spacing = Pt(10), Pt(3), 1.0
    heading.keep_with_next = True
    for name in ("List Bullet", "List Number"):
        set_font(name, 11)
        note.styles[name].paragraph_format.space_after = Pt(2.5)


def add(style, *parts):
    """Add a paragraph. Every second part is bold."""
    paragraph = note.add_paragraph(style=style)
    for place, text in enumerate(parts):
        paragraph.add_run(text).bold = place % 2 == 1
    return paragraph


def bullet(*parts):
    add("List Bullet", *parts)


def step(*parts):
    add("List Number", *parts)


def small_grey(paragraph, size=None):
    paragraph.runs[0].font.color.rgb = GREY
    if size:
        paragraph.runs[0].font.size = Pt(size)


def add_picture():
    paragraph = note.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.line_spacing = 1.0
    picture = paragraph.add_run().add_picture(str(CHART), width=Cm(16.6))
    # what a screen reader says
    picture._inline.docPr.set("descr", "Line chart: new majors stay between about 1,400 and 2,700 per yearly list, "
                                       f"closed majors rise from {MAIN[2013, 'closed']} in 2013 to "
                                       f"{TOLD[2023]['closed']:,} in 2023.")


def add_table(rows, widths):
    table = note.add_table(rows=len(rows), cols=len(widths))
    table.autofit = False
    for column, width in zip(table.columns, widths):
        column.width = width
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "bottom", "insideH"):
        line = OxmlElement(f"w:{side}")
        for name, value in (("val", "single"), ("sz", "4"), ("color", "BFBFBF")):
            line.set(qn(f"w:{name}"), value)
        borders.append(line)
    table._tbl.tblPr.append(borders)

    for number, texts in enumerate(rows):
        for place, text in enumerate(texts):
            cell = table.cell(number, place)
            cell.width = widths[place]
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = paragraph.paragraph_format.space_before = Pt(1.5)
            run = paragraph.add_run(text)
            run.font.size = Pt(10)
            run.bold = number == 0 or place == 0
            if number == 0:
                shade = OxmlElement("w:shd")
                for name, value in (("val", "clear"), ("color", "auto"), ("fill", NAVY)):
                    shade.set(qn(f"w:{name}"), value)
                cell._tc.get_or_add_tcPr().append(shade)
                run.font.color.rgb = RGBColor(255, 255, 255)
        table.rows[number]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


# ---- The text ------------------------------------------------------------------------------------------------

def openings(major):
    """How often a major was newly opened per round, second degrees left out."""
    return collections.Counter(int(row["round"]) for row in ROWS
                               if row["major_today_zh"] == major and row["event"] == "new"
                               and not row["second_degree"] and not row["repeat_of"])


def both(major):
    """The Chinese name first, then the English one."""
    return f"{major} ({NAMES[major]['en']})"


def what_it_shows():
    ai, trade, e_commerce = openings("人工智能"), openings("国际经济与贸易"), openings("跨境电子商务")
    closed = collections.Counter(row["major_zh"] for row in ROWS
                                 if row["event"] == "closed" and int(row["round"]) >= 2013)
    (first, times), (second, times_second) = closed.most_common(2)

    # The sentences below only make sense as long as this is true
    assert min(ai) == 2018 and min(e_commerce) == 2019 and max(trade) == 2021
    assert {first, second} == {"信息管理与信息系统", "公共事业管理"} and times == times_second

    bullet("", "Closing has become normal. ",
           f"{MAIN[2013, 'closed']} majors were closed in 2013 and {MAIN[2022, 'closed']} in 2022. In 2023 the ministry "
           f"counted {TOLD[2023]['closed']:,} closed and {MAIN[2023, 'new']:,} new.")
    bullet("", "AI came suddenly. ",
           f"The first majors called {both('人工智能')} are in the list of 2018. Up to 2024, {sum(ai.values())} were "
           f"opened, {ai[2019]} of them in 2019.")
    bullet("", "Almost no new classic trade degrees. ",
           f"{both('国际经济与贸易')} opened {trade[2001]} times in 2001, {trade[2021]} times in 2021 and not once in "
           f"2022 to 2024. {both('跨境电子商务')} opened {sum(e_commerce.values())} times from 2019 to 2024.")
    bullet("", "Closed most often in the lists of 2013 to 2022: ",
           f"{both('信息管理与信息系统')} and {both('公共事业管理')}, {times} times each.")
    add("Normal", "The numbers count permissions, not students. New second degrees are left out where one major is named.")


def write_text():
    note.add_paragraph("New, closed and changed university majors in China, 1999 to 2024", style="Title")
    small_grey(add("Normal", "A short note to the table china_majors.xlsx. 30 December 2026."))

    note.add_heading("In short", 1)
    bullet("", f"{len(ROWS):,} rows. ",
           "One row is one decision of China\u2019s Ministry of Education: one university, one major, one year, and what "
           "happened (new, changed, closed or refused).")
    bullet("", "The source is the ministry\u2019s own yearly lists. ",
           "Every row names its file, and every file has a web address. Some lists are reprints.")
    bullet("", "Missing: ", "the main list of 2003, and single lists of other years (see page 2).")
    bullet("", "Not checked by a person yet: ", "the English names, the marks and the themes. Claude, an AI, wrote them.")

    note.add_heading("What it shows so far", 1)
    add_picture()
    small_grey(add("Normal", "New and closed majors per yearly main list, second degrees included. Hollow points: the list "
                             "is missing and only the ministry\u2019s total is known (2003 includes a few changed majors)."),
               size=9.5)
    what_it_shows()

    note.add_heading("How it was built", 1)
    step("", "Collect. ", "The lists come from the ministry\u2019s website. For 2006 to 2008 they come from the education "
                          "offices of Fujian and Beijing. The lists of 2004 and 2005, the refused and closed majors of "
                          "2009 and the text of 2019 are reprints from news and exam portals.")
    step("", "One line, one row. ", "The original code and remark stay in the row.")
    unclear = sum(row["code_match"] == "split, unclear" for row in ROWS)
    step("", "Old codes to new codes. ", "China renumbered all majors in 2012. The ministry\u2019s own table links old and "
                                         "new. Where an old major was split up, the row is marked as unclear and nothing "
                                         f"is guessed ({unclear:,} rows).")
    step("", "Names. ", "The Chinese name comes first. Next to it stands the closest Western degree, not a word-for-word "
                        "translation. A mark shows where the name misleads or the content differs. Example: 金融学 is "
                        "word for word finance, but it is an economics degree about money, banks and markets.")
    step("", "Groups. ", "No major gets lost in a group. The official class and field, five themes of our own (chips, AI "
                         "and data, robots and smart factories, new energy, new materials) and the UNESCO field are only "
                         "extra columns.")

    note.add_heading("What was checked", 1)
    bullet("", "2004 to 2012 and 2019 to 2024: ", "every total the ministry printed for a list we have matches the table "
                                                  "exactly.")
    bullet("", "2004 and 2005, both reprints: ", "Shandong\u2019s education department has its own list for 2005, and all "
                                                "248 majors are the same. For 2004 the numbers that newspapers gave for "
                                                "Tianjin and Guangxi fit.")
    bullet("", "2021 to 2024: ", "read a second time in a different way, same result. ",
           "2019, a reprint: ", "78 rows were typed off the ministry\u2019s scan, all agree.")
    bullet("", "1999 to 2002 and 2013 to 2018: ", "no printed totals. Two copies of the list of 2000 agree except for 17 "
                                                  "university names, a newspaper gives the same number for 2002, and "
                                                  "single press numbers fit for 2015 to 2018. For 1999, 2001, 2013 and "
                                                  "2014 nothing was found to compare with.")

    note.add_heading("What is missing", 1)
    add_table([
        ("Year", "Missing", "What we know instead"),
        ("2003", "main list and refused majors",
         f"{TOLD[2003]['both']:,} new or changed, {TOLD[2003]['refused']} refused"),
        ("2005, 2023, 2024", "which majors were closed",
         f"{TOLD[2005]['closed']}, {TOLD[2023]['closed']:,} and {TOLD[2024]['closed']:,} closed; "
         f"{TOLD[2024]['paused']:,} paused in 2024"),
        ("2001, 2002, 2004", "refused majors", f"{TOLD[2004]['refused']} in 2004, no number for the other two"),
        ("since 2013", "refused majors", "no longer published"),
        ("2025", "the whole list", "only results of single provinces and universities"),
        ("before 1999", "everything", "printed bulletins only"),
    ], (Cm(4.4), Cm(4.7), Cm(7.7)))

    note.add_heading("How to use it", 1)
    second_degrees = sum(row["list"] == "second degree" and row["round"] == "2020" for row in ROWS)
    bullet("Start with the sheet By year, then look up a major in Majors, then filter Events.")
    bullet("Leave out the second degrees when you count normal majors. They are two-year add-on degrees, and one list of "
           f"2020 alone has {second_degrees:,} of them.")
    bullet("Compare only years for which the same kind of list exists. By year shows this in the column What we have.")

    note.add_heading("Still open", 1)
    bullet("The sheet \u201c50 rows to check\u201d holds 50 random rows with links to the originals. So far no person has "
           "compared them.")


draw_chart()
set_up_page()
write_text()
note.save(NOTE)
office.rewrite(NOTE)                    # sets the dates inside the file, so that every run gives the same file
print(NOTE.name, "and", CHART.name, "saved")
