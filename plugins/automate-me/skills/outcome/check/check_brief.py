"""Checks the shape of a brief written by the outcome skill.

Usage: python3 check/check_brief.py <brief.md>
From Python: check(text, path=None). Passing path runs the workstream location checks; omitting it skips them.

A slot is a top-level line `- <Label>: <value>`. A note in brackets after the label is allowed, as in
`- Taste (flag, don't filter):`. Indented `  - <item>` lines under it are more items of the same slot.
The labels are fixed (see REQUIRED and OPTIONAL). Questions go in a block headed
`## Questions`, as numbered lines `1. <question>?`.

Fails when:
- Run mode is present but invalid, or parallel work lacks a separate output plan;
- a required slot is missing, or any slot label appears more than once;
- a slot has no value and no items;
- Signed-off is present but has no SHA-256 hash in its value;
- Plan first does not start with `yes` or `none needed`;
- an `investigate:` or `out of scope:` item sits outside Must-haves, or a `how:` item outside Skills;
- a slot that holds `unknown:` also offers a default;
- an item that starts with `unknown` is not `unknown: <question>?` (a note may follow the question);
- the Unknowns slot is not `none` and holds an item that is not an unknown marker;
- the Unknowns slot says `none` while another slot holds an unknown marker;
- there are unknowns but no Questions block, or the block has more than 3 numbered questions,
  or a numbered question has no question mark;
- an item is only trap adjectives (modern, clean, good, better, correct, valid, nice), with no
  visible signal named;
- a Must-haves rule (not `investigate:`, `out of scope:` or `unknown`) has no `[id]` prefix;
- a Must-have id has no Verify line, or a Verify line names no id or an unknown id;
- Verify is neither `none` nor two nonempty lists with every id under a heading;
- a Verify line has no backticked command, or the command is not first in the value;
- an id is used more than once among Must-haves or among Verify lines;
- Kind is `build` or `design` with `Plan first: yes` and `Your decisions` is missing or empty, or
  `Your decisions` is present and holds neither a single `none needed: <reason>` item nor decision
  lines with 2 or 3 different `;`-separated Options, a Pick naming one of them, and a real Why. A
  note in parentheses never counts as a marker or a separator. A Why fails when it is empty, holds
  a `<...>` template, is wrapped in <>, [] or {}, starts with a marker such as tbd or unknown followed
  by punctuation, is only a fixed fill-in note such as `ask the user`, or has under 3 words. The check cannot tell who
  typed a why;
- Kind is `ui` and `Design facts` is missing or empty, or the named path does not exist
  (absolute paths are used as given; SKIP when no brief path is given);
- given a file path, no `briefs/WORKSTREAMS` file is found (starting at the path if it is a
  directory or its parent folder, at each directory look for `briefs/WORKSTREAMS`), a non-blank
  line in `briefs/WORKSTREAMS` (read as UTF-8 with an optional BOM, split on newlines only) has
  leading or trailing whitespace (blank lines are ignored; lines starting with `#` are comments
  and are ignored; padded lines fail with a message to remove the spaces), Workstream is not
  listed in the nearest `briefs/WORKSTREAMS`, or the parent folder name does not match Workstream
  (omitted when no path is given; path checks that cannot run print SKIP, not PASS).
Prints a PASS, FAIL, or SKIP line per check and exits 2 on a Verify list failure or 1 on other failures.
"""
import os
import re
import sys

RUN_SLOTS = ["Run mode", "Parallel writes"]
REQUIRED = ["Workstream", "Plan first", "Goal", "Decision", "Context", "Must-haves", "Taste", "Output", "Verify",
            "If stuck", "Skills", "Parking lot", "Unknowns"]
OPTIONAL = ["Kind", "Design facts", "Signed-off", "Your decisions"]
LABELS = REQUIRED + OPTIONAL
LABELS.extend(RUN_SLOTS)
SLOT = re.compile(r"^- (" + "|".join(map(re.escape, LABELS)) + r")(?:\s*\([^)]*\))?:(.*)$", re.I)
SUB = re.compile(r"^\s+[-*]\s+(.*)$")
NUMBERED = re.compile(r"^(\d+)\.\s+(.*)$")
UNKNOWN_START = re.compile(r"^unknown\b", re.I)
UNKNOWN_OK = re.compile(r"^unknown:\s*[^?\s][^?]*\?", re.I)
TRAP = {"modern", "clean", "good", "better", "correct", "valid", "nice"}
FILLER = {"a", "an", "the", "it", "its", "is", "be", "should", "must", "make", "made", "very", "really", "and",
          "or", "more", "look", "looks", "feel", "feels", "pretty", "just", "kind", "of", "enough", "to"}
