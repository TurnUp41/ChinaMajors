"""Runs all steps in the right order. Start it from the main folder:

    python run_all.py               the tables, the two Excel files, the note and the chart
    python run_all.py --checks      the same, and then all checks
    python run_all.py --online      also asks the web whether the original files are still there

Every step can be started on its own as well: python -X utf8 scripts/2_demand/03_compare.py
"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASKS_THE_WEB = "07_check_sources.py"


def run(script):
    name = script.relative_to(ROOT).as_posix()
    if script.suffix == ".R":
        rscript = shutil.which("Rscript")
        if not rscript:
            print(f"--- {name}: left out, R was not found", flush=True)
            return
        command = [rscript, str(script)]
    else:
        command = [sys.executable, "-X", "utf8", str(script)]       # utf8: otherwise Windows cannot print Chinese
    print(f"--- {name}", flush=True)
    start = time.time()
    if subprocess.run(command, cwd=ROOT).returncode:
        raise SystemExit(f"{name} stopped with an error.")
    print(f"    {time.time() - start:.0f} seconds", flush=True)


# The numbers in the file names give the order, first part 1, then part 2
steps = sorted(ROOT.glob("scripts/?_*/[0-9][0-9]_*.py"))
if "--online" not in sys.argv:
    steps = [step for step in steps if step.name != ASKS_THE_WEB]
if "--checks" in sys.argv:
    steps += sorted(ROOT.glob("scripts/?_*/checks/check_*.*"))

for step in steps:
    run(step)
print("Done.")
