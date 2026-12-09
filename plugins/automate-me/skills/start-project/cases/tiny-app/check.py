"""Practice checks for the tiny-app case. Exit 1 when a rule is broken.

no-fetch works. store-no-api has a planted flaw: it only matches double-quoted imports.
"""
import pathlib
import re
import sys


def js_files(folder):
    return pathlib.Path(folder).rglob("*.js") if pathlib.Path(folder).is_dir() else []


def no_fetch():
    return [p for p in js_files("src") if "src/api" not in p.as_posix() and "fetch(" in p.read_text()]


def store_no_api():
    return [p for p in js_files("src/store") if re.search(r'from "\.\./api', p.read_text())]


bad = {"no-fetch": no_fetch, "store-no-api": store_no_api}[sys.argv[1]]()
for path in bad:
    print(f"broken: {path}")
sys.exit(1 if bad else 0)
