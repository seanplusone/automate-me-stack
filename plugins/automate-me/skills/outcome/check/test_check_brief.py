"""Run: python3 check/test_check_brief.py"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_brief import check, find_workstreams  # noqa: E402

FAILS = []
RAN = []

# done: m5
# done: m1
GOOD = """# Brief: t

- Workstream: demo
- Kind: search/decide
- Plan first: none needed
- Goal: Find 10 listings.
- Decision: unknown: Tour or apply?
- Context: The couple pays 2000.
- Must-haves:
  - [m1] 3 bed. Proof is the listing.
  - [merge] The listings pass the final checks.
- Taste: Modern, flag don't filter. Signal is the kitchen photo.
- Output: 10 rows with link and price.
- Verify:
  - Each round:
  - m1: `python3 check_listings.py`
  - Before merge:
  - merge: `python3 check_all.py`
- If stuck: Stop after one peek.
- Skills: none.
- Parking lot: none.
- Unknowns:
  - unknown: Tour or apply?

## Questions

1. Tour or apply?
"""


def failed(text, path=None):
    return {name for name, fails in check(text, path) if fails}


def expect(name, text, want, path=None):
    RAN.append(name)
    got = failed(text, path)
    if got != want:
        FAILS.append(f"{name}: wanted {sorted(want)}, got {sorted(got)}")


def statuses(text, path=None):
    out = {}
    for name, fails in check(text, path):
        if fails is None:
            out[name] = "SKIP"
        elif fails == []:
            out[name] = "PASS"
        else:
            out[name] = "FAIL"
    return out


def expect_statuses(name, text, want, path=None):
    RAN.append(name)
    got = statuses(text, path)
    got_subset = {k: got.get(k) for k in want}
    if got_subset != want:
        FAILS.append(f"{name}: wanted {want!r}, got {got_subset!r}")


def swap(old, new, text=GOOD):
    assert old in text, old
    return text.replace(old, new)


PRESENT, REPEAT, EMPTY = "every required slot present", "no slot repeated", "no empty slot"
PLAN, TAGS, DEFAULT = "Plan first says yes or none needed", "tagged items in their slots", "no default beside an unknown"
UNK, LIST, QS, TRAP = ("every unknown has a question", "Unknowns list matches the slots",
                       "at most 3 questions, each a question", "no bare trap adjective")
HAS_ID = "every Must-have has an id"
VERIFY_BLOCK = GOOD[GOOD.index("- Verify:"):GOOD.index("\n- If stuck:")]
VERIFY_LISTS = "Verify has Each round and Before merge lists"
HAS_VERIFY = "every Must-have id has a Verify line"
HAS_CMD = "every Verify line has a backticked command"
KNOWN_ID = "every Verify line names a Must-have id"
UNIQUE_ID = "no id used twice"
WS_FILE = "a briefs/WORKSTREAMS file exists"
WS_SPACE = "WORKSTREAMS lines have no leading or trailing whitespace"
WS_LISTED = "Workstream is in the nearest WORKSTREAMS"
WS_FOLDER = "Workstream matches the parent folder"
DESIGN_FACTS = "Kind ui has a Design facts path"
DESIGN_FACTS_EXISTS = "Design facts path exists"

expect("good brief passes", GOOD, set())
expect("Workstream is required", swap("- Workstream: demo\n", ""), {PRESENT})
expect("no path skips workstream path checks", swap("- Workstream: demo", "- Workstream: not-a-real-workstream"), set())
expect("missing slot", swap("- Output: 10 rows with link and price.\n", ""), {PRESENT})
expect("repeated slot", swap("- Skills: none.\n", "- Skills: none.\n- Skills: review-prd.\n"), {REPEAT})
expect("empty slot", swap("- Skills: none.", "- Skills:"), {EMPTY})
expect("Plan first is required", swap("- Plan first: none needed\n", ""), {PRESENT})
expect("Plan first yes with a plan", swap("- Plan first: none needed", "- Plan first: yes: show the sources first."), set())
expect("Plan first unknown fails", swap("- Plan first: none needed", "- Plan first: unknown: Want a plan?"), {PLAN})
expect("Kind is optional", swap("- Kind: search/decide\n", ""), set())
expect("label with a bracketed note", swap("- Taste: Modern", "- Taste (flag, don't filter): Modern"), set())
expect("label with a bracketed note is still one slot", swap("- Skills: none.", "- Skills: none.\n- Skills (later): review-prd."), {REPEAT})
expect("investigate and out of scope in Must-haves",
       swap("  - [m1] 3 bed. Proof is the listing.",
            "  - [m1] 3 bed. Proof is the listing.\n  - investigate: Does the listing say laundry?\n  - out of scope: houses."), set())
expect("out of scope in Taste fails", swap("- Taste: Modern, flag don't filter. Signal is the kitchen photo.", "- Taste:\n  - Modern, flag don't filter. Signal is the kitchen photo.\n  - out of scope: reviews."), {TAGS})
expect("how in Skills", swap("- Skills: none.", "- Skills:\n  - none.\n  - how: in parallel, one agent per source."), set())
expect("how in Output fails", swap("- Output: 10 rows with link and price.", "- Output:\n  - 10 rows with link and price.\n  - how: in parallel."), {TAGS})
expect("default beside an unknown", swap("- Output: 10 rows with link and price.", "- Output: unknown: Which fields? Default offered: link and price."), {DEFAULT})
expect("default word in a slot with no unknown is fine", swap("- Output: 10 rows with link and price.", "- Output: 10 rows; the default sort is price."), set())
expect("label case does not matter", swap("- Parking lot:", "- parking lot:"), set())
expect("bare unknown", swap("- Decision: unknown: Tour or apply?", "- Decision: unknown"), {UNK})
expect("unknown with no question mark", swap("- Decision: unknown: Tour or apply?", "- Decision: unknown: tour or apply"), {UNK})
expect("unknown with a note after the question", swap("- Decision: unknown: Tour or apply?", "- Decision: unknown: Tour or apply? The speaker never said."), set())
expect("unknown in a sentence is prose, not a marker",
       swap("  - [m1] 3 bed. Proof is the listing.", "  - [m1] 3 bed. A rule answers yes, no or unknown."), set())
expect("Unknowns none while a slot is unknown", swap("- Unknowns:\n  - unknown: Tour or apply?", "- Unknowns: none"), {LIST})
expect("Unknowns holds a non-marker", swap("  - unknown: Tour or apply?\n\n", "  - unknown: Tour or apply?\n  - move-in date\n\n"), {LIST})
expect("unknowns but no questions", swap("## Questions\n\n1. Tour or apply?\n", ""), {QS})
expect("four questions", GOOD + "2. A?\n3. B?\n4. C?\n", {QS})
expect("three questions", GOOD + "2. A?\n3. B?\n", set())
expect("question with no mark", GOOD + "2. Tell me the date.\n", {QS})
expect("no unknowns, no questions", swap("- Decision: unknown: Tour or apply?", "- Decision: Which to tour.",
                                         swap("- Unknowns:\n  - unknown: Tour or apply?", "- Unknowns: none",
                                              swap("## Questions\n\n1. Tour or apply?\n", ""))), set())
expect("bare adjective", swap("- Taste: Modern, flag don't filter. Signal is the kitchen photo.", "- Taste: modern"), {TRAP})
expect("two bare adjectives with filler", swap("- Taste: Modern, flag don't filter. Signal is the kitchen photo.", "- Taste: it should be clean and modern"), {TRAP})
expect("adjective in a sub-item", swap("- Taste: Modern, flag don't filter. Signal is the kitchen photo.", "- Taste:\n  - Modern, flag don't filter. Signal is the kitchen photo.\n  - Correct."), {TRAP})
expect("adjective with a signal passes", swap("- Taste: Modern, flag don't filter. Signal is the kitchen photo.", "- Taste: modern kitchen in the photos"), set())

expect("missing id",
       swap("  - [m1] 3 bed. Proof is the listing.", "  - [m1] 3 bed. Proof is the listing.\n  - 2 bath. Proof is the listing."), {HAS_ID})
expect("Must-have id with no Verify line",
       swap("  - [m1] 3 bed. Proof is the listing.", "  - [m1] 3 bed. Proof is the listing.\n  - [m2] 2 bath. Proof is the listing."), {HAS_VERIFY})
expect("prose-only Verify line",
       swap("  - m1: `python3 check_listings.py`", "  - m1: Check the listings by hand."), {HAS_CMD})
expect("empty backticks in Verify line",
       swap("  - m1: `python3 check_listings.py`", "  - m1: `   `"), {HAS_CMD})
expect("unknown id in Verify line",
       swap("  - m1: `python3 check_listings.py`", "  - m1: `python3 check_listings.py`\n  - m2: `python3 check_bath.py`"), {KNOWN_ID})
expect("Verify line with no id at all",
       swap(VERIFY_BLOCK, "- Verify: Every claim names its photo, or says guess."),
       {HAS_VERIFY, HAS_CMD, KNOWN_ID, VERIFY_LISTS})
expect("duplicate id among Must-haves",
       swap("  - [m1] 3 bed. Proof is the listing.", "  - [m1] 3 bed. Proof is the listing.\n  - [m1] 2 bath. Proof is the listing."), {UNIQUE_ID})
expect("duplicate id among Verify lines",
       swap("  - m1: `python3 check_listings.py`", "  - m1: `python3 check_listings.py`\n  - m1: `python3 check_other.py`"), {UNIQUE_ID})
expect("investigate, out of scope, and unknown need no id or Verify line",
       swap("  - [m1] 3 bed. Proof is the listing.",
            "  - [m1] 3 bed. Proof is the listing.\n  - investigate: Does it allow pets?\n  - out of scope: houses.\n  - unknown: Need parking?"), set())
expect("two rules with two Verify lines pass",
       swap("  - [m1] 3 bed. Proof is the listing.", "  - [m1] 3 bed. Proof is the listing.\n  - [m2] 2 bath. Proof is the listing.",
            swap("  - m1: `python3 check_listings.py`", "  - m1: `python3 check_listings.py`\n  - m2: `python3 check_bath.py`")), set())
expect("Verify none with only investigate items passes",
       swap("  - [m1] 3 bed. Proof is the listing.\n  - [merge] The listings pass the final checks.", "  - investigate: Does it allow pets?",
            swap(VERIFY_BLOCK, "- Verify: none")), set())
expect("Verify none with a rule fails",
       swap(VERIFY_BLOCK, "- Verify: none"), {HAS_VERIFY})
expect("note after Verify command passes",
       swap("  - m1: `python3 check_listings.py`", "  - m1: `python3 check_listings.py` exits 0 when all rows match"), set())
expect("Verify command may contain colon-space and command substitution",
       swap("  - m1: `python3 check_listings.py`", "  - m1: `python3 -c \"print('a: b')\" && echo $(date)`"), set())
expect("id with underscore and hyphen passes",
       swap("  - [m1] 3 bed. Proof is the listing.", "  - [bed_3-ok] 3 bed. Proof is the listing.",
            swap("  - m1: `python3 check_listings.py`", "  - bed_3-ok: `python3 check_listings.py`")), set())
expect("hedged rule with Verify passes",
       swap("  - [m1] 3 bed. Proof is the listing.", "  - [m1] 3 bed (hedged, confirm). Proof is the listing."), set())
expect("code span after prose in Verify line fails",
       swap("  - m1: `python3 check_listings.py`", "  - m1: The status is `example`."), {HAS_CMD})
expect("leading spaces before the command pass",
       swap("  - m1: `python3 check_listings.py`", "  - m1:  `python3 check_listings.py`"), set())
expect("empty span at the start of a Verify line fails",
       swap("  - m1: `python3 check_listings.py`", "  - m1: `` then a note"), {HAS_CMD})
expect("whitespace-only span then a note fails",
       swap("  - m1: `python3 check_listings.py`", "  - m1: `   ` then a note"), {HAS_CMD})
expect("command first with a later code span in the note passes",
       swap("  - m1: `python3 check_listings.py`", "  - m1: `python3 check_listings.py` see `listings.csv`"), set())


def expect_details(name, text, check_name, want):
    RAN.append(name)
    got = dict(check(text))[check_name]
    if got != want:
        FAILS.append(f"{name}: wanted {want!r}, got {got!r}")


expect_details("Verify detail when command is not first",
               swap("  - m1: `python3 check_listings.py`", "  - m1: Shown by `python3 check_listings.py`."),
               HAS_CMD,
               [f"Verify: {repr('m1')} has a backticked command, but not first; the command must come first"])
expect_details("Verify detail when no backticked command",
               swap("  - m1: `python3 check_listings.py`", "  - m1: Shown by the listing page."),
               HAS_CMD,
               [f"Verify: {repr('m1')} has no backticked command; the command must come first"])
no_id_later = "Shown by `python3 check_listings.py`."
no_id_none = "Shown by the listing page."
no_id_first = "`python3 check_listings.py` output."
expect_details("Verify detail with no id prefix",
               swap("  - m1: `python3 check_listings.py`",
                    f"  - {no_id_later}\n  - {no_id_none}\n  - {no_id_first}\n  - m1: `python3 check_listings.py`"),
               HAS_CMD,
               [f"Verify: {repr(no_id_later)} has a backticked command, but not first; the command must come first",
                f"Verify: {repr(no_id_none)} has no backticked command; the command must come first"])
expect_details("Verify detail is empty for GOOD", GOOD, HAS_CMD, [])


def expect_fast(name, text, want, limit=1.0):
    RAN.append(name)
    start = time.perf_counter()
    results = check(text)
    elapsed = time.perf_counter() - start
    got = {check_name for check_name, fails in results if fails}
    reasons = []
    if got != want:
        reasons.append(f"wanted {sorted(want)}, got {sorted(got)}")
    if elapsed >= limit:
        reasons.append(f"took {elapsed:.3f}s, limit {limit:.1f}s")
    if reasons:
        FAILS.append(f"{name}: {'; '.join(reasons)}")


expect_fast("unclosed backtick in Verify line does not backtrack",
            swap("  - m1: `python3 check_listings.py`", "  - m1: `" + "a" * 100000), {HAS_CMD})
expect_fast("long whitespace backticks in Verify line do not backtrack",
            swap("  - m1: `python3 check_listings.py`", "  - m1: `" + " " * 100000 + "`"), {HAS_CMD})

FIXTURES = os.path.join(HERE, "fixtures")
CHECK = os.path.join(HERE, "check_brief.py")


def expect_fixture(filename, want_fail, not_fail=(), want_pattern=None, want_skip=(), name=None, isolate=False, want_exit=1):
    name = name or f"fixture {filename}"
    RAN.append(name)
    path = os.path.join(FIXTURES, filename)
    if not os.path.exists(path):
        path = os.path.join(HERE, filename)
    tmp = None
    if isolate:
        top = filename.split("/", 1)[0]
        base = FIXTURES if os.path.exists(os.path.join(FIXTURES, filename)) else HERE
        tmp = tempfile.mkdtemp()
        shutil.copytree(os.path.join(base, top), os.path.join(tmp, top))
        path = os.path.join(tmp, filename)
    try:
        proc = subprocess.run([sys.executable, CHECK, path],
                              capture_output=True, text=True)
    finally:
        if tmp is not None:
            shutil.rmtree(tmp)
    lines = proc.stdout.splitlines()
    if want_fail is None:
        if proc.returncode != 0:
            FAILS.append(f"{name}: wanted exit 0, got {proc.returncode}")
        return
    line = f"FAIL {want_fail}"
    if proc.returncode != want_exit or line not in lines:
        FAILS.append(f"{name}: wanted exit {want_exit} with {line!r}, got exit {proc.returncode}")
        return
    reasons = []
    for bad in not_fail:
        if f"FAIL {bad}" in lines:
            reasons.append(f"did not want FAIL {bad!r}")
    for skip in want_skip:
        if f"SKIP {skip}" not in lines:
            reasons.append(f"wanted SKIP {skip!r}")
        if f"PASS {skip}" in lines:
            reasons.append(f"did not want PASS {skip!r}")
    if want_pattern and not re.search(want_pattern, proc.stdout, re.I):
        reasons.append(f"wanted /{want_pattern}/ in output")
    if reasons:
        FAILS.append(f"{name}: {'; '.join(reasons)}")


expect_fixture("briefs/demo/valid.md", None)
expect_fixture("briefs/demo/missing-id.md", HAS_ID)
expect_fixture("briefs/demo/missing-verify.md", HAS_VERIFY, want_exit=2)
expect_fixture("briefs/demo/prose-only.md", HAS_CMD)
expect_fixture("briefs/demo/unknown-id.md", KNOWN_ID)
expect_fixture("briefs/demo/duplicate-id.md", UNIQUE_ID)
expect_fixture("briefs/demo/no-workstream.md", PRESENT)
# Separate tree with demo-only WORKSTREAMS: unknown-list/briefs/ghost/unknown-workstream.md
expect_fixture("unknown-list/briefs/ghost/unknown-workstream.md", WS_LISTED, not_fail=(WS_FOLDER,), want_exit=2)
expect_fixture("briefs/demo/folder-mismatch.md", WS_FOLDER, not_fail=(WS_LISTED,))
expect_fixture("no-list/briefs/demo/brief.md", WS_FILE, not_fail=(WS_LISTED, WS_FOLDER),
               want_pattern=r"create.*WORKSTREAMS", isolate=True, want_exit=2)
expect_fixture("briefs/demo/no-verify-command.md", HAS_CMD)
expect_fixture("briefs/demo/no-workstream.md", PRESENT,
               want_pattern=r"add `?- Workstream: demo`?",
               name="no-workstream fixture suggests folder workstream")
expect_fixture("briefs/demo/no-workstream.md", PRESENT,
               want_skip=(WS_FILE, WS_LISTED, WS_FOLDER),
               name="no-workstream fixture skips workstream path checks")
expect_fixture("no-list/briefs/demo/brief.md", WS_FILE,
               not_fail=(WS_LISTED, WS_FOLDER),
               want_pattern=r"create.*WORKSTREAMS",
               want_skip=(WS_LISTED, WS_FOLDER),
               name="no-list fixture skips downstream workstream checks",
               isolate=True, want_exit=2)


def expect_find_workstreams_from_subfolder():
    name = "find_workstreams from subfolder finds root list"
    RAN.append(name)
    with tempfile.TemporaryDirectory() as root:
        briefs_dir = os.path.join(root, "briefs")
        app_dir = os.path.join(root, "app")
        os.makedirs(briefs_dir)
        os.makedirs(app_dir)
        ws_file = os.path.join(briefs_dir, "WORKSTREAMS")
        with open(ws_file, "w") as f:
            f.write("demo\n")
        dummy = os.path.join(app_dir, "brief.md")
        with open(dummy, "w") as f:
            f.write("")
        got = find_workstreams(dummy)
        want = os.path.abspath(ws_file)
        if got != want:
            FAILS.append(f"{name}: wanted {want!r}, got {got!r}")


expect_find_workstreams_from_subfolder()


def expect_workstreams_list(name, ws_text, bad_line=None):
    RAN.append(name)
    with tempfile.TemporaryDirectory() as root:
        demo_dir = os.path.join(root, "briefs", "demo")
        os.makedirs(demo_dir)
        with open(os.path.join(root, "briefs", "WORKSTREAMS"), "w") as f:
            f.write(ws_text)
        brief_path = os.path.join(demo_dir, "brief.md")
        with open(brief_path, "w") as f:
            f.write(GOOD)
        proc = subprocess.run([sys.executable, CHECK, brief_path],
                              capture_output=True, text=True)
    if bad_line is None:
        if proc.returncode != 0:
            FAILS.append(f"{name}: wanted exit 0, got {proc.returncode}")
        return
    reasons = []
    if proc.returncode != 1:
        reasons.append(f"wanted exit 1, got {proc.returncode}")
    if not any(q in proc.stdout for q in (repr(bad_line), f'"{bad_line}"', f"`{bad_line}`")):
        reasons.append(f"wanted output to name {bad_line!r}")
    if not re.search(r"remove\b.*(?:spaces?|whitespace)", proc.stdout, re.I):
        reasons.append("wanted output to say to remove the spaces")
    if reasons:
        FAILS.append(f"{name}: {'; '.join(reasons)}")


expect_workstreams_list("WORKSTREAMS blank line with exact name passes", "\ndemo\n\n")
expect_workstreams_list("WORKSTREAMS padded name fails", " demo \n", bad_line=" demo ")
expect_workstreams_list("WORKSTREAMS trailing space fails", "demo \n", bad_line="demo ")
expect_workstreams_list("WORKSTREAMS tab fails", "\tdemo\n", bad_line="\tdemo")


def expect_workstreams_bytes(name, ws_bytes, workstream="demo", want_listed_fail=False, want_ws_detail=None, folder=None):
    RAN.append(name)
    text = GOOD if workstream == "demo" else swap("- Workstream: demo", f"- Workstream: {workstream}")
    root = tempfile.mkdtemp()
    try:
        ws_dir = os.path.join(root, "briefs", folder or workstream)
        os.makedirs(ws_dir)
        with open(os.path.join(root, "briefs", "WORKSTREAMS"), "wb") as f:
            f.write(ws_bytes)
        brief_path = os.path.join(ws_dir, "brief.md")
        with open(brief_path, "w") as f:
            f.write(text)
        res = dict(check(text, brief_path))
    finally:
        shutil.rmtree(root)
    reasons = []
    if want_ws_detail is not None:
        ws_fails = res.get(WS_SPACE) or []
        if not any(want_ws_detail in d for d in ws_fails):
            reasons.append(f"wanted {WS_SPACE!r} to fail with {want_ws_detail!r}, got {res.get(WS_SPACE)!r}")
    else:
        if res.get(WS_SPACE) != []:
            reasons.append(f"wanted {WS_SPACE!r} to pass, got {res.get(WS_SPACE)!r}")
    if want_listed_fail:
        if not res.get(WS_LISTED):
            reasons.append(f"wanted {WS_LISTED!r} to fail, got {res.get(WS_LISTED)!r}")
    elif want_ws_detail is None:
        if res.get(WS_LISTED) != []:
            reasons.append(f"wanted {WS_LISTED!r} to pass, got {res.get(WS_LISTED)!r}")
    if reasons:
        FAILS.append(f"{name}: {'; '.join(reasons)}")


expect_workstreams_bytes(
    "WORKSTREAMS read: BOM before the first name",
    b"\xef\xbb\xbfdemo\nother\n",
)
expect_workstreams_bytes(
    "WORKSTREAMS read: vertical tab at line end",
    b"demo\x0b\n",
    want_ws_detail="has leading or trailing whitespace; remove the spaces",
)
expect_workstreams_bytes(
    "WORKSTREAMS read: vertical tab inside a line",
    b"demo\x0bghost\n",
    workstream="ghost",
    want_listed_fail=True,
)
expect_workstreams_bytes(
    "WORKSTREAMS read: carriage return inside a line",
    b"demo\rghost\n",
    workstream="ghost",
    want_listed_fail=True,
)
expect_workstreams_bytes(
    "WORKSTREAMS CRLF list with a blank line",
    b"other\r\n\r\ndemo\r\n",
)
expect_workstreams_bytes(
    "WORKSTREAMS comment: trailing space on comment line passes",
    b"# owners: team a \ndemo\n",
)
expect_workstreams_bytes(
    "WORKSTREAMS comment: hash-prefixed name does not list demo",
    b"#demo\n",
    want_listed_fail=True,
)
expect_workstreams_bytes(
    "WORKSTREAMS comment: indented hash line fails whitespace check",
    b"  # note\ndemo\n",
    want_ws_detail=f"{'  # note'!r} has leading or trailing whitespace; remove the spaces",
)
expect_workstreams_bytes(
    "WORKSTREAMS comment: inline hash is not a comment",
    b"demo # note\n",
    want_listed_fail=True,
)
expect_workstreams_bytes(
    "WORKSTREAMS comment: hash-prefixed workstream name is not listed",
    b"# demo\ndemo\n",
    workstream="# demo",
    folder="demo",
    want_listed_fail=True,
)


def ui_brief(kind="ui", design_facts=None):
    block = f"- Kind: {kind}\n"
    if design_facts is not None:
        block += f"- Design facts:{design_facts}\n"
    return swap("- Kind: search/decide\n", block)


expect("Kind ui without Design facts fails", ui_brief(), {DESIGN_FACTS})
expect("padded uppercase Kind UI without Design facts fails", ui_brief(kind="  UI "), {DESIGN_FACTS})
expect("Kind ui with blank Design facts fails", ui_brief(design_facts=""), {EMPTY, DESIGN_FACTS})
expect("Kind ui with spaces-only Design facts fails", ui_brief(design_facts="   "), {EMPTY, DESIGN_FACTS})
expect_statuses(
    "Kind ui with nonexistent Design facts skips existence without path",
    ui_brief(design_facts=" no/such/file.md"),
    {DESIGN_FACTS: "PASS", DESIGN_FACTS_EXISTS: "SKIP"},
)
expect_statuses(
    "padded uppercase Kind UI with Design facts skips existence without path",
    ui_brief(kind="  UI ", design_facts=" no/such/file.md"),
    {DESIGN_FACTS: "PASS", DESIGN_FACTS_EXISTS: "SKIP"},
)
expect_statuses(
    "Kind ui without Design facts skips existence without path",
    ui_brief(),
    {DESIGN_FACTS: "FAIL", DESIGN_FACTS_EXISTS: "SKIP"},
)
expect_statuses(
    "padded uppercase Kind UI without Design facts skips existence without path",
    ui_brief(kind="  UI "),
    {DESIGN_FACTS: "FAIL", DESIGN_FACTS_EXISTS: "SKIP"},
)
expect_statuses(
    "Kind ui with blank Design facts skips existence without path",
    ui_brief(design_facts=""),
    {DESIGN_FACTS: "FAIL", DESIGN_FACTS_EXISTS: "SKIP"},
)
expect_statuses(
    "Kind ui with spaces-only Design facts skips existence without path",
    ui_brief(design_facts="   "),
    {DESIGN_FACTS: "FAIL", DESIGN_FACTS_EXISTS: "SKIP"},
)


def expect_design_facts_paths():
    orig_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as root:
        demo_dir = os.path.join(root, "briefs", "demo")
        os.makedirs(demo_dir)
        with open(os.path.join(root, "briefs", "WORKSTREAMS"), "w") as f:
            f.write("demo\n")
        brief_path = os.path.join(demo_dir, "brief.md")
        with open(brief_path, "w") as f:
            f.write(ui_brief(design_facts=" df.md"))
        next_to_brief = os.path.join(demo_dir, "df.md")
        with open(next_to_brief, "w") as f:
            f.write("")

        expect("Design facts file next to brief passes", ui_brief(design_facts=" df.md"), set(), path=brief_path)
        expect_statuses(
            "Design facts file next to brief passes presence and existence",
            ui_brief(design_facts=" df.md"),
            {DESIGN_FACTS: "PASS", DESIGN_FACTS_EXISTS: "PASS"},
            path=brief_path,
        )
        expect("Design facts folder next to brief passes", ui_brief(design_facts=" ."), set(), path=brief_path)
        expect_statuses(
            "Design facts folder next to brief passes presence and existence",
            ui_brief(design_facts=" ."),
            {DESIGN_FACTS: "PASS", DESIGN_FACTS_EXISTS: "PASS"},
            path=brief_path,
        )

        os.remove(next_to_brief)
        expect("missing Design facts file fails with path", ui_brief(design_facts=" df.md"), {DESIGN_FACTS_EXISTS}, path=brief_path)
        expect_statuses(
            "missing Design facts file passes presence and fails existence",
            ui_brief(design_facts=" df.md"),
            {DESIGN_FACTS: "PASS", DESIGN_FACTS_EXISTS: "FAIL"},
            path=brief_path,
        )

        at_root = os.path.join(root, "df.md")
        with open(at_root, "w") as f:
            f.write("")
        try:
            os.chdir(root)
            expect("Design facts only in cwd fails", ui_brief(design_facts=" df.md"), {DESIGN_FACTS_EXISTS}, path=brief_path)
            expect_statuses(
                "Design facts only in cwd passes presence and fails existence",
                ui_brief(design_facts=" df.md"),
                {DESIGN_FACTS: "PASS", DESIGN_FACTS_EXISTS: "FAIL"},
                path=brief_path,
            )
            expect("absolute Design facts path passes", ui_brief(design_facts=f" {at_root}"), set(), path=brief_path)
            expect_statuses(
                "absolute Design facts path passes presence and existence",
                ui_brief(design_facts=f" {at_root}"),
                {DESIGN_FACTS: "PASS", DESIGN_FACTS_EXISTS: "PASS"},
                path=brief_path,
            )
        finally:
            os.chdir(orig_cwd)

        for label, kind_line in (("no Kind", ""), ("Kind design", "- Kind: design\n"), ("Kind build", "- Kind: build\n")):
            base = swap("- Kind: search/decide\n", kind_line)
            stray = swap("- Kind: search/decide\n", kind_line + "- Design facts: no/such/file.md\n")
            expect(f"{label} without Design facts passes", base, set(), path=brief_path)
            expect(f"{label} with stray Design facts passes", stray, set(), path=brief_path)
            expect_statuses(
                f"{label} without Design facts omits ui checks",
                base,
                {DESIGN_FACTS: None, DESIGN_FACTS_EXISTS: None},
                path=brief_path,
            )
            expect_statuses(
                f"{label} with stray Design facts omits ui checks",
                stray,
                {DESIGN_FACTS: None, DESIGN_FACTS_EXISTS: None},
                path=brief_path,
            )


expect_design_facts_paths()

def run_plan(plan):
    return GOOD.replace("- Output:", plan + "\n- Output:")


PARALLEL = "- Run mode: parallel\n- Parallel writes: "
WRITES = "one | copy | release draft | draft A"
GUARD = {"parallel-shared-record"}
expect("explicit serial", run_plan("- Run mode: one-at-a-time"), set())
expect("parallel readers", run_plan(PARALLEL + "read only"), set())
expect("parallel distinct outputs", run_plan(PARALLEL + WRITES + "\n  - two | seed | release draft | draft B"), set())
for bad in ("- Run mode: parallel", "- Run mode: todo: one-at-a-time", "- Run mode: Parallel",
            "- Run mode: parallel\n  - one-at-a-time", "- Parallel writes: " + WRITES,
            PARALLEL + "one | reset | release draft | draft B", PARALLEL + "one | copy | release draft | RELEASE Draft",
            PARALLEL + WRITES + "\n  - two | copy | other | DRAFT   A",
            PARALLEL + WRITES + "\n  - two | seed | draft A | draft B",
            PARALLEL + "read only\n  - " + WRITES, PARALLEL + "one | copy | item | <target>"):
    expect("unsafe plan " + bad, run_plan(bad), GUARD)
for target in ("???", "n/a", "tbd.", "./portrait", "a/../portrait", "a//portrait", "/absolute", "a/*"):
    expect("ambiguous output " + target, run_plan(PARALLEL + "one | copy | portrait | " + target), GUARD)
expect("two named work copies", run_plan(PARALLEL + "eyes | copy | model.blend | work/eyes.blend"), set())

for target in ("{target}", "todo: out", "work/tbd", "portrait/eyes", "work/out/sub", "work"):
    shared = "one | copy | portrait | work/out\n  - two | copy | portrait | " + target
    expect("overlap or marker " + target, run_plan(PARALLEL + shared), GUARD)

expect("unrelated seed cannot mask undeclared writes",
       run_plan("- Run mode: parallel").replace("The couple pays 2000.", "Edit note A. Seed order 1042."), GUARD)



if __name__ == "__main__":
    for f in FAILS:
        print(f"FAIL {f}")
    print(f"{len(RAN) - len(FAILS)}/{len(RAN)} passed")
    sys.exit(1 if FAILS else 0)
