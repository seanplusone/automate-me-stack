"""Tests for the Your decisions slot in check_brief.py, its docs and its synthetic case.

Run: python3 check/test_check_decisions.py
"""
# done: m1, m2, m3, m4, m5, m6
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUTCOME = os.path.dirname(HERE)
SKILLS = os.path.dirname(OUTCOME)
ROOT = os.path.abspath(os.path.join(SKILLS, "..", "..", ".."))
sys.path.insert(0, HERE)
from check_brief import check  # noqa: E402

FAILS = []
RAN = []
DECISIONS = "Your decisions are complete"

BASE = """# Brief: t

- Workstream: demo
- Kind: build
- Plan first: yes: show the storage choice first.
- Goal: Build a small notes app.
- Decision: unknown: Ship it or demo it?
- Context: A solo project.
- Must-haves:
  - [m1] Notes save. Proof is the test run.
  - [merge] The suite passes.
- Taste: none
- Output: A working app.
- Verify:
  - Each round:
  - m1: `python3 run_tests.py`
  - Before merge:
  - merge: `python3 run_all.py`
- If stuck: Stop after one try.
- Skills: none.
- Parking lot: none.
- Unknowns:
  - unknown: Ship it or demo it?

## Questions

1. Ship it or demo it?
"""

DECISION = ("  - Storage: Options: sqlite (one file, one writer); postgres (many writers, needs a server);"
            " flat files (simplest, no queries). Pick: sqlite. Why: I want it to run on a laptop with no setup.")


def with_decisions(*items, text=BASE, label="- Your decisions:"):
    block = label + ("\n" + "\n".join(items) if items else "") + "\n"
    return text.replace("- Taste:", block + "- Taste:")


def failed(text):
    return {name for name, fails in check(text) if fails}


def expect(name, text, want):
    RAN.append(name)
    got = failed(text)
    if got != want:
        FAILS.append(f"{name}: wanted {sorted(want)}, got {sorted(got)}")


def decision(options="sqlite (one file); postgres (many writers)", pick="sqlite", why="I want it to run on a laptop"):
    parts = [f"  - Storage: Options: {options}."]
    if pick is not None:
        parts.append(f"Pick: {pick}.")
    if why is not None:
        parts.append(f"Why: {why}")
    return " ".join(parts)


# m1: the gate and the three failures.
expect("big build brief with no Your decisions fails", BASE, {DECISIONS})
expect("big design brief with no Your decisions fails", BASE.replace("Kind: build", "Kind: design"), {DECISIONS})
expect("empty Your decisions fails", with_decisions(), {"no empty slot", DECISIONS})
expect("complete decision passes", with_decisions(decision()), set())
expect("three-option decision passes", with_decisions(DECISION), set())
expect("decision with no Why fails", with_decisions(decision(why=None)), {DECISIONS})
expect("one bad decision among good ones fails",
       with_decisions(decision(), decision(why=None).replace("Storage", "Queue")), {DECISIONS})
expect("two complete decisions pass", with_decisions(decision(), decision().replace("Storage", "Queue")), set())

# m2: what counts as a real why.
for label, why in (("empty", ""), ("angle marker", "<your why>"), ("square marker", "[why]"),
                   ("brace marker", "{why}"), ("tbd", "tbd"), ("TODO", "TODO"), ("unknown", "unknown: why?"),
                   ("n/a", "n/a"), ("two words", "no idea"), ("punctuation only", "...")):
    expect(f"why {label} fails", with_decisions(decision(why=why)), {DECISIONS})
expect("why of three real words passes", with_decisions(decision(why="it is simple")), set())
expect("why that mentions tbd inside a sentence passes", with_decisions(decision(why="the rest is tbd later on")), set())

# m3: options, Pick, and the none-needed line.
expect("one option fails", with_decisions(decision(options="sqlite (one file)")), {DECISIONS})
expect("four options fail", with_decisions(decision(options="a (x); b (y); c (z); d (w)", pick="a")), {DECISIONS})
expect("three options pass", with_decisions(decision(options="a (x); b (y); c (z)", pick="c")), set())
expect("no Pick fails", with_decisions(decision(pick=None)), {DECISIONS})
expect("Pick that is not an option fails", with_decisions(decision(pick="mysql")), {DECISIONS})
expect("Pick case does not matter", with_decisions(decision(pick="SQLite")), set())
expect("Pick may repeat the trade-off note", with_decisions(decision(pick="sqlite (one file)")), set())
expect("no Options fails", with_decisions("  - Storage: Pick: sqlite. Why: I want it to run on a laptop"), {DECISIONS})
expect("a line that is not a decision fails", with_decisions("  - we will use sqlite"), {DECISIONS})
expect("none needed with a reason passes", with_decisions("  - none needed: the stack was fixed by the team."), set())
expect("none needed in the slot value passes", with_decisions(label="- Your decisions: none needed: the stack was fixed."), set())
expect("none needed with no reason fails", with_decisions(label="- Your decisions: none needed"), {DECISIONS})
expect("none needed with a bare colon fails", with_decisions(label="- Your decisions: none needed:"), {DECISIONS})
expect("label case does not matter", with_decisions(decision(), label="- your decisions:"), set())
expect("slot repeated fails", with_decisions(decision()).replace(
    "- Taste:", "- Your decisions:\n" + decision() + "\n- Taste:"), {"no slot repeated"})

