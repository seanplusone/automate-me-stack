import json
import sys
from pathlib import Path

imports = json.loads(Path("imports.json").read_text(encoding="utf-8"))
affected = set(sys.argv[1:])
while True:
    dependents = {path for path, dependencies in imports.items() if affected.intersection(dependencies)}
    if dependents <= affected:
        break
    affected.update(dependents)

for path in sorted(affected & imports.keys()):
    if path.startswith("tests/"):
        print(path)
