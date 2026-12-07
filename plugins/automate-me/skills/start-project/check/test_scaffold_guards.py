# done: d1
"""Run: python3 check/test_scaffold_guards.py

Checks that scaffold.py refuses a target that is a symlink, and that the react-ts template pins the
same Node range in package.json and CI. No node needed.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SCAFFOLD = os.path.join(SKILL, "scaffold.py")
BASE = os.path.join(SKILL, "presets", "react-ts", "base")
ENGINES = "^22.22.2 || ^24.15.0 || >=26"
CI_NODE = "24"
TMP = tempfile.mkdtemp(prefix="guards-")
FAILS = []


def expect(label, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + label + ("" if ok or not detail else f": {detail}"))
    if not ok:
        FAILS.append(label)


def run(dest):
    p = subprocess.run([sys.executable, SCAFFOLD, dest, "--preset", "react-ts", "--name", "demo-app"],
                       capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout + p.stderr


def node_version(path):
    m = re.search(r"""node-version:\s*["']?([^"'\s]+)""", open(path).read())
    return m.group(1) if m else None


def main():
    try:
        real = os.path.join(TMP, "real-empty")
        os.makedirs(real)
        link = os.path.join(TMP, "link")
        os.symlink(real, link)
        code, out = run(link)
        expect("scaffold exits 2 on a symlink target", code == 2 and "symlink" in out, f"exit {code}: {out[-300:]}")
        expect("nothing is written through the symlink", os.listdir(real) == [], str(os.listdir(real)))

        dangling = os.path.join(TMP, "dangling")
        os.symlink(os.path.join(TMP, "nowhere"), dangling)
        code, out = run(dangling)
        expect("scaffold exits 2 on a dangling symlink target", code == 2 and "symlink" in out, f"exit {code}: {out[-300:]}")
        expect("a dangling symlink target creates nothing", not os.path.exists(os.path.join(TMP, "nowhere")))

        # Round 3: a link named with a trailing slash or dot must not slip through.
        for i, suffix in enumerate(("/.", "/", "/./")):
            real_i = os.path.join(TMP, f"real-{i}")
            link_i = os.path.join(TMP, f"link-{i}")
            os.makedirs(real_i)
            os.symlink(real_i, link_i)
            code, out = run(link_i + suffix)
            expect(f"scaffold exits 2 on a symlink target spelled with {suffix!r}",
                   code == 2 and "symlink" in out, f"exit {code}: {out[-300:]}")
            expect(f"nothing is written through the symlink spelled with {suffix!r}",
                   os.listdir(real_i) == [], str(os.listdir(real_i)))
            d2 = os.path.join(TMP, f"dangle-{i}")
            nowhere = os.path.join(TMP, f"nowhere-{i}")
            os.symlink(nowhere, d2)
            code, out = run(d2 + suffix)
            expect(f"scaffold exits 2 on a dangling symlink spelled with {suffix!r}",
                   code == 2 and "symlink" in out, f"exit {code}: {out[-300:]}")
            expect(f"a dangling symlink spelled with {suffix!r} creates nothing", not os.path.lexists(nowhere))

        # A new folder under a real parent still scaffolds, and a new folder under a symlink parent is allowed.
        sub = os.path.join(TMP, "parent", "child")
        os.makedirs(os.path.join(TMP, "parent"))
        code, out = run(sub + "/")
        expect("a normal new target with a trailing slash scaffolds", code == 0, out[-300:])
        parent_link = os.path.join(TMP, "parent-link")
        os.symlink(os.path.join(TMP, "parent"), parent_link)
        code, out = run(os.path.join(parent_link, "other"))
        expect("a new folder under a symlink parent scaffolds", code == 0, out[-300:])

        plain = os.path.join(TMP, "plain")
        code, out = run(plain)
        expect("a normal new target still scaffolds", code == 0 and os.path.isfile(os.path.join(plain, "package.json")), out[-300:])

        pkg = open(os.path.join(BASE, "package.json")).read()
        m = re.search(r'"engines":\s*\{\s*"node":\s*"([^"]+)"', pkg)
        expect("package.json engines.node is the supported range", bool(m) and m.group(1) == ENGINES, str(m and m.group(1)))
        ci = node_version(os.path.join(BASE, ".github", "workflows", "ci.yml"))
        expect("template CI node-version sits inside that range", ci == CI_NODE, str(ci))
        root = os.path.abspath(os.path.join(SKILL, "..", "..", "..", ".."))
        suite = os.path.join(root, ".github", "workflows", "suite.yml")
        if os.path.isfile(suite):
            expect("repo CI node-version matches the template", node_version(suite) == CI_NODE, str(node_version(suite)))
        skill_md = open(os.path.join(SKILL, "SKILL.md")).read()
        expect("SKILL.md names the supported Node range", "22.22.2" in skill_md and "24.15" in skill_md)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"FAIL scaffold guards: {len(FAILS)} failed" if FAILS else "PASS scaffold guards")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
