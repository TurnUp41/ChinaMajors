"""Step 8: the Excel workbook. It only arranges what the earlier steps have produced.

Reads the CSV files in data, writes results/china_majors.xlsx.
The sheet "By year" counts the sheet "Events" with live formulas. All other numbers are fixed.
"""
import collections
import datetime
import math
import random
import sys
from pathlib import Path

import xlsxwriter
from xlsxwriter.utility import xl_col_to_name as letter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import lookup
import read_me_sheet
from codes import ABOLISHED, CATALOGUE_1998, CATALOGUE_2025, CATALOGUE_2026, OLD_NAMES, SUCCESSORS
from files import DATA, RESULTS, read_csv

EVENTS = read_csv(DATA / "china_majors_events.csv")
ALL_COLUMNS = list(EVENTS[0])
SHOWN = ALL_COLUMNS[:ALL_COLUMNS.index("route")]            # the technical columns behind it stay in the CSV
PLACE = {name: number for number, name in enumerate(SHOWN)}
BY_ROUND = collections.defaultdict(list)
for event_row in EVENTS:
    BY_ROUND[event_row["round"]].append(event_row)

NAMES = lookup.major_names()
SOURCES = read_csv(DATA / "sources_checked.csv")

RESULTS.mkdir(exist_ok=True)
book = xlsxwriter.Workbook(RESULTS / "china_majors.xlsx",
                           {"strings_to_urls": False, "strings_to_numbers": False, "strings_to_formulas": False})
book.set_properties({"title": "New, closed and changed university majors in China, 1999 to 2024",
                     "comments": "Built from the yearly lists of China's Ministry of Education",
                     "created": datetime.datetime(2026, 12, 30)})   # a fixed date keeps the file the same in every run


# ---- How cells look ------------------------------------------------------------------------------------------

def style(**settings):
    return book.add_format({"font_name": "Arial", "font_size": 10, "valign": "top", **settings})


NAVY, BLUE, GREY = "#1F3864", "#0000FF", "#7F7F7F"
MARK_COLOURS = {"name misleads": "#FCE4D6", "different content": "#FFF2CC", "China only": "#DDEBF7"}
WITH_ZERO = "#,##0;-#,##0;0"

plain, bold, wrapped, centred = style(), style(bold=True), style(text_wrap=True), style(align="center")
title, subtitle = (style(bold=True, font_size=size, font_color=NAVY) for size in (16, 12))
header = style(bold=True, font_color="#FFFFFF", bg_color=NAVY, text_wrap=True, valign="vcenter",
               border=1, border_color="#8EA9DB")
number = style(num_format=WITH_ZERO)
percent = style(num_format="0.0%")
total = style(num_format=WITH_ZERO, bold=True, top=1)
from_ministry = style(num_format="#,##0", font_color=BLUE)
year_style = style(num_format="0", bold=True, align="center")
year_missing = style(bold=True, font_color="#C00000")
not_published = style(font_color=GREY, align="right")
gap = style(bg_color="#F8CBAD")
to_fill_in = style(bg_color="#FFF2CC", border=1, border_color="#BFBFBF", text_wrap=True)
link = style(font_color="#0563C1", underline=1)
example = style(font_color="#595959", text_wrap=True)

SHEETS = {name: book.add_worksheet(name) for name in
          ("Read me", "By year", "Events", "Majors", "Themes", "Old to new codes", "Sources", "50 rows to check")}

FIXED = ("Fixed numbers, counted once from the sheet Events when this file was built. "
         "They do not change if you edit Events.")


def write_header(sheet, columns, row=0, height=None):
    """`columns` is a list of (title, width)."""
    for place, (text, width) in enumerate(columns):
        sheet.write(row, place, text, header)
        sheet.set_column(place, place, width)
    longest = max(len(text) for text, _ in columns)
    sheet.set_row(row, height or (45 if longest > 22 else 32))


def write_texts(sheet, row, values, bold_columns=()):
    for place, text in enumerate(values):
        if text:
            sheet.write_string(row, place, text, bold if place in bold_columns else plain)


def colour_if(sheet, column, last_row, text, **look):
    sheet.conditional_format(1, column, last_row, column, {
        "type": "cell", "criteria": "==", "value": f'"{text}"', "format": book.add_format(look)})


def colour_marks(sheet, column, last_row):
    for mark, colour in MARK_COLOURS.items():
        colour_if(sheet, column, last_row, mark, bg_color=colour)


