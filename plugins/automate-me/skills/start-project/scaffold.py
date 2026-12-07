#!/usr/bin/env python3
"""Scaffold a new project from a start-project preset.

Usage:
  python3 scaffold.py <target> --preset <name> --name <app-name> [--shared-state no|yes] [--presets-dir <dir>]
"""
import argparse
import json
import os
from pathlib import PurePath
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PRESETS_DIR = os.path.join(HERE, "presets")
VALID_NAME = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
DONE_MARKER = re.compile(r"^// done: ")


def last_component(path):
    """The path with trailing separators and trailing '.' parts removed, without resolving links."""
    parts = list(PurePath(path).parts)
    while len(parts) > 1 and parts[-1] == ".":
        parts.pop()
    return os.path.join(*parts)

def die(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    return 2


def copy_tree(src_root, dest_root, app_name, created):
    for dirpath, dirnames, filenames in os.walk(src_root):
        dirnames.sort()
        rel_dir = os.path.relpath(dirpath, src_root)
        target_dir = dest_root if rel_dir == "." else os.path.join(dest_root, rel_dir)
        os.makedirs(target_dir, exist_ok=True)
        for fname in sorted(filenames):
            src_path = os.path.join(dirpath, fname)
            out_name = ".gitignore" if fname == "gitignore" else fname
            dest_path = os.path.join(target_dir, out_name)
            rel_out = os.path.relpath(dest_path, dest_root).replace(os.sep, "/")
            with open(src_path, "rb") as f:
                raw = f.read()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                with open(dest_path, "wb") as f:
                    f.write(raw)
            else:
                lines = text.splitlines(keepends=True)
                if lines and DONE_MARKER.match(lines[0]):
                    text = "".join(lines[1:])
                text = text.replace("__APP_NAME__", app_name)
                with open(dest_path, "w", encoding="utf-8") as f:
                    f.write(text)
            created.add(rel_out)


def merge_shared_dependencies(target, preset_meta):
    extra_deps = preset_meta.get("shared_state", {}).get("dependencies", {})
    if not extra_deps:
        return
    manifest = preset_meta["manifest"]
    manifest_file = manifest.get("file")
    deps_key = manifest.get("deps_key")
    if not manifest_file or not deps_key or not manifest_file.endswith(".json"):
        return
    manifest_path = os.path.join(target, manifest_file)
    if not os.path.isfile(manifest_path):
        return
    with open(manifest_path, encoding="utf-8") as f:
        data = json.load(f)
    deps = data.get(deps_key)
    if not isinstance(deps, dict):
        deps = {}
    deps.update(extra_deps)
    data[deps_key] = dict(sorted(deps.items()))
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Scaffold a new project from a preset.")
    parser.add_argument("target", help="Target directory (must be new or empty).")
    parser.add_argument("--preset", required=True, help="Preset name under presets/.")
    parser.add_argument("--name", required=True, help="Name for the new app.")
    parser.add_argument(
        "--shared-state",
        default="no",
        help="Include shared client state overlay: no or yes (default: no).",
    )
    parser.add_argument(
        "--presets-dir",
        default=PRESETS_DIR,
        help="Directory containing preset folders (default: presets/ beside this script).",
    )
    args = parser.parse_args(argv)

    if args.shared_state not in ("no", "yes"):
        return die(f"invalid --shared-state value {args.shared_state!r}; expected 'no' or 'yes'")

    if not VALID_NAME.fullmatch(args.name):
        return die(
            f"invalid --name {args.name!r}; use lowercase letters, digits, -, ., _ and start with a letter or digit"
        )

    if os.sep in args.preset or "/" in args.preset or args.preset in ("", ".", ".."):
        return die(f"invalid --preset {args.preset!r}")

    preset_dir = os.path.join(args.presets_dir, args.preset)
    preset_json = os.path.join(preset_dir, "preset.json")
    base_dir = os.path.join(preset_dir, "base")
    if not os.path.isdir(preset_dir) or not os.path.isfile(preset_json) or not os.path.isdir(base_dir):
        return die(f"preset not found: {args.preset}")

    with open(preset_json, encoding="utf-8") as f:
        preset_meta = json.load(f)

    manifest = preset_meta.get("manifest")
    if not isinstance(manifest, dict) or not isinstance(manifest.get("file"), str) or not manifest["file"]:
        return die(f"preset {args.preset!r} has no manifest block")

    target = args.target
    if os.path.islink(last_component(target)):
        return die(f"target path is a symlink: {target}")
    if os.path.exists(target):
        if not os.path.isdir(target):
            return die(f"target exists and is not a directory: {target}")
        if os.listdir(target):
            return die(f"target directory is not empty: {target}")
    else:
        os.makedirs(target, exist_ok=True)

    created = set()
    copy_tree(base_dir, target, args.name, created)

    if args.shared_state == "yes":
        overlay_dir = os.path.join(preset_dir, "shared-state")
        if os.path.isdir(overlay_dir):
            copy_tree(overlay_dir, target, args.name, created)
        merge_shared_dependencies(target, preset_meta)

    for rel in sorted(created):
        print(rel)
    print(f"SCAFFOLD: OK {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
