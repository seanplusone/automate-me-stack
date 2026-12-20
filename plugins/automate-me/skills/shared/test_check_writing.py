"""Run: python3 shared/test_check_writing.py"""
import contextlib
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_writing import check_writing  # noqa: E402

FAILS = []


def fails_for(text):
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(text)
    with contextlib.redirect_stdout(io.StringIO()):
        return check_writing(f.name)


def expect(name, text, rule):
    found = fails_for(text)
    hit = any(rule in f for f in found) if rule else not found
    if not hit:
        FAILS.append(f"{name}: wanted {rule or 'no failure'}, got {found}")


expect("fancy is", "The script serves as the guard.\n", "W20")
expect("not just", "This is not just a rename but a behavior change.\n", "W21")
expect("not only", "It not only moves the file but rewrites it.\n", "W21")
expect("abstract noun", "That is the bedrock of the review.\n", "W22")
expect("abstract noun plural", "Both paradigms fail here.\n", "W22")
expect("new plain word", "Additionally, the path is wrong.\n", "W5")
expect("plain sentence passes", "The path is wrong at line 99.\n", None)
expect("but without not just", "It is not cached, but it is fast.\n", None)
expect("code span is skipped", "Call `ensureLoaded()` before the save.\n", None)
expect("code span ignored for sentence length",
       "Run `python3 check/size.py origin/master pr-123 --exclude '.claude/**' --exclude 'docs/**' --plan plan.tsv` first.\n",
       None)
expect("bad example is skipped", '- Bad: "This serves as the bedrock."\n', None)
expect("long dash still caught", "The pull runs on a schedule — not instantly.\n", "W1")
expect("arrow outside code still caught", "Save -> retry.\n", "W11")


# The old fused sentence from PR #10, resume-shape.md at the parent of ddd9174.
# done: m2
PR10_SENTENCE = (
    "The logs show what ran once. `check_repro.py` proves it again: the test file "
    "must be new (it did not exist at the parent commit), the parent must be an "
    "ancestor of head, and it runs the head version of the test on the parent "
    "tree, where it must fail, and on head, where it must pass. A tweaked old "
    "test, or a test that already passed on the parent, fails that check. It does "
    "not prune other worktrees in the repo.\n"
)

# The four-line list from ddd9174.
# done: m2
PR10_LIST = (
    "The logs show what ran once. `check_repro.py` proves the fix with four checks:\n"
    "- The test file is new.\n"
    "- The parent commit comes before head.\n"
    "- The test fails on the parent.\n"
    "- The test passes on head.\n"
)

expect("PR #10 fused sentence fails W27", PR10_SENTENCE, "W27")
expect("PR #10 four-line list passes W27", PR10_LIST, None)
expect("two conditions with and do not trip W27",
       "Never write a value the user has not confirmed, and never write a secret.\n",
       None)

DESC = (
    "Review a sample report and draft a short summary of what it says. "
    "Use when the user asks to review a report or write a summary."
)
assert 80 <= len(DESC) <= 1024 and "use when" in DESC.lower()


def skill_path(folder, text):
    root = tempfile.mkdtemp()
    folder_path = os.path.join(root, folder)
    os.makedirs(folder_path)
    path = os.path.join(folder_path, "SKILL.md")
    open(path, "w").write(text)
    return path


def skill_fails(folder, text):
    path = skill_path(folder, text)
    with contextlib.redirect_stdout(io.StringIO()):
        return check_writing(path)


def expect_skill(name, folder, text, rule):
    found = skill_fails(folder, text)
    hit = any(rule in f for f in found) if rule else not found
    if not hit:
        FAILS.append(f"{name}: wanted {rule or 'no failure'}, got {found}")


def skill_text(name, desc, body="Run the steps in order.\n"):
    return f"---\nname: {name}\ndescription: {desc}\n---\n{body}"


# done: m3
expect_skill(
    "a 501-line SKILL.md body fails",
    "report-review",
    skill_text("report-review", DESC, "Run the steps in order.\n" * 501),
    "over 500 lines",
)
expect_skill(
    "a 500-line SKILL.md body passes",
    "report-review",
    skill_text("report-review", DESC, "Run the steps in order.\n" * 500),
    None,
)

# done: m4
expect_skill(
    "a name that does not match the folder fails",
    "report-review",
    skill_text("other-name", DESC),
    "name does not match",
)
expect_skill(
    "a short description fails",
    "report-review",
    skill_text("report-review", "Use when reviewing a report."),
    "80 to 1024",
)
expect_skill(
    "a description over 1024 characters fails",
    "report-review",
    skill_text("report-review", ("Use when reviewing a report. " + "More detail follows. ") * 80),
    "80 to 1024",
)
expect_skill(
    "a description with no when-to-use trigger fails",
    "report-review",
    skill_text("report-review", "Review a sample report and draft a short summary of what it says in plain words."),
    "when-to-use",
)
expect_skill(
    "a valid SKILL.md passes the skill gates",
    "report-review",
    skill_text("report-review", DESC),
    None,
)

# done: m1
HERE = os.path.dirname(os.path.abspath(__file__))
PLAYBOOK = os.path.join(HERE, "playbooks", "write-a-skill.md")
if not os.path.isfile(PLAYBOOK):
    FAILS.append("skill creation playbook is missing: shared/playbooks/write-a-skill.md")
else:
    text = open(PLAYBOOK).read()
    low = text.lower()
    if "check_writing.py" not in text or "skill.md" not in low:
        FAILS.append("skill creation playbook does not tell the writer to run check_writing.py on SKILL.md")
    if "stop" not in low:
        FAILS.append("skill creation playbook does not say to stop when the writing check fails")

skills_root = os.path.dirname(HERE)
skill_files = sorted(
    os.path.join(dirpath, name)
    for dirpath, _, names in os.walk(skills_root)
    for name in names
    if name == "SKILL.md" and f"{os.sep}cases{os.sep}" not in dirpath + os.sep
)
if not skill_files:
    FAILS.append("suite found no SKILL.md files under the skills folder")
for path in skill_files:
    with contextlib.redirect_stdout(io.StringIO()):
        found = check_writing(path)
    if found:
        rel = os.path.relpath(path, skills_root)
        FAILS.append(f"suite writing check failed on {rel}: {found}")

if __name__ == "__main__":
    for f in FAILS:
        print(f"FAIL {f}")
    print("failed" if FAILS else "all passed")
    sys.exit(1 if FAILS else 0)