def codes_are_text(sheet, area):
    """Codes such as 020101 are text. Tell Excel not to put a green warning triangle on them."""
    sheet.ignore_errors({"number_stored_as_text": area})


# ---- Events --------------------------------------------------------------------------------------------------

EVENT_WIDTHS = {
    "id": 18, "round": 7, "event": 15, "university": 24, "major_zh": 22, "major_en": 34, "meaning": 16, "note": 30,
    "event_detail": 24, "students_from": 14, "second_degree": 14, "authority_zh": 16, "authority_en": 22,
    "class_zh": 16, "class_en": 22, "field_zh": 10, "field_en": 16, "code_today": 11, "major_today_zh": 20,
    "major_today_en": 30, "code_match": 15, "code_options": 24, "eu_field_code": 14, "eu_field": 28, "degree_zh": 10,
    "degree_en": 16, "years": 7, "joint_programme": 16, "independent_college": 19, "brand_new_major": 16,
    "controlled": 10, "code_printed": 12, "remark_zh": 20, "list": 13, "list_no": 7, "repeat_of": 16,
    "source_file": 26, "source_row": 14}


def events_sheet():
    sheet = SHEETS["Events"]
    write_header(sheet, [(name, EVENT_WIDTHS.get(name, 15)) for name in SHOWN], height=32)
    for number_of_row, row in enumerate(EVENTS, 1):
        for name, place in PLACE.items():
            if row[name] == "":
                continue
            if name in ("round", "students_from") or name.startswith("theme_"):
                sheet.write_number(number_of_row, place, int(row[name]), centred)
            else:
                sheet.write_string(number_of_row, place, row[name], bold if name == "major_zh" else plain)

    last = len(EVENTS)
    sheet.freeze_panes(1, PLACE["major_zh"] + 1)
    sheet.autofilter(0, 0, last, len(SHOWN) - 1)
    codes_are_text(sheet, f"A1:{letter(len(SHOWN) - 1)}{last + 1}")
    colour_marks(sheet, PLACE["meaning"], last)
    for event, colour in (("new", "#375623"), ("closed", "#C00000"), ("refused", GREY), ("changed", "#806000")):
        colour_if(sheet, PLACE["event"], last, event, font_color=colour)


# ---- By year -------------------------------------------------------------------------------------------------

YEARS = list(range(1999, 2026))
MISSING_YEARS = (2003, 2025)
WHAT_WE_HAVE = {
    **dict.fromkeys(range(2006, 2023), "complete"),
    1999: "new, changed and refused; closed only where the list says so",
    2000: "new, changed and refused",
    2001: "new and changed; no refused or closed list found",
    2002: "new, changed and closed; no refused list found",
    2003: "MISSING. Only one small notice and the second degrees",
    2004: "new, changed and closed; no refused list found",
    2005: "new, changed and refused; the two closed majors only as a total",
    2023: "new and changed; closed majors only as a total",
    2024: "new and changed; closed and paused majors only as totals",
    2025: "MISSING. No national list found",
}
YEAR_COLUMNS = [
    ("Round (year of the list)", 9), ("First students", 9), ("What we have", 60),
    ("New", 8), ("of these second degrees", 10), ("Changed", 9), ("Closed", 8), ("Refused", 8), ("To be inspected", 10),
    ("Small notices: new", 9), ("Small notices: registered late", 10), ("Small notices: changed", 9),
    ("Second-degree lists: new", 10), ("Second-degree lists: refused", 10),
    ("Ministry's total: new", 10), ("Ministry's total: changed", 10), ("Ministry's total: new or changed", 11),
    ("Ministry's total: refused", 10), ("Ministry's total: closed", 10), ("Ministry's total: paused", 10),
    ("Our rows minus the ministry's total", 11), ("Share of rows without one clear code today", 13),
    ("New majors: chips", 9), ("New majors: AI and data", 9), ("New majors: robots, smart factories", 11),
    ("New majors: new energy", 9), ("New majors: new materials", 10),
]
HEADER_ROW = 3                                  # counted from 0, as xlsxwriter does
FIRST_YEAR_ROW = HEADER_ROW + 1
SUM_ROW = FIRST_YEAR_ROW + len(YEARS)
MAIN_EVENTS = {"new": 3, "changed": 5, "closed": 6, "refused": 7, "to be inspected": 8}
# The chart has its own three columns at the far right: event, name in the chart, colour of the line, column with our
# count, column with the ministry's total
CHART_LINES = {28: ("new", "New", "#257DE0", 3, 16), 29: ("closed", "Closed", "#F47230", 6, 18),
               30: ("refused", "Refused", "#00B894", 7, 17)}
