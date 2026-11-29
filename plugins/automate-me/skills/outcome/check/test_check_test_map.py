"""Run: python3 check/test_check_test_map.py"""
import json
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "check_test_map.py"
FIXTURES = HERE / "fixtures/test-map"
CART = "tests/test_cart.py"
CART_TEST = "def test_cart():\n    assert 1 + 1 == 2\n"


def git(repo, *args):
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True, timeout=20,
    ).stdout.strip()


def write(repo, path, content):
    file = repo / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content, encoding="utf-8")


def init(repo, **files):
    git(repo, "init", "-q")
    for path, content in {"README.md": "# Shop\n", **files}.items():
        write(repo, path, content)
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t",
        "-c", "commit.gpgsign=false", "commit", "-qm", "Base")
    return git(repo, "rev-parse", "HEAD")


def expect(repo, brief, base, *lines, code=0, proof=False):
    if not SCRIPT.is_file():
        raise AssertionError(f"missing {SCRIPT.name}")

    args = ["--proof", str(repo / "proof")] if proof else []
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(FIXTURES / brief), base, *args],
        cwd=repo, capture_output=True, text=True, timeout=20,
    )
    output = proc.stdout + proc.stderr
    if code == 2:
        actual = output.splitlines()
        matches = len(actual) == 1 and actual[0].startswith("ERROR: ")
        expected = "one ERROR line"
    else:
        blocking = sum(line.startswith("FLAG: ") for line in lines)
        summary = f"FAIL test map: {blocking} blocking" if blocking else "PASS test map"
        expected = [*lines, summary]
        matches = proc.stdout.splitlines() == expected
    if proc.returncode != code or not matches or "Traceback" in output:
        raise AssertionError(
            f"expected exit {code} with {expected!r}, got exit {proc.returncode}: {output!r}"
        )


def add_cart_test(repo, marker=""):
    write(repo, CART, marker + CART_TEST)
    git(repo, "add", CART)


def unmapped(repo):
    # done: m2
    base = init(repo)
    add_cart_test(repo)
    expect(
        repo, "docs.md", base,
        f"WARNING: {CART} names no Done id with a done: marker; something may be wrong. "
        "Add done: <id> for the Must-have it proves.",
    )
    write(repo, CART, "# done: m1\n" + CART_TEST)
    expect(repo, "docs.md", base)


def unknown_id(repo):
    # done: m3
    base = init(repo)
    add_cart_test(repo, "# done: m99\n")
    expect(repo, "docs.md", base, f"FLAG: {CART} names unknown Done id m99; fix the marker or add the id to the brief.", code=1)


def no_proving_test(repo):
    # done: m4
    base = init(repo, **{CART: "# done: m1\n" + CART_TEST})
    write(repo, CART, "# done: m1\n" + CART_TEST.replace("1 + 1", "2 - 0"))
    expect(
        repo, "cart.md", base,
        f"WARNING: {CART} names no Done id with a done: marker; something may be wrong. "
        "Add done: <id> for the Must-have it proves.",
        "FLAG: m1 has no proving test; add done: m1 to the test that proves it.",
        code=1,
    )
    write(repo, CART, "# done: m1, m2\n" + CART_TEST)
    expect(repo, "cart.md", base)


def change_price(repo, config=None):
    imports = {
        "src/a.py": [],
        "src/b.py": ["src/a.py"],
        "tests/test_b.py": ["src/b.py"],
        "tests/test_other.py": [],
        "tests/test_a_names.py": [],
    }
    files = {
        "src/a.py": "price = 1\n",
        "src/b.py": "from src.a import price\n",
        "tests/test_b.py": "from src.b import price\n",
        "tests/test_other.py": "quantity = 1\n",
        "tests/test_a_names.py": 'name = "a"\n',
        "imports.json": json.dumps(imports),
    }
    if config is not None:
        files[".automate-me/tests.toml"] = config
    base = init(repo, **files)
    write(repo, "src/a.py", "price = 2\n")
    return base


def related_config():
    command = shlex.join([sys.executable, str(FIXTURES / "fake_related.py")])
    return f"related = {json.dumps(command)}\n"


