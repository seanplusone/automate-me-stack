"""Shared writing check for automate-me. Checks the [script] rules in shared/writing-rules.md.

Usage: python3 check_writing.py <file>
"""
import os
import re
import sys


def norm(s):
    s = s.strip().strip('"').strip("'").strip()
    return re.sub(r"\s+", " ", s)


def sentences(text):
    return [s for s in re.split(r"(?<=[.?!])\s+", norm(text)) if s]


CHATBOT = ["great question", "i hope this helps", "let me know if", "certainly!", "of course!", "absolutely right"]
PLAIN = ["utilize", "leverage", "facilitate", "crucial", "pivotal", "robust", "seamless", "delve", "enhance", "ensure",
         "additionally", "garner", "interplay", "intricate", "showcase", "testament", "tapestry", "vibrant", "fostering"]
FILLER = ["in order to", "due to the fact that", "it is important to note"]
FANCY_IS = ["serves as", "stands as", "boasts"]
NOT_JUST = re.compile(r"\bnot (just|only|merely)\b[^.?!]*\bbut\b")
ABSTRACT_NOUNS = ["substrate", "locus", "vantage", "nexus", "bedrock", "paradigm", "modality", "north star",
                  "flywheel", "endgame"]


REQUIRE = re.compile(r"\b(must not|must|never|always)\b", re.I)
LIST_AND_OR = re.compile(r",\s+(and|or)\s+", re.I)
TRIGGER = re.compile(r"\buse (when|for|as|before|after|on)\b", re.I)
PARENS = re.compile(r"\([^()]*\)")


def strip_parens(s):
    prev = None
    while prev != s:
        prev = s
        s = PARENS.sub("", s)
    return s


def fused_conditions(sent):
    """True when a sentence lists 3 or more conditions with commas and and/or."""
    plain = strip_parens(sent)
    return len(REQUIRE.findall(plain)) >= 3 and plain.count(",") >= 2 and LIST_AND_OR.search(plain)


def frontmatter_and_body(text):
    if not text.startswith("---"):
        return None, text
    rest = text[3:]
    if rest.startswith("\n"):
        rest = rest[1:]
    end = rest.find("\n---")
    if end < 0:
        return None, text
    meta = rest[:end]
    body = rest[end + 4:]
    if body.startswith("\n"):
        body = body[1:]
    return meta, body


def description_of(meta):
    match = re.search(r"^description:\s*(.*)$", meta, re.M)
    if not match:
        return None
    first = match.group(1)
    rest = meta[match.end():]
    if re.match(r">-?\s*$|\|-?\s*$", first):
        lines = []
        for line in rest.splitlines():
            if re.match(r"^[A-Za-z0-9_-]+:", line):
                break
            lines.append(line)
        return norm("\n".join(lines)) or None
    if first[:1] in "'\"" and len(first) >= 2 and first.endswith(first[:1]):
        return first[1:-1]
    if first.strip():
        return first.strip().strip('"').strip("'")
    lines = []
    for line in rest.splitlines():
        if re.match(r"^[A-Za-z0-9_-]+:", line):
            break
        lines.append(line)
    return norm("\n".join(lines)) or None


def check_skill_md(path):
    fails = []
    text = open(path).read()
    meta, body = frontmatter_and_body(text)
    body_lines = body.splitlines()
    if len(body_lines) > 500:
        fails.append(
            f"SKILL.md body is over 500 lines ({len(body_lines)}); move detail to references/"
        )
    folder = os.path.basename(os.path.dirname(os.path.abspath(path)))
    if meta is None:
        fails.append("SKILL.md name does not match the folder; add YAML frontmatter")
        fails.append("SKILL.md description must be 80 to 1024 characters")
        fails.append("SKILL.md description needs a when-to-use trigger")
        return fails
    name_match = re.search(r"^name:\s*[\"']?([A-Za-z0-9-]+)[\"']?\s*$", meta, re.M)
    name = name_match.group(1) if name_match else ""
    if name != folder:
        fails.append(f"SKILL.md name does not match the folder {folder}")
    desc = description_of(meta)
    if desc is None or not (80 <= len(desc) <= 1024):
        fails.append("SKILL.md description must be 80 to 1024 characters")
    if not desc or not TRIGGER.search(desc):
        fails.append("SKILL.md description needs a when-to-use trigger")
    return fails


def check_writing(path):
    """Checks the [script] rules in ../shared/writing-rules.md.

    Skips PRD quotes, code blocks, inline code and "- Bad:" counter-examples, which name a banned form on purpose.
    """
    fails = []
    fenced = False
    for n, raw in enumerate(open(path), 1):
        line = raw.rstrip("\n")
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        if fenced or line.strip().startswith(("Quote:", "- Bad:")):
            continue
        line = re.sub(r"`[^`]*`", "", line)
        low = line.lower()
        where = f"line {n}"
        if "—" in line or "–" in line:
            fails.append(f"{where} W1 long dash")
        if re.search("[‘’“”]", line):
            fails.append(f"{where} W3 curly quote")
        for p in CHATBOT:
            if p in low:
                fails.append(f"{where} W4 chatbot phrase: {p}")
        for w in PLAIN:
            if re.search(rf"\b{w}\w*", low):
                fails.append(f"{where} W5 plain word: {w}")
        for p in FILLER:
            if p in low:
                fails.append(f"{where} W6 filler: {p}")
        for p in FANCY_IS:
            if p in low:
                fails.append(f"{where} W20 say is: {p}")
        if NOT_JUST.search(low):
            fails.append(f"{where} W21 not just X but Y")
        for w in ABSTRACT_NOUNS:
            if re.search(rf"\b{w}s?\b", low):
                fails.append(f"{where} W22 abstract noun: {w}")
        for sent in sentences(re.sub(r"^[#>*\-\s]+", "", line)):
            if len(sent.split()) > 30:
                fails.append(f"{where} W9 sentence over 30 words; split it, keeping the articles (W11)")
            if fused_conditions(sent):
                fails.append(f"{where} W27 sentence joins 3 or more conditions with commas and and/or; use a list")
        if re.search(r"(→|->|=>)", line):
            fails.append(f"{where} W11 arrow in prose")
    if os.path.basename(path) == "SKILL.md":
        fails.extend(check_skill_md(path))
    report(f"writing: {path}", fails)
    return fails


FAILED = []


def report(label, fails):
    if fails:
        FAILED.append(label)
    print(f"{'FAIL' if fails else 'PASS'} {label}")
    for f in fails:
        print(f"  {f}")


if __name__ == "__main__":
    sys.exit(1 if check_writing(sys.argv[1]) else 0)
