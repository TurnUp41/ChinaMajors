"""One reader for every form in which the ministry has published its lists since 1999.

The readers only copy what is printed. They add plain rows to ROWS, and everything odd goes to LOG.
"""
import collections
import re

import fitz                     # PyMuPDF, reads PDF files
import openpyxl
from lxml import html

from catalogues import names_1998
from files import MINISTRY, PAGES, READABLE
from word_tables import SAME_AS_ABOVE, blocks, expand, squeeze

FIELDS = ["round", "list", "section", "no", "authority", "university", "code_printed", "major_printed",
          "degree", "years", "remark", "seats", "source_file", "source_row"]

# What the column titles mean. "both" is one title above two columns: first the authority, then the university.
COLUMNS = {
    "序号": "no",
    "主管部门、学校名称": "both",
    "主管部门、独立学院名称": "both",
    "主管部门": "authority",
    "主管部门名称": "authority",
    "学校名称": "university",
    "专业代码": "code_printed",
    "专业名称": "major_printed",
    "修业年限": "years",
    "学位授予门类": "degree",
    "备注": "remark",
    "每年招生人数": "seats",
}
# Chapter numbers in the lists of 2019 and 2020
SECTIONS = {"一": "filed", "二": "approved", "三": "changed", "四": "closed"}

ROWS, LOG = [], []
SKIPPED = collections.Counter()         # page numbers and footnotes that stand inside a table
NAMES_1998 = names_1998()


def add(**values):
    ROWS.append({field: values.get(field, "") for field in FIELDS})


def read_table(rows, round_, list_, section, source):
    """Read one table. A row is a list of (text, columns covered).

    The order of the columns changes over the years, so the title row decides which column is which.
    """
    authority = ""
    previous = {}
    for number, row in enumerate(rows, 1):
        cells = [text for text, _ in row]
        grid = expand(row)
        filled = [text for text in cells if text]

        if "专业代码" in cells and "专业名称" in cells:             # code and name of the major: the title row
            titles = [COLUMNS.get(text, "") for text in cells]
            title_grid = [COLUMNS.get(text, "") for text in grid]
            if title_grid[:2] == ["both", ""] or (title_grid[0] == "" and title_grid[1] == "university"):
                title_grid[:2] = ["authority", "university"]
            continue
        if not filled:
            continue

        # Only the first cell is filled: a heading, a page number or a footnote
        if len(filled) == 1 and (len(cells) == 1 or not any(cells[1:])):
            text = filled[0]
            if re.match("[一二三四五六]、", text):
                if section == "by heading" or section in SECTIONS.values():
                    section = SECTIONS[text[0]]
            elif re.match(r"^[\-—–•·.\s]*\d+[\-—–•·.\s]*$", text):
                SKIPPED[(round_, "page number")] += 1
            elif re.match("^注[：:]|^专业代码加有", text):          # "note:" and "codes with the letter ..."
                SKIPPED[(round_, "footnote")] += 1
            else:
                authority = text                                    # a province or a ministry
            continue

        # Merged cells shorten a row. If the number of cells does not fit the titles, count columns instead.
        if len(cells) == len(titles) and "both" in titles:
            pairs = zip(titles, cells)
        else:
            pairs = zip(title_grid, grid)
        record = {}
        for title, text in pairs:
            if title:
                record[title] = record.get(title) or text
        if "both" in record:
            record["university"] = record.pop("both")
        for title, text in record.items():
            if text == SAME_AS_ABOVE:
                record[title] = previous.get(title, "")
        record["authority"] = record.get("authority") or authority or previous.get("authority", "")
        record["university"] = record.get("university") or previous.get("university", "")
        previous = record
        add(round=round_, list=list_, section=section, source_file=source, source_row=number, **record)


def read_word(name, round_, list_, sections, folder=READABLE):
    """Read the tables of a Word file. `sections` has one label per table, None means: leave it out."""
    tables = [content for kind, content in blocks(folder / name) if kind == "table"]
    if len(tables) != len(sections):
        LOG.append(f"  look: {name} has {len(tables)} tables, expected {len(sections)}")
    for number, (rows, section) in enumerate(zip(tables, sections), 1):
        if section:
            source = f"{folder.name}/{name}" + (f"#table{number}" if len(tables) > 1 else "")
            read_table(rows, round_, list_, section, source)


