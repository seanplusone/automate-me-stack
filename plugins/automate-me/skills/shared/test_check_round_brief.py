"""Run: python3 shared/test_check_round_brief.py"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, "check_round_brief.py")
CASES = os.path.join(HERE, "cases", "round-brief")

# Remove each named field and its children from the same known-good brief.
BROKEN = {
    "- Reference:": ("missing: Reference", 1),
    "- Scale:": ("missing: Scale", 1),
    "  - Maker and placement:": ("Scale: missing Maker and placement", 1),
    "- Goal:": ("missing: Goal", 1),
    "- Done check:": ("missing: Done check", 1),
    "- May touch:": ("missing: May touch", 1),
    "- Don'ts:": ("missing: Don'ts", 2),
    "  - Don't hand-make": ("Don'ts: missing the line", 1),
    "  - high view from the ridge": ("Extra angles: need at least 2", 1),
    "- Self-compare:": ("missing: Self-compare", 1),
}


def suite(check):
    """Runs every case against one copy of the checker and returns the failures."""
    fails = []

    def expect(name, ok, got):
        if not ok:
            fails.append(f"{name}: {got}")

    def run(path, *args):
        r = subprocess.run([sys.executable, check, path, *args], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def details(out):
        return [line for line in out.splitlines() if line.startswith("  ")]

    def variant(tmp, edits, base="good.md", name="brief.md"):
        text = open(os.path.join(CASES, base)).read()
        for old, new in edits:
            expect(f"{name}: edit applies", old in text, old)
            text = text.replace(old, new)
        path = os.path.join(tmp, name)
        with open(path, "w") as f:
            f.write(text)
        return path

    code, out = run(os.path.join(CASES, "good.md"))
    expect("the valid brief exits 0", code == 0 and out.startswith("PASS"), out)
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(CASES, "ref"), os.path.join(tmp, "ref"))
        lines = open(os.path.join(CASES, "good.md")).readlines()
        for name, (needle, count) in BROKEN.items():
            start = next(i for i, line in enumerate(lines) if line.startswith(name))
            end = start + 1
            if name.startswith("- "):
                while end < len(lines) and lines[end].startswith("  "):
                    end += 1
            code, out = run(variant(tmp, [("".join(lines[start:end]), "")]))
            expect(f"{name} exits 1", code == 1 and out.startswith("FAIL"), out)
            expect(f"{name} says {needle!r}", needle in out, out)
            expect(f"{name} names only its own part", len(details(out)) == count, out)

        def case(name, edits, *needles):
            code, out = run(variant(tmp, edits))
            expect(f"{name} exits 1", code == 1, out)
            for n in needles:
                expect(f"{name} says {n!r}", n in out, out)

        ref = "ref/hillside-village.png"
        full = os.path.join(tmp, ref)
        code, out = run(variant(tmp, [("- Goal:", "- Goal: [Round 2]")]))
        expect("bracketed prefix is real text", code == 0, out)
        case("empty repeat", [("  - Final scale:", "  - Final scale: TBD\n  - Final scale:")], "Scale:")

        case("mixed placeholder", [("scene/placements.json", "<tbd>")], "May touch: unfilled")
        case("unfilled extra reference", [(ref, ref + "\n  - TBD")], "Reference: unfilled")
        os.symlink("brief.md", os.path.join(tmp, "fake.png"))
        case("non-image symlink", [(ref, "fake.png")], "not an image")
        shutil.copyfile(check, os.path.join(tmp, "text.png"))
        case("renamed text", [(ref, "text.png")], "not an image")
        case("absolute reference", [(ref, full)], "relative")
        case("extra reference", [(ref, ref + "\n  - other.png")], "exactly one")
        case("case variant duplicate", [("- Goal:", "- goal: first\n- Goal:")], "appears 2 times: Goal")
        case("duplicate scale", [("  - Final scale:", "  - final scale: second\n  - Final scale:")], "repeated")
        case("repeated camera", [("high view from the ridge", "LOW VIEW FROM THE VALLEY FLOOR.")], "Extra angles")
        angles = "- Extra angles:\n  - low view from the valley floor\n  - high view from the ridge"
        fixed = "- Extra angles: fixed view only"
        code, out = run(variant(tmp, [(angles, fixed), ("- Goal:", "- goal:")]))
        expect("explicit fixed view and label case", code == 0, out)
        case("fixed plus another", [(angles, fixed + "\n  - left\n  - right")], "fixed view")
        with tempfile.TemporaryDirectory(dir=tmp) as child:
            os.symlink(full, os.path.join(child, "alias.png"))
            for name in ("alias.png", "../" + ref):
                code, out = run(variant(child, [(ref, name)]))
                expect("reference stays in root", code == 1 and "outside" in out, out)

        case("no Final scale", [("  - Final scale: 60 houses across a 400 m by 300 m hillside\n", "")], "Scale: missing Final scale")
        case("no This round tunes", [("  - This round tunes: roof pitch and wall color variety\n", "")], "Scale: missing This round tunes")
        case("an unfilled template value", [("- Goal: the houses read as a real hillside village, not a grid of boxes", "- Goal: <what this round changes>")], "missing: Goal")
        case("a none value", [("- Self-compare: up to 3", "- Self-compare: none")], "missing: Self-compare")
        case("a text file as the reference", [("hillside-village.png", "hillside-village.txt")], "Reference: not an image path")
        case("a reference that does not exist", [("ref/hillside-village.png", "ref/gone.png")], "Reference: file does not exist")
        case("self-compare above 3", [("up to 3", "up to 4")], "Self-compare: limit must be")
        case("self-compare of 0", [("up to 3", "up to 0")], "Self-compare: limit must be")
        case("two identical angles", [("  - high view from the ridge", "  - low view from the valley floor")], "Extra angles: need at least 2")
        case("a slot twice", [("- Goal: the houses", "- Goal: x\n- Goal: the houses")], "appears 2 times: Goal")
        case("the no-hand-make line reworded", [("Don't hand-make anything an asset or a built-in tool already gives you.", "Avoid hand-making things.")], "Don'ts: missing the line")
        case("the main camera listed as an angle", [("  - high view from the ridge", "  - Main camera")], "Extra angles: need at least 2")
        case("two self-compare limits", [("- Self-compare: up to 3\n", "- Self-compare: up to 3\n  - up to 9\n")], "Self-compare: limit must be")
        case("a tbd with a period", [("- Goal: the houses read as a real hillside village, not a grid of boxes", "- Goal: TBD.")], "missing: Goal")
        case("question marks as a done check", [("- Done check: the main render", "- Done check: ???\n- Notes: the main render")], "missing: Done check")
        case("nothing as the files it may touch", [("- May touch:\n  - scene/village.py\n  - scene/placements.json\n", "- May touch: nothing\n")], "missing: May touch")
        case("a bracket placeholder", [("  - Final scale: 60 houses across a 400 m by 300 m hillside", "  - Final scale: [how many]")], "Scale: missing Final scale")
        case("only the mandatory don't", [("  - Don't change the terrain or the lighting.\n", "")], "Don'ts: add at least one more")

        code, out = run(variant(tmp, [("  - Don't hand-make anything an asset or a built-in tool already gives you.", "  - dont hand-make anything an asset or a built-in tool already gives you")]))
        expect("the no-hand-make line must match", code == 1, out)
        other = tempfile.mkdtemp()
        try:
            path = variant(other, [])
            code, out = run(path)
            expect("a reference missing beside the brief fails", code == 1 and "file does not exist" in out, out)
            code, out = run(path, "--root", tmp)
            expect("--root resolves the reference", code == 0, out)
        finally:
            shutil.rmtree(other)
    return fails


def mutants():
    """Yields (label, path) for a copy of the checker with one required-part line deleted from PARTS or SCALE_PARTS."""
    lines = open(CHECK).read().splitlines(keepends=True)
    start = None
    with tempfile.TemporaryDirectory() as tmp:
        for i, line in enumerate(lines):
            if re.match(r"^(PARTS|SCALE_PARTS) = \[", line):
                start = i
            elif start is not None and line.startswith("]"):
                start = None
            elif start is not None and line.strip():
                path = os.path.join(tmp, "mutant.py")
                with open(path, "w") as f:
                    f.write("".join(lines[:i] + lines[i + 1:]))
                yield line.strip(), path


if __name__ == "__main__":
    FAILS = suite(CHECK)
    count = 0
    for label, path in mutants():
        count += 1
        if not suite(path):
            FAILS.append(f"deleting {label} from the checker leaves every test passing")
    if count != 12:
        FAILS.append(f"expected 12 required-part lines to mutate, found {count}")
    if FAILS:
        print("\n".join(FAILS))
        sys.exit(1)
    print("PASS test_check_round_brief")