# m4: no gate outside big build and design work, and a present slot is checked anywhere.
SEARCH = BASE.replace("Kind: build", "Kind: search/decide")
expect("search brief with Plan first yes needs no Your decisions", SEARCH, set())
expect("build brief with Plan first none needed needs no Your decisions",
       BASE.replace("Plan first: yes: show the storage choice first.", "Plan first: none needed"), set())
expect("brief with no Kind needs no Your decisions", BASE.replace("- Kind: build\n", ""), set())
expect("a present slot is checked on a search brief", with_decisions(decision(why=None), text=SEARCH), {DECISIONS})
expect("a complete slot on a search brief passes", with_decisions(decision(), text=SEARCH), set())

# Review round 1: placeholders in disguise, real whys that open with a marker word, and hostile input.
for label, why in (("quoted angle marker", '"<your why>"'), ("angle marker with a note", "<your why here>"),
                   ("marker then a comma", "TBD, ask the user"), ("three angle markers", "<why> <why> <why>"),
                   ("fill-in note", "(user to fill in)"), ("the user will say", "the user will say"),
                   ("nested angle marker", "<add <the reason> here>"), ("quoted tbd", '"tbd"')):
    expect(f"why {label} fails", with_decisions(decision(why=why)), {DECISIONS})
for why in ("None of us want to run a server", "Unknown load, so one file is fine", "Todo lists stay small here",
            "NA region users only, one laptop", "Требует меньше ресурсов", '"it runs on my laptop"',
            "x < y here and y > z there"):
    expect(f"real why passes: {why}", with_decisions(decision(why=why)), set())
expect("the same option twice fails", with_decisions(decision(options="sqlite (a); SQLite (b)")), {DECISIONS})
expect("a note in parentheses may hold a semicolon",
       with_decisions(decision(options="sqlite (fast; cheap); postgres (slow)")), set())
expect("a note in parentheses may hold the word Why",
       with_decisions(decision(options="sqlite (why: cheap); postgres (why: slow)")), set())
expect("none needed with a template reason fails", with_decisions(label="- Your decisions: none needed: <reason>"), {DECISIONS})
expect("none needed with dots fails", with_decisions(label="- Your decisions: none needed: ..."), {DECISIONS})
expect("none needed with two words fails", with_decisions(label="- Your decisions: none needed: stack fixed"), {DECISIONS})
RAN.append("hostile input is checked in linear time")
for hostile in (decision(options="(" * 100000 + "; b", pick="b"), decision(why="x " * 50000 + "<"),
                decision(options="a (" * 30000 + "; b", pick="b")):
    started = time.time()
    check(with_decisions(hostile))
    if time.time() - started > 2:
        FAILS.append("hostile input took more than 2 seconds")
        break

# Review round 2: a fill-in note fails only when it is the whole why.
for why in ("Users fill in forms faster on one page", "Nurses fill in charts at the bedside",
            "the user will mostly read on phones", "we ask the user once at login, so tokens are fine",
            "Data to be added later by the import job is fine", "The user will see fewer prompts"):
    expect(f"real why passes: {why}", with_decisions(decision(why=why)), set())
for why in ("< your why here >", "[ the user will say ]", "ask the user", "To be decided", "the user to pick"):
    expect(f"why {why} fails", with_decisions(decision(why=why)), {DECISIONS})

# Review round 3: only a fixed note is a placeholder, never free text after a verb.
for why in ("The user will add lots of photos", "The user will choose dark mode often", "The user will pick in one tap",
            "User will decide per tenant at signup"):
    expect(f"real why passes: {why}", with_decisions(decision(why=why)), set())
for why in ("To be decided by the user", "will be filled in", "the user will decide", "Fill it in"):
    expect(f"why {why} fails", with_decisions(decision(why=why)), {DECISIONS})

expect("two picks cannot hide the first", with_decisions(decision().replace("Pick:", "Pick: flat files. Pick:")), {DECISIONS})
expect("two whys cannot hide an empty one", with_decisions(decision().replace("Why:", "Why: Why:")), {DECISIONS})
expect("repeated choice name", with_decisions(decision(), decision().replace("Storage:", "storage:")), {DECISIONS})
expect("option labels cannot be empty", with_decisions(decision(options="sqlite (small); (fast)")), {DECISIONS})
expect("wrong order fails", with_decisions("  - Storage: Pick: sqlite. Options: sqlite; text. Why: I run offline."), {DECISIONS})

