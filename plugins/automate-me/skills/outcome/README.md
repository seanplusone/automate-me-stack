# outcome

Part of `automate-me`. Shared writing rules live in `../shared/writing-rules.md`. The brief's slots and traps come from `../brief-check/SKILL.md`.

Turns a rough idea, often a spoken ramble, into a brief an agent can run. It sorts what was said, fills the slots, marks every gap as an unknown with its question, and reads the brief back with at most 3 questions. Nothing runs until the user says yes.

Status: new. Four synthetic scored cases. The `run-*` briefs were written by hand to show the scorer working. One blind run has been scored. A fresh agent read only `SKILL.md` and brief-check's, never a key. Its scores and the key changes it led to are in each case's `runs/score.md`. Its briefs live outside the repo.

## What the checks cover, and what they don't

`check/check_brief.py` checks a brief's shape:

- every required slot is present once and filled (Workstream, Plan first, Goal, Decision, Context, Must-haves, Taste, Output, Verify, If stuck, Skills, Parking lot, Unknowns; Kind is optional). A note in brackets after a label, as in `- Taste (flag, don't filter):`, is allowed;
- Plan first starts with `yes` or `none needed`;
- an `investigate:` or `out of scope:` item sits in Must-haves, and a `how:` item in Skills;
- a slot that holds `unknown:` offers no default beside it;
- every item that starts with `unknown` reads `unknown: <question>?`;
- the Unknowns list holds only unknown markers, and does not say `none` while a slot is unknown;
- a brief with unknowns has a Questions block, with at most 3 numbered questions, each with a question mark;
- no item is only trap adjectives (modern, clean, good, better, correct, valid, nice);
- every Must-haves rule (not `investigate:`, `out of scope:` or `unknown`) has an `[id]` prefix;
- every rule id has one Verify line with a backticked command, and no id is unknown or repeated;
- Verify has nonempty `Each round:` and `Before merge:` lists, or is `none`. A missing or empty list, a flat list, or an id before the first heading prints STOP and exits 2.
- given a file path, walks up from the brief's folder and looks for `briefs/WORKSTREAMS` at each directory (so a run from a subfolder finds the project's list). It checks that Workstream is in that allow-list (one allowed name per line, blank lines ignored) and matches the parent folder. Lines starting with `#` are comments and are ignored. A line with leading or trailing whitespace fails with a message to remove the spaces. If `briefs/WORKSTREAMS` is missing, it fails with a message to ask before creating the file. Path checks that cannot run print SKIP, not PASS. When called with no path, it still requires the Workstream slot and skips the folder and allow-list checks.

The check cannot run the command or know that it passes.

`check/proof.py` runs each Verify command and checks the saved proof files. Both `run` and `check` validate the brief with `check_brief.py` first. If any check fails, they print the failing checks, touch no proof files, and exit 2. Both also require the current directory to be inside a git repo, or they exit 2 without writing proof files. Otherwise `run` writes `<out-dir>/verify-<id>.txt` with `exit=<integer>` on line 1, `cmd: <command>` on line 2, and the combined output from line 3 on. Output that is not UTF-8 is saved with replacement characters. A timeout kills the command's whole process group and records `exit=124`. After running all commands, `run` writes `<out-dir>/proof-summary.txt` with the starting HEAD sha, `dirty=yes|no`, and a final `VERIFY: PASS` or `VERIFY: FAIL` line. Paths in the out dir and gitignored files do not count as dirty. Its `check` subcommand checks that each Must-have id has a file with `exit=0` and the current command on line 2. It also requires `proof-summary.txt` to pass for a clean tree at the current HEAD. Each run writes a seal in the git dir with the starting HEAD and proof file digests. If the seal is missing or disagrees with otherwise passing proof, `check` reports STOP with exit 2 until a human runs `proof.py --reset`. The seal cannot prevent forgery by an agent that edits the seal inside the git dir.

`check/check_signoff.py` checks that the brief carries a sign-off for the current Done. Use `hash <brief.md>` to print the SHA-256 of the parsed Must-haves. Verify commands stay outside the hash. Run the check before starting a build. Both proof modes also require it. A missing or stale sign-off exits 2 with STOP. The line is plain text, so the check cannot tell who typed it.

`check/check_roles.py` checks the role map and the builder and reviewer chosen for a handoff. It starts with `references/default-role-map.toml`, then reads the user map in `~/.automate-me/role-map.toml` and the project map in `.automate-me/role-map.toml` at the git root. Set `AUTOMATE_ME_ROLE_MAP` or `AUTOMATE_ME_PROJECT_ROLE_MAP` to change those paths. The project wins over user, and user wins over default, per role. With `--default`, `--user` or `--project`, it reads only the layers you pass.

