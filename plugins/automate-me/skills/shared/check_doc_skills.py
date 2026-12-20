"""Checks that every skill named in docs exists under plugins/automate-me/skills.

Usage: python3 check_doc_skills.py <file> [<file> ...]

A skill name comes from `/automate-me:<name>` or a backticked name. The name must
match a folder with SKILL.md under this skills tree, including shared/skills/.
"""
import os
import re
import sys

SLASH_SKILL = re.compile(r"/automate-me:([A-Za-z0-9][A-Za-z0-9_-]*)")
BACKTICK = re.compile(r"`([^`\n]+)`")
HYPHEN_NAME = re.compile(r"^([a-z][a-z0-9]*(?:-[a-z0-9]+)+)/?$")
SKILLS_PATH = re.compile(r"^skills/([a-z][a-z0-9-]*)/?$")
BEFORE_NON_SKILL = re.compile(r"\b(?:plugin|marketplace)(?:\s+named)?[\s,]+$", re.I)
AFTER_NON_SKILL = re.compile(r"^\s+(?:plugin|marketplace)\b", re.I)


def find_skills(skills_root):
    skills = set()
    for root, _dirs, files in os.walk(skills_root):
        if "SKILL.md" in files:
            skills.add(os.path.basename(root))
    return skills


def check_text(text, skills_root):
    skills = find_skills(skills_root)
    fails = []
    fenced = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip("\n")
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        for match in SLASH_SKILL.finditer(line):
            name = match.group(1)
            if name not in skills:
                fails.append(f"line {lineno}: unknown skill {name}")
        if fenced:
            continue
        for match in BACKTICK.finditer(line):
            token = match.group(1).strip()
            if "/automate-me:" in token:
                continue
            skill_match = SKILLS_PATH.match(token)
            if skill_match:
                name = skill_match.group(1)
                if name not in skills:
                    fails.append(f"line {lineno}: unknown skill {name}")
                continue
            hyphen_match = HYPHEN_NAME.match(token)
            if not hyphen_match:
                continue
            before = line[: match.start()]
            after = line[match.end() :]
            if BEFORE_NON_SKILL.search(before) or AFTER_NON_SKILL.search(after):
                continue
            name = hyphen_match.group(1)
            if name not in skills:
                fails.append(f"line {lineno}: unknown skill {name}")
    return fails


def check_files(paths, skills_root):
    fails = []
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        for item in check_text(text, skills_root):
            fails.append(f"{path}: {item}")
    return fails


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip())
        return 2
    skills_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    fails = check_files(argv[1:], skills_root)
    if fails:
        print("FAIL doc skills")
        for item in fails:
            print(f"  {item}")
        return 1
    print("PASS doc skills: " + ", ".join(argv[1:]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
