"""Check which changed tests prove the brief's Done and which affected tests ran.

Usage: python3 check/check_test_map.py <brief.md> <base> [--proof <out dir>]
Exit 0 for a pass, 1 for blocking findings, or 2 for an input or git error.
"""
import argparse
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tomllib

sys.dont_write_bytecode = True
from check_brief import RULE_ID, VERIFY_ID, parse
from check_test_edits import is_test

MARKER = re.compile(r"^\s*(?:#+|//+|--|;+|%+|/\*+)\s*done:\s*([A-Za-z][A-Za-z0-9_-]*(?:\s*,\s*[A-Za-z][A-Za-z0-9_-]*)*)")
TEST_CONFIG = ".automate-me/tests.toml"


def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, check=True,
    ).stdout


def brief_ids(path):
    slots, _, _ = parse(path.read_text(encoding="utf-8"))
    if "Must-haves" not in slots:
        raise ValueError(f"{path} has no Must-haves slot")
    ids = dict.fromkeys(match[1] for item in slots["Must-haves"]
                        if (match := RULE_ID.match(item)))
    commands = {}
    for item in slots.get("Verify", []):
        match = VERIFY_ID.match(item)
        if match and (command := re.search(r"`([^`]*)`", match[2])):
            commands[match[1]] = command[1]
    return {rule_id: commands.get(rule_id, "") for rule_id in ids}


def names_changed_test(command, changed_tests):
    for token in command.split():
        token = token.strip("'\":;&|()<>").removeprefix("./")
        if token and not any(char in token for char in "*?[") and is_test(os.path.basename(token)):
            if any(path == token or path.endswith("/" + token) for path in changed_tests):
                return True
    return False


def marker_ids(root, base, path):
    patch = git("--literal-pathspecs", "diff", "-U0", "--no-color", "--no-ext-diff",
                base, "--", path, cwd=root).decode("utf-8", errors="replace")
    ids = {}
    for line in patch.split("\n"):
        if line.startswith("+") and not line.startswith("+++"):
            if match := MARKER.match(line[1:]):
                ids.update(dict.fromkeys(rule_id.strip() for rule_id in match[1].split(",")))
    return ids


def map_findings(rules, test_markers):
    for path, ids in test_markers.items():
        if not ids:
            yield (f"WARNING: {path} names no Done id with a done: marker; something may be wrong. "
                   "Add done: <id> for the Must-have it proves.")
    proved = set()
    for path, ids in test_markers.items():
        proved.update(ids)
        for rule_id in ids:
            if rule_id not in rules:
                yield f"FLAG: {path} names unknown Done id {rule_id}; fix the marker or add the id to the brief."
    for rule_id, command in rules.items():
        if rule_id not in proved and names_changed_test(command, test_markers):
            yield f"FLAG: {rule_id} has no proving test; add done: {rule_id} to the test that proves it."


def test_commands(root):
    try:
        with (root / TEST_CONFIG).open("rb") as config:
            data = tomllib.load(config)
    except OSError:
        return None, None, f"no {TEST_CONFIG}"
    except (tomllib.TOMLDecodeError, UnicodeDecodeError):
        return None, None, f"{TEST_CONFIG} is not valid TOML"

    related, full = (data.get(key) for key in ("related", "full"))
    if not isinstance(full, str) or not full.strip():
        full = None
    if not isinstance(related, str) or not related.strip():
        return None, full, f"no related command in {TEST_CONFIG}"
    return related, full, None


def related_tests(root, command, sources):
    try:
        result = subprocess.run(
            f"{command} {shlex.join(sources)}", shell=True, cwd=root,
            timeout=300, capture_output=True, text=True, errors="replace",
        )
    except subprocess.TimeoutExpired:
        return set(), "related command timed out"
    if result.returncode:
        return set(), f"related command failed with exit {result.returncode}"
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}, None


def affected_findings(root, sources, changed_tests, proof):
    related, full, reason = test_commands(root)
    if sources:
        if reason is None:
            tests, reason = related_tests(root, related, sources)
        if reason is not None:
            yield f"affected: full suite ({reason})"
            if proof is not None and full is None:
                yield (f"WARNING: no full command in {TEST_CONFIG}, so the proof cannot show the full suite ran. "
                       f"Add a full key to {TEST_CONFIG}.")
        else:
            affected = sorted(tests.difference(changed_tests))
            for path in affected:
                yield f"affected: {path}"
            if proof is not None:
                for path in affected:
                    if not any(path in output for output in proof):
                        yield f"FLAG: affected test {path} is not in the proof; run it and add its output to the proof."

    if proof is not None and full is not None and not any(full in output for output in proof):
        yield (f"FLAG: the proof does not show the full suite command: {full}; "
               "run it and add its output to the proof.")


def read_proof(directory):
    if not directory.is_dir():
        raise ValueError(f"proof directory does not exist: {directory}")
    return [path.read_text(encoding="utf-8", errors="replace")
            for path in directory.glob("verify-*.txt") if path.is_file()]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("brief", type=Path)
    parser.add_argument("base")
    parser.add_argument("--proof", type=Path)
    args = parser.parse_args()

    try:
        rules = brief_ids(args.brief)
        proof = read_proof(args.proof) if args.proof is not None else None
        root = Path(os.fsdecode(git("rev-parse", "--show-toplevel")).rstrip("\n"))
        base = git("rev-parse", "--verify", "--end-of-options",
                   f"{args.base}^{{commit}}", cwd=root).decode("ascii").strip()
        changed = git("diff", "--name-only", "--no-renames", "--diff-filter=AM",
                      "-z", base, "--", cwd=root)
        paths = os.fsdecode(changed).split("\0")[:-1]
        test_markers = {path: marker_ids(root, base, path) for path in paths if is_test(path)}
        sources = [path for path in paths if path not in test_markers]
        findings = list(map_findings(rules, test_markers))
        if sources or proof is not None:
            findings.extend(affected_findings(root, sources, test_markers, proof))
    except (OSError, ValueError, subprocess.CalledProcessError) as err:
        reason = os.fsdecode(err.stderr).strip() if isinstance(err, subprocess.CalledProcessError) else str(err)
        print("ERROR: " + " ".join((reason or str(err)).splitlines()), file=sys.stderr)
        return 2

    for line in findings:
        print(line)
    blocking = sum(line.startswith("FLAG: ") for line in findings)
    print(f"FAIL test map: {blocking} blocking" if blocking else "PASS test map")
    return int(bool(blocking))


if __name__ == "__main__":
    sys.exit(main())
