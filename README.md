# automate-me-stack

Claude Code skills that take a change from the PRD to a reviewed PR. They review the PRD, design the EDD, prove the change in the running app, and review the PRs that implement it. Each skill holds its output to scripted checks, and the scored ones have practice cases you can run.

```
PRD  ->  review-prd  ->  PM answers  ->  write-edd  ->  you approve  ->  implementation  ->  verify-web  ->  review-pr
```

New here? [GUIDE.md](GUIDE.md) says which skill to use when, and what to type.

A Claude Code hook limits oversized text reads. [docs/big-reads.md](docs/big-reads.md) explains the rule and the two options.

## How it works

### 1. From an idea to an approved Done

```mermaid
flowchart TD
  Idea[Idea] --> Brief[Brief]
  Brief --> Checks[Checks]
  Checks --> Approve[You approve Done]
  Approve --> Build[Build]
```

A rough idea becomes a brief. Checks have to pass before you see the Done. Nothing is built until you approve that Done.

- A colleague's message goes to decode-ask first.
- If the idea is too big for one brief, breakdown splits it into at most 8 slices.
- A rough idea goes to outcome, which writes a brief in the slots of `outcome/references/slots.md`.
- A draft prompt you already wrote can go to outcome too. It checks the brief itself.
- A script checks the Signed-off line exists, but a person checks the build actually waited for the yes.

### 2. Build

```mermaid
flowchart TD
  Tests[Tests first] --> Build[Build]
  Build --> Proof[Proof]
```

Failing tests land before the code. Then the build makes them pass. Proof runs at the end and has to pass before the run moves on.

- Failing tests land first, so each check proves it can catch a miss.
- The build runs next and edits only what the brief asks for.
- Proof runs every Verify command from the brief and must pass before moving on.
- Words alone do not count as proof.

### 3. Checks

```mermaid
flowchart TD
  Suite[Full suite] --> Unslop[Unslop]
  Unslop --> Scans[Safety and secret scans]
```

After proof passes, the branch goes through three gates. The full suite, the writing check, and safety and secret scans all run before a PR goes out.

- The full suite runs every test and skill check in the repo.
- The writing check (unslop) fails long sentences, filler words, long dashes, and arrows in prose.
- Safety and secret scans check the diff for secrets, private paths, and unsafe edits.
- Every gate has to pass before the PR goes out.

### 4. Review and merge

```mermaid
flowchart TD
  Main[Main review] --> Second[Second review]
  Second --> Draft[Draft PR]
  Draft --> Approve[You approve the merge]
```

Two different models review the diff before it reaches you. The change opens as a draft PR, and nothing merges without your yes.

- Main review runs on Opus or Sonnet.
- Second review runs on Codex.
- No model reviews its own diff.
- The PR opens as a draft, never marked ready on its own.
- Nothing is merged without your yes.

## How to use

- `/automate-me:outcome`: give it a rough idea or a draft prompt. It checks the brief itself, so there is no separate brief check. A ramble waits for your yes. A draft prompt runs once its gaps are fixed.
- `/automate-me:review-prd`: give it a PRD. It also checks points that contradict each other. Say "light pass" for a quick gaps-only review.
- `/automate-me:write-for pm` or `/automate-me:write-for engineer`: one draft in that reader's voice.

## Origin

I built these skills while working as an engineer on a production SaaS product, where they ran on real PRDs, design docs and pull requests. This repo is a generalized copy made for public use:

- Product names, internal systems, tickets and infrastructure details are removed.
- Skills that were tied to one company's stack (`query-db`, `working-rules`, `verify-web`) are rebuilt around a config file for your own project, which `/automate-me:setup` writes for you.
- Eval cases that came from real reviews are replaced with synthetic ones, and every scorer still runs against them.

## Install

This repo is a Claude Code plugin marketplace named `automate-me-stack` that holds one plugin, `automate-me`.

```
/plugin marketplace add seanplusone/automate-me-stack
/plugin install automate-me@automate-me-stack
```

Update later with `/plugin marketplace update automate-me-stack`, then `/plugin update automate-me@automate-me-stack`.

### Install in Codex CLI

Codex CLI reads the same marketplace file, so no extra files are needed.

```
codex plugin marketplace add seanplusone/automate-me-stack
codex plugin add automate-me@automate-me-stack
```

Skills load as `automate-me:<name>` in a new Codex session.

Update:

