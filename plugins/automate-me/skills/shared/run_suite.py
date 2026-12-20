"""Run setup.sh, check_shared.py, and every skill test in the repo.

Usage: python3 run_suite.py [--root DIR] [--timeout SECONDS]
"""
import argparse
import math
import os
import signal
import subprocess
import sys

DEFAULT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
DEFAULT_TIMEOUT = 900
SKIP_DIRS = {".git", "__pycache__"}


def classify(returncode, output, timed_out, timeout, missing=False):
    if missing:
        return "FAIL", "missing file"
    if timed_out:
        return "FAIL", f"timeout after {timeout:g}s"
    if returncode != 0:
        return "FAIL", f"exit {returncode}"
    for line in output.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("SKIP"):
            return "SKIP", stripped[len("SKIP"):].lstrip(" :").rstrip()
    return "ok", ""


def run_step(cmd, cwd, timeout, check_file=None):
    if check_file is not None and not os.path.isfile(check_file):
        status, reason = classify(None, "", False, timeout, missing=True)
        return status, reason, ""
    try:
        # Start a new session so a timeout kills the child's whole process group.
        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            start_new_session=True,
        )
    except OSError as exc:
        return "FAIL", str(exc), ""

    timed_out = False
    try:
        output, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        output, _ = proc.communicate()
    output = output or ""
    status, reason = classify(proc.returncode, output, timed_out, timeout)
    return status, reason, output


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run setup.sh, check_shared.py, and every skill test.")
    parser.add_argument("--root", default=DEFAULT_ROOT, help="Repository root directory.")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="Per-step timeout in seconds.")
    args = parser.parse_args(argv)

    root = os.path.abspath(args.root)
    skills = os.path.join(root, "plugins", "automate-me", "skills")
    if not os.path.isdir(root) or not os.path.isdir(skills):
        parser.error(f"invalid --root (missing plugins/automate-me/skills): {args.root}")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be a positive number")

    setup_path = os.path.join(root, "setup.sh")
    check_shared_path = os.path.join(skills, "shared", "check_shared.py")
    steps = [
        ("setup.sh", ["sh", "setup.sh"], root, setup_path),
        ("check_shared.py", [sys.executable, check_shared_path, skills], root, check_shared_path),
    ]
    test_steps = []
    for dirpath, dirnames, filenames in os.walk(skills):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in filenames:
            if fname.startswith("test_") and fname.endswith(".py"):
                full = os.path.join(dirpath, fname)
                rel = os.path.relpath(full, skills).replace(os.sep, "/")
                test_steps.append((rel, [sys.executable, fname], dirpath, full))
    test_steps.sort(key=lambda item: item[0])
    steps.extend(test_steps)

    summary_lines = []
    failed = 0
    skipped = 0
    for name, cmd, cwd, check_file in steps:
        status, reason, output = run_step(cmd, cwd, args.timeout, check_file)
        line = f"ok {name}" if status == "ok" else f"{status} {name}: {reason}"
        print(line, flush=True)
        if status == "FAIL":
            failed += 1
            for tail in output.splitlines()[-20:]:
                print(f"  {tail}", flush=True)
        elif status == "SKIP":
            skipped += 1
        summary_lines.append(line)

    print("=== summary ===")
    for line in summary_lines:
        print(line)
    print(f"suite: {len(steps)} steps, {failed} failed, {skipped} skipped")
    print("SUITE: FAIL" if failed else "SUITE: PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
