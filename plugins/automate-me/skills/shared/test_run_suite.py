"""Run: python3 shared/test_run_suite.py [m1|m2|m3|m4]   (no argument runs all)

Builds throwaway trees in a temp dir and runs run_suite.py on them with --root.
It never runs the runner on the real tree, so it cannot call itself.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
RUNNER = os.path.join(HERE, "run_suite.py")
WORKFLOWS = os.path.join(REPO, ".github", "workflows")
FAILS = []
RUN = []

PASS_TEST = "import os\nopen(os.path.join(os.environ['SUITE_MARKS'], %r), 'w').write(os.getcwd())\nprint('fine')\n"
FAIL_TEST = "print('boom: planted failure')\nraise SystemExit(1)\n"
SKIP_TEST = "print('SKIP guard eval: no database here')\nraise SystemExit(0)\n"
HANG_TEST = "import time\ntime.sleep(60)\n"


def tree(tests, setup="echo setup ok\n", broken_link=False):
    """A tiny repo: setup.sh, the real check_shared.py, and the given tests {relpath: text}."""
    root = tempfile.mkdtemp()
    skills = os.path.join(root, "plugins", "automate-me", "skills")
    os.makedirs(os.path.join(skills, "shared"))
    for name in ("check_shared.py", "check_writing.py"):
        shutil.copy(os.path.join(HERE, name), os.path.join(skills, "shared", name))
    if setup is not None:
        with open(os.path.join(root, "setup.sh"), "w") as f:
            f.write(setup)
    os.makedirs(os.path.join(skills, "demo"))
    with open(os.path.join(skills, "demo", "SKILL.md"), "w") as f:
        f.write("See `../nope.md`.\n" if broken_link else "Plain text.\n")
    for rel, text in tests.items():
        path = os.path.join(skills, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
    marks = os.path.join(root, "marks")
    os.makedirs(marks)
    return root, skills, marks


def run(root, marks, *extra):
    env = {**os.environ, "SUITE_MARKS": marks}
    p = subprocess.run([sys.executable, RUNNER, "--root", root, *extra],
                       capture_output=True, text=True, env=env, timeout=120)
    return p.returncode, p.stdout + p.stderr


def summary(out):
    return out.split("=== summary ===", 1)[1] if "=== summary ===" in out else ""


def check(name, ok, detail=""):
    RUN.append(name)
    if not ok:
        FAILS.append(f"{name}: {detail}"[:600])


# done: m1
def m1():
    if not os.path.isfile(RUNNER):
        FAILS.append(f"m1 run_suite.py is missing: {RUNNER}")
        return
    tests = {"a/test_one.py": PASS_TEST % "one", "b/c/test_two.py": PASS_TEST % "two"}
    root, skills, marks = tree(tests, setup="touch setup-ran\n")
    code, out = run(root, marks)
    check("m1 a clean tree exits 0", code == 0, f"exit {code}\n{out}")
    check("m1 every test file ran", sorted(os.listdir(marks)) == ["one", "two"], str(os.listdir(marks)))
    check("m1 setup.sh ran in the repo root", os.path.isfile(os.path.join(root, "setup-ran")))
    ran_in = open(os.path.join(marks, "two")).read() if os.path.isfile(os.path.join(marks, "two")) else ""
    check("m1 a test runs in its own folder", os.path.realpath(ran_in) == os.path.realpath(os.path.join(skills, "b", "c")), ran_in)
    s = summary(out)
    for step in ("setup.sh", "check_shared.py", "a/test_one.py", "b/c/test_two.py"):
        check(f"m1 summary lists {step}", re.search(rf"^ok {re.escape(step)}\b", s, re.M) is not None, s)
    check("m1 summary ends with SUITE: PASS", s.strip().endswith("SUITE: PASS"), s)

    root, _, marks = tree(tests, setup="echo nope >&2\nexit 3\n")
    code, out = run(root, marks)
    check("m1 a failing setup.sh exits nonzero", code != 0, out)
    check("m1 a failing setup.sh is named", re.search(r"^FAIL setup\.sh", summary(out), re.M) is not None, out)

    root, _, marks = tree(tests, setup=None)
    code, out = run(root, marks)
    check("m1 a missing setup.sh exits nonzero", code != 0, out)

    root, _, marks = tree(tests, broken_link=True)
    code, out = run(root, marks)
    check("m1 a failing check_shared.py exits nonzero", code != 0, out)
    check("m1 a failing check_shared.py is named", re.search(r"^FAIL check_shared\.py", summary(out), re.M) is not None, out)


# done: m2
def m2():
    if not os.path.isfile(RUNNER):
        FAILS.append(f"m2 run_suite.py is missing: {RUNNER}")
        return
    tests = {"a/test_ok.py": PASS_TEST % "ok", "q/test_skip.py": SKIP_TEST}
    root, _, marks = tree(tests)
    code, out = run(root, marks)
    s = summary(out)
    check("m2 a skip alone exits 0", code == 0, f"exit {code}\n{out}")
    check("m2 the skip is named in the summary", re.search(r"^SKIP q/test_skip\.py\b", s, re.M) is not None, s)
    check("m2 the skip reason is kept", "no database here" in s, s)
    check("m2 the skips are counted", re.search(r"\b1 skipped\b", s) is not None, s)
    check("m2 the passing test is not a skip", re.search(r"^SKIP a/test_ok\.py", s, re.M) is None, s)
    check("m2 the skip is not shown as ok", re.search(r"^ok q/test_skip\.py", s, re.M) is None, s)
    mid = {"q/test_mid.py": "print('a SKIP word mid line')\n"}
    root, _, marks = tree(mid)
    _, out = run(root, marks)
    check("m2 SKIP in mid line is not a skip", "0 skipped" in summary(out), summary(out))
    root, _, marks = tree({**tests, "z/test_bad.py": FAIL_TEST})
    code, out = run(root, marks)
    check("m2 a skip plus a failure still exits nonzero", code != 0, out)


# done: m3
def m3():
    names = sorted(n for n in os.listdir(WORKFLOWS) if n.endswith((".yml", ".yaml"))) if os.path.isdir(WORKFLOWS) else []
    check("m3 a workflow file exists in .github/workflows", bool(names), WORKFLOWS)
    for name in names:
        text = open(os.path.join(WORKFLOWS, name)).read()
        if "run_suite.py" not in text:
            continue
        check("m3 it triggers on pull_request", re.search(r"^\s*pull_request\s*:", text, re.M) is not None, text)
        check("m3 it triggers on push to main", re.search(r"^\s*push\s*:", text, re.M) is not None
              and re.search(r"branches\s*:\s*\[?\s*['\"]?main\b", text) is not None, text)
        check("m3 it never uses pull_request_target", "pull_request_target" not in text, text)
        check("m3 its token is read-only", re.search(r"^permissions:\s*\n\s+contents:\s*read\b", text, re.M) is not None, text)
        m = re.search(r"^\s*-?\s*run:\s*(?:python3?\s+)?(\S*run_suite\.py)\b", text, re.M)
        check("m3 a run line calls run_suite.py", m is not None, text)
        if m:
            check("m3 that path exists", os.path.isfile(os.path.join(REPO, m.group(1))), m.group(1))
        return
    check("m3 a workflow runs run_suite.py", False, f"files: {names}")


# done: m4
def m4():
    if not os.path.isfile(RUNNER):
        FAILS.append(f"m4 run_suite.py is missing: {RUNNER}")
        return
    good = {"a/test_ok.py": PASS_TEST % "ok"}
    root, _, marks = tree({**good, "z/test_planted.py": FAIL_TEST})
    code, out = run(root, marks)
    s = summary(out)
    check("m4 a planted failing test exits nonzero", code != 0, out)
    check("m4 the summary names it as FAIL", re.search(r"^FAIL z/test_planted\.py\b", s, re.M) is not None, s)
    check("m4 its output is shown", "boom: planted failure" in out, out)
    check("m4 the other test still ran", os.path.isfile(os.path.join(marks, "ok")), out)
    check("m4 the counts say 1 failed", re.search(r"\b1 failed\b", s) is not None, s)
    check("m4 the summary ends with SUITE: FAIL", s.strip().endswith("SUITE: FAIL"), s)

    root, _, marks = tree({**good, "z/test_syntax.py": "def (:\n"})
    code, out = run(root, marks)
    check("m4 a test that cannot start exits nonzero", code != 0, out)

    root, _, marks = tree({**good, "z/test_hang.py": HANG_TEST})
    code, out = run(root, marks, "--timeout", "2")
    check("m4 a hung test fails by timeout", code != 0 and re.search(r"^FAIL z/test_hang\.py.*timeout", summary(out), re.M) is not None, out)

    root, _, marks = tree(good)
    code, _ = run(root, marks)
    check("m4 the same tree without the plant exits 0", code == 0)


GROUPS = {"m1": m1, "m2": m2, "m3": m3, "m4": m4}
want = sys.argv[1:] or list(GROUPS)
for key in want:
    GROUPS[key]()
print("\n".join(FAILS) or f"{len(RUN)}/{len(RUN)} passed")
sys.exit(1 if FAILS else 0)