SMALLER_LISTS = {9: ("small notice", "new"), 10: ("small notice", "registered late"), 11: ("small notice", "changed"),
                 12: ("second degree", "new"), 13: ("second degree", "refused")}


def state_of_list(year, event):
    """'count' if we have this list, otherwise 'none' (never published), 'total only' or 'missing'."""
    if event == "closed" and year in (2023, 2024):
        return "total only"
    never_published = {"refused": year >= 2013, "closed": year in (2000, 2012), "changed": year == 2012,
                       "to be inspected": year not in (2010, 2011)}
    if never_published.get(event):
        return "none"
    not_found = {"refused": (2001, 2002, 2004), "closed": (2001, 2005)}
    if year in MISSING_YEARS or year in not_found.get(event, ()):
        return "missing"
    return "count"


def count(year, **wanted):
    return sum(all(row[name] == value for name, value in wanted.items()) for row in BY_ROUND.get(str(year), []))


def area(name):
    column = letter(PLACE[name])
    return f"Events!${column}$2:${column}${len(EVENTS) + 1}"


def countifs(row, **wanted):
    """The same as count(), but as an Excel formula. Column A of the row holds the year."""
    parts = [f"{area('round')},$A{row}"]
    for name, value in wanted.items():
        parts.append(f"{area(name)},{value if isinstance(value, int) else chr(34) + value + chr(34)}")
    return f"COUNTIFS({','.join(parts)})"


def by_year_sheet():
    sheet = SHEETS["By year"]
    sums = collections.Counter()

    def formula(row, column, text, value, look=number):
        # The value goes into the file next to the formula. Programs that do not calculate show it.
        sheet.write_formula(row, column, "=" + text, look, value)
        sums[column] += value

    sheet.write(0, 0, "Events per year", title)
    sheet.write(1, 0, "Black numbers are live formulas that count the sheet Events. Blue numbers are totals from the "
                      "ministry's own notices. Orange cells are missing: the list exists, but it is not in this table. "
                      "\u201cnone\u201d means the ministry published no such list that year.", plain)
    sheet.write(2, 0, "The numbers of different years are only comparable where the column \u201cWhat we have\u201d says "
                      "complete.", plain)
    write_header(sheet, YEAR_COLUMNS, HEADER_ROW, height=62)

    for row, year in enumerate(YEARS, FIRST_YEAR_ROW):
        excel_row = row + 1
        missing = year in MISSING_YEARS
        sheet.write_number(row, 0, year, year_style)
        sheet.write(row, 1, year + 1, centred)
        sheet.write(row, 2, WHAT_WE_HAVE[year], year_missing if missing else plain)

        for event, column in MAIN_EVENTS.items():
            state = state_of_list(year, event)
            if state == "count":
                wanted = {"list": "main", "event": event}
                formula(row, column, countifs(excel_row, **wanted), count(year, **wanted))
            elif state == "missing":
                sheet.write_blank(row, column, None, gap)
            else:
                sheet.write(row, column, state, not_published)
        if missing:
            sheet.write_blank(row, 4, None, gap)
        else:
            wanted = {"list": "main", "event": "new", "second_degree": "yes"}
            formula(row, 4, countifs(excel_row, **wanted), count(year, **wanted))

        for column, (list_, event) in SMALLER_LISTS.items():
            if count(year, list=list_, event=event):
                formula(row, column, countifs(excel_row, list=list_, event=event), count(year, list=list_, event=event))

        ministry_columns(sheet, formula, row, year)
        chart_columns(sheet, row, year)

        if str(year) in BY_ROUND:
            rows = BY_ROUND[str(year)]
            with_code = sum(bool(event_row["code_today"]) for event_row in rows)
            formula(row, 21, f"1-{countifs(excel_row, code_today='<>')}/COUNTIFS({area('round')},$A{excel_row})",
                    1 - with_code / len(rows), percent)

        for column, theme in enumerate(lookup.THEME_NAMES, 22):
            if missing:
                sheet.write_blank(row, column, None, gap)
                continue
            all_new = {"event": "new", "theme_" + theme: 1}
            second = {"event": "new", "second_degree": "yes", "theme_" + theme: 1}
            value = sum(event_row["event"] == "new" and not event_row["second_degree"]
                        and event_row["theme_" + theme] == "1" for event_row in BY_ROUND[str(year)])
            formula(row, column, f"{countifs(excel_row, **all_new)}-{countifs(excel_row, **second)}", value)

    sheet.write(SUM_ROW, 0, "Sum", total)
    for column in range(1, len(YEAR_COLUMNS)):
        if 3 <= column <= 13 or column >= 22:
            name = letter(column)
            sheet.write_formula(SUM_ROW, column, f"=SUM({name}{FIRST_YEAR_ROW + 1}:{name}{SUM_ROW})", total, sums[column])
        else:
            sheet.write_blank(SUM_ROW, column, None, total)
    sheet.freeze_panes(HEADER_ROW + 1, 1)

    for row, text in enumerate((
            "First students: the autumn in which the first new students can start, as written in the notices. For the "
            "rounds 1999 and 2001 the text of the notice was not found, so the same rule is assumed.",
            "New: university and major together count once. Two universities opening the same major are two rows. If a "
            "university opens a major for two different degrees, the ministry prints two rows, and so do we.",
            "Changed: until 2011 the lists mix new and changed majors in one table. The remark in the list decides which "
            "is which. In round 2004 the ministry's total of 2,442 also includes the 12 closed majors.",
            "Themes count all new first degrees of the round, small notices included, second degrees left out. The jump "
            "in new energy and new materials in 2010 comes from the industry notice of July 2010. The first major called "
            "artificial intelligence dates from round 2018.",
            "Addresses of the ministry's totals: see the end of the sheet Sources.",
            "Chart: where a point is hollow, the list is missing and only the ministry's total is known. The total of 2003 "
            "includes a few changed majors."), SUM_ROW + 2):
        sheet.write(row, 0, text, plain)
    sheet.insert_chart(SUM_ROW + 9, 0, line_chart())