```
codex plugin marketplace upgrade automate-me-stack
codex plugin remove automate-me@automate-me-stack
codex plugin add automate-me@automate-me-stack
```

Remove:

```
codex plugin remove automate-me@automate-me-stack
codex plugin marketplace remove automate-me-stack
```

Run `python3 plugins/automate-me/skills/shared/test_codex_install.py` to check the files Codex reads.

Every skill is named verb first and loads as `/automate-me:<name>`.

| When you want to | Type |
|---|---|
| Find the gaps in a PRD and the questions for its PM (ask for the light pass for gaps only) | `review-prd` |
| Write the EDD for a reviewed PRD | `write-edd` |
| Understand a long doc or a large PR before reviewing it | `explain-doc` |
| Review one PR, or a set of linked PRs | `review-pr` |
| Prove a change, or a PR's test plan, in the running web app | `verify-web` |
| Fail a page whose backgrounds are beige, or far from a locked palette | `check-palette` |
| Split a branch or PR that is too big to review | `split-pr` |
| Commit a change and open it as a draft PR linked to its ticket | `open-pr` |
| Query one of your Postgres databases, read-only by default | `query-db` |
| Configure a project for these skills (databases, tracker, tests, web app) | `setup` |
| Write something a PM or an engineer will read | `write-for` |
| Turn a colleague's ask into claims, proposals, fix options and tests before running anything | `decode-ask` |
| Load a set of working rules for this session | `working-rules` |
| Turn a rough idea, a spoken ramble or a draft prompt into a checked brief an agent can run | `outcome` |
| Break an idea into small items an agent can build and prove, on one page | `breakdown` |

The skills under `shared/skills/` run inside those, not on their own. Their names match the EDD steps they fill: `current-state`, `blast-radius`, `design-options` and `panel-check`.

## Set up for your project

Most skills work as installed. Four read a file from your project's `.claude/` folder. The quick way is to run this once in the project:

```
/automate-me:setup
```

It detects what it can from the repo (default branch, test command, local ports, Postgres services, database env variable names and MCP servers, never secret values). Then it asks a few multiple-choice questions, checks the answers and writes the files below. Run it again to change them. To do it by hand, copy each example from the skill's folder:

| Skill | Copy | To | What it holds |
|---|---|---|---|
| `query-db` | `query-db.example.json` | `.claude/query-db.json` | Named databases and their environments, marking the default and prod. Each connects through a read-only Postgres MCP server, a `psql` service, an env variable, or your own tunnel command. No passwords. |
| `working-rules` | `project-profile.example.md` | `.claude/project-profile.md` | Tracker and ticket format, base branch, worktree setup, test commands, local app URL |
| `open-pr` | the "Opening a PR" section of `project-profile.example.md` | `.claude/project-profile.md` | Ticket URL, review status, reviewer, project board, labels |
| `verify-web` | `verify-web.example.yaml` | `.claude/verify-web.yaml` | App URLs, test logins by role, health checks, workers, evidence folder |

When you pick a Postgres MCP connection and none exists, setup can add one to `.mcp.json`, with credentials only as `${VAR}` references. Point it at a read-only login.

