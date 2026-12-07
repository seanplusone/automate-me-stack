#!/usr/bin/env python3
"""Check that a scaffolded project matches its preset structure.

Usage:
  python3 check/check_kickoff.py <project-dir> --preset <name> [--shared-state no|yes] [--presets-dir <dir>]
"""
import argparse
import fnmatch
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
PRESETS_DIR = os.path.join(SKILL, "presets")


def die(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    return 2


def matches_any(filename, globs):
    return any(fnmatch.fnmatch(filename, pat) for pat in globs)


def find_test_beside_code(project_dir, root_rel, test_globs, skip_dirs):
    search_root = os.path.join(project_dir, root_rel)
    if not os.path.isdir(search_root):
        return None
    skip = set(skip_dirs)
    for dirpath, dirnames, filenames in os.walk(search_root):
        dirnames[:] = sorted(d for d in dirnames if d not in skip)
        tests = sorted(f for f in filenames if matches_any(f, test_globs))
        if not tests:
            continue
        non_tests = [
            f
            for f in filenames
            if not matches_any(f, test_globs)
            and not f.startswith(".")
            and not f.lower().endswith(".md")
        ]
        if non_tests:
            return os.path.relpath(os.path.join(dirpath, tests[0]), project_dir).replace(os.sep, "/")
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Verify a project kickoff layout against a preset.")
    parser.add_argument("project_dir", help="Project directory to check.")
    parser.add_argument("--preset", required=True, help="Preset name under presets/.")
    parser.add_argument(
        "--shared-state",
        default="no",
        help="Check shared client state requirements too: no or yes (default: no).",
    )
    parser.add_argument(
        "--presets-dir",
        default=PRESETS_DIR,
        help="Directory containing preset folders (default: presets/ in the skill folder).",
    )
    args = parser.parse_args(argv)

    if args.shared_state not in ("no", "yes"):
        return die(f"invalid --shared-state value {args.shared_state!r}; expected 'no' or 'yes'")

    if not os.path.isdir(args.project_dir):
        return die(f"project directory not found: {args.project_dir}")

    if os.sep in args.preset or "/" in args.preset or args.preset in ("", ".", ".."):
        return die(f"invalid --preset {args.preset!r}")

    preset_json = os.path.join(args.presets_dir, args.preset, "preset.json")
    if not os.path.isfile(preset_json):
        return die(f"preset not found: {args.preset}")

    with open(preset_json, encoding="utf-8") as f:
        meta = json.load(f)

    manifest = meta.get("manifest")
    if not isinstance(manifest, dict) or not isinstance(manifest.get("file"), str) or not manifest["file"]:
        return die(f"preset {args.preset!r} has no manifest block")

    manifest_file = manifest["file"]
    scripts_key = manifest.get("scripts_key")
    skip_dirs = set(manifest.get("skip_dirs", []))

    shared = meta.get("shared_state", {}) if args.shared_state == "yes" else {}
    required_dirs = list(meta.get("required_dirs", [])) + list(shared.get("required_dirs", []))
    required_files = list(meta.get("required_files", [])) + list(shared.get("required_files", []))
    required_scripts = list(meta.get("scripts", []))
    tests_beside = meta.get("tests_beside", "src")
    test_globs = list(meta.get("test_globs", []))

    fails = 0

    def report(ok, what, detail=""):
        nonlocal fails
        if ok:
            print(f"PASS {what}" + (f": {detail}" if detail else ""))
        else:
            fails += 1
            print(f"FAIL {what}" + (f": {detail}" if detail else ""))

    for rel in required_dirs:
        ok = os.path.isdir(os.path.join(args.project_dir, rel))
        report(ok, f"folder {rel}", "" if ok else "missing")

    for rel in required_files:
        ok = os.path.isfile(os.path.join(args.project_dir, rel))
        report(ok, f"file {rel}", "" if ok else "missing")

    manifest_path = os.path.join(args.project_dir, manifest_file)
    scripts = {}
    manifest_error = ""
    if os.path.isfile(manifest_path):
        try:
            with open(manifest_path, encoding="utf-8") as f:
                manifest_data = json.load(f)
            raw_scripts = manifest_data.get(scripts_key) if scripts_key else None
            if isinstance(raw_scripts, dict):
                scripts = raw_scripts
            else:
                manifest_error = f"{manifest_file} has no {scripts_key} object"
        except (OSError, ValueError) as exc:
            manifest_error = f"could not read {manifest_file} ({exc})"
    else:
        manifest_error = f"{manifest_file} is missing"

    for name in required_scripts:
        val = scripts.get(name)
        ok = isinstance(val, str) and bool(val.strip())
        report(ok, f"script {name}", "" if ok else (manifest_error or f"missing from {manifest_file}"))

    found_test = find_test_beside_code(args.project_dir, tests_beside, test_globs, skip_dirs)
    if found_test:
        report(True, "test beside the code", found_test)
    else:
        globs_str = ", ".join(test_globs)
        report(
            False,
            "test beside the code",
            f"no file matching {globs_str} next to a source file under {tests_beside}",
        )

    if fails:
        print(f"KICKOFF: FAIL ({fails})")
        return 1
    print("KICKOFF: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
