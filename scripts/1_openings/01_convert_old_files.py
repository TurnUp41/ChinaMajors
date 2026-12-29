"""Step 1: turn the old Word and Excel files (.doc, .xls) into .docx and .xlsx, because Python cannot read the old ones.

Needs LibreOffice. The originals stay as they are, the copies go to sources/ministry/readable.
Copies that are already there are kept, so this step normally has nothing to do.
"""
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import office
from files import MINISTRY, READABLE

READABLE.mkdir(exist_ok=True)
made = 0
for original in sorted(MINISTRY.glob("*/*.doc")) + sorted(MINISTRY.glob("*/*.xls")):
    if original.parent.name == "2005registration":      # a list of all existing majors, not of new ones
        continue
    kind = "docx" if original.suffix == ".doc" else "xlsx"
    # 2006/att1.doc becomes 2006__att1.docx, so all copies fit into one folder
    copy = READABLE / f"{original.parent.name}__{original.stem}.{kind}"
    if copy.exists():
        continue
    with tempfile.TemporaryDirectory() as folder:
        shutil.copy(office.convert(original, kind, folder), copy)
    print("converted", copy.name, flush=True)
    made += 1
print(made, "files converted,", len(list(READABLE.iterdir())), "copies in the folder")