def ministry_columns(sheet, formula, row, year):
    """The ministry's own totals in blue, and how far our rows are away from them."""
    if year not in lookup.totals():
        return
    both, new, changed, refused, closed, paused, _address = lookup.totals()[year]
    for column, told in enumerate((new, changed, both, refused, closed, paused), 14):
        if told:
            sheet.write_number(row, column, int(told), from_ministry)
    if year in MISSING_YEARS:
        return

    parts, difference = [], 0
    # In 2004 the ministry counted the closed majors together with the new and changed ones
    together = ["new", "changed", "closed"] if year == 2004 else ["new", "changed"]
    for column, told, events in ((14, new, ["new"]), (15, changed, ["changed"]), (16, both, together),
                                 (17, refused, ["refused"]), (18, closed, ["closed"])):
        # Here we have no list to compare the total with
        only_a_total = (column == 17 and year == 2004) or (column == 18 and year in (2005, 2023, 2024))
        if not told or only_a_total:
            continue
        cells = "+".join(f"{letter(MAIN_EVENTS[event])}{row + 1}" for event in events)
        parts.append(f"ABS({cells}-{letter(column)}{row + 1})")
        difference += abs(sum(count(year, list="main", event=event) for event in events) - int(told))
    formula(row, 20, "+".join(parts), difference)


def only_total(year, event):
    """The ministry's total for a year whose list we do not have. None if we have the list or know no total."""
    if state_of_list(year, event) == "count" or year not in lookup.totals():
        return None
    both, _new, _changed, refused, closed, _paused, _address = lookup.totals()[year]
    told = {"new": both, "refused": refused, "closed": closed}[event]
    return int(told) if told else None


def chart_columns(sheet, row, year):
    """The numbers for the chart. It cannot read the table itself: Excel draws a cell with a word in it as zero, so
    "total only" would look as if no major had been closed in 2023."""
    for column, (event, name, _colour, ours, ministry) in CHART_LINES.items():
        sheet.write(HEADER_ROW, column, f"For the chart: {name.lower()}", header)
        sheet.set_column(column, column, 10)
        told = only_total(year, event)
        if told is not None:
            sheet.write_formula(row, column, f"={letter(ministry)}{row + 1}", number, told)
        elif state_of_list(year, event) == "count":
            sheet.write_formula(row, column, f"={letter(ours)}{row + 1}", number, count(year, list="main", event=event))


