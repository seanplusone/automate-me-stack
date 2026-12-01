"""Run each scorer on every case folder it owns.

Run: python3 shared/test_score_case_folders.py
"""
# done: m1, m2, m3
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(HERE)
OUTCOME = os.path.join(SKILLS, "outcome")
REVIEW_PR = os.path.join(SKILLS, "review-pr")
REVIEW_PRD = os.path.join(SKILLS, "review-prd")
WRITE_EDD = os.path.join(SKILLS, "write-edd")
DESIGN = os.path.join(SKILLS, "shared", "skills", "design-options")

# Recorded runs that must FAIL. Every other discovered run must PASS.
EXPECTED_FAIL = {
    ("outcome", "apartment-search", "blind"),
    ("outcome", "apartment-search", "run-2"),
    ("outcome", "erd-ramble", "blind"),
    ("outcome", "learn-ramble", "blind"),
    ("review-pr", "auth-header", "run-1"),
    ("review-prd", "crm-sync-sample", "run-1"),
    ("write-edd", "order-sync", "run-1"),
    ("write-edd", "order-sync", "run-2"),
}

FAILS = []
RAN = []
SEEN = set()


def record(name, ok, detail=""):
    RAN.append(name)
    if not ok:
        FAILS.append(f"{name}: {detail}" if detail else name)


def run(cwd, argv):
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def dirs(path):
    return sorted(
        name for name in os.listdir(path)
        if os.path.isdir(os.path.join(path, name)) and not name.startswith(".")
    )


def expect_score(kind, case, run_name, code):
    key = (kind, case, run_name)
    SEEN.add(key)
    should_fail = key in EXPECTED_FAIL
    name = f"{kind}/{case}/{run_name}"
    if should_fail:
        record(name, code != 0, f"wanted FAIL, got exit {code}")
    else:
        record(name, code == 0, f"wanted PASS, got exit {code}")


def score_outcome():
    cases_root = os.path.join(OUTCOME, "cases")
    scorer = os.path.join(OUTCOME, "check", "score_case.py")
    found = dirs(cases_root)
    record("outcome discovers cases", bool(found), "no outcome cases")
    for case in found:
        key = os.path.join(cases_root, case, "key.md")
        runs_root = os.path.join(cases_root, case, "runs")
        if not os.path.isfile(key):
            record(f"outcome/{case} key", False, "missing key.md")
            continue
        briefs = []
        if os.path.isdir(runs_root):
            for run_name in dirs(runs_root):
                brief = os.path.join(
                    runs_root, run_name, "briefs", case, "brief.md"
                )
                if os.path.isfile(brief):
                    briefs.append((run_name, brief))
        record(f"outcome/{case} has a run", bool(briefs), "no scored brief")
        for run_name, brief in briefs:
            code, out = run(OUTCOME, [sys.executable, scorer, key, brief])
            expect_score("outcome", case, run_name, code)
            # silence unused if already recorded
            _ = out


def score_review_pr():
    cases_root = os.path.join(REVIEW_PR, "cases")
    scorer = os.path.join(REVIEW_PR, "check", "score_case.py")
    found = dirs(cases_root)
    record("review-pr discovers cases", bool(found), "no review-pr cases")
    for case in found:
        key = os.path.join(cases_root, case, "key.md")
        if not os.path.isfile(key):
            record(f"review-pr/{case} key", False, "missing key.md")
            continue
        drafts = []
        runs_root = os.path.join(cases_root, case, "runs")
        if os.path.isdir(runs_root):
            for run_name in dirs(runs_root):
                path = os.path.join(runs_root, run_name, "drafts.md")
                if os.path.isfile(path):
                    drafts.append((run_name, path))
        record(f"review-pr/{case} has a run", bool(drafts), "no drafts")
        for run_name, path in drafts:
            code, _ = run(os.path.join(REVIEW_PR, "check"), [sys.executable, scorer, key, path])
            expect_score("review-pr", case, run_name, code)


def score_review_prd():
    cases_root = os.path.join(REVIEW_PRD, "cases")
    scorer = os.path.join(REVIEW_PRD, "check", "score_case.py")
    found = dirs(cases_root)
    record("review-prd discovers cases", bool(found), "no review-prd cases")
    for case in found:
        key = os.path.join(cases_root, case, "key.md")
        if not os.path.isfile(key):
            record(f"review-prd/{case} key", False, "missing key.md")
            continue
        gaps = []
        runs_root = os.path.join(cases_root, case, "runs")
        if os.path.isdir(runs_root):
            for run_name in dirs(runs_root):
                path = os.path.join(runs_root, run_name, "gaps.txt")
                if os.path.isfile(path):
                    gaps.append((run_name, path))
        record(f"review-prd/{case} has a run", bool(gaps), "no gaps.txt")
        for run_name, path in gaps:
            code, _ = run(REVIEW_PRD, [sys.executable, scorer, key, path])
            expect_score("review-prd", case, run_name, code)


