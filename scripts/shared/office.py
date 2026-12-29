"""Everything that needs LibreOffice, and a small fix for the dates inside Office files."""
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import openpyxl

USUAL_PLACES = [
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    "/usr/bin/soffice",
]


def find_libreoffice():
    for place in [shutil.which("soffice"), *USUAL_PLACES]:
        if place and Path(place).exists():
            return place
    raise SystemExit("LibreOffice was not found. Please install it, or add soffice to the PATH.")


def convert(source, kind, target_folder):
    """Save a copy of an Office file in another format, for example kind="docx". Returns the new file."""
    with tempfile.TemporaryDirectory() as profile:      # an own profile, so that several copies can run at once
        subprocess.run([find_libreoffice(), "--headless", "--norestore",
                        f"-env:UserInstallation={Path(profile).as_uri()}",
                        "--convert-to", kind, "--outdir", str(target_folder), str(source)],
                       capture_output=True, timeout=300, check=True)
    made = Path(target_folder) / f"{Path(source).stem}.{kind}"
    if not made.exists():
        raise SystemExit(f"LibreOffice could not convert {source}")
    return made


def rewrite(path, change=lambda name, content: content):
    """Rewrite an Office file (it is a ZIP archive) and set every date inside to the same day.

    Without this the file would look different after every run, even if no number in it has changed.
    """
    path = Path(path)
    with zipfile.ZipFile(path) as old:
        parts = [(name, old.read(name)) for name in old.namelist()]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as new:
        for name, content in parts:
            if name == "docProps/core.xml":
                content = re.sub(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", b"2026-12-29T00:00:00Z", content)
            entry = zipfile.ZipInfo(name, date_time=(2026, 12, 29, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            new.writestr(entry, change(name, content))


def without_results(name, content):
    """Take the stored results out of a sheet, so that LibreOffice has to calculate every formula itself."""
    if name.startswith("xl/worksheets/sheet"):
        return re.sub(rb"(</f>)<v>[^<]*</v>", rb"\1", content)
    return content


def calculated_values(path, sheets=None):
    """Let LibreOffice calculate all formulas of a workbook. Returns sheet name -> {cell: value}."""
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / "copy.xlsx"
        shutil.copy(path, copy)
        rewrite(copy, without_results)
        return stored_values(convert(copy, "xlsx", Path(folder) / "done"), sheets)


def stored_values(path, sheets=None):
    """The results that are stored in a workbook, without calculating anything."""
    workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
    found = {name: {cell.coordinate: cell.value for row in workbook[name].iter_rows() for cell in row
                    if cell.value is not None}
             for name in sheets or workbook.sheetnames}
    workbook.close()                    # otherwise Windows does not let us delete the file
    return found


FORMULA_CELL = re.compile(rb'<c r="([A-Z]+[0-9]+)"([^>]*)>(<f.*?</f>)<v ?(?:/>|></v>)</c>', re.S)


def fill_in_results(path):
    """openpyxl writes formulas without their results. Let LibreOffice calculate them and store them in the file.

    Excel calculates them itself. But a preview, or a program that only reads values, would show empty cells.
    Returns the number of formulas. Stops if one of them gives an error.
    """
    results = calculated_values(path)
    sheets = {f"xl/worksheets/sheet{number}.xml": name for number, name in enumerate(results, 1)}
    formulas = 0

    def add_results(part, content):
        if part not in sheets:
            return content
        values = results[sheets[part]]

        def fill(cell):
            nonlocal formulas
            formulas += 1
            place, look, formula = cell.group(1), cell.group(2), cell.group(3)
            value = values.get(place.decode(), "")
            if isinstance(value, str):
                assert not value.startswith("#"), f"{sheets[part]} {place.decode()} gives {value}"
                look += b' t="str"'
            return b'<c r="%s"%s>%s<v>%s</v></c>' % (place, look, formula, escape(str(value)).encode())

        return FORMULA_CELL.sub(fill, content)

    rewrite(path, add_results)
    return formulas