def line_chart():
    chart = book.add_chart({"type": "line"})
    last = FIRST_YEAR_ROW + YEARS.index(2024)       # there is no list for 2025, so the lines end one year earlier
    for column, (event, name, colour, _ours, _ministry) in CHART_LINES.items():
        hollow = {"fill": {"color": "#FFFFFF"}, "border": {"color": colour, "width": 1.5}}
        chart.add_series({
            "name": name,
            "points": [None if only_total(year, event) is None else hollow for year in YEARS if year <= 2024],
            "categories": ["By year", FIRST_YEAR_ROW, 0, last, 0],
            "values": ["By year", FIRST_YEAR_ROW, column, last, column],
            "line": {"color": colour, "width": 2.25},
            "marker": {"type": "circle", "size": 5, "fill": {"color": colour}, "border": {"color": colour}}})
    chart.set_title({"name": "New, closed and refused majors per round", "name_font": {"name": "Arial", "size": 12},
                     "overlay": False})
    chart.set_legend({"position": "bottom", "font": {"name": "Arial"}})
    chart.show_blanks_as("gap")                 # a missing year must not look like zero
    chart.set_size({"width": 900, "height": 340})
    chart.set_y_axis({"major_gridlines": {"visible": True, "line": {"color": "#D9D9D9"}},
                      "num_font": {"name": "Arial"}, "num_format": "#,##0"})
    chart.set_x_axis({"num_font": {"name": "Arial", "rotation": -45}})
    return chart


# ---- Majors --------------------------------------------------------------------------------------------------

CLASSES = lookup.classes()
UNESCO = lookup.unesco_fields()
CODE_2025 = {major["name"]: code for code, major in CATALOGUE_2025.items()}
CODE_2026 = {major["name"]: code for code, major in CATALOGUE_2026.items()}

OLD_CODES = collections.defaultdict(list)       # name -> its codes before 2012
for old_code, old_name in OLD_NAMES.items():
    OLD_CODES[old_name].append(old_code)
for old_code, old_major in CATALOGUE_1998.items():
    if old_code not in OLD_NAMES and old_major["name"] not in OLD_CODES:
        OLD_CODES[old_major["name"]].append(old_code)

MAJOR_COLUMNS = [
    ("major_zh", 24), ("major_en", 46), ("meaning", 16), ("word for word, if different", 34), ("note", 44),
    ("status", 28), ("added in round", 27), ("code_today", 10), ("class_zh", 16), ("class_en", 24), ("field_zh", 10),
    ("field_en", 18), ("code in the 2026 catalogue, if new or moved", 14),
    ("old codes and names (1998 to 2011) that became this major", 34), ("what this old major became in 2012", 34),
    ("eu_field_code", 9), ("eu_field", 28), ("new (first degree)", 9), ("changed", 9), ("closed", 9), ("refused", 9),
    ("registered late", 10), ("new second degrees", 9), ("first round in the lists", 9), ("last round in the lists", 9),
    ("themes", 22),
]


def catalogue_order(name):
    """Majors of today first, then those of 2026, then old ones, then names that never got a code."""
    if name in CODE_2025:
        return 0, CODE_2025[name]
    if name in CODE_2026:
        return 1, CODE_2026[name]
    if OLD_CODES.get(name):
        return 2, OLD_CODES[name][0]
    return 3, name


def status(name, events):
    if name in CODE_2025:
        return "in today's catalogue"
    if name in CODE_2026:
        return "new in the 2026 catalogue"
    if any(code in ABOLISHED for code in OLD_CODES.get(name, [])):
        return "abolished in 2012"
    if OLD_CODES.get(name):
        return "old name until 2011"
    if all(row["event"] == "refused" for row in events):
        return "never got a code"
    return "other spelling or single case"


def with_part(code, name, part):
    return f"{code} {name}" + (" (part)" if part == "part" else "")