MAX_QUESTIONS = 3
PLAN_OK = re.compile(r"^(yes\b|none needed\b)", re.I)
TAGS = {"investigate": ["Must-haves"], "out of scope": ["Must-haves"], "how": ["Skills"]}
TAG = re.compile(r"^(" + "|".join(map(re.escape, TAGS)) + r"):", re.I)
RULE_ID = re.compile(r"^\[([A-Za-z][A-Za-z0-9_-]*)\]\s+\S")
VERIFY_ID = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$")
VERIFY_LISTS = {label.lower(): label for label in ("Each round:", "Before merge:")}
VERIFY_LIST_CHECK = "Verify has Each round and Before merge lists"
BACKTICK_CMD = re.compile(r"^\s*`\s*[^`\s][^`]*`")
BACKTICK_SPAN = re.compile(r"`\s*[^`\s][^`]*`")
SIGNOFF_HASH = re.compile(r"\bsha256=([0-9a-f]{64})\b")
DECISION_KINDS = {"build", "design"}
PLAN_YES = re.compile(r"^yes\b", re.I)
NONE_NEEDED_START = re.compile(r"^none needed\b", re.I)
NONE_NEEDED_OK = re.compile(r"^none needed:\s*(.*)$", re.I)
DECISION_MARKERS = (("options", re.compile(r"\bOptions:", re.I)),
                    ("pick", re.compile(r"\bPick:", re.I)),
                    ("why", re.compile(r"\bWhy:", re.I)))
WHY_WRAP = re.compile(r"^(?:<.*>|\[[^\[\]]*\]|\{[^{}]*\})$")
WHY_ANGLE = re.compile(r"<(?:[^<>\s]+\s+[^<>]*|why|reason|placeholder|tbd|todo)>", re.I)
WHY_MARKER = re.compile(r"^(?:(?:tbd|tba|idk)\b|(?:todo|unknown)\s+(?:after|by|until|pending)\b|(?:todo|unknown|n/a|na|none)\s*(?:$|[^\w\s]))", re.I)
WHY_FILL_IN = re.compile(r"^\W*(?:(?:the )?user (?:to|will) (?:fill(?: it)? in|say|write|decide|pick|choose|add)"
                         r"|(?:to|will) be (?:filled(?: in)?|decided|written|added)(?: by the user)?"
                         r"|(?:i )?will decide(?: this)? later|ask the user|fill (?:it )?in)\W*$", re.I)


def canon(label):
    return next(x for x in LABELS if x.lower() == label.lower())


def parse(text):
    """Returns (slots, questions, counts). slots maps a label to its list of items."""
    slots, counts, questions = {}, {}, []
    current, last_item, in_questions = None, None, False
    for raw in text.splitlines():
        line = raw.rstrip()
        if re.match(r"^#+\s", line):
            in_questions = bool(re.match(r"^#+\s+Questions\b", line, re.I))
            current = None
            continue
        if in_questions:
            m = NUMBERED.match(line.strip())
            if m:
                questions.append(m.group(2).strip())
            elif line.strip() and questions and raw[:1].isspace():
                questions[-1] += " " + line.strip()
            continue
        m = SLOT.match(line)
        if m:
            current = canon(m.group(1))
            counts[current] = counts.get(current, 0) + 1
            slots.setdefault(current, [])
            value = m.group(2).strip()
            if value:
                slots[current].append(value)
            last_item = value or None
            continue
        if current is None:
            continue
        sub = SUB.match(line)
        if sub:
            slots[current].append(sub.group(1).strip())
            last_item = sub.group(1).strip()
        elif line.strip() and raw[:1].isspace() and last_item is not None:
            slots[current][-1] += " " + line.strip()
        elif not line.strip():
            continue
        else:
            current = None
    return slots, questions, counts


def is_bare_trap(item):
    words = [w for w in re.findall(r"[a-z]+", item.lower()) if w not in FILLER]
    return bool(words) and all(w in TRAP for w in words)