# In 1999 and 2000 a line looks like this: university (only once per block), code, signs, major
CODE_LINE = re.compile(r"^\s*(?:([^\s\d].*?)\s*)?(?<!\d)(\d{6})\s*([*WYS]*)\s+(\S.*?)\s*$")


def open_brackets(text):
    return len(re.findall("[(（〈]", text)) > len(re.findall("[)）〉]", text))


def read_aligned_lines(name, round_):
    """1999 and 2000 have no tables, only lines padded with spaces."""
    authority = university = ""
    section = "new or changed"
    expected = ""                       # what the next line of a title should be
    row = None                          # the last row, in case its name goes on in the next line

    for number, (_, line) in enumerate(blocks(READABLE / name), 1):
        line = line.replace("\u3000", "  ").rstrip()
        text = squeeze(line)
        if not re.search("[\u4e00-\u9fff]", text):
            LOG.append(f"  dropped, no Chinese text: {name} line {number}: {text}")
            continue
        place = {"round": round_, "list": "main", "source_file": f"readable/{name}", "source_row": number}
        name_goes_on = row is not None and open_brackets(row["major_printed"])
        found = CODE_LINE.match(line)

        if found and (found.group(1) or not name_goes_on):
            if found.group(1):
                university = squeeze(found.group(1))
            add(section=section, authority=authority, university=university,
                code_printed=found.group(2) + found.group(3), major_printed=squeeze(found.group(4)), **place)
            row = ROWS[-1]
        elif text.startswith("附件"):                                 # "attachment": the title of a new list
            section, expected, row = "new or changed", "title", None
        elif re.match(r"\d{4}年度", text) or text.startswith("的高等学校"):    # second line of that title
            expected = "authority"
        elif "不同意" in text:                                         # "not approved"
            section, row = "refused", None
        elif name_goes_on or (row is not None and re.match("[(（〈]", text)):
            row["major_printed"] += text
        elif expected == "authority":
            authority, university, expected = text, "", ""
        else:                                                         # a major without a code
            both = re.match(r"^\s*(\S+)\s{3,}(\S+)$", line)
            if both:
                university = both.group(1)
            add(section=section, authority=authority, university=university,
                major_printed=both.group(2) if both else text, **place)
            row = ROWS[-1]
            LOG.append(f"  no code: {name} line {number}: {section} | {university} | {row['major_printed']}")


def page_lines(page):
    """The text of a saved web page, line by line, without spaces."""
    source = (PAGES / page).read_text(encoding="utf-8")
    source = re.sub(r"<(script|style).*?</\1>", "", source, flags=re.S | re.I)
    source = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>", "\n", source)
    source = re.sub(r"<[^>]+>", "", source).replace("<", "")
    text = html.fromstring("<div>" + source + "</div>").text_content()
    return [squeeze(line) for line in text.split("\n") if squeeze(line)]


def split_universities(text):
    """Split "A、B(由C、D调整)、E" at the commas, but never inside brackets."""
    parts, depth, current = [], 0, ""
    for sign in text:
        if sign in "(（〈":
            depth += 1
        if sign in ")）〉":
            depth = max(0, depth - 1)
        if sign in "、，," and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += sign
    return [part for part in parts + [current] if part]


# Sometimes the next major follows without a line break, right behind the last university
TWO_IN_ONE_LINE = re.compile(r"([\u4e00-\u9fff、（）()]+)[（(](\d{6}[*WYS△]*)[）)]：")


def cut_before_major(found):
    """The code tells which name must end here, and the old catalogue tells where that name begins."""
    text, code = found.group(1), found.group(2)
    for name in sorted(NAMES_1998.get(code[:6], []), key=len, reverse=True):
        if len(text) > len(name) + 3 and text.endswith(name):
            text = text[:-len(name)] + "\n" + name
            break
    return f"{text}({code})："