def majors_sheet():
    sheet = SHEETS["Majors"]
    write_header(sheet, MAJOR_COLUMNS, height=62)

    events_of = collections.defaultdict(list)
    for row in EVENTS:
        events_of[row["major_zh"]].append(row)
    came_from = collections.defaultdict(list)               # today's code -> the old majors in it
    for old_code, targets in SUCCESSORS.items():
        for new_code, _new_name, part in targets:
            came_from[new_code].append(with_part(old_code, OLD_NAMES.get(old_code, ""), part))
    added = {row["major_zh"]: row["round_added"] for row in read_csv(DATA / "years_added.csv")}
    themes = collections.defaultdict(list)
    for theme, code, state, _why in lookup.read("themes.txt"):
        if state == "in":
            themes[code].append(lookup.THEME_NAMES[theme])

    order = sorted(NAMES, key=catalogue_order)
    for row, zh in enumerate(order, 1):
        name, events = NAMES[zh], events_of.get(zh, [])
        code, code_2026 = CODE_2025.get(zh, ""), CODE_2026.get(zh, "")
        known_code = code or code_2026
        class_, field = CLASSES.get(known_code[:4], ("", "")), CLASSES.get(known_code[:2], ("", ""))

        became = [with_part(*target) for old_code in OLD_CODES.get(zh, []) for target in SUCCESSORS.get(old_code, [])]
        rounds = [int(event_row["round"]) for event_row in events]

        def times(event, second_degree=None):
            return sum(event_row["event"] == event and not event_row["repeat_of"]
                       and second_degree in (None, bool(event_row["second_degree"])) for event_row in events)

        values = [
            zh, name["en"], name["mark"] or "same", name["literal"] if name["literal"] != name["en"] else "",
            name["note"], status(zh, events),
            added.get(zh, "").replace("first edition 2012", "already in the 2012 catalogue"),
            code, *class_, *field, code_2026 if code_2026 != code else "",
            "; ".join(came_from.get(code, [])), "" if code else "; ".join(dict.fromkeys(became)),
            name["unesco"], UNESCO[name["unesco"]],
            times("new", False), times("changed"), times("closed"), times("refused"), times("registered late", False),
            times("new", True), min(rounds, default=""), max(rounds, default=""), ", ".join(themes.get(code, [])),
        ]
        for column, value in enumerate(values):
            if isinstance(value, int):
                sheet.write_number(row, column, value, plain)
            elif value:
                sheet.write_string(row, column, value, bold if column == 0 else wrapped if column == 4 else plain)

    sheet.write_comment(0, 17, FIXED, {"x_scale": 2})
    sheet.freeze_panes(1, 2)
    sheet.autofilter(0, 0, len(order), len(MAJOR_COLUMNS) - 1)
    colour_marks(sheet, 2, len(order))
    codes_are_text(sheet, f"A1:{letter(len(MAJOR_COLUMNS) - 1)}{len(order) + 1}")


# ---- Themes --------------------------------------------------------------------------------------------------

def themes_sheet():
    sheet = SHEETS["Themes"]
    write_header(sheet, [("theme", 26), ("code_today", 11), ("major_zh", 28), ("major_en", 42), ("counted?", 10),
                         ("why", 70), ("new since round 2012 (first degree)", 16)])
    opened = collections.Counter(row["code_today"] for row in EVENTS
                                 if row["event"] == "new" and not row["second_degree"] and not row["repeat_of"]
                                 and int(row["round"]) >= 2012)
    entries = lookup.read("themes.txt")
    for row, (theme, code, state, why) in enumerate(entries, 1):
        zh = CATALOGUE_2025[code]["name"]
        write_texts(sheet, row, [lookup.THEME_NAMES[theme], code, zh, NAMES[zh]["en"],
                                 "yes" if state == "in" else "no", why], bold_columns=[2])
        sheet.write_number(row, 6, opened[code], number)

    last = len(entries)
    sheet.write_comment(0, 6, FIXED, {"x_scale": 2})
    sheet.freeze_panes(1, 0)
    sheet.autofilter(0, 0, last, 6)
    codes_are_text(sheet, f"B2:B{last + 1}")
    colour_if(sheet, 4, last, "no", font_color=GREY, italic=True)


# ---- Old to new codes ----------------------------------------------------------------------------------------