`verify-web` drives the browser through an MCP server: [Playwright MCP](https://github.com/microsoft/playwright-mcp) by default, or Chrome DevTools MCP.

### Optional: pstack

Nothing here needs pstack. If you have it installed, the spikes step in `write-edd` follows its Prototype playbook, and `working-rules` layers on top of `/pstack:poteto-mode`. To install it:

```
/plugin marketplace add cursor/plugins
/plugin install pstack@cursor-plugins
```

## Layout

Skills live under `plugins/automate-me/skills/`, and hooks live under `plugins/automate-me/hooks/`:

- `review-prd/` finds gaps in a PRD and runs `find-prd-collisions` on them. It also has a light pass for gaps only, with no code checks. It checks every question and every rewrite against the PRD and the product's code, and uses the PRD's own names. Engineering questions and defects go to a separate list. It asks the PM only what the engineer would otherwise have to guess, one situation per question with no proposed answers. The questions go in one block from `templates/open-questions.md`, added at the bottom of the PRD. `cases/crm-sync-sample` scores it on an invented PRD.
- `write-edd/` writes a draft EDD with blast radius, evidence, spikes (run or blocked with a reason) and two mermaid diagrams built from the delta list. `cases/order-sync` is an invented PHP repo and PRD, scored by `check/check_all.sh`.
- `verify-web/` proves a change in the running web app the way a user would see it. Its `doctor.py` is read-only and config-driven. It checks the health URLs and any containers and workers you list. It also catches a worker that started before the last change to its code, and a page and background jobs that run different code trees. Then it drives the screens through the browser MCP and keeps evidence: snapshots, screenshots, console errors and failed requests. Each side effect is checked a second way. `verify-web pr <number>` reads a PR's test plan and runs each scenario on the base branch, then the PR branch. It writes `verify.md` with a VERIFIED, CONTRADICTED or NOT RUN verdict per scenario, for `review-pr` to use. `cases/demo-app` is a small invented web app with a PR that claims a fix it doesn't make.
- `check-palette/` loads a page in headless Chromium and fails each large background that is beige or far from a locked palette. Beige passes when the user allows it. `check/test_check_palette.py` runs it on the pages in `cases/`. Then it breaks one rule at a time in a copy of the script and fails if a broken copy still passes.
- `query-db/` runs read-only Postgres queries on the databases named in `.claude/query-db.json`, for example `query analytics prod`. The default is the non-prod environment. Prod is used only when named in that message, and prod writes are always refused. Before the first query on each database and environment, `guard.sql` counts the tables the login can write to, and the skill refuses a read-only environment whose login can write. `check/check_config.py` rejects a config that allows prod writes or holds a secret. `check/test_guard.py` proves the guard on two throwaway databases.
- `setup/` configures a project for `query-db`, `working-rules`, `open-pr` and `verify-web`, in the style of pstack's setup. `detect.py` reads the repo and reports each value with the file it came from, never a secret value. The skill asks, validates with each skill's own checker, and writes whole files, so a rerun updates them. It runs only when typed.
- `explain-doc/` turns a long design doc, PRD, runbook or PR into one page a reader can follow without opening the source. `check/check_map.py` holds the map to its limits, a cold read on a smaller model checks it, and `check/render_page.py` renders the page. It explains only; it judges nothing and posts nothing.
- `review-pr/` reviews one PR or a set of linked PRs and drafts at most 5 short inline comments per PR, with a verdict. `check/check_drafts.py` holds it to that length. `playbooks/eval-gap.md` asks whether the eval runs the production checks, scored by `cases/eval-gap` on an invented PR. Checks for each file type load from `references/`. `cases/refund-endpoint` and `cases/auth-header` score it on invented PRs. Nothing is posted until a person says so.
- `split-pr/` says whether a branch or PR is too big to review well and, if so, plans the stack of PRs it becomes. `check/size.py` owns the thresholds and fails a plan that misses a file, puts one in two slices, or would revert a newer change on the base. It plans only.
- `open-pr/` commits the change on a ticket branch and opens it as a draft PR linked to the ticket in your tracker. Reviewer, project board and labels are optional settings. It stages only the files the change touched and confirms the title, message and file list once before it writes anything. It runs only when typed.
- `decode-ask/` turns a colleague's message into one short page before anything runs. The page lists what they want decided, each claim in system terms, each proposal, and each test with the result that would change the answer. Tests then run one per turn after a go, and the reply is drafted from the results.
- `working-rules/` holds working rules for a session: response style, scope, verification, process, review voice and delegation. `fix <ticket>` and `pickup <ticket>` run a ticket from worktree to draft PR with checkpoints, using the values in `.claude/project-profile.md`. Each pause writes `RESUME.md` in the shape of `shared/resume-shape.md` and must pass `shared/check_resume.py`. Pickup rechecks every done item through its evidence and reruns a bug fix's repro with `shared/check_repro.py`. `check/check_profile.py` fails when a placeholder the rules use is missing from the profile, and `--filled` fails a value still left as a placeholder. It loads only when typed.
- `write-for/` is a standalone writing skill: one piece of text in, one draft out, for a `pm` or an `engineer`, in the matching voice from `shared/voices/`.
- `outcome/` turns a rough idea, typed or spoken, into a brief. Project briefs live at `briefs/<workstream>/<feature>.md`, with allowed names listed in `briefs/WORKSTREAMS`. It sorts the ramble into decisions, thinking aloud, tangents and questions. It fills the slots in `references/slots.md`, scores a draft prompt on them, and marks every gap it can't fill as unknown with a question. Then it reads the brief back with at most 3 questions, and nothing runs from a ramble until the user says yes. Big build and design briefs also carry a Your decisions section, where the user picks an option and writes the why. After the build, `check/proof.py` runs every Verify command, saves each result, and fails when a Must-have has no saved passing run. `cases/` holds six rambles: an apartment search, an ERD, a PRD review, learning a topic, a settings page, and a storage choice. `check/score_case.py` scores them for kept facts, asked gaps and no invented ones.
- `breakdown/` turns an idea too big for one prompt into at most 8 small items in a `plan.json`. Each item names its outcome, done check, limits, harness, try cap, verifier, model, effort and the only context its agent gets. `check_plan.py` holds it to those limits, at most 8 labeled gaps and the writing rules. `render_plan.py` draws the page (a build-order diagram, one plain line per item, details folded) and prints any item as an agent prompt with `--prompt`. The user then challenges one item at a time, and each answer is logged as held or changed.
- `shared/` holds what all of them use:
  - `writing-rules.md` and `check_writing.py`, plus `pr_prose.py`, which runs the same check over the comments, markdown, commit messages and body a PR publishes.
  - `client_sweep.py`: finds every repo and client that reads a changed key, searching each `--repo` you pass by the key's name, the value's shape and the payload it travels in. `working-rules fix` runs it before any "no effect" claim.
  - `resume-shape.md` and `check_resume.py`: the `RESUME.md` a paused run leaves. Each done item ends in a pointer that must resolve: a log, a script with its exit and log, or a commit. Words alone fail as self-report. `cases/resume/` holds the synthetic fixtures.
  - `check_repro.py`: the parent-vs-head check for a bug fix. In throwaway worktrees it runs the head version of the new test on the parent tree, where it must fail, and at head, where it must pass. A tweaked old test that already passed fails it.
  - `harness-kinds.md`: the names for the check that proves a change, used by decode-ask and breakdown.
  - `rules/`: the gap rules. PM questions sit at the top, and review-prd reads them. Engineer checks go in `rules/eng/`, empty for now. breakdown reads both.
  - `voices/`: who a draft is written for. `engineer.md` is the voice for PR review comments, and `pm.md` is for questions a non-technical PM reads.
  - `skills/current-state`: how the code does one thing today, step by step with file:line.
  - `skills/blast-radius`: what fires, filters or depends on one entity. `check_blast.py` checks both lists against the code.
  - `skills/design-options`: proposes a design, or judges one, starting from what already exists. `cases/preset-field` and `cases/csv-export` score its judge mode with `check/score_judge.py`.
  - `skills/panel-check`: several reviewers with different lenses, a skeptic, and a blind judge mode for scoring.
  - `playbooks/learn-from-run.md`: turns misses into proposed rules. A person approves each one.
  - `playbooks/build-a-scene.md`: builds a visual or 3D scene one round at a time with any agent that accepts an image. Each round starts from a reference image and a brief in the shape of `round-brief-shape.md`. `check_round_brief.py` fails a brief that lacks a part, and `cases/round-brief/` holds the synthetic fixtures.
  - `check_shared.py`: fails when a `../` path or link does not resolve, when a shared skill names the skill that calls it, or when a script is not called as `"$SKILL_DIR"/<path>`.
- `plugins/automate-me/hooks/` holds `hooks.json` and `read_size_hook.py`, which call `shared/check_read_size.py` to block oversized reads.

## Checks

Every check prints PASS or FAIL and exits 1 on FAIL. `shared/test_check_writing.py` also runs `check_writing.py` on every `SKILL.md`. From the repo root, run:

```
python3 plugins/automate-me/skills/shared/run_suite.py
```

It runs `setup.sh`, `check_shared.py` and every test, lists any SKIP by name in the summary, and CI runs it on every PR.

`query-db/check/test_guard.py` needs a local Postgres or a pulled `postgres:16` image. Without one, it prints SKIP and is listed in the summary. The `verify-web` PR case needs Node with Playwright. `check-palette/check/test_check_palette.py` needs Python Playwright with Chromium. Without them, it prints SKIP and is listed in the summary.

## Credits

Ideas adapted, with credit, from pstack by Lauren Tan (MIT): the `how`, `architect`, `blast-radius` and `reflect` skills, the Eval playbook, and the encode-lessons principle. Also from Cursor's `continual-learning` plugin (MIT).

Every rule names what enforces it: a script, a second model, or a person.

## License

MIT. See [LICENSE](LICENSE).
