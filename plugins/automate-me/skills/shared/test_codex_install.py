"""Check that Codex CLI can find and install automate-me from this repo.

Run: python3 shared/test_codex_install.py

Codex CLI reads the Claude marketplace file .claude-plugin/marketplace.json and
loads skills from the plugin's skills/ folder. The test checks those files and
the Codex install steps in README.md.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
FAILS = []

MARKETPLACE = "automate-me-stack"
PLUGIN = "automate-me"
README_COMMANDS = [
    f"codex plugin marketplace add seanplusone/{MARKETPLACE}",
    f"codex plugin add {PLUGIN}@{MARKETPLACE}",
    f"codex plugin marketplace upgrade {MARKETPLACE}",
    f"codex plugin remove {PLUGIN}@{MARKETPLACE}",
    f"codex plugin marketplace remove {MARKETPLACE}",
]


def expect(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'} {name}")
    if not ok:
        FAILS.append(f"{name}: {detail}".rstrip(": "))


def load_json(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


market = load_json(os.path.join(ROOT, ".claude-plugin", "marketplace.json"))
expect("marketplace file .claude-plugin/marketplace.json loads", isinstance(market, dict))
market = market if isinstance(market, dict) else {}
expect("marketplace name is automate-me-stack", market.get("name") == MARKETPLACE, repr(market.get("name")))

entries = [p for p in market.get("plugins", []) if isinstance(p, dict) and p.get("name") == PLUGIN]
expect("marketplace lists automate-me", len(entries) == 1, f"{len(entries)} entries")
source = entries[0].get("source") if entries else None
expect("automate-me source is a local path", isinstance(source, str) and source.startswith("./"), repr(source))
plugin_dir = os.path.join(ROOT, source) if isinstance(source, str) else ""
expect("automate-me source folder exists", bool(plugin_dir) and os.path.isdir(plugin_dir), repr(source))

skills_dir = os.path.join(plugin_dir, "skills") if plugin_dir else ""
skills = []
if skills_dir and os.path.isdir(skills_dir):
    skills = [n for n in os.listdir(skills_dir) if os.path.isfile(os.path.join(skills_dir, n, "SKILL.md"))]
expect("plugin skills/ folder holds skills", len(skills) > 0, skills_dir)

manifest = load_json(os.path.join(plugin_dir, ".claude-plugin", "plugin.json")) if plugin_dir else None
expect("plugin manifest name is automate-me", isinstance(manifest, dict) and manifest.get("name") == PLUGIN)

try:
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        readme = handle.read()
except OSError:
    readme = ""
for command in README_COMMANDS:
    expect(f"README has: {command}", re.search(r"^\s*" + re.escape(command) + r"\s*$", readme, re.M) is not None)

if FAILS:
    for item in FAILS:
        print("FAIL:", item)
    sys.exit(1)
print("PASS codex install")
