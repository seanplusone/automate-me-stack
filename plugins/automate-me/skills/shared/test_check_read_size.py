"""Run: python3 shared/test_check_read_size.py [m1 m2 m3 m4 m5 m6]

With no ids, every group runs.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.path.join(PLUGIN, "..", ".."))
CHECK = os.path.join(HERE, "check_read_size.py")
HOOK = os.path.join(PLUGIN, "hooks", "read_size_hook.py")
HOOKS_JSON = os.path.join(PLUGIN, "hooks", "hooks.json")
DOC = os.path.join(ROOT, "docs", "big-reads.md")
FAILS = []
TMP = tempfile.mkdtemp()
CLEAN_ENV = {k: v for k, v in os.environ.items() if not k.startswith("READ_SIZE_")}


def expect(name, ok, detail=""):
    if not ok:
        FAILS.append(f"{name}: {detail}".rstrip(": "))


def write(name, lines, width=20):
    path = os.path.join(TMP, name)
    with open(path, "w", encoding="utf-8") as f:
        for n in range(lines):
            f.write(f"line {n:06d} " + "x" * width + "\n")
    return path


def run(args, stdin="", env=None):
    return subprocess.run([sys.executable, *args], input=stdin, capture_output=True,
                          text=True, timeout=30, env=env or CLEAN_ENV)


def hook(payload, env=None):
    return run([HOOK], json.dumps(payload), env)


def read_call(path, **extra):
    return {"hook_event_name": "PreToolUse", "tool_name": "Read",
            "tool_input": {"file_path": path, **extra}}


def bash_call(command, stdout, stderr=""):
    return {"hook_event_name": "PostToolUse", "tool_name": "Bash",
            "tool_input": {"command": command},
            "tool_response": {"stdout": stdout, "stderr": stderr, "interrupted": False}}


def text_of(result):
    return result.stdout + result.stderr


# done: m1
from check_read_size import check_output
expect("non-UTF8 output uses actual bytes", check_output(b"\xff", max_bytes=1) is None)
expect("UTF8 output over the limit", check_output("가", max_bytes=2) is not None)
utf = os.path.join(TMP, "slice.txt")
with open(utf, "wb") as f:
    f.write(b"x"*150000 + b"\n" + ("가"*13333+"\n").encode() + b"y"*40001)
for offset, status in ((1, 2), (2, 0), (3, 2), (4, 0)):
    expect(f"byte boundary at offset {offset}", hook(read_call(utf, offset=offset, limit=1)).returncode == status)
expect("line cap is inclusive", hook(bash_call("demo", "a\n"*400)).stdout.strip()=="")
expect("over the line cap", "401" in hook(bash_call("demo", "a\n"*401)).stdout)
expect("joined streams stay exact", "401" in hook(bash_call("demo", "a\n"*399+"b", "warning")).stdout)
expect("stdin counts original line endings", run([CHECK,"output","--max-bytes","2"],"a\r\n").returncode==2)
expect("zero limit reads nothing", hook(read_call(utf, limit=0)).returncode==0)

BIG = write("big.log", 1000)
SMALL = write("small.log", 20)
WIDE = write("wide.log", 10, width=10000)


expect("tilde-expanded input", hook(read_call("~/big.log"), dict(CLEAN_ENV, HOME=TMP)).returncode==2)
expect("integral JSON number", hook(read_call(BIG, offset=1.0)).returncode==2)
expect("uneven KB shows exact bytes", "40001 B" in hook(read_call(utf, offset=3, limit=1)).stderr)
event = bash_call("demo", "")
event["tool_response"] = {"output": "x"*40001}
expect("alternate Bash output", "Notice:" in hook(event).stdout)
expect("unrecognized event stays with host", hook({}).returncode==0)

expect("no fabricated byte between streams", hook(bash_call("demo", "a"*20000, "b"*20000)).stdout == "")
expect("count both streams over the limit", "40001 B" in hook(bash_call("demo", "a"*20000, "b"*20001)).stdout)
expect("trim numeric range", hook(read_call(BIG, limit="500 ")).returncode == 2)

def m1():
    # done: m1
    expect("m1 check_read_size.py exists", os.path.isfile(CHECK), CHECK)
    expect("m1 read_size_hook.py exists", os.path.isfile(HOOK), HOOK)
    r = run([CHECK, "file", BIG])
    expect("m1 script blocks a 1000-line file", r.returncode == 2, f"exit {r.returncode}")
    r = run([CHECK, "file", WIDE])
    expect("m1 script blocks a 10-line file of 100 KB by bytes", r.returncode == 2, f"exit {r.returncode}")
    r = run([CHECK, "file", BIG, "--offset", "1", "--limit", "900"])
    expect("m1 script blocks a 900-line slice", r.returncode == 2, f"exit {r.returncode}")
    r = run([CHECK, "file", BIG], env={**CLEAN_ENV, "READ_SIZE_MAX_LINES": "100"})
    expect("m1 READ_SIZE_MAX_LINES lowers the limit", r.returncode == 2, f"exit {r.returncode}")
    r = run([CHECK, "file", SMALL, "--max-lines", "10"])
    expect("m1 --max-lines lowers the limit", r.returncode == 2, f"exit {r.returncode}")
    r = hook(read_call(BIG))
    expect("m1 hook blocks a Read of a 1000-line file", r.returncode == 2, f"exit {r.returncode}")
    r = run([CHECK, "file", BIG, "--limit", "nope"])
    expect("m1 bad --limit is a usage error, exit 3", r.returncode == 3, f"exit {r.returncode}")
    with open(HOOKS_JSON, encoding="utf-8") as f:
        wiring = json.load(f)["hooks"]
    pre = json.dumps(wiring.get("PreToolUse", []))
    post = json.dumps(wiring.get("PostToolUse", []))
    expect("m1 hooks.json wires PreToolUse Read", '"Read"' in pre and "read_size_hook.py" in pre, pre)
    expect("m1 hooks.json wires PostToolUse Bash", '"Bash"' in post and "read_size_hook.py" in post, post)
    src = open(CHECK, encoding="utf-8").read()
    expect("m1 core script has no agent-specific code",
           not any(word in src for word in ("tool_input", "hook_event_name", "PreToolUse", "CLAUDE")))
    # done: m1


def m2():
    # done: m2
    for name, result in (("script", run([CHECK, "file", BIG])), ("hook", hook(read_call(BIG)))):
        msg = text_of(result).lower()
        expect(f"m2 {name} message names the file", "big.log" in msg, msg)
        expect(f"m2 {name} message gives the size", "1000" in msg, msg)
        expect(f"m2 {name} message names offset and limit", "offset" in msg and "limit" in msg, msg)
        expect(f"m2 {name} message names a targeted search", "search" in msg, msg)
        expect(f"m2 {name} message names a helper agent", "helper" in msg and "agent" in msg, msg)
        expect(f"m2 {name} message asks for a short summary", "summary" in msg, msg)
    # done: m2


def m3():
    # done: m3
    r = run([CHECK, "file", SMALL])
    expect("m3 script allows a 20-line file", r.returncode == 0, f"exit {r.returncode} {text_of(r)}")
    r = run([CHECK, "file", BIG, "--offset", "500", "--limit", "50"])
    expect("m3 script allows a 50-line slice of a big file", r.returncode == 0, f"exit {r.returncode} {text_of(r)}")
    r = run([CHECK, "file", BIG, "--offset", "901"])
    expect("m3 script measures the 100 lines left after the offset", r.returncode == 0, f"exit {r.returncode} {text_of(r)}")
    r = run([CHECK, "file", BIG, "--max-lines", "2000"])
    expect("m3 --max-lines raises the limit", r.returncode == 0, f"exit {r.returncode}")
    r = run([CHECK, "file", BIG], env={**CLEAN_ENV, "READ_SIZE_MAX_LINES": "2000"})
    expect("m3 READ_SIZE_MAX_LINES raises the limit", r.returncode == 0, f"exit {r.returncode}")
    r = run([CHECK, "file", os.path.join(TMP, "missing.log")])
    expect("m3 a missing file is left to the reader", r.returncode == 0, f"exit {r.returncode}")
    r = hook(read_call(SMALL))
    expect("m3 hook allows a Read of a small file", r.returncode == 0, f"exit {r.returncode} {text_of(r)}")
    r = hook(read_call(BIG, offset=500, limit=50))
    expect("m3 hook allows a Read with offset and limit", r.returncode == 0, f"exit {r.returncode} {text_of(r)}")
    r = run([HOOK], "not json")
    expect("m3 hook fails open on bad input", r.returncode == 0, f"exit {r.returncode}")
    # done: m3


def m4():
    # done: m4
    expect("m4 check_read_size.py exists", os.path.isfile(CHECK), CHECK)
    expect("m4 read_size_hook.py exists", os.path.isfile(HOOK), HOOK)
    big_out = open(BIG, encoding="utf-8").read()
    r = run([CHECK, "output"], big_out)
    msg = text_of(r).lower()
    expect("m4 script flags 1000 lines of shell output", r.returncode == 2, f"exit {r.returncode}")
    expect("m4 script output message points to the Read tool", "read tool" in msg, msg)
    expect("m4 script output message names offset and a helper agent",
           "offset" in msg and "helper" in msg and "summary" in msg, msg)
    r = run([CHECK, "output"], "ok\n" * 5)
    expect("m4 script allows 5 lines of shell output", r.returncode == 0, f"exit {r.returncode}")
    r = hook(bash_call("cat notes.txt", big_out))
    try:
        reply = json.loads(r.stdout)
    except ValueError:
        reply = {}
    reason = str(reply.get("reason", "")).lower()
    expect("m4 hook blocks big Bash output", r.returncode == 0 and reply.get("decision") == "block",
           f"exit {r.returncode} {r.stdout}")
    expect("m4 hook reason points to the Read tool and a helper agent",
           "read tool" in reason and "helper" in reason, reason)
    r = hook(bash_call("cat notes.txt", "", big_out))
    expect("m4 hook counts stderr too", '"block"' in r.stdout, r.stdout)
    r = hook(bash_call("cat " + BIG, "short\n"))
    expect("m4 hook measures output, not the command text", r.returncode == 0 and not r.stdout.strip(),
           f"exit {r.returncode} {r.stdout}")
    # done: m4


def m5():
    # done: m5
    expect("m5 docs/big-reads.md exists", os.path.isfile(DOC), DOC)
    doc = open(DOC, encoding="utf-8").read() if os.path.isfile(DOC) else ""
    low = doc.lower()
    expect("m5 doc has a top-down mermaid line", "```mermaid" in doc and "flowchart TD" in doc)
    expect("m5 doc says why big reads hurt", "context" in low)
    expect("m5 doc names offset and limit", "offset" in low and "limit" in low)
    expect("m5 doc names the helper agent option", "helper" in low and "summary" in low)
    expect("m5 doc says how to change the limit", "READ_SIZE_MAX_LINES" in doc and "READ_SIZE_MAX_BYTES" in doc)
    for name in ("README.md", "GUIDE.md"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        expect(f"m5 {name} links docs/big-reads.md", "(docs/big-reads.md)" in text)
    # done: m5


def m6():
    # done: m6
    for script in ("check_doc_skills.py", "check_writing.py"):
        r = run([os.path.join(HERE, script), DOC])
        expect(f"m6 {script} passes on docs/big-reads.md", r.returncode == 0, text_of(r).strip())
    # done: m6


GROUPS = {"m1": m1, "m2": m2, "m3": m3, "m4": m4, "m5": m5, "m6": m6}
for gid in sys.argv[1:] or list(GROUPS):
    try:
        GROUPS[gid]()
    except Exception as exc:  # a missing file or a crash fails the group
        FAILS.append(f"{gid} crashed: {type(exc).__name__}: {exc}")

if FAILS:
    print("FAIL test_check_read_size.py")
    for item in FAILS:
        print(f"  {item}")
    raise SystemExit(1)
print("PASS test_check_read_size.py")