def is_none(items):
    return len(items) == 1 and items[0].strip().rstrip(".").lower() == "none"


def mask_parens(text):
    """Blank every character inside parentheses, so a note in brackets never holds a marker or a ';'."""
    depth, out = 0, []
    for ch in text:
        if ch == "(":
            depth += 1
        out.append(" " if depth else ch)
        if ch == ")" and depth:
            depth -= 1
    return "".join(out)


def norm_option(text):
    return re.sub(r"\s+", " ", mask_parens(text.strip().rstrip(".")).strip().rstrip(".").strip()).lower()


def split_options(text):
    parts, start = [], 0
    for i, ch in enumerate(mask_parens(text)):
        if ch == ";":
            parts.append(text[start:i].strip().rstrip(".").strip())
            start = i + 1
    parts.append(text[start:].strip().rstrip(".").strip())
    return parts


def is_placeholder_why(text):
    w = text.strip().strip("\"'\u201c\u201d\u2018\u2019").strip().rstrip(".").strip()
    if not any(c.isalpha() for c in w):
        return True
    if WHY_WRAP.match(w) or WHY_ANGLE.search(w) or WHY_MARKER.match(w) or WHY_FILL_IN.match(w):
        return True
    return len([tok for tok in w.split() if any(c.isalnum() for c in tok)]) < 3


def check_decisions(items):
    if not items:
        return ["Your decisions is missing; add `- Your decisions:` with one line per big choice, or `none needed: <reason>`"]
    if len(items) == 1 and NONE_NEEDED_OK.match(items[0]) and not is_placeholder_why(NONE_NEEDED_OK.match(items[0]).group(1)):
        return []
    fails = []
    seen = set()
    for item in items:
        if NONE_NEEDED_START.match(item):
            fails.append(f"Your decisions: {item!r} needs a real reason after 'none needed:' and must be the only item")
            continue
        found = {}
        masked = mask_parens(item)
        repeated = []
        # A sentence in the final reason can discuss options in ordinary prose.
        why_start = re.search(r"\bWhy:", masked, re.I)
        for key, pat in DECISION_MARKERS:
            field = masked[:why_start.start()] if key == "options" and why_start else masked
            markers = list(pat.finditer(field))
            if markers:
                found[key] = markers[0].span()
                if len(markers) > 1:
                    repeated.append(key)
        if repeated:
            fails.append("Your decisions: repeated field " + ", ".join(repeated))
            continue
        if not found:
            fails.append(f"Your decisions: {item!r} is not a decision line ('<name>: Options: ...; ... Pick: ... Why: ...')")
            continue
        positions = sorted((start, end, key) for key, (start, end) in found.items())
        if len(positions) == 3 and [key for _, _, key in positions] != ["options", "pick", "why"]:
            fails.append("Your decisions: write Options, Pick and Why in that order")
            continue
        prefix = item[:positions[0][0]]
        if ":" not in prefix or not item.split(":", 1)[0].strip():
            fails.append(f"Your decisions: {item!r} has no decision name before Options")
            continue
        name = item.split(":", 1)[0].strip()
        choice = " ".join(name.casefold().split())
        if choice in seen:
            fails.append(f"Your decisions: repeated choice {name!r}")
            continue
        seen.add(choice)
        sections = {}
        for idx, (_, end, key) in enumerate(positions):
            next_start = positions[idx + 1][0] if idx + 1 < len(positions) else len(item)
            sections[key] = item[end:next_start].strip()
        choices = {}
        if "options" not in sections:
            fails.append(f'Your decisions: "{name}" has no Options')
        else:
            opts = split_options(sections["options"])
            if len(opts) not in (2, 3) or any(not norm_option(o) for o in opts):
                fails.append(f'Your decisions: "{name}" needs 2 or 3 nonempty Options separated by ";"')
            else:
                for option in opts:
                    key = " ".join(option.casefold().split())
                    if key in choices:
                        fails.append(f'Your decisions: "{name}" lists the same option twice')
                        break
                    choices[key] = norm_option(option)
        if "pick" not in sections:
            fails.append(f'Your decisions: "{name}" has no Pick')
        else:
            pick = sections["pick"].strip().rstrip(".").strip()
            pick_norm = norm_option(pick)
            if not pick_norm:
                fails.append(f'Your decisions: "{name}" has an empty Pick')
            elif choices and " ".join(pick.casefold().split()) not in choices and (
                    "(" in pick or list(choices.values()).count(pick_norm) != 1):
                fails.append(f'Your decisions: "{name}" Pick {pick!r} does not match any listed option')
        if "why" not in sections:
            fails.append(f'Your decisions: "{name}" has no Why; the user writes it, the bot never does')
        elif is_placeholder_why(sections["why"]):
            fails.append(f'Your decisions: "{name}" Why {sections["why"]!r} is missing or a placeholder; the user writes it, the bot never does')
    return fails


