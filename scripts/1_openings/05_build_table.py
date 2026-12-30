"""Step 5: turn the plain rows into the finished table. Every rule stands in this file, no row was changed by hand.

Reads data/china_majors_as_printed.csv, writes data/china_majors_events.csv and logs/build_table.txt.
One row of the result is one decision: one university, one major, one year, and what happened.
"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import lookup
from codes import ABOLISHED, CATALOGUE_2025, OLD_NAMES, SUCCESSORS, successors
from files import DATA, MINISTRY, read_csv, write_csv, write_log

NAMES = lookup.major_names()
CLASSES = lookup.classes()
FIELDS_EN = {zh: en for code, (zh, en) in CLASSES.items() if len(code) == 2}
UNESCO = lookup.unesco_fields()
THEMES = lookup.themes()
AUTHORITIES = {printed: (zh, en, kind) for printed, zh, en, kind in lookup.read("authorities.txt")}
SOURCES = {row[0] for row in lookup.read("sources.txt")}

CODE_BY_NAME = {major["name"]: code for code, major in CATALOGUE_2025.items()}
OLD_CODE_BY_NAME = {name: code for code, name in OLD_NAMES.items()}

COLUMNS = [
    "id", "round", "event", "university", "major_zh", "major_en", "meaning", "note", "event_detail",
    "students_from", "second_degree", "authority_zh", "authority_en", "class_zh", "class_en", "field_zh",
    "field_en", *("theme_" + theme for theme in lookup.THEME_NAMES), "code_today", "major_today_zh",
    "major_today_en", "code_match", "code_options", "eu_field_code", "eu_field", "degree_zh", "degree_en",
    "years", "joint_programme", "independent_college", "brand_new_major", "controlled", "code_printed",
    "remark_zh", "list", "list_no", "repeat_of", "source_file", "source_row",
    # The last eight are technical. They are only in the CSV, not in the workbook.
    "route", "literal_en", "class_code", "field_code", "sign", "major_printed", "university_printed",
    "authority_source",
]
LOG = []


# ---- Repairs of single rows ----------------------------------------------------------------------------------

# Three codes on the 2019 web page have misread letters. The names show which major is meant.
MISREAD_CODES = {"0807ITT": "080717T", "0807m": "080717T", "08071IT": "080711T"}
# The same language in another spelling
SAME_LANGUAGE = {"緬甸语": "缅甸语", "僧加罗语": "僧伽罗语", "希伯莱语": "希伯来语"}
MISPRINTED_UNIVERSITIES = {"茂名学": "茂名学院", "蛛埠学院": "蚌埠学院"}
# Two universities that were printed without anything between them
GLUED_UNIVERSITIES = {"郑州工程学院河南大学": ["郑州工程学院", "河南大学"]}

# ---- What only the text of a notice says ---------------------------------------------------------------------

# "These majors already have students"
ALREADY_RUNNING = {"pages/2005_army_colleges.html", "readable/2006mid_a__list.docx"}
# "These universities may start (or go on with) ..."
NEW_OR_RUNNING = {"readable/2005mid__list.docx", "readable/2006mid_c__list.docx"}
# Only three notices about second degrees name the first year with students
SECOND_DEGREES_START = {2002: "2003", 2003: "2004", 2004: "2005"}

YEARS = {"二年": "2", "两年": "2", "三年": "3", "四年": "4", "五年": "5", "七年": "7", "八年": "8",
         "四年或五年": "4 or 5", "五年或六年": "5 or 6"}


def same_brackets(text):
    """Chinese and Western brackets are mixed in the lists. Use the Chinese ones everywhere."""
    return text.replace("(", "（").replace(")", "）").replace("〈", "（").replace("〉", "）")


def clean_major(printed):
    """'应用化学(由原化学专业调整)' becomes '应用化学' plus the remark '由原化学专业调整' (was: chemistry).

    Brackets that belong to the name stay where they are.
    """
    name, remarks = same_brackets(printed), []
    while True:
        # year, changed, closed, in preparation, merged, starting level
        found = re.match(r"^(.+?)（([^（）]*(?:年|调整|撤销|筹建|并入|起点)[^（）]*)）(.*)$", name)
        if not found:
            break
        name = found.group(1) + found.group(3)
        remarks.append(found.group(2))
    return SAME_LANGUAGE.get(name, name), remarks


def clean_university(printed):
    """Returns the name, whether it is marked as an independent college, and a note such as 'in preparation'."""
    name = same_brackets(re.sub(r"\s", "", printed))
    independent = bool(re.search("[※＊*]", name))
    name = re.sub("[※＊*]", "", name)
    # 筹建 = being founded, 暂名 = name for now, 原 = formerly
    found = re.match(r"^(.*?)((?:（(?:筹|筹建|暂名|原[^（）]*)）)+)$", name)
    note = ""
    if found:
        name, note = found.group(1), found.group(2)
    return MISPRINTED_UNIVERSITIES.get(name, name), independent, note


def what_was_changed(remark):
    """Which change does the remark describe? Empty if it describes none."""
    def has(pattern):
        return re.search(pattern, remark)

    if has("由.*(调整|整合)$|由.*专业(合并)?调整|整合") and not has("修业年限由|学位授予门类由|标识"):
        return "converted from another major"
    if has("更正"):
        return "correction of an earlier entry"
    if has("修业年限.*调整|调整修业年限|调整年限"):
        return "years of study and degree field" if has("学位授予.*调整|学位") else "years of study"
    if has("学位授予门类增加"):
        return "second degree field added"
    if has("学位授予.*调整|调整学位"):
        return "degree field"
    if has("师范(专业)?标识"):
        return "teacher-training status"
    if has("^已设"):
        return "admission rule only, the major already existed"
    if has("并入"):
        return "moved to or from another university"
    return ""


def what_happened(row, remark):
    """Gives (event, detail). Many lists mix new and changed majors, there the remark decides."""
    section, file = row["section"], row["source_file"]
    if section == "closed":
        if "撤销合作办学" in remark:
            return "closed", "joint programme with a foreign partner closed"
        if "尚有" in remark:                                 # "there still is ..."
            return "closed", "only one version closed, the major goes on in another version"
        return "closed", ""

    change = what_was_changed(remark)
    if section == "to be inspected":
        return "to be inspected", "decision open, students only after an inspection"
    if section == "refused":
        return "refused", f"asked for a change: {change}" if change else ""
    if remark == "撤销":                                     # "closed", in a list of new majors
        return "closed", ""
    if section == "changed":
        return "changed", change or "degree field or years of study"
    if change:
        return "changed", change
    if file in ALREADY_RUNNING:
        return "registered late", "the major already had students"
    if row["round"] == "1999" and "筹建" in remark and "专业" not in remark:
        return "new", "in preparation"
    if "恢复" in remark:
        return "new", "closed earlier, opened again"
    if "需考察" in remark:
        return "new", "admission only after an inspection"
    if re.search("试办|试点", remark):
        return "new", "trial"
    if file in NEW_OR_RUNNING:
        return "new", "new or already running, the notice does not say"
    return "new", ""


def find_code_today(round_, code, name):
    """Gives (code of today, how it was found, possible codes if it stays open)."""
    if not code:
        if name in CODE_BY_NAME:
            return CODE_BY_NAME[name], "by name", []
        return "", "never had a code", []
    if round_ >= 2012:
        if code in CATALOGUE_2025:
            return code, "same", []
        if name in CODE_BY_NAME:
            return CODE_BY_NAME[name], "by name", []
        return "", "not found", []
    if code in SUCCESSORS:
        options = successors(code)
        if len(options) == 1:
            return options[0], "one successor", []
        return "", "split, unclear", options                 # we do not guess which one it became
    if code in ABOLISHED:
        return "", "abolished in 2012", []
    if name in CODE_BY_NAME:
        return CODE_BY_NAME[name], "by name", []
    return "", "not in the old-to-new table", []


def find_years(row, remark):
    """How long the programme takes. The remark counts more than the column, because it says what is new."""
    years = YEARS.get(row["years"], "")
    for part in remark.split("；"):
        years = YEARS.get(part, years)
    changed_to = re.search(r"修业年限(?:由.年)?(?:调整|更正)为?(.年)", remark)
    if changed_to:
        years = YEARS[changed_to.group(1)]
    if not years and row["list"] == "main" and (int(row["round"]) <= 2002 or row["round"] == "2004"):
        years = "4"                                          # these lists only name exceptions
    return years


def first_students(row, event):
    """The autumn in which the first students can start."""
    round_ = int(row["round"])
    if event not in ("new", "changed"):
        return ""
    if row["list"] == "main" or "2010industry" in row["source_file"]:
        return str(round_ + 1)
    if row["list"] == "small notice":
        return str(round_)
    return SECOND_DEGREES_START.get(round_, "")


ORIGINALS = {}


def original_place(source, row_number):
    """'readable/2008__beijing_all.docx#table1' and 145 become '2008/beijing_all.doc' and 'table 1, row 145'."""
    copy, _, table = source.partition("#table")
    if copy not in ORIGINALS:
        file = copy
        if copy.startswith("readable/"):
            folder, _, name = copy.removeprefix("readable/").partition("__")
            stem = name.rsplit(".", 1)[0]
            file = next(f"{folder}/{path.name}" for path in (MINISTRY / folder).iterdir() if path.stem == stem)
        assert file in SOURCES, f"{file} is missing in sources.txt"
        ORIGINALS[copy] = file
    return ORIGINALS[copy], f"table {table}, row {row_number}" if table else f"row {row_number}"


def list_number(row, position):
    """The running number of a row, as printed. Small notices often have none, then we count ourselves."""
    printed = row["no"].strip()
    if (row["round"], row["section"], printed) == ("2020", "approved", "1157"):
        printed = "157"                                      # a slip in the ministry's file
    counts = printed.isdigit() and row["list"] == "main"
    return printed, int(printed) if counts else position


ID_PARTS = {"new or changed": "nc", "to be inspected": "inspect"}


def part_of_id(row):
    if row["list"] == "small notice":
        return "notice"
    if row["list"] == "second degree":
        return "second-refused" if row["section"] == "refused" else "second"
    return ID_PARTS.get(row["section"], row["section"])


def build_row(printed, university_printed, position):
    round_ = int(printed["round"])
    major, bracket_remarks = clean_major(printed["major_printed"])
    university, independent, university_note = clean_university(university_printed)
    column_remark = printed["remark"].replace(")(", "；").replace(")（", "；")
    remark_printed = "；".join(part for part in [*bracket_remarks, column_remark] if part)
    remark = same_brackets(remark_printed).rstrip(",，")

    code_printed = MISREAD_CODES.get(printed["code_printed"], printed["code_printed"])
    if code_printed != printed["code_printed"]:
        LOG.append(f"misread code on the news portal, the ministry's scan has {code_printed}: "
                   f"{round_} {university} {major} {printed['code_printed']}")
    found = re.match(r"^(\w*?\d{3,7})([A-Za-z*＊△]*)$", code_printed)
    code, sign = (found.group(1), found.group(2).upper().replace("＊", "*")) if found else (code_printed, "")

    code_used = "" if code == "99J001" else code             # not an official code
    # Sometimes the printed code belongs to another major. Then we trust the name.
    wrong_code = (round_ <= 2011 and code_used in OLD_NAMES and OLD_NAMES[code_used] != major
                  and OLD_CODE_BY_NAME.get(major, code_used) != code_used)
    if wrong_code:
        LOG.append(f"printed code {code_used} belongs to {OLD_NAMES[code_used]}, name used instead: "
                   f"{round_} {university} {major}")
        code_used = OLD_CODE_BY_NAME[major]
    today, how, options = find_code_today(round_, code_used, major)
    if wrong_code:
        how = "by name"

    # An old major that was split has several possible codes. If they all lie in one class, the class is still clear.
    possible = [today] if today else options
    class_codes = {option[:4] for option in possible}
    field_codes = {option[:2] for option in possible}
    class_code = class_codes.pop() if len(class_codes) == 1 else ""
    field_code = field_codes.pop() if len(field_codes) == 1 else ""
    themes = set.intersection(*(THEMES.get(option, set()) for option in possible)) if possible else set()

    event, detail = what_happened(printed, remark)
    years = find_years(printed, remark)
    second_degree = (printed["list"] == "second degree" or "二学位" in remark
                     or (years == "2" and "起点" not in remark))

    authority = AUTHORITIES.get(printed["authority"])
    if printed["authority"] and not authority:
        LOG.append(f"unknown authority {printed['authority']}")

    assert major in NAMES, f"no English name for {major} ({round_})"
    name = NAMES[major]
    major_today = CATALOGUE_2025[today]["name"] if today else ""
    number_printed, number = list_number(printed, position)
    degree = printed["degree"].rstrip("?？")
    source_file, source_row = original_place(printed["source_file"], printed["source_row"])

    if printed["section"] in ("filed", "approved"):
        route = printed["section"]
    else:
        route = "approved" if "2010industry" in printed["source_file"] else "not stated"

    def yes(condition):
        return "yes" if condition else ""

    return {
        "id": f"{round_}-{part_of_id(printed)}-{number:04d}",
        "round": round_,
        "event": event,
        "event_detail": detail,
        "students_from": first_students(printed, event),
        "route": route,
        "university": university,
        "major_zh": major,
        "major_en": name["en"],
        "meaning": name["mark"] or "same",
        "literal_en": name["literal"],
        "note": name["note"],
        "authority_zh": authority[0] if authority else "",
        "authority_en": authority[1] if authority else "",
        "authority_source": "list" if authority else "",
        "class_code": class_code,
        "class_zh": CLASSES[class_code][0] if class_code else "",
        "class_en": CLASSES[class_code][1] if class_code else "",
        "field_code": field_code,
        "field_zh": CLASSES[field_code][0] if field_code else "",
        "field_en": CLASSES[field_code][1] if field_code else "",
        **{"theme_" + theme: 1 if theme in themes else "" for theme in lookup.THEME_NAMES},
        "code_today": today,
        "major_today_zh": major_today,
        "major_today_en": NAMES[major_today]["en"] if today else "",
        "code_match": how,
        "code_options": "; ".join(f"{option} {CATALOGUE_2025[option]['name']}" for option in options),
        "eu_field_code": name["unesco"],
        "eu_field": UNESCO[name["unesco"]],
        "degree_zh": degree,
        "degree_en": " or ".join(FIELDS_EN[part] for part in degree.split("或")) if degree else "",    # 或 = or
        "years": years,
        "second_degree": yes(second_degree),
        "joint_programme": yes("H" in sign or remark in ("H", "HA") or "合作办学" in remark),
        "independent_college": yes(independent),
        "brand_new_major": yes("新专业" in remark or "c_approved_new" in printed["source_file"]),
        "controlled": yes(re.search(r"[K*△]", sign)),
        "code_printed": code_printed,
        "sign": sign,
        "major_printed": printed["major_printed"],
        "university_printed": university_printed,
        "remark_zh": remark_printed + (" " + university_note if university_note else ""),
        "list": printed["list"],
        "list_no": number_printed,
        "repeat_of": "",
        "source_file": source_file,
        "source_row": source_row,
    }


def make_ids_unique(rows):
    """Small notices of one year come from several files, so a number can occur twice. Add a letter then."""
    number = collections.Counter(row["id"] for row in rows)
    used = collections.Counter()
    for row in rows:
        id_ = row["id"]
        if number[id_] > 1:
            row["id"] += "abcdefgh"[used[id_]]
            used[id_] += 1
    assert len({row["id"] for row in rows}) == len(rows)


def fill_in_authorities(rows):
    """The lists of 2001, 2002 and 2004 name no province. Take it from other years, but only where it is clear."""
    def authority(row):
        return row["authority_zh"], row["authority_en"]

    def fill(row, found, source):
        (row["authority_zh"], row["authority_en"]), = found
        row["authority_source"] = source

    # First choice: the lists of 2003 to 2012, because they are closest in time
    nearby = collections.defaultdict(set)
    for row in rows:
        if row["authority_zh"] and 2003 <= row["round"] <= 2012:
            nearby[row["university"]].add(authority(row))
    for row in rows:
        if not row["authority_zh"] and len(nearby[row["university"]]) == 1:
            fill(row, nearby[row["university"]], "filled from the lists of 2003 to 2012")

    # Second choice: any other list, if it always names the same province (ministries changed too often)
    provinces = {zh for zh, _en, kind in AUTHORITIES.values() if kind == "P"}
    any_year = collections.defaultdict(set)
    for row in rows:
        if row["authority_source"] == "list":
            any_year[row["university"]].add(authority(row))
    for row in rows:
        found = any_year[row["university"]]
        if not row["authority_zh"] and len(found) == 1 and next(iter(found))[0] in provinces:
            fill(row, found, "filled from other lists")


def mark_repeats(rows):
    """A few openings stand in two lists, once in a notice and once in the main list. Point to the first one."""
    same = collections.defaultdict(list)
    for row in rows:
        if row["event"] in ("new", "registered late"):
            same[row["university"], row["major_zh"], row["second_degree"]].append(row)
    for group in same.values():
        for row in group:
            if row["list"] == "main":
                continue
            for other in group:
                if other is row or abs(other["round"] - row["round"]) > 1 or other["repeat_of"]:
                    continue
                if other["list"] == "main" or (other["round"], other["id"]) < (row["round"], row["id"]):
                    row["repeat_of"] = other["id"]
                    break


def main():
    printed_rows = read_csv(DATA / "china_majors_as_printed.csv")
    rows = []
    position, left_out = collections.Counter(), collections.Counter()
    for printed in printed_rows:
        part = (printed["round"], printed["list"], printed["section"])
        position[part] += 1
        # three years (三年) or college level (专科): no bachelor at the end
        if printed["years"] == "三年" or "专科专业" in printed["remark"]:
            left_out[part] += 1
            continue
        universities = GLUED_UNIVERSITIES.get(printed["university"], [printed["university"]])
        if len(universities) > 1:
            LOG.append("two universities printed without a separator, now two rows: "
                       f"{printed['round']} {printed['major_printed']}")
        for university in universities:
            rows.append(build_row(printed, university, position[part]))

    make_ids_unique(rows)
    fill_in_authorities(rows)
    mark_repeats(rows)
    write_csv(DATA / "china_majors_events.csv", rows, COLUMNS)

    LOG.insert(0, f"rows read {len(printed_rows)}, three-year college programmes left out "
                  f"{sum(left_out.values())} {dict(left_out)}, rows in the table {len(rows)}")
    write_log("build_table.txt", LOG)
    print(LOG[0])


main()
