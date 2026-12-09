"""Run: python3 shared/test_skill_diet.py

Guards the skills diet: the top-level skill list, no stale names in docs,
and the moved content. Old score.md files are history and are not scanned.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(SKILLS, "..", "..", ".."))
FAILS = []

EXPECTED = {
    "breakdown", "check-palette", "decode-ask", "explain-doc",
    "open-pr", "outcome", "query-db", "review-pr",
    "review-prd", "setup", "split-pr", "verify-web", "working-rules",
    "start-project", "write-edd", "write-for",
}
REMOVED = ("brief-check", "review-prd-light", "write-for-pm", "write-for-engineer")
OLD_NAME = re.compile("|".join(re.escape(name) for name in REMOVED))
OLD_SLASH = re.compile(r"/automate-me:find-prd-collisions")
SLOT_LABELS = ("Before you start", "Goal", "Must-haves", "Output", "Verify", "If stuck")


def expect(name, ok, detail=""):
    if not ok:
        FAILS.append(f"{name}: {detail}".rstrip(": "))


def read(*parts):
    path = os.path.join(*parts)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def section(text, heading_pattern):
    """Return the body lines under the first heading that matches."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if re.match(r"#{1,6}\s+" + heading_pattern, line, re.I):
            body = []
            for later in lines[index + 1:]:
                if re.match(r"#{1,6}\s", later):
                    break
                body.append(later)
            return body
    return None


# done: m1
found = {
    name for name in os.listdir(SKILLS)
    if os.path.isfile(os.path.join(SKILLS, name, "SKILL.md"))
}
expect("top-level skill list", found == EXPECTED,
       f"extra {sorted(found - EXPECTED)}, missing {sorted(EXPECTED - found)}")
# done: m1
expect(
    "no top-level find-prd-collisions",
    not os.path.isfile(os.path.join(SKILLS, "find-prd-collisions", "SKILL.md")),
)
expect(
    "nested find-prd-collisions exists",
    os.path.isfile(os.path.join(
        SKILLS, "review-prd", "skills", "find-prd-collisions", "SKILL.md"
    )),
)

# done: m4
this_file = os.path.abspath(__file__)
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
    for filename in filenames:
        path = os.path.join(dirpath, filename)
        if filename == "score.md" or os.path.abspath(path) == this_file:
            continue
        try:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            match = OLD_NAME.search(line)
            if match:
                expect("stale skill name", False,
                       f"{os.path.relpath(path, ROOT)}:{lineno} names {match.group(0)}")

# done: m2
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
    for filename in filenames:
        path = os.path.join(dirpath, filename)
        if os.path.abspath(path) == this_file:
            continue
        try:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if OLD_SLASH.search(line):
                expect("stale slash command", False,
                       f"{os.path.relpath(path, ROOT)}:{lineno} names "
                       "/automate-me:find-prd-collisions")

# done: m4
slots = read(SKILLS, "outcome", "references", "slots.md")
expect("outcome/references/slots.md exists", slots is not None)
if slots is not None:
    for label in SLOT_LABELS:
        expect("slots.md slot", label.lower() in slots.lower(), f"missing {label}")
    expect("slots.md traps", "Adjective with no proof" in slots, "trap list is missing")
    expect("slots.md fix or ask", re.search(r"stop and ask", slots, re.I) is not None,
           "fix-or-ask rule is missing")
outcome = read(SKILLS, "outcome", "SKILL.md") or ""
expect("outcome links slots.md", "references/slots.md" in outcome)
expect("outcome handles a draft prompt", "draft prompt" in outcome.lower())

# done: m4
review = read(SKILLS, "review-prd", "SKILL.md") or ""
light = section(review, r"light")
expect("review-prd has a light section", light is not None)
if light is not None:
    body = [line for line in light if line.strip()]
    expect("light note length", 1 <= len(body) <= 5, f"{len(body)} lines")

# done: m3
playbook = read(SKILLS, "review-prd", "playbooks", "review-a-prd.md") or ""
review_readme = read(SKILLS, "review-prd", "README.md") or ""
expect("review-prd lists collisions as a sub-skill",
       "skills/find-prd-collisions" in review)
expect("playbook calls nested collisions",
       "skills/find-prd-collisions" in playbook)
expect("playbook drops old path", "../find-prd-collisions" not in playbook)
expect("review-prd README calls nested collisions",
       "skills/find-prd-collisions" in review_readme)
expect("review-prd README drops old path",
       "../find-prd-collisions" not in review_readme)

# done: m4
collisions = read(
    SKILLS, "review-prd", "skills", "find-prd-collisions", "SKILL.md"
) or ""
expect("find-prd-collisions points at review-prd light",
       "review-prd" in collisions and "light" in collisions.lower())

# done: m4
write_for = read(SKILLS, "write-for", "SKILL.md") or ""
expect("write-for name", re.search(r"^name: write-for$", write_for, re.M) is not None)
for voice in ("pm", "engineer"):
    expect(f"write-for loads {voice} voice", f"voices/{voice}.md" in write_for)
    expect(f"{voice} voice file exists",
           os.path.isfile(os.path.join(SKILLS, "shared", "voices", f"{voice}.md")))
expect("write-for runs the writing check", "check_writing.py" in write_for)

# done: m4, m5
readme = read(ROOT, "README.md") or ""
usage = section(readme, r"how to use")
expect("README has a How to use section", usage is not None)
if usage is not None:
    joined = "\n".join(usage)
    for command in ("/automate-me:outcome", "/automate-me:review-prd",
                    "/automate-me:write-for"):
        expect("README usage names", command in joined, command)
    expect("How to use does not name collisions command",
           "find-prd-collisions" not in joined)
guide = read(ROOT, "GUIDE.md") or ""
expect("GUIDE lists write-for", "/automate-me:write-for" in guide)
expect("README lists write-for", "`write-for`" in readme)
# done: m5
expect("README has no top-level collisions row",
       re.search(r"\|\s*`find-prd-collisions`\s*\|", readme) is None)
expect("README layout has no top-level collisions folder",
       re.search(r"^-\s*`find-prd-collisions/`", readme, re.M) is None)
expect("README layout describes collisions under review-prd",
       re.search(r"`review-prd/`.*collision", readme) is not None
       or "runs `find-prd-collisions`" in readme
       or "runs find-prd-collisions" in readme)

# done: m6
plugin = json.loads(read(ROOT, "plugins", "automate-me", ".claude-plugin", "plugin.json"))
market = json.loads(read(ROOT, ".claude-plugin", "marketplace.json"))
market_versions = {item.get("version") for item in market.get("plugins", [])}
expect("versions match", market_versions == {plugin["version"]},
       f"plugin {plugin['version']}, marketplace {sorted(market_versions)}")
expect("version above 0.18.0", tuple(int(n) for n in plugin["version"].split(".")) > (0, 18, 0),
       plugin["version"])

if FAILS:
    for item in FAILS:
        print("FAIL:", item)
    sys.exit(1)
print("PASS skill diet")