def find_workstreams(path):
    abs_path = os.path.abspath(path)
    d = abs_path if os.path.isdir(abs_path) else os.path.dirname(abs_path)
    while True:
        candidate = os.path.join(d, "briefs", "WORKSTREAMS")
        if os.path.isfile(candidate):
            return candidate
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


def explicit_name(name):
    """Require a concrete record label or a canonical relative path."""
    markers = {"", "none", "tbd", "todo", "unknown", "n/a", "na"}
    if name in markers or not re.fullmatch(r"[\w .#/-]+", name):
        return False
    for part in name.split("/"):
        if part != part.strip() or part.rstrip(" .") in markers or not any(c.isalnum() for c in part):
            return False
    return True


def parallel_shared_record(slots):
    """A missing mode keeps old briefs serial. Never infer isolation from prose."""
    mode = slots.get("Run mode", ["one-at-a-time"])
    rows = slots.get("Parallel writes", [])
    if mode == ["one-at-a-time"]:
        return ["Parallel writes needs Run mode: parallel"] if rows else []
    if mode != ["parallel"]:
        return ["Run mode must be exactly parallel or one-at-a-time"]
    if rows == ["read only"]:
        return []
    if not rows:
        return ["parallel needs Parallel writes: read only or one row per output"]
    sources, targets = set(), set()
    for row in rows:
        parts = [" ".join(part.casefold().split()) for part in row.split("|")]
        if len(parts) != 4 or not all(explicit_name(name) for name in parts):
            return ["Parallel writes needs owner | copy or seed | source | output"]
        owner, action, source, target = parts
        if action not in {"copy", "seed"}:
            return [f"{owner}: copy or seed a distinct record before writing"]
        if target in targets:
            return [f"Parallel writes repeats output {target!r}"]
        sources.add(source)
        targets.add(target)
    if sources & targets:
        return ["Parallel writes would overwrite a source: " + ", ".join(sorted(sources & targets))]
    # A directory owner would also control every output beneath that path.
    for path in sources | targets:
        parent = path
        while "/" in parent:
            parent = parent.rsplit("/", 1)[0]
            if parent in targets or (path in targets and parent in sources):
                return [f"Parallel writes overlaps {parent!r} and {path!r}"]
    return []