expect("deferred reason", with_decisions(decision(why="tbd after user review")), {DECISIONS})
expect("deferred exception", with_decisions(label="- Your decisions: none needed: tbd by team"), {DECISIONS})
expect("inline HTML element", with_decisions(decision(why="Keeps <button> accessible")), set())
expect("specific variant", with_decisions(decision(options="Postgres (RDS); Postgres (self-hosted)", pick="Postgres (RDS)")), set())
expect("ambiguous variant", with_decisions(decision(options="Postgres (RDS); Postgres (self-hosted)", pick="Postgres")), {DECISIONS})
expect("invented variant", with_decisions(decision(pick="sqlite (cluster)")), {DECISIONS})
expect("duplicate full label", with_decisions(decision(options="SQLite (local); sqlite (Local)", pick="sqlite (local)")), {DECISIONS})

expect("options inside explanation", with_decisions(decision(why="compared options: SQLite avoids ops")), set())
expect("reason still deferred", with_decisions(decision(why="will decide this later")), {DECISIONS})

# m5: the docs say it.
def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


DOCS = {
    "slots.md": os.path.join(OUTCOME, "references", "slots.md"),
    "SKILL.md": os.path.join(OUTCOME, "SKILL.md"),
    "outcome README": os.path.join(OUTCOME, "README.md"),
    "README": os.path.join(ROOT, "README.md"),
    "GUIDE": os.path.join(ROOT, "GUIDE.md"),
}
for name, path in DOCS.items():
    RAN.append(f"{name} names Your decisions")
    if "Your decisions" not in read(path):
        FAILS.append(f"{name} does not name Your decisions")
for name in ("slots.md", "SKILL.md"):
    text = read(DOCS[name])
    RAN.append(f"{name} says the bot never writes the why")
    if not re.search(r"never (writes|fills in) the why", text, re.I):
        FAILS.append(f"{name} does not say the bot never writes the why")
    RAN.append(f"{name} lists the placeholder rules")
    if not re.search(r"under 3 words", text, re.I):
        FAILS.append(f"{name} does not list the placeholder rules")
    RAN.append(f"{name} says the options differ and the pick names one")
    if not re.search(r"options must differ, and the pick must name one of them", text, re.I):
        FAILS.append(f"{name} does not say the options differ and the pick names one")
    RAN.append(f"{name} says the check cannot tell who typed the why")
    if not re.search(r"cannot tell who typed the why", text, re.I):
        FAILS.append(f"{name} does not say the check cannot tell who typed the why")
    RAN.append(f"{name} says the report names the decision followed")
    if not re.search(r"decision followed", text, re.I):
        FAILS.append(f"{name} does not say the report names the decision followed")
for name, path in DOCS.items():
    RAN.append(f"{name} passes check_writing")
    proc = subprocess.run([sys.executable, os.path.join(SKILLS, "shared", "check_writing.py"), path],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        FAILS.append(f"{name} fails check_writing: {proc.stdout.strip()}")

# m6: the synthetic case.
CASE = os.path.join(OUTCOME, "cases", "your-decisions")
RUN1 = os.path.join(CASE, "runs", "run-1", "briefs", "your-decisions", "brief.md")
NO_WHY = os.path.join(CASE, "examples", "no-why.md")
if os.path.isfile(RUN1):
    expect("case run-1 passes check_brief", read(RUN1), set())
    proc = subprocess.run([sys.executable, os.path.join(HERE, "check_brief.py"), RUN1], capture_output=True, text=True)
    RAN.append("case run-1 passes check_brief with its path")
    if proc.returncode != 0:
        FAILS.append(f"case run-1 fails check_brief with its path: {proc.stdout.strip()}")
    proc = subprocess.run([sys.executable, os.path.join(HERE, "score_case.py"), os.path.join(CASE, "key.md"), RUN1],
                          capture_output=True, text=True)
    RAN.append("case run-1 passes score_case")
    if proc.returncode != 0:
        FAILS.append(f"case run-1 fails score_case: {proc.stdout.strip()}")
else:
    RAN.append("case run-1 exists")
    FAILS.append(f"missing {RUN1}")
if os.path.isfile(NO_WHY):
    expect("case example with no why fails only on Your decisions", read(NO_WHY), {DECISIONS})
else:
    RAN.append("case no-why example exists")
    FAILS.append(f"missing {NO_WHY}")

if __name__ == "__main__":
    for f in FAILS:
        print(f"FAIL {f}")
    print(f"{len(RAN) - len(FAILS)}/{len(RAN)} passed")
    sys.exit(1 if FAILS else 0)