`check/check_test_edits.py` compares the tests-first commit with the working tree. It checks files named `test_*.py`, `*_test.*`, `*.test.*`, or `*.spec.*` and files under `tests` or `__tests__` folders. A fix triggers exit 2 for test file deletion, renaming, type changes, binary edits, nonblank line changes or removals, or an added skip marker. You can add new tests. The script saves the stop and its reasons in the git dir. A human can clear it with `--reset`.

`check/check_test_map.py` maps changed tests to Must-haves through `done: <id>` markers. A marker counts only as a comment at the start of an added line, such as `# done: m3` or `// done: m3`. It prints a `WARNING:` for an unmapped test. A Must-have whose Verify only re-runs unchanged tests counts as proved. For source changes, the `related` key in `.automate-me/tests.toml` at the git root supplies the affected tests. The script never matches tests by file name. If the related command is unavailable or fails, the check falls back to the full suite. The `full` key declares the full-suite command for proof checks. After every fix, run the Each round commands and the affected tests. When the check prints `affected: full suite`, leave that run to Before merge.

Before merge runs `verify:pr` once at PR open, using the declared `full` command. It is the exact command CI will run later. It is never skipped, because scoped tests miss config, CSS and end-to-end changes. With `--proof`, the check flags proof that lacks the declared `full` command. A passing CI check read from the code host may stand in if it ran that same command. An agent's report that tests passed never counts.

`check/secret_scan.py` runs gitleaks on staged changes or a commit range and redacts the findings. Exit 0 means clean. Exit 1 allows one cleanup and rerun. Exit 2 means stop and report to the human. The script keeps scan state in the git dir. Use `--install` to add the pre-commit hook. A human can clear the scan state with `--reset`.

`check/score_case.py` scores a brief against a case key: facts in the speaker's words, slot terms, gaps asked rather than guessed, guesses that must not appear, and Parking lot items.

Neither script checks the flow in `SKILL.md`. These parts are instructions only, checked by a person reading the transcript:

- the sort into five piles, including self-corrections and hedges (the key checks only its result in the brief);
- the "Check even if unsaid" limits for each kind (a key checks them only where the case names them);
- that the read-back comes before anything runs, and that nothing runs without a yes;
- that the 3 questions are the right ones, ranked decision, then limits and scope, then intent;
- the brief-check scoring and run at hand-off;
- the iterate step (only changed lines shown) and the learn step (offered once).

## Blind runs

The `run-1` and `run-2` briefs are hand-written: they prove the scorers work, not the skill. The real eval is a blind run. A fresh agent gets only `SKILL.md`, `../brief-check/SKILL.md` and each case's `input.md`. It never sees a key or another run, and it writes the read-back brief for each case. Those briefs are scored with `check/score_case.py`.

| Run | Skill version | apartment-search | erd-ramble | prd-review-ramble | learn-ramble | Total | Invented facts |
|---|---|---|---|---|---|---|---|
| Blind 1 | first draft | 20/26 | 17/19 | 17/18 | 16/18 | 70/81 | 0 |
| Blind 2 | after the fixes below | 24/28 | 17/19 | 18/18 | 17/18 | 76/83 | 0 |

Blind 1 is scored with the whole-word scorer. Its first, substring scorer counted "pet" inside "carpet" as asking about pets. Between the runs, some keys were loosened where the blind brief was right and the key too literal, and kept strict where the skill really missed. Each change and its reason is in that case's `runs/score.md`. Blind 2's briefs are kept in each case's `runs/blind/`. After the Verify format change, the blind briefs and run briefs got ids and Verify lines added by hand; their scores did not change.

Known gaps after blind 2, left as they are because a fix would need another blind run:

- In a search, it can still miss limits the speaker never mentioned, like area or pets.
- It sometimes picks a visible signal for an adjective ("looks clean") instead of asking for one.
- It puts a few items in a fair slot that the key does not expect, such as the floor rule under Must-haves and not Taste.

## Brief format

```
# Brief: <title>

- Workstream: <name>
- Kind: build | review | design | learn | search/decide | ui
- Plan first: yes: <plan> | none needed
- Goal: <value>
- Decision: <value, or unknown: <question>?>
- Must-haves:
  - [m1] <rule>
  - [m2] <rule proved by the full suite>
  - investigate: <question the agent answers by looking>
  - out of scope: <exclusion>
...
- Verify:
  - Each round:
  - m1: `<command or script path>`
  - Before merge:
  - m2: `<full command from .automate-me/tests.toml>`
...
- Unknowns:
  - unknown: <question>?

## Questions

1. <question>?
```

A slot is a top-level line `- <Label>: <value>`. Indented `  - ` lines under it are more items of that slot. An indented line that is not a bullet continues the item above it. The Questions block runs from a `## Questions` heading to the next heading.

The skill writes unknowns as `unknown: <question>?` with a colon, not a long dash, because the shared writing check bans long dashes (W1).

