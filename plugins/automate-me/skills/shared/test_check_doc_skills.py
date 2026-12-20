"""Run: python3 shared/test_check_doc_skills.py"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_doc_skills import check_files, check_text  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
README = os.path.join(ROOT, "README.md")
GUIDE = os.path.join(ROOT, "GUIDE.md")
FAILS = []

# done: m5
PLANTED = "Use `/automate-me:not-a-real-skill` before the run.\n"


def expect(name, ok, detail=""):
    if not ok:
        FAILS.append(f"{name}: {detail}".rstrip(": "))


found = check_text(PLANTED, SKILLS)
expect(
    "a planted bad skill name fails",
    any("not-a-real-skill" in item for item in found),
    f"wanted a failure naming not-a-real-skill, got {found}",
)

found = check_text("Use `/automate-me:outcome` on a ramble.\n", SKILLS)
expect("a named skill that exists passes", not found, f"got {found}")

found = check_files([README, GUIDE], SKILLS)
expect("README.md and GUIDE.md name only skills that exist", not found, f"got {found}")

# done: m5
if FAILS:
    print("FAIL test_check_doc_skills.py")
    for item in FAILS:
        print(f"  {item}")
    raise SystemExit(1)
print("PASS test_check_doc_skills.py")
