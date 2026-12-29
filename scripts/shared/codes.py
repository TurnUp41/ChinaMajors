"""From the code printed in a list to today's code.

In 2012 the ministry gave every major a new code. Lists up to 2011 use the old ones.
"""
import collections
import re

import catalogues

CATALOGUE_1998 = catalogues.catalogue_1998()
CATALOGUE_2025 = catalogues.catalogue_since_2012(2025)
CATALOGUE_2026 = catalogues.catalogue_since_2012(2026)
TABLES = catalogues.old_to_new_tables()


def first_six(text):
    return re.match(r"\d{6}", text).group(0)


def without_note(name):
    return re.sub(r"[（(]注.*", "", name)                                    # 注 = note


def read_tables():
    successors = collections.defaultdict(list)
    names, abolished = {}, set()
    for table in TABLES:
        new_code = new_name = ""
        for row in table:
            if len(row) != 4:
                continue
            if re.match(r"\d{6}", row[0]):          # otherwise the row still belongs to the new major above
                new_code, new_name = row[0], row[1]
            if not re.search(r"\d{6}", row[2]):
                continue
            old_code, old_name = first_six(row[2]), row[3]
            if "撤销" in old_name:                   # 撤销 = abolished
                abolished.add(old_code)
                names.setdefault(old_code, re.sub(r"\[.*?\]", "", old_name))
                continue
            only_a_part = "（部分）" in old_name or "(部分)" in old_name        # 部分 = part of it
            names.setdefault(old_code, re.sub(r"[（(]部分[）)]|\[.*?\]", "", old_name))
            successors[old_code].append((first_six(new_code), without_note(new_name),
                                         "part" if only_a_part else "all"))
    return successors, names, abolished


# SUCCESSORS: old code -> [(new code, new name, "part" or "all"), ...]
# OLD_NAMES:  old code -> old name
# ABOLISHED:  old codes that ended in 2012 without a successor
SUCCESSORS, OLD_NAMES, ABOLISHED = read_tables()

# The catalogue of 2012, taken from the same table: code -> name
NAMES_2012 = {first_six(row[0]): without_note(row[1])
              for table in TABLES for row in table
              if len(row) == 4 and re.match(r"\d{6}", row[0])}


def successors(old_code):
    """All new codes an old code can lead to, each only once."""
    return sorted({new_code for new_code, _name, _part in SUCCESSORS.get(old_code, [])})