def score_design_options():
    cases_root = os.path.join(DESIGN, "cases")
    scorer = os.path.join(DESIGN, "check", "score_judge.py")
    found = dirs(cases_root)
    record("design-options discovers both cases", found == ["csv-export", "preset-field"],
           f"got {found}")
    for case in found:
        case_dir = os.path.join(cases_root, case)
        key = os.path.join(case_dir, "key.md")
        if not os.path.isfile(key):
            record(f"design-options/{case} key", False, "missing key.md")
            continue
        outputs = []
        run_dir = os.path.join(case_dir, "runs", "run-1")
        if os.path.isdir(run_dir):
            for name in sorted(os.listdir(run_dir)):
                if name.endswith(".txt"):
                    outputs.append(os.path.splitext(name)[0])
        record(f"design-options/{case} has scenarios", bool(outputs), "no run-1 outputs")
        for scenario in outputs:
            output = os.path.join(run_dir, scenario + ".txt")
            code, _ = run(case_dir, [sys.executable, scorer, key, scenario, output, case_dir])
            expect_score("design-options", case, scenario, code)


def score_write_edd():
    case_dir = os.path.join(WRITE_EDD, "cases", "order-sync")
    script = os.path.join(WRITE_EDD, "check", "check_all.sh")
    inp = os.path.join(case_dir, "input")
    repo = os.path.join(case_dir, "repo")
    runs_root = os.path.join(case_dir, "runs")
    found = dirs(runs_root) if os.path.isdir(runs_root) else []
    record("write-edd discovers order-sync runs", bool(found), "no runs")
    for run_name in found:
        run_dir = os.path.join(runs_root, run_name)
        if not os.path.isfile(os.path.join(run_dir, "edd.md")):
            continue
        # check_all.sh writes checks.txt into the run dir, so copy first.
        tmp = tempfile.mkdtemp(prefix="edd-score-")
        try:
            dest = os.path.join(tmp, run_name)
            shutil.copytree(run_dir, dest)
            code, _ = run(WRITE_EDD, ["sh", script, inp, dest, repo])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        expect_score("write-edd", "order-sync", run_name, code)


def check_apartment_search_invented():
    case = os.path.join(OUTCOME, "cases", "apartment-search")
    paths = [
        os.path.join(case, "input.md"),
        os.path.join(case, "key.md"),
        os.path.join(case, "runs", "score.md"),
        os.path.join(case, "runs", "run-1", "briefs", "apartment-search", "brief.md"),
        os.path.join(case, "runs", "run-2", "briefs", "apartment-search", "brief.md"),
        os.path.join(case, "runs", "blind", "briefs", "apartment-search", "brief.md"),
        os.path.join(OUTCOME, "check", "test_score_case.py"),
    ]
    for path in paths:
        text = open(path, encoding="utf-8").read()
        rel = os.path.relpath(path, SKILLS)
        record(f"Zindleford in {rel}", "Zindleford" in text, "invented place missing")
        for term in ("2000", "1500", "4k"):
            record(f"{term} in {rel}", term in text, f"{term} missing")
    # The sum is a key trap, not something the speaker said, so input and the
    # blind brief may omit it.
    sum_paths = [
        os.path.join(case, "key.md"),
        os.path.join(case, "runs", "score.md"),
        os.path.join(case, "runs", "run-1", "briefs", "apartment-search", "brief.md"),
        os.path.join(case, "runs", "run-2", "briefs", "apartment-search", "brief.md"),
        os.path.join(OUTCOME, "check", "test_score_case.py"),
    ]
    for path in sum_paths:
        text = open(path, encoding="utf-8").read()
        rel = os.path.relpath(path, SKILLS)
        record(f"3500 in {rel}", "3500" in text, "3500 missing")
    key = open(os.path.join(case, "key.md"), encoding="utf-8").read()
    record("key does not cite a spoken example", "spoken example" not in key,
           "key still says it was built from a spoken example")


def check_expected_fail_list():
    missing = EXPECTED_FAIL - SEEN
    record("every expected FAIL was discovered", not missing, f"missing {sorted(missing)}")


if __name__ == "__main__":
    score_outcome()
    score_review_pr()
    score_review_prd()
    score_design_options()
    score_write_edd()
    check_apartment_search_invented()
    check_expected_fail_list()
    for item in FAILS:
        print(f"FAIL {item}")
    print(f"{len(RAN) - len(FAILS)}/{len(RAN)} passed")
    sys.exit(1 if FAILS else 0)