def check(text, path=None):
    slots, questions, counts = parse(text)
    results = []

    def add(name, fails):
        results.append((name, fails))

    parent = os.path.basename(os.path.dirname(os.path.abspath(path))) if path is not None else None
    missing_slots = []
    for s in REQUIRED:
        if s not in counts:
            if s == "Workstream" and parent:
                missing_slots.append(f"missing slot: Workstream; add `- Workstream: {parent}`")
            else:
                missing_slots.append(f"missing slot: {s}")
    add("every required slot present", missing_slots)
    add("no slot repeated", [f"slot {s} appears {n} times" for s, n in counts.items() if n > 1])
    add("no empty slot", [f"slot {s} is empty" for s, items in slots.items() if not items])

    if any(label in slots for label in RUN_SLOTS):
        add("parallel-shared-record", parallel_shared_record(slots))

    if "Signed-off" in slots:
        signed_off = slots["Signed-off"]
        add("Signed-off has a SHA-256 hash",
            [] if signed_off and SIGNOFF_HASH.search(signed_off[0]) else
            ["Signed-off needs sha256= followed by 64 lowercase hex characters"])

    bad_unknown = [f"{s}: {i!r} is not 'unknown: <question>?'" for s, items in slots.items() for i in items
                   if UNKNOWN_START.match(i) and not UNKNOWN_OK.match(i)]
    add("every unknown has a question", bad_unknown)

    unknowns = slots.get("Unknowns", [])
    marked = [s for s, items in slots.items() if s != "Unknowns" and any(UNKNOWN_START.match(i) for i in items)]
    list_fails = []
    if is_none(unknowns):
        list_fails += [f"Unknowns says none but {s} is unknown" for s in marked]
    else:
        list_fails += [f"Unknowns item is not an unknown marker: {i!r}. Report only goes in If stuck, exclusions in"
                       f" Must-haves as 'out of scope:'" for i in unknowns if not UNKNOWN_START.match(i)]
    add("Unknowns list matches the slots", list_fails)

    q_fails = []
    has_unknowns = bool(marked) or (unknowns and not is_none(unknowns))
    if has_unknowns and not questions:
        q_fails.append("there are unknowns but no numbered question in a Questions block")
    if len(questions) > MAX_QUESTIONS:
        q_fails.append(f"{len(questions)} questions, at most {MAX_QUESTIONS}")
    q_fails += [f"question {n} has no question mark" for n, q in enumerate(questions, 1) if "?" not in q]
    add(f"at most {MAX_QUESTIONS} questions, each a question", q_fails)

    plan = slots.get("Plan first", [])
    add("Plan first says yes or none needed",
        [f"Plan first is {plan[0]!r}; write 'yes: <plan>' or 'none needed'" for _ in [0] if plan and not PLAN_OK.match(plan[0])])

    tag_fails = []
    for s, items in slots.items():
        for i in items:
            m = TAG.match(i)
            if m and s not in TAGS[m.group(1).lower()]:
                tag_fails.append(f"{s}: {m.group(1)!r} item belongs in {' or '.join(TAGS[m.group(1).lower()])}")
    add("tagged items in their slots", tag_fails)

    add("no default beside an unknown",
        [f"{s} offers a default beside an unknown; leave the unknown on its own" for s, items in slots.items()
         if any(re.search(r"\bunknown:", i, re.I) for i in items) and any(re.search(r"\bdefault", i, re.I) for i in items)])

    add("no bare trap adjective", [f"{s}: {i!r} names no visible signal" for s, items in slots.items()
                                   for i in items if is_bare_trap(i)])

    rules = [i for i in slots.get("Must-haves", []) if not (TAG.match(i) or UNKNOWN_START.match(i))]
    rule_ids, no_id = [], []
    for i in rules:
        m = RULE_ID.match(i)
        if m:
            rule_ids.append(m.group(1))
        else:
            no_id.append(f"Must-haves: {i!r} has no '[id]' prefix")
    add("every Must-have has an id", no_id)

    verify = slots.get("Verify", [])
    verify_items = [] if is_none(verify) else verify
    rule_id_set = set(rule_ids)
    verify_ids, no_cmd, bad_verify_id = [], [], []
    populated_lists = set()
    list_fails = []
    heading = None

    def no_cmd_detail(label, value):
        if BACKTICK_SPAN.search(value):
            return f"Verify: {label!r} has a backticked command, but not first; the command must come first"
        return f"Verify: {label!r} has no backticked command; the command must come first"

    for v in verify_items:
        if v.lower() in VERIFY_LISTS:
            heading = v.lower()
            continue
        m = VERIFY_ID.match(v)
        if not m:
            bad_verify_id.append(f"Verify: {v!r} has no '<id>:' prefix")
            if rules and not BACKTICK_CMD.search(v):
                no_cmd.append(no_cmd_detail(v, v))
            continue
        vid, rest = m.group(1), m.group(2)
        verify_ids.append(vid)
        if heading is None:
            list_fails.append(f"Verify id {vid!r} appears before either heading")
        else:
            populated_lists.add(heading)
        if vid not in rule_id_set:
            bad_verify_id.append(f"Verify: {vid!r} is not a Must-have id")
        if rules and not BACKTICK_CMD.search(rest):
            no_cmd.append(no_cmd_detail(vid, rest))

    if not is_none(verify):
        list_fails.extend(f"Verify has no id lines under {label!r}"
                          for key, label in VERIFY_LISTS.items() if key not in populated_lists)
    add(VERIFY_LIST_CHECK, list_fails)

    verify_id_set = set(verify_ids)
    add("every Must-have id has a Verify line",
        [f"Must-haves: id {i!r} has no Verify line" for i in dict.fromkeys(rule_ids) if i not in verify_id_set])
    add("every Verify line has a backticked command", no_cmd)
    add("every Verify line names a Must-have id", bad_verify_id)

    dup_ids = []
    for label, ids in (("Must-haves", rule_ids), ("Verify", verify_ids)):
        seen = {}
        for i in ids:
            seen[i] = seen.get(i, 0) + 1
        dup_ids += [f"{label}: id {i!r} appears {n} times" for i, n in seen.items() if n > 1]
    add("no id used twice", dup_ids)

    kind_items = slots.get("Kind", [])
    kind_val = kind_items[0].strip().lower() if kind_items else ""
    decisions_required = kind_val in DECISION_KINDS and bool(plan and PLAN_YES.match(plan[0].strip()))
    if counts.get("Your decisions", 0) <= 1 and (decisions_required or "Your decisions" in slots):
        add("Your decisions are complete", check_decisions(slots.get("Your decisions", [])))

    if kind_val == "ui":
        df_items = slots.get("Design facts", [])
        df_path = df_items[0].strip() if df_items else ""
        df_present_fails = [] if df_path else [
            "Kind is ui but Design facts is missing or empty; add `- Design facts: <path>`"
        ]
        if not df_path or path is None:
            df_exists_fails = None
        else:
            target = df_path if os.path.isabs(df_path) else os.path.join(os.path.dirname(os.path.abspath(path)), df_path)
            df_exists_fails = [] if os.path.exists(target) else [
                f"Design facts path {df_path!r} does not exist (checked {target})"
            ]
        add("Kind ui has a Design facts path", df_present_fails)
        add("Design facts path exists", df_exists_fails)

    if path is not None:
        ws_items = slots.get("Workstream", [])
        if not ws_items:
            ws_file_fails, ws_ws_fails, ws_listed_fails, ws_folder_fails = None, None, None, None
        else:
            ws = ws_items[0].strip()
            ws_file = find_workstreams(path)
            if ws_file is None:
                ws_file_fails = [
                    "no briefs/WORKSTREAMS found; ask before you create a briefs/WORKSTREAMS file listing the allowed workstreams, one per line"
                ]
                ws_ws_fails, ws_listed_fails, ws_folder_fails = None, None, None
            else:
                ws_file_fails, ws_ws_fails, ws_listed_fails, ws_folder_fails = [], [], [], []
                allowed = set()
                with open(ws_file, encoding="utf-8-sig", newline="") as f:
                    for line in [l[:-1] if l.endswith("\r") else l for l in f.read().split("\n")]:
                        if not line.strip() or line.startswith("#"):
                            continue
                        if line != line.strip():
                            ws_ws_fails.append(
                                f"{ws_file}: line {line!r} has leading or trailing whitespace; remove the spaces"
                            )
                        else:
                            allowed.add(line)
                if ws not in allowed:
                    ws_listed_fails.append(f"Workstream {ws!r} is not listed in {ws_file}")
                if parent != ws:
                    ws_folder_fails.append(f"parent folder {parent!r} does not match Workstream {ws!r}")
        add("a briefs/WORKSTREAMS file exists", ws_file_fails)
        add("WORKSTREAMS lines have no leading or trailing whitespace", ws_ws_fails)
        add("Workstream is in the nearest WORKSTREAMS", ws_listed_fails)
        add("Workstream matches the parent folder", ws_folder_fails)
    return results


def main(path):
    exit_code = 0
    with open(path) as f:
        text = f.read()
    for name, fails in check(text, path):
        if fails is None:
            print(f"SKIP {name}")
            continue
        print(f"{'FAIL' if fails else 'PASS'} {name}")
        for fail in fails:
            print(f"  {fail}")
        if fails and name == VERIFY_LIST_CHECK:
            print(f'STOP: {"; ".join(fails)}. Split Verify into "Each round:" and "Before merge:" lists, '
                  'each with at least one id line.')
            exit_code = 2
        elif fails:
            exit_code = max(exit_code, 1)
    print(f"{'FAIL' if exit_code else 'PASS'} brief: {path}")
    return exit_code


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        sys.exit(0 if len(sys.argv) == 2 else 2)
    sys.exit(main(sys.argv[1]))
