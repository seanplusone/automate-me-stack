"""Block oversized file reads or command output, and name two options.

Usage:
  python3 check_read_size.py file <path> [--offset N] [--limit N] [--max-lines N] [--max-bytes N]
  python3 check_read_size.py output [--max-lines N] [--max-bytes N]

Defaults: 400 lines and 40000 bytes (overridden by READ_SIZE_MAX_LINES and
READ_SIZE_MAX_BYTES, or by --max-lines and --max-bytes).
Exits 0 to allow, 2 to block (message on stderr), or 3 on a usage error.
"""
import argparse
import os
import sys

DEFAULT_MAX_LINES = 400
DEFAULT_MAX_BYTES = 40000
BINARY_PROBE_BYTES = 8192

OPTIONS = (
    "Pick one:\n"
    "(a) Read only the part you need: Read with offset and limit, or a targeted search such as grep.\n"
    "(b) If a helper agent is authorized, have it read in small sections and return a short summary."
)


class UsageParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(3, f"{self.prog}: error: {message}\n")


def _format_bytes(num_bytes):
    if num_bytes >= 1000 and num_bytes % 1000 == 0:
        return f"{num_bytes // 1000} KB"
    return f"{num_bytes} B"


def _resolve_limit(value, env_name, default):
    if value is not None:
        return value
    raw = os.environ.get(env_name)
    if raw is not None and raw.strip() != "":
        try:
            parsed = int(raw.strip())
            if parsed >= 0:
                return parsed
        except ValueError:
            pass
    return default


def _file_message(name, lines, num_bytes, max_lines, max_bytes):
    return (
        f"Blocked: this read returns {lines} lines ({_format_bytes(num_bytes)}) of {name}. "
        f"The limit is {max_lines} lines or {_format_bytes(max_bytes)}.\n"
        f"{OPTIONS}"
    )


def _output_message(lines, num_bytes, max_lines, max_bytes):
    return (
        f"Notice: this command printed {lines} lines ({_format_bytes(num_bytes)}). "
        f"The limit is {max_lines} lines or {_format_bytes(max_bytes)}.\n"
        f"To read a file, use the Read tool, not a shell dump.\n"
        f"{OPTIONS}"
    )


def check_file(path, offset=None, limit=None, max_lines=None, max_bytes=None):
    """Return None to allow the slice of path, or a block message string."""
    line_cap = _resolve_limit(max_lines, "READ_SIZE_MAX_LINES", DEFAULT_MAX_LINES)
    byte_cap = _resolve_limit(max_bytes, "READ_SIZE_MAX_BYTES", DEFAULT_MAX_BYTES)
    start = 1 if offset is None or offset < 1 else offset
    lines = 0
    num_bytes = 0
    try:
        if limit == 0 or not os.path.isfile(path):
            return None
        with open(path, "rb") as f:
            if b"\x00" in f.read(BINARY_PROBE_BYTES):
                return None
            f.seek(0)
            # Count one physical line even if it takes many buffers. Stop at the
            # end of the slice before asking for any bytes from the next line.
            line_no = 1
            first_chunk = True
            while limit is None or line_no < start + limit:
                chunk = f.readline(65536)
                if not chunk:
                    break
                if line_no >= start:
                    lines += int(first_chunk)
                    num_bytes += len(chunk)
                first_chunk = chunk.endswith(b"\n")
                if first_chunk:
                    line_no += 1
    except OSError:
        return None
    if lines > line_cap or num_bytes > byte_cap:
        name = os.path.basename(path) or path
        return _file_message(name, lines, num_bytes, line_cap, byte_cap)
    return None


def check_output(text, max_lines=None, max_bytes=None, *, stderr=""):
    """Return None to allow text, or a block message string."""
    line_cap = _resolve_limit(max_lines, "READ_SIZE_MAX_LINES", DEFAULT_MAX_LINES)
    byte_cap = _resolve_limit(max_bytes, "READ_SIZE_MAX_BYTES", DEFAULT_MAX_BYTES)
    if text is None:
        text = ""
    raw = text if isinstance(text, bytes) else text.encode("utf-8")
    err = stderr if isinstance(stderr, bytes) else stderr.encode("utf-8")
    lines = len(raw.splitlines()) + len(err.splitlines())
    num_bytes = len(raw) + len(err)
    if lines > line_cap or num_bytes > byte_cap:
        return _output_message(lines, num_bytes, line_cap, byte_cap)
    return None


def _non_negative_int(value):
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid integer value: {value!r}") from exc
    if parsed < 0:
        raise argparse.ArgumentTypeError(f"must be >= 0: {value!r}")
    return parsed


def _positive_int(value):
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid integer value: {value!r}") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError(f"must be >= 1: {value!r}")
    return parsed


def _build_parser():
    parser = UsageParser(prog="check_read_size.py")
    sub = parser.add_subparsers(dest="mode", required=True)

    file_p = sub.add_parser("file", help="Check a file or line slice.")
    file_p.add_argument("path")
    file_p.add_argument("--offset", type=_positive_int, default=None)
    file_p.add_argument("--limit", type=_non_negative_int, default=None)
    file_p.add_argument("--max-lines", type=_non_negative_int, default=None)
    file_p.add_argument("--max-bytes", type=_non_negative_int, default=None)

    out_p = sub.add_parser("output", help="Check text piped on stdin.")
    out_p.add_argument("--max-lines", type=_non_negative_int, default=None)
    out_p.add_argument("--max-bytes", type=_non_negative_int, default=None)
    return parser


def main(argv=None):
    args = _build_parser().parse_args(argv)
    if args.mode == "file":
        msg = check_file(
            args.path,
            offset=args.offset,
            limit=args.limit,
            max_lines=args.max_lines,
            max_bytes=args.max_bytes,
        )
    else:
        msg = check_output(
            sys.stdin.buffer.read(),
            max_lines=args.max_lines,
            max_bytes=args.max_bytes,
        )
    if msg is not None:
        print(msg, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
