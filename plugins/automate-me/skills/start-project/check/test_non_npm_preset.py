# done: d6
"""Run: python3 check/test_non_npm_preset.py

Runs scaffold.py and check_kickoff.py on cases/non-npm/presets/make-app, a synthetic preset with
no package.json. The manifest block in preset.json names the manifest file, its scripts key, its
dependencies key and the folders to skip. No node needed.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
PRESETS = os.path.join(SKILL, "cases", "non-npm", "presets")
SCAFFOLD = os.path.join(SKILL, "scaffold.py")
CHECK = os.path.join(HERE, "check_kickoff.py")
REACT_PRESET = os.path.join(SKILL, "presets", "react-ts", "preset.json")
TMP = tempfile.mkdtemp(prefix="non-npm-")
FAILS = []


def expect(label, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + label + ("" if ok or not detail else f": {detail}"))
    if not ok:
        FAILS.append(label)


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout + p.stderr


def scaffold(dest, shared, presets=PRESETS, preset="make-app"):
    return run([sys.executable, SCAFFOLD, dest, "--preset", preset, "--name", "demo-app",
                "--shared-state", shared, "--presets-dir", presets])


def check(dest, shared, presets=PRESETS, preset="make-app"):
    return run([sys.executable, CHECK, dest, "--preset", preset, "--shared-state", shared,
                "--presets-dir", presets])


def load(path):
    with open(path) as f:
        return json.load(f)


def last(out):
    lines = out.strip().splitlines()
    return lines[-1] if lines else ""


def main():
    try:
        small = os.path.join(TMP, "small")
        code, out = scaffold(small, "no")
        expect("scaffold writes the non-npm preset", code == 0 and last(out).startswith("SCAFFOLD: OK"), out[-500:])
        expect("no package.json is written", not os.path.exists(os.path.join(small, "package.json")))
        tasks = load(os.path.join(small, "tasks.json")) if os.path.isfile(os.path.join(small, "tasks.json")) else {}
        expect("the app name lands in tasks.json", tasks.get("name") == "demo-app", str(tasks))
        expect("no shared-state dependency without a yes", "statelib" not in tasks.get("requires", {}), str(tasks))
        code, out = check(small, "no")
        expect("check_kickoff passes on the non-npm preset", code == 0 and last(out) == "KICKOFF: OK", out[-600:])
        expect("check_kickoff reads scripts from the manifest",
               any(l.startswith("PASS script test") for l in out.splitlines()), out[-600:])

        large = os.path.join(TMP, "large")
        code, out = scaffold(large, "yes")
        expect("scaffold with shared state exits 0", code == 0, out[-500:])
        tasks = load(os.path.join(large, "tasks.json")) if os.path.isfile(os.path.join(large, "tasks.json")) else {}
        expect("shared-state dependency lands under the manifest deps key",
               tasks.get("requires", {}).get("statelib") == "1.0.0", str(tasks))
        expect("no dependencies key is invented", "dependencies" not in tasks, str(tasks))
        code, out = check(large, "yes")
        expect("check_kickoff passes on the large non-npm case", code == 0 and last(out) == "KICKOFF: OK", out[-600:])

        for label, mutate, name in [
            ("a missing manifest", lambda d: os.remove(os.path.join(d, "tasks.json")), "tasks.json"),
            ("a missing script", lambda d: _drop_target(d, "lint"), "lint"),
            ("a missing folder", lambda d: shutil.rmtree(os.path.join(d, "src")), "src"),
        ]:
            copy = os.path.join(TMP, "mut-" + name)
            shutil.copytree(small, copy)
            mutate(copy)
            code, out = check(copy, "no")
            named = [l for l in out.splitlines() if l.startswith("FAIL") and name in l]
            expect(f"check_kickoff fails on {label}", code == 1 and bool(named) and "package.json" not in out, out[-600:])

        skip = os.path.join(TMP, "skip")
        shutil.copytree(small, skip)
        os.remove(os.path.join(skip, "src", "app_spec.py"))
        hidden = os.path.join(skip, "src", ".venv", "pkg")
        os.makedirs(hidden)
        for name in ("x_spec.py", "x.py"):
            open(os.path.join(hidden, name), "w").write("pass\n")
        code, out = check(skip, "no")
        expect("a test found only in a skip_dirs folder does not count",
               code == 1 and "test beside the code" in out, out[-600:])

        nomanifest = os.path.join(TMP, "presets-no-manifest")
        shutil.copytree(PRESETS, nomanifest)
        path = os.path.join(nomanifest, "make-app", "preset.json")
        meta = load(path)
        del meta["manifest"]
        json.dump(meta, open(path, "w"))
        code, out = scaffold(os.path.join(TMP, "nm1"), "no", presets=nomanifest)
        expect("scaffold exits 2 on a preset with no manifest block", code == 2 and "manifest" in out, f"exit {code}: {out[-300:]}")
        code, out = check(small, "no", presets=nomanifest)
        expect("check_kickoff exits 2 on a preset with no manifest block", code == 2 and "manifest" in out, f"exit {code}: {out[-300:]}")

        meta = load(REACT_PRESET)
        expect("react-ts preset.json carries the npm manifest block",
               meta.get("manifest") == {"file": "package.json", "scripts_key": "scripts",
                                        "deps_key": "dependencies", "skip_dirs": ["node_modules"]},
               str(meta.get("manifest")))
        for script in (SCAFFOLD, CHECK):
            text = open(script).read()
            for word in ("package.json", "node_modules"):
                expect(f"{os.path.basename(script)} does not name {word}", word not in text)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"FAIL non-npm preset: {len(FAILS)} failed" if FAILS else "PASS non-npm preset")
    return 1 if FAILS else 0


def _drop_target(d, name):
    path = os.path.join(d, "tasks.json")
    data = load(path)
    data["targets"].pop(name)
    json.dump(data, open(path, "w"))


if __name__ == "__main__":
    sys.exit(main())
