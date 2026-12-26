"""Checks a round brief markdown file for all required slots and constraints.

Usage: python3 check_round_brief.py <brief.md> [--root DIR]

The format:

    # Round: <short title>

    - Reference: <path to image relative to --root>
    - Scale:
      - Final scale: <target scale>
      - Maker and placement: <how instances are built and placed>
      - This round tunes: <what this round changes>
    - Goal: <what this round achieves>
    - Done check: <how to verify the render>
    - May touch:
      - <file or folder>
    - Don'ts:
      - Don't hand-make anything an asset or a built-in tool already gives you.
      - <round-specific don't>
    - Extra angles:
      - <angle 1>
      - <angle 2>
    - Self-compare: up to <1|2|3>

Each slot appears once. For a single approved camera use Extra angles: fixed view only. Reference resolves against --root (default: the brief's folder).
Prints PASS or FAIL then indented detail lines, and exits 1 on FAIL.
"""
import argparse
import os
import re
import sys

LABELS = {
    "Reference", "Scale", "Goal", "Done check",
    "May touch", "Don'ts", "Extra angles", "Self-compare",
}
EMPTY_WORDS = {"", "none", "nothing", "tbd", "todo", "n/a", "na", "unknown"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
MANDATORY_DONT = "Don't hand-make anything an asset or a built-in tool already gives you."

SLOT = re.compile(r"^- ([A-Za-z '-]+?):(.*)$")
ITEM = re.compile(r"^\s+- (.*)$")
SELF_COMPARE = re.compile(r"^up to ([1-3])$", re.I)
MAIN_CAMERA = re.compile(r"^\W*(the )?main (camera|view|angle|shot)\b", re.I)

SCALE_PARTS = [
    "Final scale",
    "Maker and placement",
    "This round tunes",
]


def straight(s):
    return s.replace("\u2019", "'").replace("\u2018", "'")


def is_empty(val):
    s = val.strip().strip(".!?-_ ").lower()
    return s in EMPTY_WORDS or s.startswith("<") or bool(re.fullmatch(r"\[[^\]]*\]", s))


def norm_line(s):
    return re.sub(r"\s+", " ", straight(s).strip()).rstrip(".").lower()


def entries(slot):
    if slot is None:
        return []
    val, items = slot
    return [x for x in ([val] + items) if not is_empty(x)]


def parse(lines):
    """Returns slots mapping each known label to a list of (value, items) pairs."""
    slots = {}
    current = None
    for raw in lines:
        line = straight(raw.rstrip("\r\n"))
        if not line.strip():
            continue
        m = SLOT.match(line)
        if m:
            label = next((key for key in LABELS if key.casefold() == m.group(1).strip().casefold()), None)
            if label in LABELS:
                entry = (m.group(2).strip(), [])
                slots.setdefault(label, []).append(entry)
                current = entry
            else:
                current = None
            continue
        i = ITEM.match(line)
        if i and current is not None:
            current[1].append(i.group(1).strip())
            continue
        if not line[0].isspace():
            current = None
    return slots


def check_nonempty(label, slot, root):
    if not entries(slot):
        return [f"missing: {label}"]
    return []


def check_reference(label, slot, root):
    vals = entries(slot)
    if not vals:
        return [f"missing: {label}"]
    if len(vals) != 1:
        return ["Reference: supply exactly one image"]
    ref = vals[0].strip().strip("`'\"")
    if os.path.splitext(ref)[1].lower() not in IMAGE_EXTS:
        return [f"Reference: not an image path: {ref}"]
    if os.path.isabs(ref):
        return ["Reference: use a relative path"]
    root = os.path.realpath(root)
    target = os.path.realpath(os.path.join(root, ref))
    if os.path.commonpath([root, target]) != root:
        return [f"Reference: outside the project root: {ref}"]
    if not os.path.isfile(target):
        return [f"Reference: file does not exist: {ref}"]
    try:
        with open(target, "rb") as image:
            head = image.read(16)
    except OSError:
        return [f"Reference: cannot read: {ref}"]
    # A header is evidence of type. It cannot verify that a renderer can decode the whole file.
    signatures = {
        ".png": head.startswith(b"\x89PNG\r\n\x1a\n"),
        ".jpg": head.startswith(b"\xff\xd8\xff"),
        ".jpeg": head.startswith(b"\xff\xd8\xff"),
        ".webp": head[:4] == b"RIFF" and head[8:12] == b"WEBP",
        ".gif": head.startswith((b"GIF87a", b"GIF89a")),
    }
    if not signatures[os.path.splitext(ref)[1].lower()]:
        return [f"Reference: not an image of the named type: {ref}"]
    return []


def check_scale(label, slot, root):
    vals = entries(slot)
    if not vals:
        return [f"missing: {label}"]
    found = set()
    for item in vals:
        if ":" in item:
            k, v = item.split(":", 1)
            key = k.strip().lower()
            if key in found:
                return [f"Scale: repeated {k.strip()}"]
            if is_empty(v):
                return [f"Scale: missing {k.strip()}"]
            found.add(key)
    return [f"Scale: missing {part}" for part in SCALE_PARTS if part.lower() not in found]


def check_donts(label, slot, root):
    vals = entries(slot)
    if not vals:
        return [f"missing: {label}"]
    target = norm_line(MANDATORY_DONT)
    if not any(norm_line(x) != target for x in vals):
        return ["Don'ts: add at least one more don't besides the mandatory line"]
    return []


def check_hand_make(label, slot, root):
    target = norm_line(MANDATORY_DONT)
    if not any(norm_line(x) == target for x in entries(slot)):
        return [f"Don'ts: missing the line: {MANDATORY_DONT}"]
    return []


def check_angles(label, slot, root):
    vals = entries(slot)
    if not vals:
        return [f"missing: {label}"]
    names = [norm_line(x) for x in vals]
    if "fixed view only" in names:
        return [] if len(names) == 1 else ["Extra angles: fixed view only must stand alone"]
    distinct = {x for x in names if not MAIN_CAMERA.match(x)}
    if len(distinct) < 2:
        return [f"Extra angles: need at least 2 different angles, found {len(distinct)}"]
    return []


def check_self_compare(label, slot, root):
    vals = entries(slot)
    if not vals:
        return [f"missing: {label}"]
    val = " | ".join(v.strip() for v in vals)
    m = SELF_COMPARE.fullmatch(re.sub(r"\s+", " ", val))
    if not m or not (1 <= int(m.group(1)) <= 3):
        return [f"Self-compare: limit must be `up to N` with N from 1 to 3, got: {val}"]
    return []


PARTS = [
    ("Reference", check_reference),
    ("Scale", check_scale),
    ("Goal", check_nonempty),
    ("Done check", check_nonempty),
    ("May touch", check_nonempty),
    ("Don'ts", check_donts),
    ("Don'ts", check_hand_make),
    ("Extra angles", check_angles),
    ("Self-compare", check_self_compare),
]


def check_round_brief(path, root=None):
    root = root or os.path.dirname(os.path.abspath(path))
    with open(path, encoding="utf-8") as f:
        slots = parse(f)
    fails = []
    for label, seen in slots.items():
        value, items = seen[0]
        if entries(seen[0]) and any(is_empty(x) for x in (items + ([value] if value else []))):
            fails.append(f"{label}: unfilled item")
        if len(seen) > 1:
            fails.append(f"slot appears {len(seen)} times: {label}")
    for label, fn in PARTS:
        slot = slots[label][0] if label in slots else None
        fails += fn(label, slot, root)
    print(f"{'FAIL' if fails else 'PASS'} round-brief: {path}")
    for f in fails:
        print(f"  {f}")
    return fails


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Check a round brief markdown file.")
    ap.add_argument("brief")
    ap.add_argument("--root", help="folder that Reference resolves against (default: the brief's folder)")
    a = ap.parse_args()
    sys.exit(1 if check_round_brief(a.brief, a.root) else 0)