def old_to_new_sheet():
    sheet = SHEETS["Old to new codes"]
    write_header(sheet, [("old code (1998 to 2011)", 14), ("old name", 28), ("old name in English", 40),
                         ("new code (since 2012)", 14), ("new name", 28), ("new name in English", 40), ("how", 26),
                         ("used in the table?", 44)])

    def english(name):
        return NAMES[name]["en"] if name in NAMES else ""

    row = 0
    for old_code in sorted(set(SUCCESSORS) | ABOLISHED):
        targets = SUCCESSORS.get(old_code, [])
        several = len({code for code, _name, _part in targets}) > 1
        old_name = OLD_NAMES.get(old_code, "")
        for new_code, new_name, part in targets or [("", "", "")]:
            if not targets:
                how, used = "abolished", "no: abolished"
            else:
                how = "only a part of the old major" if part == "part" else "whole old major"
                used = "no: several successors, so no code today" if several else "yes"
            # A few names in the table of 2012 differ a little from today's catalogue
            name_today = new_name if new_name in NAMES else CATALOGUE_2025.get(new_code, {}).get("name", "")
            row += 1
            write_texts(sheet, row, [old_code, old_name, english(old_name), new_code, new_name, english(name_today),
                                     how, used], bold_columns=[1, 4])
    sheet.freeze_panes(1, 2)
    sheet.autofilter(0, 0, row, 7)
    codes_are_text(sheet, f"A1:H{row + 1}")


# ---- Sources -------------------------------------------------------------------------------------------------

ISCED_ADDRESS = ("https://www.uis.unesco.org/sites/default/files/medias/fichiers/2025/04/international-standard-"
                 "classification-of-education-fields-of-education-and-training-2013-detailed-field-descriptions-2015-en.pdf")


def sources_sheet():
    sheet = SHEETS["Sources"]
    day = datetime.date.fromisoformat(SOURCES[0]["checked_on"])
    write_header(sheet, [("file (in the folder sources/ministry)", 38), ("round", 8), ("what it holds", 54),
                         ("who published this copy", 34), ("date of the notice", 20), ("address of the file", 60),
                         ("page of the notice", 60), ("rows in Events", 10), ("size in bytes", 12),
                         ("fingerprint (SHA-256)", 30), (f"online on {day.day} {day:%B %Y}?", 20)])
    rows_from = collections.Counter(row["source_file"] for row in EVENTS)
    for row, source in enumerate(SOURCES, 1):
        write_texts(sheet, row, [source[name] for name in ("file", "round", "content", "published_by", "date")])
        for column, name in ((5, "address"), (6, "notice_page")):
            if source[name]:
                sheet.write_url(row, column, source[name], link)
        if rows_from[source["file"]]:
            sheet.write_number(row, 7, rows_from[source["file"]], number)
        sheet.write_number(row, 8, int(source["bytes"]), number)
        sheet.write_string(row, 9, source["sha256"], plain)
        sheet.write_string(row, 10, source["online"], plain)

    row = len(SOURCES) + 2
    sheet.write(row, 0, "Where the ministry's totals come from (sheet By year, blue numbers)", subtitle)
    for year, values in lookup.totals().items():
        row += 1
        sheet.write_string(row, 0, f"round {year}", plain)
        sheet.write_url(row, 5, values[-1], link)
    row += 2
    sheet.write(row, 0, "Other tables used", subtitle)
    sheet.write_string(row + 1, 0, "European comparison of fields: UNESCO, ISCED-F 2013", plain)
    sheet.write_url(row + 1, 5, ISCED_ADDRESS, link)
    sheet.freeze_panes(1, 1)
    codes_are_text(sheet, f"B1:B{len(SOURCES) + 1}")


# ---- 50 rows to check ----------------------------------------------------------------------------------------

SCAN_PAGES = {"2019-filed-1525": ", page 42", "2019-approved-0065": ", page 49"}  # looked up in the scan by eye


def pick_50():
    """Two rows from each of the 25 main lists.

    Every list has its own dice with a fixed start, so a new list never changes the rows of the other lists.
    """
    picked = []
    for round_ in sorted({row["round"] for row in EVENTS if row["list"] == "main"}):
        dice = random.Random(f"list of {round_}")
        picked += dice.sample([row for row in EVENTS if row["round"] == round_ and row["list"] == "main"], 2)
    assert len(picked) == 50
    return picked


def where_to_look(row):
    if row["round"] in ("1999", "2000"):
        return "below the university"
    if row["round"] in ("2001", "2002", "2004"):
        return "behind the major"
    if row["list_no"]:
        return f"number {row['list_no']}" + SCAN_PAGES.get(row["id"], "")
    return row["source_row"]


