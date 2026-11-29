"""Run: python3 check/test_check_brief_sets.py"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"
DEMO = FIXTURES / "briefs/demo"
LIST_FAIL = "FAIL Verify has Each round and Before merge lists"
STOP_SUFFIX = 'Split Verify into "Each round:" and "Before merge:" lists, each with at least one id line.'


def expect(path, codes, *, failure=None, detail=None, stop=False):
    proc = subprocess.run(
        [sys.executable, str(HERE / "check_brief.py"), str(path)],
        capture_output=True, text=True, timeout=20,
    )
    lines = proc.stdout.splitlines()
    problems = []
    if proc.returncode not in codes:
        problems.append(f"expected exit {' or '.join(map(str, codes))}, got {proc.returncode}")
        problems.extend(line for line in lines if line.startswith("FAIL ") and not line.startswith("FAIL brief:"))
    if stop and not any(line.startswith("STOP: ") and line.endswith(STOP_SUFFIX) for line in lines):
        problems.append("missing list STOP")
    if failure and failure not in lines:
        problems.append(f"missing {failure!r}")
    if detail and not any(line.startswith("  ") and detail in line for line in lines):
        problems.append(f"missing detail {detail!r}")
    if proc.stderr:
        problems.append(f"unexpected stderr: {proc.stderr.strip()}")
    if problems:
        return f"{path.name}: {', '.join(problems)}"
    return None


def missing_each_round():
    # done: m2
    return [
        expect(DEMO / name, (2,), failure=LIST_FAIL, stop=True)
        for name in ("missing-each-round.md", "empty-each-round.md")
    ]


def missing_before_merge():
    # done: m3
    return [
        expect(DEMO / name, (2,), failure=LIST_FAIL, stop=True)
        for name in ("missing-before-merge.md", "empty-before-merge.md")
    ]


def two_lists():
    # done: m4
    return [
        expect(DEMO / "two-lists.md", (0,)),
        expect(FIXTURES / "proof/briefs/demo/none.md", (0,)),
    ]


def flat_list():
    # done: m2
    return [expect(DEMO / "flat-list.md", (2,), failure=LIST_FAIL, stop=True)]


def one_id_per_list():
    # done: m5
    return [
        expect(DEMO / "id-in-both-lists.md", (1, 2),
               failure="FAIL no id used twice", detail="Verify: id 'm1' appears 2 times"),
        expect(DEMO / "command-after-prose.md", (1, 2),
               failure="FAIL every Verify line has a backticked command",
               detail="Verify: 'm1' has a backticked command, but not first"),
    ]


def main(args):
    # done: m1
    cases = {case.__name__.replace("_", "-"): case for case in (
        missing_each_round, missing_before_merge, two_lists, flat_list, one_id_per_list,
    )}
    if len(args) > 1 or (args and args[0] not in cases):
        print(f"Usage: {Path(__file__).name} [{'|'.join(cases)}]", file=sys.stderr)
        return 2

    result = 0
    for name in args or cases:
        try:
            problems = [problem for problem in cases[name]() if problem]
        except (OSError, subprocess.SubprocessError) as err:
            problems = [str(err)]
        if problems:
            for problem in problems:
                print(f"FAIL {name}: {problem}")
            result = 1
        else:
            print(f"PASS {name}")
    return result


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
