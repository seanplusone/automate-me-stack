"""Claude Code hook adapter for check_read_size.py.

Reads hook JSON from stdin and fails open (exit 0, no output) on bad input or
other tools.
"""
import json
import os
import re
import sys

SHARED = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "shared")
)
if SHARED not in sys.path:
    sys.path.insert(0, SHARED)

from check_read_size import check_file, check_output  # noqa: E402

DEFAULT_READ_LIMIT = 2000
_INT_RE = re.compile(r"-?[0-9]+")


def _parse_optional_int(value):
    if value is None:
        return None, True
    if isinstance(value, bool):
        return None, False
    if isinstance(value, int):
        return value, True
    if isinstance(value, str) and _INT_RE.fullmatch(value):
        return int(value), True
    return None, False


def _extract_response_text(response):
    if isinstance(response, str):
        return response
    if isinstance(response, dict):
        parts = []
        for key in ("stdout", "stderr"):
            val = response.get(key)
            if isinstance(val, str) and val:
                parts.append(val)
        if len(parts) == 2 and not parts[0].endswith("\n"):
            return parts[0] + "\n" + parts[1]
        return "".join(parts)
    return None


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(payload, dict):
        return 0

    event = payload.get("hook_event_name")
    tool = payload.get("tool_name")

    try:
        if event == "PreToolUse" and tool == "Read":
            tool_input = payload.get("tool_input")
            if not isinstance(tool_input, dict):
                return 0
            file_path = tool_input.get("file_path")
            if not isinstance(file_path, str) or not file_path:
                return 0
            offset, ok_offset = _parse_optional_int(tool_input.get("offset"))
            limit, ok_limit = _parse_optional_int(tool_input.get("limit"))
            if not ok_offset or not ok_limit:
                return 0
            if (offset is not None and offset < 0) or (limit is not None and limit < 0):
                return 0
            if limit is None:
                limit = DEFAULT_READ_LIMIT
            msg = check_file(file_path, offset=offset, limit=limit)
            if msg is not None:
                print(msg, file=sys.stderr)
                return 2
            return 0

        if event == "PostToolUse" and tool == "Bash":
            text = _extract_response_text(payload.get("tool_response"))
            if text is None:
                return 0
            msg = check_output(text)
            if msg is not None:
                print(json.dumps({"decision": "block", "reason": msg}))
            return 0
    except Exception:
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