def read_by_major(page, round_, list_="main"):
    """The lists of 2000 to 2002 and of 2004 name one major per line, then all universities that got it."""
    section = entry = None
    entries = []
    waiting = list(enumerate(page_lines(page), 1))
    while waiting:
        number, line = waiting.pop(0)
        heading = re.match(r"^([一二三])、(增设|调整|撤销)专业", line)
        if heading:
            section = {"增设": "new", "调整": "changed", "撤销": "closed"}[heading.group(2)]
            entry = None
            continue
        if section is None:                                           # still above the list
            continue
        if re.match(r"^[（(]本资料|^注[：:]|^扫一扫", line):            # the footer of the page
            break

        line = TWO_IN_ONE_LINE.sub(cut_before_major, line)
        if "\n" in line:
            cut = line.index("\n")
            LOG.append(f"  split in two: {page} line {number}: ...{line[max(0, cut - 12):cut + 24]!r}")
        line, *rest = line.split("\n")
        waiting[:0] = [(number, part) for part in rest]

        found = re.match(r"^(.+?)[（(](\d{6})([*WYS△]*)[）)]?[：:]?(.*)$", line)
        if found and not re.search("[、：:]", found.group(1)):
            entry = {"line": number, "section": section, "major": found.group(1),
                     "code": found.group(2) + found.group(3), "universities": found.group(4)}
            entries.append(entry)
        elif entry:                                                   # the universities go on
            entry["universities"] += line
        else:
            LOG.append(f"  look: {page} line {number}: {line[:80]}")

    for entry in entries:
        for printed in split_universities(re.sub("注[：:]以上.*$", "", entry["universities"])):
            university, remark = printed, ""
            bracket = re.match(r"^(.*?)[（(〈](.*)[）)〉]?。?$", printed)
            if bracket:
                inside = re.sub("[）)〉]$", "", bracket.group(2))
                # major, year, change, degree: this bracket is a remark. Any other belongs to the name.
                if re.search("专业|年|调整|学位", inside):
                    university, remark = bracket.group(1), inside
            add(round=round_, list=list_, section=entry["section"], university=university.rstrip("。；;"),
                code_printed=entry["code"], major_printed=entry["major"], remark=remark,
                source_file=f"pages/{page}", source_row=entry["line"])


def read_web_table(page, round_, list_, section):
    """Read the longest table of a saved web page."""
    tables = html.fromstring((PAGES / page).read_text(encoding="utf-8")).xpath("//table")
    table = max(tables, key=lambda found: len(found.xpath(".//tr")))
    rows = []
    reaches_down = {}                   # column -> how many more rows a tall cell still covers
    for tr in table.xpath(".//tr"):
        row, column = [], 0
        cells = list(tr.xpath("./td|./th"))
        while cells or column in reaches_down:
            if column in reaches_down:
                row.append((SAME_AS_ABOVE, 1))
                reaches_down[column] -= 1
                if reaches_down[column] <= 0:
                    del reaches_down[column]
                column += 1
                continue
            cell = cells.pop(0)
            width, height = int(cell.get("colspan") or 1), int(cell.get("rowspan") or 1)
            row.append((squeeze(cell.text_content()), width))
            if height > 1:
                for offset in range(width):
                    reaches_down[column + offset] = height - 1
            column += width
        rows.append(row)
    read_table(rows, round_, list_, section, f"pages/{page}")


def read_excel(name, round_):
    sheet = openpyxl.load_workbook(READABLE / name, read_only=True).worksheets[0]
    rows = [[(squeeze(str(cell)) if cell is not None else "", 1) for cell in row]
            for row in sheet.iter_rows(values_only=True)]
    read_table(rows, round_, "main", "by heading", f"readable/{name}")


def read_pdf(year, section_of):
    """`section_of(row, running number)` says what happened to the major in this row."""
    rows = []
    for page in fitz.open(MINISTRY / str(year) / "list.pdf"):
        for table in page.find_tables().tables:
            rows += [[(squeeze(cell), 1) for cell in row] for row in table.extract()]
    before = len(ROWS)
    read_table(rows, year, "main", "not known yet", f"{year}/list.pdf")
    for number, row in enumerate(ROWS[before:], 1):
        row["section"] = section_of(row, number)
