"""Step 7: are the original files still online, and are our copies the same size?

Asks the web server of every file in scripts/lookup/sources.txt and notes size and fingerprint (SHA-256) of our copy.
Writes data/sources_checked.csv. The result depends on the day, so run it only if you want a new answer.
"""
import collections
import datetime
import hashlib
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import lookup
from files import DATA, MINISTRY, write_csv

COLUMNS = ["file", "round", "content", "published_by", "date", "address", "notice_page"]


def ask(address, method):
    """The size the server names for this file, or None if it names none."""
    request = urllib.request.Request(address, method=method,
                                     headers={"User-Agent": "Mozilla/5.0", "Accept-Encoding": "identity"})
    with urllib.request.urlopen(request, timeout=14) as answer:
        return answer.headers.get("Content-Length")


def check(source):
    copy = MINISTRY / source["file"]
    size = copy.stat().st_size
    online = ""
    for method in ("HEAD", "GET"):          # HEAD only asks for the size. Some servers refuse it, then try GET.
        try:
            size_there = ask(source["address"], method)
        except Exception as error:
            code = getattr(error, "code", "")
            online = f"no answer ({type(error).__name__}{f' {code}' if code else ''})"
            if code in (403, 412):                      # the page is there, but it only opens for people
                online = f"refuses scripts (HTTP {code}), please open it in a browser"
            continue
        # A web page changes a little with every visit, so its size says nothing
        if source["file"].startswith("pages/") or not size_there:
            online = "online"
        elif int(size_there) == size:
            online = "online, same size"
        else:
            online = f"online, size {size_there}"
        break
    return {**source, "bytes": size, "sha256": hashlib.sha256(copy.read_bytes()).hexdigest(),
            "checked_on": datetime.date.today().isoformat(), "online": online}


sources = [dict(zip(COLUMNS, row, strict=True)) for row in lookup.read("sources.txt")]
with ThreadPoolExecutor(8) as pool:
    checked = list(pool.map(check, sources))
write_csv(DATA / "sources_checked.csv", checked, [*COLUMNS, "bytes", "sha256", "checked_on", "online"])

listed = {source["file"] for source in sources}
there = {path.relative_to(MINISTRY).as_posix() for path in MINISTRY.rglob("*")
         if path.is_file() and "readable" not in path.parts}
print("files without a line in sources.txt:", sorted(there - listed),
      "| lines without a file:", sorted(listed - there))
print(collections.Counter(row["online"] for row in checked))
for row in checked:
    if row["online"] not in ("online", "online, same size"):
        print("  ", row["file"], row["online"])
