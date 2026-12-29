"""Step 7: the second Excel workbook. The numbers on the sheet "Results" are live formulas on the other sheets.

Reads the CSV files of steps 2 to 6, writes results/majors_pay_and_demand.xlsx.
Needs LibreOffice at the end, to store the calculated values next to the formulas.
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.text import RichText
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.text import CharacterProperties, Paragraph, ParagraphProperties
from openpyxl.drawing.text import Font as ChartFont
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula

import programmes as shandong
import read_me_sheet

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import csv_tables
import lookup
import office
from files import RESULTS

YEARS = range(2020, 2027)
YEARS_WITH_PLACES = range(2020, 2026)           # the table of 2026 prints no places
NAMES = lookup.major_names()


def number(text):
    """'12.0' becomes 12, '0.5' stays 0.5, an empty text becomes an empty cell. Other texts stay as they are."""
    try:
        value = float(text)
    except ValueError:
        return text or None
    return int(value) if value == int(value) else value


def mark(major):
    return NAMES[major]["mark"] or "same"


def note(major):
    return NAMES[major]["note"]


BY_MAJOR = csv_tables.read("by_major.csv")
PAIRS = csv_tables.read("new_against_older.csv")
EVENTS = csv_tables.read("china_majors_events.csv")
CLASS_EN = dict(zip(BY_MAJOR.class_zh, BY_MAJOR.class_en))
MAJOR_EN = dict(zip(BY_MAJOR.major_zh, BY_MAJOR.major_en))
IS_NEW = {major: since.isdigit() for major, since in zip(BY_MAJOR.major_zh, BY_MAJOR.in_national_list_since_round)}


# ---- How cells look ------------------------------------------------------------------------------------------

NAVY, BLUE, GREY = "1F3864", "0000FF", "595959"
HEADER_FILL = PatternFill("solid", fgColor=NAVY)
WHOLE, SHARE, DISTANCE = "#,##0", "0%", "+0.0%;-0.0%"


def arial(size=10, **look):
    return Font(name="Arial", size=size, **look)


def write_table(sheet, top, titles, rows, formats=None, blue=()):
    """Write a table and return its last row. `formats` and `blue` name columns, the first one is 0."""
    for column, text in enumerate(titles, 1):
        cell = sheet.cell(top, column, text)
        cell.font, cell.fill = arial(bold=True, color="FFFFFF"), HEADER_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left" if column == 1 else "center")
    for row, values in enumerate(rows, top + 1):
        for column, value in enumerate(values):
            cell = sheet.cell(row, column + 1, None if value == "" else value)
            cell.font = arial(color=BLUE) if column in blue else arial()
            if formats and formats.get(column):
                cell.number_format = formats[column]
    return top + len(rows)


book = Workbook()
book.remove(book.active)
read_me = book.create_sheet("Read me")
results = book.create_sheet("Results")


class DataSheet:
    """A sheet with one long table. It knows its columns by name, so formulas can point to them.

    `columns` is a list of (short name, title, width) or (short name, title, width, number format).
    `make_rows` gets a function letter(name) and gives the rows.
    """

    def __init__(self, title, columns, make_rows, freeze="C2", wrapped=(), header_height=72):
        self.title = title
        self.letters = {name: get_column_letter(place) for place, (name, *_) in enumerate(columns, 1)}
        rows = make_rows(self.letters.get)
        self.last = len(rows) + 1

        sheet = book.create_sheet(title)
        write_table(sheet, 1, [column[1] for column in columns], rows,
                    {place: column[3] for place, column in enumerate(columns) if len(column) > 3})
        sheet.row_dimensions[1].height = header_height
        sheet.freeze_panes = freeze
        sheet.auto_filter.ref = f"A1:{get_column_letter(len(columns))}{self.last}"
        for name, _, width, *_ in columns:
            sheet.column_dimensions[self.letters[name]].width = width
        for row in sheet.iter_rows(min_row=2, min_col=2):
            for cell in row:
                if isinstance(cell.value, str) and not cell.value.startswith("="):
                    cell.alignment = Alignment(horizontal="left", indent=1)
        for name in wrapped:
            for row in range(2, self.last + 1):
                sheet[f"{self.letters[name]}{row}"].alignment = Alignment(wrap_text=True, vertical="top",
                                                                          horizontal="left", indent=1)

    def area(self, name):
        letter = self.letters[name]
        return f"'{self.title}'!${letter}$2:${letter}${self.last}"


# ---- By major ------------------------------------------------------------------------------------------------

def rows_by_major(letter):
    rows = []
    for row, major in enumerate(BY_MAJOR.to_dict("records"), 2):
        zh, since = major["major_zh"], major["in_national_list_since_round"]
        times, better = f"{letter('compared')}{row}", f"{letter('more_wanted')}{row}"
        rows.append([
            zh, major["major_en"], mark(zh), note(zh), number(since), "new" if since.isdigit() else "older",
            *(major[name] for name in ("class_zh", "class_en", "field_zh", "field_en", "code_2026")),
            number(major["openings_1999_2024"]), number(major["closings_in_our_table"]),
            *(number(major[f"universities_{year}"]) for year in YEARS),
            *(number(major[f"places_{year}"]) for year in YEARS_WITH_PLACES),
            number(major["compared"]), number(major["more_wanted"]), f'=IF({times}=0,"",{better}/{times})',
            *(number(major[f"position_{year}"]) for year in YEARS),
            number(major["pay_2025_graduates_yuan"]), major["graduates_nationwide"]])
    return rows


by_major = DataSheet("By major", [
    ("major_zh", "major_zh", 26), ("major_en", "major_en", 34), ("meaning", "meaning", 15), ("note", "note", 44),
    ("since", "in the national list since round", 13), ("group", "new or older", 9),
    ("class_zh", "class_zh", 20), ("class_en", "class_en", 28), ("field_zh", "field_zh", 11), ("field_en", "field_en", 22),
    ("code", "code in the 2026 list", 11), ("openings", "openings in our table, 1999 to 2024", 12),
    ("closings", "closings in our table", 10),
    *((f"universities_{year}", f"universities that admit in Shandong, {year}", 12) for year in YEARS),
    *((f"places_{year}", f"places in Shandong, {year}", 10) for year in YEARS_WITH_PLACES),
    ("compared", "times compared, 2020 to 2026", 12), ("more_wanted", "times more wanted than the older ones", 12),
    ("share", "share more wanted", 10, SHARE),
    *((f"position_{year}", f"position inside the university, {year} (0 = most wanted, 100 = least)", 13)
      for year in YEARS),
    ("pay", "pay of 2025 graduates, yuan a month (only the 30 best-paid majors are public)", 17, WHOLE),
    ("graduates", "graduates a year in the whole country (29 majors read)", 17),
], rows_by_major, header_height=100)


# ---- Newest majors, and all their printed rows ----------------------------------------------------------------

NEWEST_ROWS = csv_tables.read("newest_majors_rows.csv")


def rows_newest_majors(_letter):
    opened = EVENTS[(EVENTS["round"] == "2024") & (EVENTS.event == "new") & (EVENTS.second_degree == "")]
    universities = opened.groupby("major_today_zh").university.agg(list)
    newest = BY_MAJOR[BY_MAJOR.in_national_list_since_round.isin(["2024", "2025"])]
    rows = []
    for major in newest.sort_values(["in_national_list_since_round", "code_2026"]).to_dict("records"):
        zh, since = major["major_zh"], int(major["in_national_list_since_round"])
        printed = NEWEST_ROWS[(NEWEST_ROWS.major_zh == zh) & (NEWEST_ROWS.year.astype(int) > since)
                              & (NEWEST_ROWS.kind != "vocational university")]
        in_2025, in_2026 = (printed[printed.year == year] for year in ("2025", "2026"))
        if since == 2024:
            first_year = in_2025
            opened_by = [len(universities[zh]), "、".join(universities[zh])]
            seen_2025 = [len(in_2025), int(pd.to_numeric(in_2025.places).sum()) or None]
        else:                                                   # no national list says who opened a major in round 2025
            first_year = in_2026
            opened_by = ["not published", "not published"]
            seen_2025 = [None, None]
        rows.append([zh, major["major_en"], mark(zh), note(zh), since, since + 1, major["class_zh"], major["class_en"],
                     *opened_by, *seen_2025, len(in_2026), "、".join(first_year.university)])
    return rows


DataSheet("Newest majors", [
    ("major_zh", "major_zh", 26), ("major_en", "major_en", 36), ("meaning", "meaning", 15), ("note", "note", 50),
    ("since", "in the national list since round", 12), ("first", "first students, autumn", 10),
    ("class_zh", "class_zh", 18), ("class_en", "class_en", 26),
    ("opened", "universities that opened it in round 2024", 13), ("who", "which universities", 44),
    ("rows_2025", "printed rows in Shandong 2025", 12), ("places_2025", "places in Shandong 2025", 11),
    ("rows_2026", "printed rows in Shandong 2026 (no places printed)", 14),
    ("where", "universities in the Shandong table in the first year", 44),
], rows_newest_majors, wrapped=("note", "who", "where"))


def rows_newest_rows(_letter):
    rows = []
    for row in NEWEST_ROWS.sort_values(["year", "in_national_list_since_round", "major_zh"]).to_dict("records"):
        early = int(row["year"]) <= int(row["in_national_list_since_round"])
        rows.append([
            number(row["year"]), row["major_zh"], row["major_en"], row["university"], row["note"],
            row["kind"] + (", printed before the major was in the ordinary list" if early else ""),
            *(number(row[name]) for name in ("places", "rank_last_admitted", "place", "of", "others")),
            {"True": "yes", "False": "no"}.get(row["better"], ""), number(row["in_national_list_since_round"]),
            row["subjects_required_2026"], row["university_code"]])
    return rows


DataSheet("Newest rows", [
    ("year", "year", 7), ("major_zh", "major_zh", 24), ("major_en", "major_en", 34), ("university", "university", 30),
    ("note", "note behind the major, as printed", 30), ("kind", "kind of row", 22),
    ("places", "places (not printed in 2026)", 10),
    ("rank", "rank of the last student admitted (small = more wanted)", 14, WHOLE),
    ("place", "place inside the university (1 = most wanted)", 13), ("of", "of how many single majors", 11),
    ("others", "middle rank of the older majors of the same class there", 16, WHOLE),
    ("better", "more wanted than these?", 12), ("since", "in the national list since round", 12),
    ("subjects", "exam subjects required (2026 only)", 20), ("code", "university code", 10),
], rows_newest_rows, freeze="D2")


# ---- New against older ---------------------------------------------------------------------------------------

def rows_pairs(letter):
    rows = []
    for row, pair in enumerate(PAIRS.to_dict("records"), 2):
        rank, middle = f"{letter('rank')}{row}", f"{letter('middle')}{row}"
        rows.append([
            number(pair["year"]), pair["university"], pair["major_zh"], pair["major_en"], pair["compared_in_class"],
            CLASS_EN.get(pair["compared_in_class"], ""), number(pair["in_national_list_since_round"]), pair["wave"],
            number(pair["rank_last_admitted"]), number(pair["middle_rank_of_older_majors"]),
            number(pair["number_of_older_majors"]), f"=IF({rank}<{middle},1,0)", f"={rank}/{middle}-1",
            number(pair["places"]), number(pair["middle_places_of_older_majors"]),
            pair["opened_here_in_rounds"].replace(";", ", "), pair["university_code"],
            number(pair["compared_every_year_2021_2026"])])
    return rows


pairs = DataSheet("New against older", [
    ("year", "year", 7), ("university", "university", 28), ("major_zh", "major_zh", 24), ("major_en", "major_en", 32),
    ("class_zh", "compared in class", 20), ("class_en", "class in English", 28),
    ("since", "in the national list since round", 12), ("wave", "group", 12),
    ("rank", "rank of the last student admitted", 13, WHOLE), ("middle", "middle rank of the older majors", 13, WHOLE),
    ("number", "number of older majors", 10), ("more_wanted", "more wanted (1 = yes)", 10),
    ("distance", "distance to the older ones (minus = more wanted)", 13, "0.0%"), ("places", "places", 9),
    ("older_places", "middle number of places of the older majors", 14), ("opened", "opened here in rounds", 14),
    ("code", "university code", 10), ("every_year", "compared every year 2021 to 2026 (1 = yes)", 13),
], rows_pairs, freeze="D2")


# ---- After opening -------------------------------------------------------------------------------------------

AGES = range(1, 8)


def rows_after_opening(_letter):
    printed = csv_tables.read("shandong_2020_2026.csv")
    university = dict(zip(printed.university_code, printed.university_latest_name))
    rows = []
    for programme in csv_tables.read("after_opening_programmes.csv").to_dict("records"):
        first = int(programme["first_students"])
        distances = [programme.get(str(first + age - 1), "") for age in AGES]
        rows.append([
            first, university[programme["university_code"]], programme["major_zh"], MAJOR_EN[programme["major_zh"]],
            programme["compared_in_class"], CLASS_EN.get(programme["compared_in_class"], ""),
            "yes" if IS_NEW[programme["major_zh"]] else "no",
            # the CSV holds logarithms, a reader wants percent
            *(np.exp(float(distance)) - 1 if distance else None for distance in distances),
            programme["university_code"]])
    return rows


after_opening = DataSheet("After opening", [
    ("first", "first students, autumn", 10), ("university", "university", 28), ("major_zh", "major_zh", 24),
    ("major_en", "major_en", 32), ("class_zh", "compared in class", 20), ("class_en", "class in English", 28),
    ("new", "major itself new in the country (after the 2012 list)?", 14),
    *((f"year_{age}", f"distance in year {age}", 11, "0.0%") for age in AGES), ("code", "university code", 10),
], rows_after_opening, freeze="D2")


# ---- Pay -----------------------------------------------------------------------------------------------------

def rows_pay(_letter):
    def from_by_major(name, row):
        return f'=IFERROR(INDEX({by_major.area(name)},MATCH(B{row},{by_major.area("major_zh")},0)),"")'

    rows = []
    for row, major in enumerate(csv_tables.read("pay_2025_graduates_top30.csv").to_dict("records"), 2):
        since = major["in_national_list_since"]
        rows.append([
            number(major["place"]), major["major_zh"], major["major_en"], mark(major["major_zh"]),
            number(major["yuan_per_month"]), number(since), "new" if since.isdigit() else "older", major["class_zh"],
            CLASS_EN.get(major["class_zh"], ""), major["place_in_class"],
            *(from_by_major(name, row) for name in ("share", "position_2026", "openings", "closings"))])
    return rows


DataSheet("Pay", [
    ("place", "place", 7), ("major_zh", "major_zh", 26), ("major_en", "major_en", 34), ("meaning", "meaning", 15),
    ("yuan", "yuan a month, half a year after graduation (2025 graduates)", 16, WHOLE),
    ("since", "in the national list since round", 13), ("group", "new or older", 9), ("class_zh", "class_zh", 18),
    ("class_en", "class_en", 28), ("in_class", "place inside its class, among the majors in this list", 14),
    ("share", "share more wanted than older majors of the class (Shandong 2020 to 2026)", 17, SHARE),
    ("position", "position inside the university, 2026 (0 = most wanted)", 15),
    ("openings", "openings in our table, 1999 to 2024", 12), ("closings", "closings in our table", 11),
], rows_pay, freeze="D2")


# ---- Results -------------------------------------------------------------------------------------------------
# Every function writes one table below the row it gets, and returns the last row it used.

YEAR, WAVE, MAJOR, CLASS = (pairs.area(name) for name in ("year", "wave", "major_zh", "class_zh"))
MORE_WANTED, DISTANCE_TO_OLDER, EVERY_YEAR = (pairs.area(name) for name in ("more_wanted", "distance", "every_year"))
GROUP = by_major.area("group")


def heading(row, text, explanation=None):
    """Returns the row where the table can start."""
    results.cell(row, 1, text).font = arial(size=12, bold=True, color=NAVY)
    if not explanation:
        return row + 1
    results.cell(row + 1, 1, explanation).font = arial(italic=True, color=GREY)
    return row + 2


def middle_value(cell, formula):
    """Excel has no MEDIANIFS, so the middle value of a part of the rows needs an array formula."""
    results[cell] = ArrayFormula(cell, formula)
    results[cell].font = arial()
    results[cell].number_format = DISTANCE


def share_per_year(column, value, row, header):
    """Share more wanted for one group (such as one wave) and one year. The year stands in the header row."""
    letters = [get_column_letter(place) for place in range(column, column + len(YEARS))]
    return [f'=IF(COUNTIFS({value},{YEAR},{letter}${header})=0,"",SUMIFS({MORE_WANTED},{value},{YEAR},{letter}${header})'
            f'/COUNTIFS({value},{YEAR},{letter}${header}))' for letter in letters]


def how_often(row):
    top = heading(row, "1. How often is a new major more wanted than the older ones?",
                  "New = joined the national list after its 2012 edition. Compared with the middle one of the older majors "
                  "of the same class, at the same university, in the same year.")
    first, last = top + 1, top + len(YEARS)
    rows = [[year, f"=COUNTIFS({YEAR},A{n})", f"=SUMIFS({MORE_WANTED},{YEAR},A{n})", f"=C{n}/B{n}", ""]
            for n, year in enumerate(YEARS, first)]
    n = last + 1
    rows.append(["All years", f"=SUM(B{first}:B{last})", f"=SUM(C{first}:C{last})", f"=C{n}/B{n}", ""])
    rows.append(["For comparison: older majors against each other",
                 f'=SUMIFS({by_major.area("compared")},{GROUP},"older")',
                 f'=SUMIFS({by_major.area("more_wanted")},{GROUP},"older")', f"=C{n + 1}/B{n + 1}", ""])
    end = write_table(results, top, ["Year", "Comparisons", "More wanted", "Share",
                                     "Middle distance in rank (plus = less wanted)"], rows,
                      {1: WHOLE, 2: WHOLE, 3: SHARE, 4: DISTANCE})
    for n in range(first, last + 1):
        middle_value(f"E{n}", f"=MEDIAN(IF({YEAR}=A{n},{DISTANCE_TO_OLDER}))")
    middle_value(f"E{last + 1}", f"=MEDIAN({DISTANCE_TO_OLDER})")
    return top, end


def by_wave(row, programmes):
    top = heading(row, "2. By the year in which the major came into the national list")
    rows = []
    for n, wave in enumerate(shandong.WAVES, top + 1):
        rows.append([wave, f"=COUNTIFS({WAVE},$A{n})", *share_per_year(3, f"{WAVE},$A{n}", n, top),
                     f"=SUMIFS({MORE_WANTED},{WAVE},$A{n})/B{n}", ""])
    end = write_table(results, top, ["In the list since", "Comparisons", *YEARS, "All years",
                                     "Average distance in rank, all years (95 % range); plus = less wanted"], rows,
                      {1: WHOLE, **dict.fromkeys(range(2, 10), SHARE)})
    for n, wave in enumerate(shandong.WAVES, top + 1):
        found = shandong.regression(programmes[programmes.wave.isin([wave, "older"])])
        effect, low, high = (f"{found[name] * 100:+.1f} %" for name in ("effect", "low", "high"))
        cell = results.cell(n, 11, f"{effect} ({low} to {high})")
        cell.font, cell.alignment = arial(color=BLUE), Alignment(horizontal="left", indent=1)
    return end


def most_wanted_first(column, at_least):
    """The majors (or classes) with enough comparisons, sorted by the share that is more wanted."""
    groups = PAIRS.assign(better=PAIRS.more_wanted == "True").groupby(column).better.agg(["size", "mean"])
    return groups[groups["size"] >= at_least].sort_values("mean", ascending=False).index


def single_majors(row):
    top = heading(row, "3. The new majors with at least 75 comparisons",
                  "Share more wanted than the older majors of their class. 50 % would mean: as wanted as the older ones.")
    class_of = dict(zip(PAIRS.major_zh, PAIRS.compared_in_class))
    rows = []
    for n, major in enumerate(most_wanted_first("major_zh", 75), top + 1):
        rows.append([f"{major}, {MAJOR_EN[major]}", f'=COUNTIFS({MAJOR},"{major}")',
                     f'=SUMIFS({MORE_WANTED},{MAJOR},"{major}")/B{n}', *share_per_year(4, f'{MAJOR},"{major}"', n, top),
                     f"{class_of[major]}, {CLASS_EN.get(class_of[major], '')}"])
    end = write_table(results, top, ["Major", "Comparisons", "All years", *YEARS, "Compared inside this class"], rows,
                      {1: WHOLE, **dict.fromkeys(range(2, 10), SHARE)})
    results.column_dimensions["K"].width = 46
    for n in range(top + 1, end + 1):
        results.cell(n, 11).alignment = Alignment(horizontal="left", indent=1)
    return top, end


def single_classes(row):
    top = heading(row, "4. By class of majors (at least 80 comparisons)")
    rows = [[f"{class_}, {CLASS_EN.get(class_, '')}", f'=COUNTIFS({CLASS},"{class_}")',
             f'=SUMIFS({MORE_WANTED},{CLASS},"{class_}")/B{n}']
            for n, class_ in enumerate(most_wanted_first("compared_in_class", 80), top + 1)]
    return write_table(results, top, ["Class", "Comparisons", "Share more wanted"], rows, {1: WHOLE, 2: SHARE})


def places(row):
    top = heading(row, "5. Places for Shandong in single majors",
                  "Only ordinary rows. The table of 2026 does not print places. The table of 2020 does not mark teacher "
                  "training, so its older majors include it.")

    def total(name, group):
        return f'=SUMIFS({by_major.area(name)},{GROUP},"{group}")'

    rows = []
    for n, year in enumerate(YEARS, top + 1):
        if year in YEARS_WITH_PLACES:
            row_places = [total(f"places_{year}", "older"), total(f"places_{year}", "new"), f"=C{n}/(B{n}+C{n})"]
        else:
            row_places = ["not printed", "not printed", ""]
        rows.append([year, *row_places, total(f"universities_{year}", "older"), total(f"universities_{year}", "new"),
                     f"=F{n}/(E{n}+F{n})"])
    return write_table(results, top, ["Year", "Places, older majors", "Places, new majors", "New majors' share of places",
                                      "Programmes, older majors", "Programmes, new majors",
                                      "New majors' share of programmes"], rows,
                       {1: WHOLE, 2: WHOLE, 3: "0.0%", 4: WHOLE, 5: WHOLE, 6: "0.0%"})


def years_after_opening(row):
    top = heading(row, "6. What happens after a university opens a programme?",
                  "Programmes from our own table of openings, seen every year from the first one until 2026. Share more "
                  "wanted than the middle one of the neighbours opened at least four years earlier.")
    first = after_opening.area("first")
    rows = [[autumn, f"=COUNTIFS({first},$A{n})",
             *(f'=COUNTIFS({first},$A{n},{after_opening.area(f"year_{age}")},"<0")/$B{n}'
               if autumn + age - 1 <= 2026 else "" for age in AGES)]
            for n, autumn in enumerate(YEARS_WITH_PLACES, top + 1)]
    return write_table(results, top, ["First students, autumn", "Programmes", *(f"Year {age}" for age in AGES)], rows,
                       {1: WHOLE, **dict.fromkeys(range(2, 9), SHARE)})


def first_year(row):
    top = heading(row, "7. First year after opening: is it the new major or the new programme?",
                  "All openings of the rounds 2019 to 2024 that can be compared in their first year.")
    programmes = csv_tables.read("after_opening_first_year.csv")
    rows = []
    for text, state in (("Major itself new in the country (after the 2012 list)", "True"),
                        ("Older major, opened newly at this university", "False")):
        distance = programmes[programmes.new_in_country == state].distance.astype(float)
        rows.append([text, len(distance), int((distance < 0).sum()), float((distance < 0).mean()),
                     float(np.exp(distance.mean()) - 1)])
    return write_table(results, top, ["Opened programme", "Compared", "More wanted", "Share", "Average distance in rank"],
                       rows, {1: WHOLE, 3: SHARE, 4: DISTANCE}, blue=(1, 2, 3, 4))


def other_ways(row, programmes):
    top = heading(row, "8. Does the result depend on how we count?")
    compared = shandong.compare(programmes)
    years_present = programmes.groupby("university_code").year.nunique()
    always_there = years_present[years_present == 7].index
    before_2026, in_2026 = programmes[programmes.year < 2026], programmes[programmes.year == 2026]
    _, with_teachers = shandong.load(("ordinary", "teacher training"))
    _, better_rank = shandong.load(of_several_rows="min")

    rows = [[text, len(way), float(way.more_wanted.mean())] for text, way in (
        ("Same universities in all seven years", compared[compared.university_code.isin(always_there)]),
        ("Only older majors with a similar number of places (2020 to 2025)",
         shandong.compare(before_2026, similar_places=True)),
        ("Only older majors with the same required exam subjects (2026)", shandong.compare(in_2026, same_subjects=True)),
        ("Teacher training programmes counted as well", shandong.compare(with_teachers)),
        ("Majors printed twice: the better rank instead of the worse one", shandong.compare(better_rank)))]
    return write_table(results, top, ["Way of counting", "Comparisons", "Share more wanted"], rows,
                       {1: WHOLE, 2: SHARE}, blue=(1, 2))


def same_programmes(row):
    top = heading(row, "9. The same programmes in every year from 2021 to 2026",
                  "Only new majors that can be compared at the same university in each of the six years.")
    years = range(2021, 2027)
    rows = [[year, f"=COUNTIFS({YEAR},A{n},{EVERY_YEAR},1)", f"=SUMIFS({MORE_WANTED},{YEAR},A{n},{EVERY_YEAR},1)/B{n}", ""]
            for n, year in enumerate(years, top + 1)]
    end = write_table(results, top, ["Year", "Programmes", "Share more wanted",
                                     "Middle distance in rank (plus = less wanted)"], rows,
                      {1: WHOLE, 2: SHARE, 3: DISTANCE})
    for n in range(top + 1, end + 1):
        middle_value(f"D{n}", f"=MEDIAN(IF({YEAR}=A{n},IF({EVERY_YEAR}=1,{DISTANCE_TO_OLDER})))")
    return end


def add_chart(top, end, place):
    """A bar for every major of table 3."""
    def text(size, bold=None):
        return CharacterProperties(sz=size, b=bold, latin=ChartFont(typeface="Arial"))

    chart = BarChart()
    chart.type, chart.style, chart.gapWidth = "bar", 10, 45
    chart.add_data(Reference(results, min_col=3, min_row=top + 1, max_row=end), titles_from_data=False)
    chart.set_categories(Reference(results, min_col=1, min_row=top + 1, max_row=end))
    chart.series[0].graphicalProperties = GraphicalProperties(solidFill="257DE0")
    chart.series[0].invertIfNegative = False

    chart.title = ("How often each new major is more wanted than the older majors of its class "
                   "(50 % = equally wanted)")
    chart.title.overlay = False
    chart.title.tx.rich.p[0].pPr = ParagraphProperties(defRPr=text(1200, True))
    chart.legend = None
    chart.roundedCorners = False

    chart.y_axis.scaling.min, chart.y_axis.scaling.max, chart.y_axis.majorUnit = 0, 1, 0.25
    chart.y_axis.number_format = SHARE
    chart.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill="D9D9D9", w=6350))
    chart.x_axis.scaling.orientation = "maxMin"                 # the most wanted major at the top
    for axis in (chart.x_axis, chart.y_axis):
        axis.delete = False                                     # otherwise Excel hides the axis
        axis.txPr = RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=text(900, False)),
                                          endParaRPr=CharacterProperties(sz=900))])

    chart.dataLabels = DataLabelList()
    chart.dataLabels.showVal, chart.dataLabels.numFmt = True, SHARE
    for part in ("showSerName", "showCatName", "showLegendKey", "showPercent"):
        setattr(chart.dataLabels, part, False)
    chart.width, chart.height = 25, 16
    results.add_chart(chart, place)


def fill_results():
    results["A1"] = "New majors against older majors in Shandong, 2020 to 2026"
    results["A1"].font = arial(size=16, bold=True, color=NAVY)
    results["A2"] = "Black numbers are live formulas on the other sheets. Blue numbers were calculated by a script."
    results["A2"].font = arial(italic=True, color=GREY)
    results.column_dimensions["A"].width = 60
    for column in range(2, 13):
        results.column_dimensions[get_column_letter(column)].width = 12.5

    _, programmes = shandong.load()
    first_table, end = how_often(4)
    end = by_wave(end + 2, programmes)
    majors_top, end = single_majors(end + 2)
    add_chart(majors_top, end, f"M{first_table}")
    end = single_classes(end + 2)
    end = places(end + 2)
    end = years_after_opening(end + 2)
    end = first_year(end + 2)
    end = other_ways(end + 2, programmes)
    end = same_programmes(end + 2)

    for row in range(1, end + 1):
        first = results.cell(row, 1)
        is_header = first.fill.fgColor.rgb == "00" + NAVY
        first.alignment = Alignment(horizontal="left", vertical="center" if is_header else None, wrap_text=is_header)
        if is_header:                                           # as high as its longest title needs
            lines = max(math.ceil(len(str(cell.value)) * 1.25 / results.column_dimensions[cell.column_letter].width)
                        for cell in results[row][1:11] if cell.value)
            results.row_dimensions[row].height = 8 + 13 * lines
    results.freeze_panes = "B4"
    results.sheet_view.showGridLines = False


# ---- Read me -------------------------------------------------------------------------------------------------

def fill_read_me():
    read_me.column_dimensions["A"].width = 30
    read_me.column_dimensions["B"].width = 118
    read_me.sheet_view.showGridLines = False

    def label(row, text, size=10, color="000000"):
        read_me.cell(row, 1, text).font = arial(size=size, bold=True, color=color)
        read_me.cell(row, 1).alignment = Alignment(vertical="top")

    label(1, "Pay, places and demand by university major", 16, NAVY)
    row = 3
    for title, lines in read_me_sheet.SECTIONS.items():
        if title:
            label(row, title, 12, NAVY)
            row += 1
        for name, text in lines:
            label(row, name)
            cell = read_me.cell(row, 2, text)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.font = arial()
            if text.startswith("http"):
                cell.hyperlink = text
                cell.font = arial(color="0563C1", underline="single")
            row += 1
        row += 1


fill_results()
fill_read_me()
WORKBOOK = RESULTS / "majors_pay_and_demand.xlsx"
book.save(WORKBOOK)
formulas = office.fill_in_results(WORKBOOK)
print(WORKBOOK.name, "saved,", formulas, "formulas calculated without an error")