## Key format

A key is markdown. Only lines that start with one of these words are scored. Lines inside code blocks are skipped. Parts are separated by ` | `. A term written `a/b` matches either side. Matching ignores case.

A term (in Slot, Any, Unknown and Parking lines) matches at the start of a word. So `pet` matches "pets" but not "carpet". A term of 3 letters or fewer must be the whole word, or that word plus s, so `ERD` does not match "erDiagram". A term that ends in a digit must end the number, and a term of several words matches as a phrase. Pick terms that cannot mean something else in a brief. The bare word `version` matched "the standup version" until it became `postgres version`.

| Line | Passes when |
|---|---|
| `Fact: <term>` | the term appears in the brief as written. A term that starts or ends with a letter or digit must not run into another one. So `10` does not match `100`, and `2600` does not match `2,600`. |
| `Slot: <Label> \| <term> \| ...` | that slot's items, joined, hold every term. |
| `Any: <id> \| <term> \| ...` | the brief holds every term, in any slot. Use it when the slot is a fair judgment call, such as where a tool is named. |
| `Unknown: <id> \| <term> \| ...` | one unknown marker or one numbered question holds every term. The gap was asked, not guessed. |
| `Forbidden: <id> \| <regex>` | the regex (Python, case-insensitive) matches nowhere in the brief once every sentence that ends in `?` is removed. A match means the brief invented a fact. |
| `Parking: <id> \| <term> \| ...` | the Parking lot slot holds every term. |

Write one `Fact:` line per fact, so a miss names the fact. When a blind run misses a key item, decide whether the key was too literal or the skill missed. Loosen only the first kind. Record each change and its reason in `runs/score.md` under "Key changes after blind run". Keep a forbidden regex narrow enough that a correct brief cannot trip it, and give it a case where the regex fires in `runs/run-2` or in `check/test_score_case.py`.

## Layout

```
outcome/
  README.md                         this file
  SKILL.md                          sort, fill, mark unknowns, read back, hand off
  check/
    check_brief.py                  the shape check
    check_roles.py                  checks role maps and handoffs
    check_signoff.py                checks sign-off for the current Done
    check_test_edits.py             stops when a fix edits an existing test
    check_test_map.py               maps changed tests to Done and checks affected tests
    fixtures/                       synthetic briefs, one defect each, used by the test
      roles/                        maps for test_check_roles.py
      test-map/                     briefs and fake related command for test_check_test_map.py
      proof/                        briefs for test_proof.py
    proof.py                        runs Verify commands and checks saved proof files
    score_case.py                   scores a brief against a case key
    secret_scan.py                  scans git changes for secrets with gitleaks
    test_check_brief.py             python3 check/test_check_brief.py
    test_check_roles.py             python3 check/test_check_roles.py
    test_check_signoff.py           python3 check/test_check_signoff.py
    test_check_test_edits.py        python3 check/test_check_test_edits.py
    test_check_test_map.py          python3 check/test_check_test_map.py
    test_proof.py                   python3 check/test_proof.py
    test_score_case.py              python3 check/test_score_case.py
    test_secret_scan.py             python3 check/test_secret_scan.py
  references/
    default-role-map.toml           shipped role map
  cases/
    apartment-search/               search/decide: a rent split, a stretch budget, photos over descriptions
      input.md                      the ramble, the only thing the skill is given
      key.md                        facts, slot terms, unknowns, forbidden guesses, parking lot
      runs/run-1/briefs/apartment-search/brief.md
                                    hand-written, passes (28 of 28)
      runs/run-2/briefs/apartment-search/brief.md
                                    fails on purpose: guesses the cap, a move-in date and an area (21 of 28)
      runs/score.md                 why run-2 fails, the blind score, key changes, scorer outputs
    erd-ramble/                     build: an ERD with two points still open
    prd-review-ramble/              review: a PRD path said with "I think", questions to look up, a tangent
    learn-ramble/                   learn: indexes for a slow query; output is an explanation and a check
                                    each of the last three: input.md, key.md, runs/*/briefs/*/brief.md, runs/score.md
    settings-page/                  ui: a cramped settings page with a Design facts file
```

## Run the checks

From `outcome/`:

```
python3 check/test_check_brief.py
python3 check/test_check_roles.py
python3 check/test_check_signoff.py
python3 check/test_check_test_edits.py
python3 check/test_check_test_map.py
python3 check/test_proof.py
python3 check/test_score_case.py
python3 check/test_secret_scan.py
for c in cases/*/; do
  for b in "$c"runs/*/briefs/*/brief.md; do
    python3 check/check_brief.py "$b" | tail -1
    python3 check/score_case.py "$c"key.md "$b" | tail -1
  done
done
```

Every `run-1` passes both. `apartment-search/runs/run-2` passes the shape check and fails the score, which is the point of it.
