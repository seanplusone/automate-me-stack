"""Verify every bound in <project>/bounds.json by planting a violation in a copy.

Usage: python3 check_bounds.py <project dir>
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def safe_target(root, rel):
    if not isinstance(rel, str) or not rel or os.path.isabs(rel):
        die(f"invalid plant.file (must be relative inside project): {rel!r}")
    root_real = os.path.realpath(root)
    target = os.path.realpath(os.path.join(root_real, rel))
    try:
        inside = os.path.commonpath([root_real, target]) == root_real
    except ValueError:
        inside = False
    if not inside or target == root_real:
        die(f"plant.file leaves project: {rel}")
    return target


def run_bound(project, bound):
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, "project")
        shutil.copytree(project, copy)
        target = safe_target(copy, bound["plant"]["file"])
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(bound["plant"]["text"])
        try:
            done = subprocess.run(
                bound["check"], shell=True, cwd=copy, timeout=60,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            return done.returncode != 0
        except subprocess.TimeoutExpired:
            return False


def main():
    if len(sys.argv) != 2:
        die("Usage: python3 check_bounds.py <project dir>")
    project = sys.argv[1]
    bounds_path = os.path.join(project, "bounds.json")
    try:
        with open(bounds_path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as err:
        die(f"cannot read bounds.json: {err}")
    bounds = data.get("bounds") if isinstance(data, dict) else None
    if not isinstance(bounds, list) or not bounds:
        die("bounds.json has no bounds")
    for bound in bounds:
        plant = bound.get("plant") if isinstance(bound, dict) else None
        if not (isinstance(plant, dict) and isinstance(plant.get("text"), str)
                and isinstance(bound.get("id"), str) and isinstance(bound.get("check"), str)):
            die(f"bounds.json: each bound needs id, plant (file, text) and check: {bound!r}")
        safe_target(project, plant["file"])
    missed = 0
    for bound in bounds:
        caught = run_bound(project, bound)
        status = "CAUGHT" if caught else "MISSED"
        print(f"{status} {bound['id']}")
        if not caught:
            missed += 1
    sys.exit(1 if missed else 0)


if __name__ == "__main__":
    main()
