"""Run: python3 test_check_bounds.py

Runs check_bounds.py on the practice case and on small throwaway projects.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "check_bounds.py")
CASE = os.path.join(HERE, "cases", "tiny-app")
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
FAILS = []


def expect(name, ok, detail=""):
    if not ok:
        FAILS.append(f"{name}: {detail}".rstrip(": "))


def run(project):
    done = subprocess.run([sys.executable, SCRIPT, project], capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def snapshot(folder):
    seen = {}
    for dirpath, _, names in os.walk(folder):
        for name in names:
            path = os.path.join(dirpath, name)
            with open(path, "rb") as handle:
                seen[os.path.relpath(path, folder)] = hashlib.sha256(handle.read()).hexdigest()
    return seen


def project_with(folder, bounds):
    with open(os.path.join(folder, "bounds.json"), "w") as handle:
        json.dump({"bounds": bounds}, handle)


def bound(plant_file="src/a.txt", check="! grep -rq BAD src"):
    return {"id": "b1", "folder": "src", "rule": "No BAD.", "plant": {"file": plant_file, "text": "BAD\n"}, "check": check}


# done: d2
before = snapshot(CASE)
code, out = run(CASE)
expect("practice case exits nonzero", code != 0, str(code))
expect("working check is CAUGHT", "CAUGHT only-api-fetches" in out, out)
expect("flawed check is MISSED", "MISSED store-no-api" in out, out)
expect("practice case files unchanged", snapshot(CASE) == before)

with tempfile.TemporaryDirectory() as tmp:
    project_with(tmp, [bound()])
    code, out = run(tmp)
    expect("exit 0 when every plant is caught", code == 0 and "CAUGHT b1" in out, f"{code} {out}")
    expect("plant stays out of the project", not os.path.exists(os.path.join(tmp, "src")))

with tempfile.TemporaryDirectory() as tmp:
    code, out = run(tmp)
    expect("missing bounds.json exits nonzero", code != 0 and "bounds.json" in out, f"{code} {out}")

with tempfile.TemporaryDirectory() as tmp:
    project_with(tmp, [bound(plant_file="../escape.txt")])
    code, out = run(tmp)
    expect("plant path outside the project is refused", code != 0, f"{code} {out}")
    expect("nothing written outside the project", not os.path.exists(os.path.join(tmp, "..", "escape.txt")))

# done: d1
skill = os.path.join(HERE, "SKILL.md")
expect("SKILL.md exists", os.path.isfile(skill))
if os.path.isfile(skill):
    with open(skill, encoding="utf-8") as handle:
        text = handle.read()
    expect("SKILL.md is at most 60 lines", len(text.splitlines()) <= 60, str(len(text.splitlines())))
    for word in ("framework", "roles", "bounds", "source of truth", "check_bounds.py"):
        expect(f"SKILL.md names {word}", word in text.lower())

# done: d5
for doc in ("README.md", "GUIDE.md"):
    if not os.path.isfile(os.path.join(ROOT, doc)):
        continue  # a copy of the skill folder, as the d3 broken-build run uses
    with open(os.path.join(ROOT, doc), encoding="utf-8") as handle:
        rows = [line for line in handle if line.startswith("|") and "start-project" in line]
    expect(f"{doc} has one start-project row", len(rows) == 1, str(len(rows)))

if FAILS:
    for item in FAILS:
        print("FAIL:", item)
    sys.exit(1)
print("PASS check_bounds")
