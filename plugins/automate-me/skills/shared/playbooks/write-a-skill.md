# Write a skill

When you create or edit a `SKILL.md` in this plugin, run the writing check before you hand it over.

1. Draft or edit the `SKILL.md`.
2. From `plugins/automate-me/skills`, run `python3 shared/check_writing.py <path-to-SKILL.md>`.
3. If the check fails, fix the flagged lines and run it again.
4. Stop if it still fails. Do not hand over a skill that fails the check.

The same check runs on every `SKILL.md` in the test suite.