def rows_to_check_sheet():
    sheet = SHEETS["50 rows to check"]
    sheet.write(0, 0, "50 random rows to check by hand", title)
    for row, text in enumerate((
            "How: open the original (blue link, or the same file in the folder sources/ministry). Copy the Chinese "
            "university name into the search (Ctrl+F) and compare the line with this row. Then fill in the two yellow "
            "columns.",
            "Three special cases: 1999 and 2000 print the university only once, and its majors stand below it. 2001, "
            "2002 and 2004 are sorted by major, so search for the major and look for the university behind it. 2019 is a "
            "scan without search, so scroll to the number.",
            "How chosen: by a random number generator, two from every main list. The small notices and the lists of "
            "second degrees are not among them. Please do not swap a row for an easier one.",
            "What it tells you: if all 50 are right, the share of wrong rows in the main lists is very likely below 6 "
            "percent, counting every list the same. Each wrong row tells you which list to look at again."), 1):
        sheet.write(row, 0, text, plain)

    top = 6
    write_header(sheet, [("no.", 9), ("id", 18), ("round", 8), ("event", 13), ("university", 26), ("major_zh", 24),
                         ("major_en", 38), ("code_printed", 13), ("remark in the list", 24), ("open the original", 32),
                         ("where in the file", 20), ("right? (yes / no)", 12), ("if no: what is wrong", 40)], top)
    for column, text in enumerate(("example", "2019-filed-0850", "2019", "new", "江西农业大学", "数据科学与大数据技术",
                                   "Data Science (Computing)", "080910T", "\u25b3", "2019/list.pdf",
                                   "number 850, page 25")):
        sheet.write_string(top + 1, column, text, example)
    sheet.write(top + 1, 11, "yes", to_fill_in)
    sheet.write(top + 1, 12, "", to_fill_in)

    address = {source["file"]: source["address"] for source in SOURCES}
    for number_of_row, event_row in enumerate(pick_50(), 1):
        row = top + 1 + number_of_row
        sheet.write_number(row, 0, number_of_row, plain)
        for column, name in enumerate(("id", "round", "event", "university", "major_zh", "major_en", "code_printed",
                                       "remark_zh"), 1):
            sheet.write_string(row, column, event_row[name], bold if name == "major_zh" else plain)
        file = event_row["source_file"]
        if file.startswith("pages/2019"):       # the text came from a news portal, so check it against the ministry's scan
            file = "2019/list.pdf"
        sheet.write_url(row, 9, address[file], link, file)
        sheet.write_string(row, 10, where_to_look(event_row), plain)
        sheet.write_blank(row, 11, None, to_fill_in)
        sheet.write_blank(row, 12, None, to_fill_in)
    sheet.data_validation(top + 1, 11, top + 51, 11, {"validate": "list", "source": ["yes", "no"]})
    sheet.freeze_panes(top + 1, 0)
    codes_are_text(sheet, "A1:M61")


# ---- Read me -------------------------------------------------------------------------------------------------

def read_me():
    sheet = SHEETS["Read me"]
    sheet.hide_gridlines(2)
    sheet.set_column(0, 0, 30)
    sheet.set_column(1, 1, 112)
    sheet.write(0, 0, "New, closed and changed university majors in China, 1999 to 2024", title)

    row = 2
    for heading, entries in (
            ("", read_me_sheet.introduction(EVENTS)),
            ("The sheets", read_me_sheet.SHEETS),
            ("What is missing", read_me_sheet.MISSING),
            ("Please keep in mind", read_me_sheet.KEEP_IN_MIND),
            ("The marks in the column meaning", read_me_sheet.MARKS),
            ("The columns of the sheet Events", read_me_sheet.columns(ALL_COLUMNS[len(SHOWN):]))):
        if heading:
            sheet.write(row, 0, heading, subtitle)
            row += 1
        for label, text in entries:
            colour = MARK_COLOURS.get(label)
            sheet.write(row, 0, label, style(bg_color=colour) if colour else bold)
            sheet.write(row, 1, text, wrapped)
            sheet.set_row(row, 13.5 * math.ceil(len(text) / 118) + 1.5)     # about 118 letters fit into one line
            row += 1
        row += 1
    sheet.activate()


read_me()
by_year_sheet()
events_sheet()
majors_sheet()
themes_sheet()
old_to_new_sheet()
sources_sheet()
rows_to_check_sheet()
book.close()
print("china_majors.xlsx:", len(EVENTS), "events,", len(NAMES), "majors")
