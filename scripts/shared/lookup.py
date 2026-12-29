"""Reads the small word lists in scripts/lookup.

They are plain text: one entry per line, values separated by |, and # starts a comment.
"""
import collections

from files import LOOKUP

THEME_NAMES = {
    "chips": "chips",
    "ai_data": "AI and data",
    "robots_factories": "robots and smart factories",
    "new_energy": "new energy",
    "new_materials": "new materials",
}

# The marks next to the English names. An empty mark means: close enough to the Western degree.
MARKS = {"": "", "L": "name misleads", "D": "different content", "C": "China only"}


def read(name):
    with open(LOOKUP / name, encoding="utf-8") as file:
        return [line.rstrip("\n").split("|") for line in file
                if line.strip() and not line.startswith("#")]


def classes():
    """Code with two digits (field) or four digits (class) -> (Chinese, English)."""
    return {code: (zh, en) for code, zh, en in read("classes.txt")}


def unesco_fields():
    """UNESCO's fields of study (ISCED-F 2013): code -> name."""
    return dict(read("isced.txt"))


def themes():
    """Today's code -> the themes this major counts for. The reasons stand in themes.txt."""
    found = collections.defaultdict(set)
    for theme, code, state, _why in read("themes.txt"):
        if state == "in":
            found[code].add(theme)
    return found


def totals():
    """Numbers the ministry printed in its own notices.

    round -> [new or changed, new, changed, refused, closed, paused, web address]
    """
    return {int(row[0]): row[1:] for row in read("totals.txt")}


def major_names():
    """Chinese name -> English name, word-for-word name, mark, note and UNESCO field."""
    names = {}
    for path in sorted((LOOKUP / "names").glob("*.txt")):
        default_field = ""
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            if line.startswith("@"):                    # "@0541" sets the UNESCO field for the lines below it
                default_field = line[1:].strip()
                continue
            zh, en, literal, mark, note, field = [part.strip() for part in line.split("|")]
            zh = zh.replace("(", "（").replace(")", "）")
            if zh not in names:                         # the first entry counts
                names[zh] = {"en": en, "literal": literal or en, "mark": MARKS[mark],
                             "note": note, "unesco": field or default_field}
    return names
