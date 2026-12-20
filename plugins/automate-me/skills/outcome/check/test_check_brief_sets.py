"""Run: python3 check/test_check_brief_sets.py"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEMO = HERE / "fixtures/briefs/demo"


def run(name):
    return subprocess.run([sys.executable, str(HERE / "check_brief.py"), str(DEMO / name)],
                          capture_output=True, text=True, timeout=20)


def main():
    # done: m1, m2, m3
    fails = []
    passing = run("two-lists.md")
    if passing.returncode != 0:
        fails.append(f"two-lists.md: wanted exit 0, got {passing.returncode}")
    flat = run("flat-list.md")
    if flat.returncode != 2 or "STOP:" not in flat.stdout:
        fails.append(f"flat-list.md: wanted exit 2 with STOP, got {flat.returncode}")
    for fail in fails:
        print(f"FAIL {fail}")
    print("PASS brief sets" if not fails else f"FAIL brief sets: {len(fails)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
