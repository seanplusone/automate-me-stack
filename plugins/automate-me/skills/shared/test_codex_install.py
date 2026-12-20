"""Check that Codex CLI can find and install automate-me from this repo.

Run: python3 shared/test_codex_install.py

Codex CLI reads the Claude marketplace file .claude-plugin/marketplace.json and
loads skills from the plugin's skills/ folder. The test checks those files and
the install, update and remove code blocks under the README Codex heading.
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
README_HEADING = "### Install in Codex CLI"
README_BLOCKS = {
    "install": [
        f"codex plugin marketplace add seanplusone/{MARKETPLACE}",
        f"codex plugin add {PLUGIN}@{MARKETPLACE}",
    ],
    "update": [
        f"codex plugin marketplace upgrade {MARKETPLACE}",
        f"codex plugin remove {PLUGIN}@{MARKETPLACE}",
        f"codex plugin add {PLUGIN}@{MARKETPLACE}",
    ],
    "remove": [
        f"codex plugin remove {PLUGIN}@{MARKETPLACE}",
        f"codex plugin marketplace remove {MARKETPLACE}",
    ],
}


def codex_section(text):
    """Lines under the Codex heading, up to the next heading."""
    lines = text.splitlines()
    if README_HEADING not in lines:
        return None
    body = []
    for line in lines[lines.index(README_HEADING) + 1:]:
        if re.match(r"#{1,6}\s", line):
            break
        body.append(line.strip())
    return body


def code_blocks(lines):
    """Command lines of each fenced code block, in order."""
    blocks, current = [], None
    for line in lines:
        if line.startswith("```"):
            if current is None:
                current = []
            else:
                blocks.append(current)
                current = None
        elif current is not None:
            current.append(line)
    return blocks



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
section = codex_section(readme)
expect(f"README has heading: {README_HEADING}", section is not None)
blocks = code_blocks(section or [])
for index, (name, commands) in enumerate(README_BLOCKS.items()):
    found = blocks[index] if index < len(blocks) else None
    expect(f"README Codex {name} block is: {' ; '.join(commands)}", found == commands, f"found {found}")

if FAILS:
    for item in FAILS:
        print("FAIL:", item)
    sys.exit(1)
print("PASS codex install")
