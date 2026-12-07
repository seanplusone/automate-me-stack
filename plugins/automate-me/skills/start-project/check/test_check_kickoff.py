# done: d6
"""Run: python3 check/test_check_kickoff.py

Scaffolds both cases in cases/ with scaffold.py, then expects check_kickoff.py to pass on each.
It removes one required folder or file at a time from a fresh copy and expects a FAIL that names it.
No node needed.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
CASES = os.path.join(SKILL, "cases")
SCAFFOLD = os.path.join(SKILL, "scaffold.py")
CHECK = os.path.join(HERE, "check_kickoff.py")
FOLDERS = ["src/features", "src/api", "src/config", ".github/workflows"]
FAILS = []
TMP = tempfile.mkdtemp(prefix="kickoff-")


def expect(label, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + label + ("" if ok or not detail else f": {detail}"))
    if not ok:
        FAILS.append(label)


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout + p.stderr


def answers(case):
    with open(os.path.join(CASES, case, "answers.json")) as f:
        return json.load(f)


def make(case, dest):
    a = answers(case)
    code, out = run([sys.executable, SCAFFOLD, dest, "--preset", a["preset"], "--name", a["name"],
                     "--shared-state", a["shared_state"]])
    expect(f"{case}: scaffold.py exits 0", code == 0, out[-800:])
    return a


def check(dest, shared):
    return run([sys.executable, CHECK, dest, "--preset", "react-ts", "--shared-state", shared])


def last(out):
    lines = out.strip().splitlines()
    return lines[-1] if lines else ""


def expect_fail_naming(label, dest, shared, name):
    code, out = check(dest, shared)
    named = [l for l in out.splitlines() if l.startswith("FAIL") and name in l]
    expect(label, code == 1 and bool(named) and last(out).startswith("KICKOFF: FAIL"), f"exit {code}: {out[-600:]}")


def main():
    try:
        for case in ("small-app", "large-app"):
            base = os.path.join(TMP, case)
            a = make(case, base)
            if not os.path.isdir(base):
                continue
            code, out = check(base, a["shared_state"])
            expect(f"{case}: check_kickoff passes", code == 0 and last(out) == "KICKOFF: OK", f"exit {code}: {out[-600:]}")
            required = FOLDERS + (["src/store"] if a["shared_state"] == "yes" else [])
            for rel in required:
                copy = os.path.join(TMP, f"{case}-no-{rel.replace('/', '-')}")
                shutil.copytree(base, copy)
                shutil.rmtree(os.path.join(copy, rel))
                expect_fail_naming(f"{case}: check_kickoff fails without {rel}", copy, a["shared_state"], rel)
            for rel in ("src/api/queryKeys.ts", ".github/workflows/ci.yml"):
                copy = os.path.join(TMP, f"{case}-no-{os.path.basename(rel)}")
                shutil.copytree(base, copy)
                os.remove(os.path.join(copy, rel))
                expect_fail_naming(f"{case}: check_kickoff fails without {rel}", copy, a["shared_state"], rel)
            copy = os.path.join(TMP, f"{case}-no-lint")
            shutil.copytree(base, copy)
            pkg_path = os.path.join(copy, "package.json")
            with open(pkg_path) as f:
                pkg = json.load(f)
            pkg.get("scripts", {}).pop("lint", None)
            with open(pkg_path, "w") as f:
                json.dump(pkg, f, indent=2)
            expect_fail_naming(f"{case}: check_kickoff fails without a lint script", copy, a["shared_state"], "lint")
            copy = os.path.join(TMP, f"{case}-no-tests")
            shutil.copytree(base, copy)
            for dirpath, _, filenames in os.walk(os.path.join(copy, "src")):
                for name in filenames:
                    if ".test." in name:
                        os.remove(os.path.join(dirpath, name))
            expect_fail_naming(f"{case}: check_kickoff fails with no test beside the code", copy, a["shared_state"], "test")
        small = os.path.join(TMP, "small-app")
        if os.path.isdir(small):
            expect_fail_naming("small-app: check_kickoff with --shared-state yes needs src/store", small, "yes", "src/store")
        exists = os.path.isfile(CHECK)
        expect("check_kickoff.py exists", exists)
        code, _ = check(os.path.join(TMP, "missing"), "no")
        expect("check_kickoff exits 2 on a missing folder", exists and code == 2)
        code, _ = run([sys.executable, CHECK, small, "--preset", "no-such-preset"])
        expect("check_kickoff exits 2 on an unknown preset", exists and code == 2)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"FAIL check_kickoff: {len(FAILS)} failed" if FAILS else "PASS check_kickoff")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
