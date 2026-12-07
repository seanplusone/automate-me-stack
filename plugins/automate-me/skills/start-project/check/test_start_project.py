# done: d1, d2, d3, d4, d5
"""Run: python3 check/test_start_project.py [d1 ... d5] [--require-node]

Scaffolds the react-ts cases in cases/ into temp folders, installs them with npm, and runs
typecheck, lint and test. Then it plants each file in cases/planted/ and expects lint to fail.
With no ids it runs d1 to d5. It prints SKIP without a supported node (^22.22.2, ^24.15.0 or 26 and later) and npm, and fails
instead with --require-node.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
CASES = os.path.join(SKILL, "cases")
PLANTED = os.path.join(CASES, "planted")
SCAFFOLD = os.path.join(SKILL, "scaffold.py")
PRESET = os.path.join(SKILL, "presets", "react-ts")
REDUX_DEPS = ("@reduxjs/toolkit", "react-redux", "redux")
IDS = ("d1", "d2", "d3", "d4", "d5")
FAILS = []
TMP = tempfile.mkdtemp(prefix="start-project-")
BUILT = {}


def expect(label, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + label + ("" if ok or not detail else f": {detail}"))
    if not ok:
        FAILS.append(label)


def node_ok():
    if not shutil.which("node") or not shutil.which("npm"):
        return False, "node and npm are not on PATH"
    out = subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip()
    m = re.match(r"v(\d+)\.(\d+)", out)
    ver = tuple(int(x) for x in re.findall(r"\d+", out)[:3]) if m else ()
    if len(ver) < 3 or not (ver >= (26, 0, 0) or (24, 15, 0) <= ver < (25, 0, 0) or (22, 22, 2) <= ver < (23, 0, 0)):
        return False, f"node {out or 'unknown'} is outside ^22.22.2 || ^24.15.0 || >=26"
    return True, ""


def run(cmd, cwd, timeout=600):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def answers(case):
    with open(os.path.join(CASES, case, "answers.json")) as f:
        return json.load(f)


def scaffold(case, dest):
    a = answers(case)
    code, out = run([sys.executable, SCAFFOLD, dest, "--preset", a["preset"], "--name", a["name"],
                     "--shared-state", a["shared_state"]], SKILL)
    return code, out


def built(case):
    """Scaffold and npm install a case once per run. Returns the project dir or None."""
    if case in BUILT:
        return BUILT[case]
    dest = os.path.join(TMP, case)
    code, out = scaffold(case, dest)
    expect(f"{case}: scaffold.py exits 0", code == 0, out[-800:])
    if code != 0:
        BUILT[case] = None
        return None
    code, out = run(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], dest, timeout=900)
    expect(f"{case}: npm install exits 0", code == 0, out[-800:])
    BUILT[case] = dest if code == 0 else None
    return BUILT[case]


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def src_files(root):
    for dirpath, dirnames, filenames in os.walk(os.path.join(root, "src")):
        dirnames[:] = [d for d in dirnames if d != "node_modules"]
        for name in filenames:
            yield os.path.join(dirpath, name)


def deps(root):
    try:
        pkg = json.loads(read(os.path.join(root, "package.json")))
    except ValueError:
        return {}
    return {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}


def scripts_pass(case, root):
    for script in ("typecheck", "lint", "test"):
        code, out = run(["npm", "run", script], root)
        expect(f"{case}: npm run {script} passes", code == 0, out[-1500:])


def lint_file(root, rel):
    """Lint one file. Returns (exit code, error messages, fatal messages)."""
    code, out = run(["npx", "--no-install", "eslint", "--format", "json", rel], root)
    try:
        results = json.loads(out[out.index("["):])
    except ValueError:
        return code, [], [out[-800:]]
    msgs = [m for r in results for m in r.get("messages", [])]
    fatal = [m.get("message", "") for m in msgs if m.get("fatal")]
    errors = [m for m in msgs if m.get("severity") == 2 and not m.get("fatal")]
    return code, errors, fatal


def plant(root, src_name, rel, text_fn=None):
    dest = os.path.join(root, rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    text = read(os.path.join(PLANTED, src_name))
    with open(dest, "w", encoding="utf-8") as f:
        f.write(text_fn(text) if text_fn else text)
    return rel


def unplant(root, rel):
    os.remove(os.path.join(root, rel))


def expect_lint_fails(case, root, src_name, rel, rules, must_say, text_fn=None):
    plant(root, src_name, rel, text_fn)
    try:
        code, errors, fatal = lint_file(root, rel)
    finally:
        unplant(root, rel)
    hit = [e for e in errors if e.get("ruleId") in rules and must_say in e.get("message", "")]
    expect(f"{case}: lint fails on {src_name} at {rel}", code != 0 and bool(hit) and not fatal,
           f"exit {code}, errors {[(e.get('ruleId'), e.get('message')) for e in errors]}, fatal {fatal}")


def expect_lint_passes(case, root, src_name, rel):
    plant(root, src_name, rel)
    try:
        code, errors, fatal = lint_file(root, rel)
    finally:
        unplant(root, rel)
    expect(f"{case}: lint allows {src_name} at {rel}", code == 0 and not errors and not fatal,
           f"exit {code}, errors {[(e.get('ruleId'), e.get('message')) for e in errors]}, fatal {fatal}")


def d1():
    root = built("small-app")
    if not root:
        return
    providers = "".join(read(p) for p in src_files(root) if "QueryClientProvider" in read(p))
    expect("small-app: a src file renders QueryClientProvider with a new QueryClient",
           "<QueryClientProvider" in providers and "new QueryClient" in providers)
    expect("small-app: src/api/queryKeys.ts exists", os.path.isfile(os.path.join(root, "src", "api", "queryKeys.ts")))
    expect("small-app: @tanstack/react-query is a dependency", "@tanstack/react-query" in deps(root))
    found = [d for d in REDUX_DEPS if d in deps(root)]
    expect("small-app: package.json has no Redux deps", not found, f"found {found}")
    expect("small-app: no src/store folder", not os.path.exists(os.path.join(root, "src", "store")))
    expect("small-app: no src file mentions Redux", not [p for p in src_files(root) if re.search(r"redux", read(p), re.I)])
    scripts_pass("small-app", root)


def d2():
    root = built("large-app")
    if not root:
        return
    texts = {p: read(p) for p in src_files(root)}
    expect("large-app: still renders QueryClientProvider", any("<QueryClientProvider" in t for t in texts.values()))
    expect("large-app: src/api/queryKeys.ts exists", os.path.isfile(os.path.join(root, "src", "api", "queryKeys.ts")))
    expect("large-app: src/store/index.ts calls configureStore",
           "configureStore" in read(os.path.join(root, "src", "store", "index.ts")))
    expect("large-app: the redux Provider wraps the app", any(re.search(r"<Provider\s+store=", t) for t in texts.values()))
    slices = [p for p, t in texts.items() if "createEntityAdapter" in t and "createSlice" in t and ".test." not in p]
    expect("large-app: exactly one createEntityAdapter slice", len(slices) == 1, f"got {slices}")
    for p in slices:
        expect(f"large-app: {os.path.relpath(p, root)} imports nothing from src/api",
               not re.search(r"""from\s+["'][^"']*\bapi\b""", texts[p]))
        expect(f"large-app: {os.path.relpath(p, root)} has a test beside it",
               any(os.path.dirname(q) == os.path.dirname(p) and ".test." in q for q in texts))
    expect("large-app: @reduxjs/toolkit and react-redux are deps", all(d in deps(root) for d in REDUX_DEPS[:2]))
    expect("large-app: @tanstack/react-query is a dependency", "@tanstack/react-query" in deps(root))
    scripts_pass("large-app", root)


def d3():
    root = built("small-app")
    if not root:
        return
    for name in ("FetchInComponent.tsx", "WindowFetch.tsx", "AxiosInComponent.tsx"):
        expect_lint_fails("small-app", root, name, f"src/features/items/{name}",
                          {"no-restricted-globals", "no-restricted-syntax", "no-restricted-properties", "no-restricted-imports"},
                          "src/api")
    expect_lint_fails("small-app", root, "FetchInComponent.tsx", "src/app/FetchInComponent.tsx",
                      {"no-restricted-globals", "no-restricted-syntax", "no-restricted-properties"}, "src/api")
    expect_lint_passes("small-app", root, "FetchInComponent.tsx", "src/api/FetchInComponent.tsx")
    expect_lint_passes("small-app", root, "AxiosInComponent.tsx", "src/api/AxiosInComponent.tsx")


def d4():
    root = built("small-app")
    if not root:
        return
    for rel in ("src/features/items/rtkQuery.ts", "src/api/rtkQuery.ts"):
        expect_lint_fails("small-app", root, "rtkQuery.ts", rel, {"no-restricted-imports"}, "RTK Query")
    expect_lint_fails("small-app", root, "rtkQueryCore.ts", "src/app/rtkQueryCore.ts", {"no-restricted-imports"}, "RTK Query")
    large = built("large-app")
    if large:
        expect_lint_fails("large-app", large, "rtkQueryCore.ts", "src/store/rtkQueryCore.ts", {"no-restricted-imports"}, "RTK Query")
        expect_lint_fails("large-app", large, "rtkQuery.ts", "src/features/drafts/rtkQuerySlice.ts",
                          {"no-restricted-imports"}, "RTK Query")
    hits = []
    for dirpath, _, filenames in os.walk(PRESET):
        for name in filenames:
            if re.search(r"""from\s+["']@reduxjs/toolkit/query|createApi\(""", read(os.path.join(dirpath, name))):
                hits.append(os.path.relpath(os.path.join(dirpath, name), PRESET))
    expect("no preset file uses RTK Query", not hits, f"got {hits}")


def d5():
    root = built("large-app")
    if not root:
        return
    expect_lint_fails("large-app", root, "serverSlice.ts", "src/features/drafts/serverSlice.ts",
                      {"no-restricted-imports"}, "src/api")
    expect_lint_fails("large-app", root, "serverSlice.ts", "src/store/serverSlice.ts", {"no-restricted-imports"}, "src/api",
                      lambda t: t.replace("../../api/items", "../api/items"))
    expect_lint_fails("large-app", root, "serverSlice.ts", "src/features/drafts/serverSlice.ts",
                      {"no-restricted-imports"}, "src/api", lambda t: t.replace("../../api/items", "../../api"))


def main(argv):
    require = "--require-node" in argv
    wanted = [a for a in argv if a != "--require-node"] or list(IDS)
    bad = [a for a in wanted if a not in IDS]
    if bad:
        print(f"unknown id {bad}; use {' '.join(IDS)}")
        return 2
    ok, why = node_ok()
    if not ok:
        if require:
            print(f"FAIL --require-node: {why}")
            return 1
        print(f"SKIP {why}")
        return 0
    try:
        for i in wanted:
            globals()[i]()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"FAIL start-project: {len(FAILS)} failed" if FAILS else "PASS start-project")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
