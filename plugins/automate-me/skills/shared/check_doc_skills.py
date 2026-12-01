"""Checks that every skill named in docs exists under plugins/automate-me/skills.

Usage: python3 check_doc_skills.py <file> [<file> ...]

A skill name comes from `/automate-me:<name>` or a backticked name. The name must
match a folder with SKILL.md under this skills tree, including shared/skills/.
"""
import os
import sys


def check_text(text, skills_root):
    # Stub for tests first. The planted-name case must fail until the build fills this in.
    return []


def check_files(paths, skills_root):
    fails = []
    for path in paths:
        text = open(path, encoding="utf-8").read()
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
