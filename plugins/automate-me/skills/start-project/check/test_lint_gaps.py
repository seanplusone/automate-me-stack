# done: d3, d4, d5
"""Run: python3 check/test_lint_gaps.py [d3 d4 d5] [--require-node]

Second round of lint probes on the react-ts preset: fetch through `self`, files outside `src/`,
and dynamic import() or require() of RTK Query or src/api. It also checks that lint still allows
a lazy import of a feature. Prints SKIP without a node the template supports, and fails instead
with --require-node.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_start_project as t  # noqa: E402

NET = {"no-restricted-globals", "no-restricted-properties", "no-restricted-imports", "no-restricted-syntax"}
IDS = ("d3", "d4", "d5")


def lint_passes(case, root, src_name, rel, text_fn=None):
    t.plant(root, src_name, rel, text_fn)
    try:
        code, errors, fatal = t.lint_file(root, rel)
    finally:
        t.unplant(root, rel)
    t.expect(f"{case}: lint allows {src_name} at {rel}", code == 0 and not errors and not fatal,
             f"exit {code}, errors {[(e.get('ruleId'), e.get('message')) for e in errors]}, fatal {fatal}")


def d3():
    root = t.built("small-app")
    if not root:
        return
    t.expect_lint_fails("small-app", root, "SelfFetch.ts", "src/features/items/useSelfFetch.ts", NET, "src/api")
    t.expect_lint_fails("small-app", root, "SelfFetch.ts", "src/app/selfFetch.ts", NET, "src/api")
    t.expect_lint_fails("small-app", root, "fetchInScript.mjs", "scripts/fetchInScript.mjs", NET, "src/api")
    t.expect_lint_fails("small-app", root, "AxiosInComponent.tsx", "scripts/AxiosInScript.tsx", NET, "src/api")
    lint_passes("small-app", root, "SelfFetch.ts", "src/api/selfFetch.ts")
    lint_passes("small-app", root, "fetchInScript.mjs", "src/api/fetchInScript.mjs")


def d4():
    root = t.built("small-app")
    if not root:
        return
    t.expect_lint_fails("small-app", root, "dynamicRtk.mjs", "src/api/dynamicRtk.mjs", NET, "RTK Query")
    t.expect_lint_fails("small-app", root, "dynamicRtk.mjs", "src/features/items/dynamicRtk.mjs", NET, "RTK Query")
    t.expect_lint_fails("small-app", root, "dynamicRtk.mjs", "scripts/dynamicRtk.mjs", NET, "RTK Query")
    t.expect_lint_fails("small-app", root, "requireRtk.cjs", "scripts/requireRtk.cjs", NET, "RTK Query")
    t.expect_lint_fails("small-app", root, "rtkQuery.ts", "scripts/rtkQuery.mjs", NET, "RTK Query")
    lint_passes("small-app", root, "lazyFeature.ts", "src/app/lazyFeature.ts")


def d5():
    root = t.built("large-app")
    if not root:
        return
    t.expect_lint_fails("large-app", root, "dynamicSlice.ts", "src/features/drafts/dynamicSlice.ts", NET, "src/api")
    t.expect_lint_fails("large-app", root, "dynamicSlice.ts", "src/store/loader.ts", NET, "src/api",
                        lambda s: s.replace("../../api/items", "../api/items"))
    lint_passes("large-app", root, "dynamicSlice.ts", "src/features/drafts/loader.ts")
    lint_passes("large-app", root, "dynamicSlice.ts", "src/features/drafts/otherSlice.ts",
                lambda s: s.replace("../../api/items", "./helpers"))


def main(argv):
    require = "--require-node" in argv
    wanted = [a for a in argv if a != "--require-node"] or list(IDS)
    bad = [a for a in wanted if a not in IDS]
    if bad:
        print(f"unknown id {bad}; use {' '.join(IDS)}")
        return 2
    ok, why = t.node_ok()
    if not ok:
        if require:
            print(f"FAIL --require-node: {why}")
            return 1
        print(f"SKIP {why}")
        return 0
    try:
        for i in wanted:
            globals()[i]()
    finally:
        shutil.rmtree(t.TMP, ignore_errors=True)
    print(f"FAIL lint gaps: {len(t.FAILS)} failed" if t.FAILS else "PASS lint gaps")
    return 1 if t.FAILS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