def affected(repo):
    # done: m5
    base = change_price(repo, related_config())
    line = "affected: tests/test_b.py"
    expect(repo, "docs.md", base, line)
    write(repo, "proof/verify-1.txt", "Shop heading verified\n")
    expect(
        repo, "docs.md", base, line,
        "FLAG: affected test tests/test_b.py is not in the proof; "
        "run it and add its output to the proof.",
        code=1, proof=True,
    )
    write(repo, "proof/verify-2.txt", "tests/test_b.py passed\n")
    expect(repo, "docs.md", base, line, proof=True)


def fallback(repo):
    # done: m10
    base = change_price(repo)
    expect(repo, "docs.md", base, "affected: full suite (no .automate-me/tests.toml)")
    write(repo, ".automate-me/tests.toml", 'related = "false"\nfull = "make test-all"\n')
    line = "affected: full suite (related command failed with exit 1)"
    expect(repo, "docs.md", base, line)
    write(repo, "proof/verify-1.txt", "make test\n")
    expect(
        repo, "docs.md", base, line,
        "FLAG: the proof does not show the full suite command: make test-all; run it and add its output to the proof.",
        code=1, proof=True,
    )
    write(repo, "proof/verify-1.txt", "make test-all\n")
    expect(repo, "docs.md", base, line, proof=True)


def full_declared(repo):
    # done: m10
    base = change_price(repo, related_config() + 'full = "make test-all"\n')
    line = "affected: tests/test_b.py"
    write(repo, "proof/verify-1.txt", "tests/test_b.py passed\n")
    write(repo, "proof/verify-2.txt", "make test-all\n")
    expect(repo, "docs.md", base, line, proof=True)
    (repo / "proof/verify-2.txt").unlink()
    expect(
        repo, "docs.md", base, line,
        "FLAG: the proof does not show the full suite command: make test-all; run it and add its output to the proof.",
        code=1, proof=True,
    )


def complete(repo):
    # done: m6
    base = change_price(repo, related_config())
    add_cart_test(repo, "# done: m1\n")
    write(repo, "proof/verify-1.txt", "tests/test_b.py passed\n")
    expect(repo, "cart.md", base, "affected: tests/test_b.py", proof=True)


def rerun_existing(repo):
    # done: m4
    base = init(repo, **{"src/price.py": "price = 1\n", "tests/test_price.py": "price = 1\n"})
    write(repo, "src/price.py", "price = 2\n")
    add_cart_test(repo, "# done: m3\n")
    expect(repo, "rerun.md", base, "affected: full suite (no .automate-me/tests.toml)")


def marker_shape(repo):
    # done: m3
    base = init(repo)
    write(repo, CART, '# done: m1\nlabel = "done: m99"\nnote = "see the done: marker docs"\n')
    write(repo, "tests/cart.test.js", '  // done: m3\nit("adds a book", () => {});\n')
    git(repo, "add", "-A")
    expect(repo, "docs.md", base)
    write(repo, "tests/price.test.js", 'it("done: m2 adds a price", () => {});\n')
    git(repo, "add", "-A")
    expect(
        repo, "docs.md", base,
        "WARNING: tests/price.test.js names no Done id with a done: marker; something may be wrong. "
        "Add done: <id> for the Must-have it proves.",
    )


def errors(repo):
    # done: m1
    base = init(repo)
    expect(repo, "docs.md", "unknown-base", code=2)
    expect(repo, "no-must-haves.md", base, code=2)


def main(args):
    cases = {case.__name__.replace("_", "-"): case for case in (
        unmapped, unknown_id, no_proving_test, affected, fallback, complete, errors,
    )}
    cases["rerun-existing"] = rerun_existing
    cases["marker-shape"] = marker_shape
    cases["full-declared"] = full_declared
    if len(args) > 1 or (args and args[0] not in cases):
        print(f"Usage: {Path(__file__).name} [{'|'.join(cases)}]", file=sys.stderr)
        return 2

    result = 0
    for name in args or cases:
        try:
            with tempfile.TemporaryDirectory() as directory:
                cases[name](Path(directory))
        except (AssertionError, OSError, subprocess.SubprocessError) as err:
            reason = getattr(err, "stderr", None) or str(err)
            print(f"FAIL {name}: {reason.strip()}")
            result = 1
        else:
            print(f"PASS {name}")
    return result


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
