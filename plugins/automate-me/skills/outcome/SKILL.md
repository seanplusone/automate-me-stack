---
name: outcome
description: Turn a rough idea, often a spoken ramble or a voice transcript, into a brief an agent can run. Sorts what was said into decisions, thinking aloud, tangents, questions and facts. Then it fills the slots in references/slots.md and marks every gap unknown with the one question that fills it. It reads the brief back with at most 3 questions. Nothing runs from a ramble until the user says yes. It also checks and tightens a draft prompt before an agent runs it. Use for /outcome, "here's a rough idea", "I'm just thinking out loud", or a long unstructured message about building, reviewing, designing, learning or deciding something. When a message looks like a ramble, offer it in one line first.
---

# Outcome

A rough idea arrives as a ramble. It mixes firm decisions with "maybe", drifts into tangents, and leaves the most important limits unsaid. This skill turns it into a brief with the shape of a prompt that works for an agent. It never fills a gap with a guess.

Voice is only how the text arrives. The skill works on the transcript, typos and all.

`$SKILL_DIR` is this skill's directory, printed as "Base directory for this skill" when it loads.

## When to offer it

The user can type `/automate-me:outcome`. They can also type `/automate-me:outcome` with a draft prompt they already wrote. A message may be a long ramble with no clear ask. Then offer it in one line: "Want me to turn this into a brief first?" Without a yes, answer the message as usual. With a yes, the skill shows the read-back and stops there. Nothing else runs until the user says yes to the brief.

If the goal is vague, offer to help define what finished looks like. When the person wants that help, use [one question at a time](references/shape-idea.md). Treat this as brainstorming even if they pasted a draft. Respect the offer above for a ramble. Return to the read-back and wait for their yes.

## A draft prompt you already wrote

If the user hands over a draft prompt instead of a ramble, skip the sort in step 1. If the task is small, quick and easy to redo (a typo fix, a one-line change, a quick lookup), say "Fine as is" and run it. Otherwise score the draft with references/slots.md, fix the mechanical gaps, ask only what the user must answer, then show the fixed prompt and run it. Never fill a gap only the user can fill with a guess. This is the one case that runs without a read-back, because the user wrote the prompt and asked for it to run. A ramble still waits for a yes.

## Kinds of rough idea

Name the kind in the brief's `Kind` slot. It changes what Output and Verify look like. The second table lists limits to check for every brief of that kind, even when the speaker never mentions them. If the ramble doesn't settle one, it becomes an unknown.

| Kind | One-line example | Output and Verify lean on |
|---|---|---|
| build | "sketch an ERD for the booking app" | a diagram or code, checked against the named entities and rules |
| review | "go through this PRD, find the holes" | gaps and questions, each tied to a section or line |
| design | "think through how the sync job should scale" | options with tradeoffs, each claim tied to the code or a run |
| learn | "help me understand how indexes work" | an explanation plus a short check of understanding, every source cited |
| search/decide | "find me a 3 bed apartment under budget" | a ranked list with fields, every claim backed by a listing or a photo |
| ui | "clean up the cramped settings page" | a rendered screen or diff, checked against the named Design facts file |

Check even if unsaid:

| Kind | Limits |
|---|---|
| build | scale, who owns each part, what already exists |
| review | deadline, who reads it, how many items at most |
| design | load, hard constraints such as cost or stack, who decides |
| learn | version, data size, where an example may run |
| search/decide | timing, location or scope, hard cap versus target |
| ui | palette, locked decisions, and the visual bar live in the named Design facts file |

A ui brief also needs a Design facts path (`- Design facts: <path>`), resolved from the brief's folder, with an absolute path used as given. The Design facts existence check prints SKIP, not PASS, when no brief path is given.

## 1. Sort what was said

Read the whole input before writing anything. Put every sentence in one of five piles:

| Pile | What it is | Example |
|---|---|---|
| Decision | Stated firmly | "carpet only in the bedrooms is fine" |
| Thinking aloud | Hedged: "maybe", "I think", "kind of" | "maybe reviews later" |
| Tangent | Off the goal | "the pricing page is a mess too" |
| Question | Something the speaker asked | "can a dog have two owners?" |
| Fact | Names, numbers, links, files | "2000", "Zindleford", "the PRD in the shared folder" |

Keep the speaker's own words for every number and name. Never round, convert or "fix" them. If they said "4k", write "4k". If they gave two numbers, do not add them up and call the sum a limit.

How each pile lands in the brief:

- **Self-correction.** "Actually X" or "no wait, X" replaces what came before. Keep only the corrected version. Do not keep both.
- **Decision.** It becomes a must-have or a taste item.
- **Thinking aloud.** If the work can start on it and a wrong guess is cheap to fix, keep it as an item and end it with "(hedged, confirm)". If the answer changes the shape of the work (a table, a cap, the scope), it becomes an unknown. It is never a plain must-have.
- **Tangent.** It goes to the Parking lot and is not acted on.
- **Question the agent can answer by looking.** Examples are "does the PRD cover annual plans?" or "why does an index help?". It becomes a Must-haves item `investigate: <question>`.
- **Question only the user can answer.** Examples are "can a dog have two owners?" or "is 4k the cap?". It becomes an unknown.
- **Exclusion.** "Not now" or "skip X" becomes a Must-haves item `out of scope: <X>`. If it is an idea for later ("maybe later"), it also goes to the Parking lot so it is not lost.
- **Process ask.** "Do them in parallel", "one agent per source" or "have someone double check" each have a slot. How the work is split goes in Skills as `how: <...>`. A second checker goes in Verify. "Report only" goes in If stuck.

## 2. Fill the brief

Use the slots in [references/slots.md](references/slots.md), under Score the slots. Read them there; this skill does not restate them. The brief adds five slots of its own: Workstream, Kind, Skills, Parking lot and Unknowns. Decision is split out of Goal so it can be marked unknown on its own line.

Ask for the workstream first, before filling other slots. The workstream question comes before the read-back and does not count toward its 3-question cap. From the current folder, look for `briefs/WORKSTREAMS` in that folder and in each parent, and offer the names in the first list you find. Lines starting with `#` are comments and are not offered as names. If no list is found, ask the user before creating `briefs/WORKSTREAMS`, and never create that file on your own. Then write the brief yourself to `<that-briefs-folder>/<workstream>/<feature>.md`, beside the list, one line per slot. Do not leave the path for the caller to invent. Use the labels exactly as the template shows them. A note in brackets after a label, as in `- Taste (flag, don't filter):`, is allowed. Workstream is required, and every other slot except Kind, Design facts, Signed-off and Your decisions is required. Your decisions is required when Kind is build or design and Plan first starts with yes.

Once Kind is ui, ask for the design facts file path right away, before filling other slots. If none exists, offer to start one in the project's own repo, never in this plugin. Like the workstream question, this ask does not count toward the 3-question cap.

```
# Brief: <short title>

- Workstream: <name>
- Kind: build | review | design | learn | search/decide | ui
- Plan first: yes: <what the plan shows first> | none needed
- Goal: <what to do>
- Decision: <what the user will decide with the result>
- Context: <what exists: repo, files, links, prior decisions>
- Your decisions:
  - <name>: Options: <A (trade-off)>; <B (trade-off)>. Pick: <option>. Why: <user's one-line why>
- Must-haves:
  - [m1] <checkable rule>
  - [m2] <rule proved by the full suite>
  - investigate: <a question the agent answers by looking>
  - out of scope: <what the speaker excluded>
- Taste: <preferences, each "flag, don't filter", with its visible signal>
- Output: <what comes back, how many, which fields>
- Verify:
  - Each round:
  - m1: `<command or script path that exits 0 when the rule holds>`
  - Before merge:
  - m2: `<full suite command>`
- If stuck: <stop rule, loop cap, never loosen a must-have without asking, report only>
- Skills:
  - <skills to call later; none run yet>
  - how: <how the work is split, e.g. in parallel>
- Parking lot: <tangents, not acted on>
- Unknowns:
  - unknown: <the one question that fills it>?

## Questions

1. <question>?
```

A slot with more than one item puts each on its own indented `  - ` line.

Each Must-haves rule gets an id (`[m1]`) and one Verify line with a backticked command that the brief writer proposes. If a rule has no command yet, write `unknown: <what command proves it?>` in Must-haves instead of a rule, and ask it in the read-back. `investigate:` and `out of scope:` items take no id and no Verify line. With no rules, Verify is `none`. check_brief.py cannot run the command or know that it passes. The builder runs every Verify command with `python3 "$SKILL_DIR"/check/proof.py run <brief.md> <out dir>`. The work is not done until `python3 "$SKILL_DIR"/check/proof.py check <brief.md> <out dir>` passes.

Verify holds two lists, `Each round:` and `Before merge:`, each with at least one id line. `check_brief.py` prints STOP for a flat Verify list, a missing or empty list, or an id before the first heading.

**Each round** runs after every fix, with the tests mapped to Done lines and a fast smoke check. **Before merge** runs once, when the PR is opened. That run is verify:pr, the exact command CI will run later. It is never skipped, because scoped tests miss config, CSS and end-to-end changes.

Plan first is the agent's call, never a question for the user. Write `yes: <what the plan shows>` when the work is big, runs many agents, or costs real time or money. Write `none needed` when it is one pass the user can redo cheaply.

Skills: propose skills that fit, from this plugin or the user's own. Examples: review-prd for a PRD (it has a light pass), review-pr for a PR, explain-doc for a long doc, write-edd for a design, decode-ask for a colleague's message. Do not run any of them yet. If the speaker wants what worked saved, say so here too; the Learn section below has the steps.

### Your decisions

Ask about one choice at a time. If the person cannot name the trade-off, show a small example drawn from their task. Let them explain their reason in their own words. Do not invent a preference, reason or approval. Give each choice a unique name and its fields once, in order. Keep later observations separate from the original decision.

For big build or design work (`Kind` is `build` or `design`, and `Plan first` starts with `yes`), list 2 or 3 options with trade-offs for each big choice. Ask the user to pick an option and say why in the read-back. That ask counts toward the 3-question cap. Paste the user's own words as the Why. The bot never writes the why. When the user's ramble already states a pick and a reason, quote those words as the Why. The brief check fails while a why is missing, so ask the user and never fill it in. A why fails when it is empty, a bracketed template such as `<why>`, a marker such as tbd, only a note such as `ask the user`, or under 3 words. The options must differ, and the pick must name one of them. The check cannot tell who typed the why, so a reviewer reads it. Write `none needed: <reason>` only when the work has no architecture or pattern choice. The build's report names the decision followed.

## 3. Mark unknowns, never guess

A slot the speaker did not fill is written `unknown: <the one question that fills it>?`. List every unknown again under Unknowns. A gap filled with a plausible guess is worse than an honest unknown, because nobody checks a guess.

Never offer a default next to an unknown ("unknown: which fields? Default: link and price"). A default is a guess the user has to catch. Leave the unknown on its own. The agent may say what it does until the answer comes, but only when that changes no result, for example "lists what the photos show and does not rate it".

Then check the "Check even if unsaid" table for the brief's kind. Each limit there that the ramble does not settle becomes an unknown.

Then apply the trap list in references/slots.md to the brief, one line per trap found:

- An adjective with no proof (modern, clean, good, correct) becomes the visible signal that shows it, or an unknown asking for one.
- Unknown treated as no: a rule answers yes, no or unknown, and unknown is flagged, not dropped.
- Taste is "flag, don't filter". Only a decision stated firmly becomes a must-have.
- Side effects (post, message, apply, edit, buy) get "report only" in If stuck unless the user asked for the action.
- Vague scope ("the PRD", "the repo") names a link, path or branch, or becomes an unknown.
- A check that needs a tool (a browser, images, a test run) names it.

Run `python3 "$SKILL_DIR"/check/check_brief.py <brief.md>` and fix what it flags. It checks the shape. Every slot is present once and filled, and Plan first says yes or none needed. Every unknown has a question and no default beside it. Tagged items sit in their slots, there are at most 3 questions, and no slot is only an adjective. Every Must-haves rule has a unique id paired with one backticked Verify command. When Kind is build or design with Plan first yes, or when Your decisions is present, it checks options, pick, and a real why. Given the file path, it walks up from the brief's folder, looks for `briefs/WORKSTREAMS` at each directory, and checks the Workstream field against the parent folder and that list. Path checks that cannot run print SKIP, not PASS. If `briefs/WORKSTREAMS` is missing, it fails with a message to ask the user before creating the file. Run `python3 "$SKILL_DIR"/../shared/check_writing.py <brief.md>` and rewrite the lines it flags.

## 4. Read back

Show the brief, one line per slot. Under it, ask at most 3 numbered questions. Ask only what nobody but the user can answer. When more unknowns compete than there are questions, ask the ones that would change the result most, in this order:

1. which decision the result is for;
2. hard limits and scope: budget or cap, dates, area, which files or set;
3. intent: what a vague word means to the user, such as "clean" or "really good".

Related unknowns about one subject may share a question. The rest stay listed under Unknowns. The agent reports them in its output and does not guess them. End with "Say yes, or answer the questions, and I'll run it."

Nothing runs until the user says yes. The agent writes the brief, shows the human the Done (Must-haves) and any Your decisions entries, and stops. Only a yes covering the displayed requirements and choices counts as sign-off. A general go-ahead to start work does not count. If the answers change the Done, show it again and wait for a yes. On that yes, the agent writes `- Signed-off: <who>, <YYYY-MM-DD>, via <where the yes was given>, sha256=<hash>` before any Questions heading. Get the hash with `python3 "$SKILL_DIR"/check/check_signoff.py hash <brief.md>`. Name where the yes was given in `via`. The line is plain text, so the check cannot tell who typed it.

## 5. Hand off

After the yes:

1. Fold the answers into the brief. A slot that was unknown now holds the user's words.
2. Score the final brief with references/slots.md (the slots table and the traps).
3. At the start of the build, run `python3 "$SKILL_DIR"/check/check_signoff.py <brief.md>`. Editing a Must-have or any Your decisions entry voids the sign-off. On exit 2 (STOP), show the human the Done and choices again and ask for a new yes.
4. Run it, or the proposed skills, by the fix-or-ask rule in references/slots.md. A gap only the user can fill still stops the run.
5. Before every commit, run `python3 "$SKILL_DIR"/check/secret_scan.py` or install the hook once with `--install`. Scan the branch commits with `--range <base>..HEAD`. On exit 1, do one cleanup and rerun. On exit 2, stop and report to the human. Never retry or use `--no-verify` to bypass the scan.
6. After the tests-first commit, run `python3 "$SKILL_DIR"/check/check_test_edits.py <tests-first sha>` before each fix commit and before `proof.py`. New tests are fine. On exit 2 (STOP), stop and report to the human. Never edit the test back to get past the stop.
7. After the build, run `python3 "$SKILL_DIR"/check/proof.py run <brief.md> <out dir>` from the folder the Verify commands assume. It saves each command's exit code, the command, and its output as `<out dir>/verify-<id>.txt`. It also writes `<out dir>/proof-summary.txt` with the starting HEAD sha, whether the git tree is dirty, and a PASS or FAIL line. Paths under the out dir and gitignored files do not count as dirty. Keep the out dir with the PR evidence. The work is not done until `python3 "$SKILL_DIR"/check/proof.py check <brief.md> <out dir>` passes on a clean tree at that HEAD. It does not prove the command tests the right thing. The PR review still reads each command. `proof.py run` writes a seal in the git dir, so rerun it whenever you need fresh proof and never edit proof files. If hand-edited proof, proof with a stale sha edited to match HEAD, or copied proof would otherwise pass, `check` reports STOP with exit 2 until a human runs `proof.py --reset`. The seal cannot prevent forgery by an agent that edits the seal inside the git dir.

### Running work in parallel

Use `- Run mode: one-at-a-time` unless parallel work is authorized. Older briefs without a mode run one at a time. A suggestion in Skills never grants permission.

For parallel work, add these lines before Questions. Use `- Parallel writes: read only` when nobody writes.

```
- Run mode: parallel
- Parallel writes:
  - eyes | copy | portrait | portrait-eyes
  - hair | copy | portrait | portrait-hair
  - tests | seed | order 1042 | order 1042 trial
```

Each row names one owner, an action, the original record or file, and a unique target. Use distinct names or relative paths. Use letters, digits, spaces, dots, hyphens, underscores or #. Reserve slashes for folders. Keep outputs outside each other and the source folders. One person integrates the results afterward. The checker compares declared names only. Verify that every actual write has a matching row, paths resolve separately and the copies exist before starting. If that fails, run one at a time.

For parallel work, brief each subagent with one part of the brief and the same Verify and If stuck lines. A different worker in the `review` role checks the work before the results come back.

### Roles at a handoff

Skills dispatch by role, never by a model name. Choose the model and effort only at a handoff, never mid-turn. Scripts run the mechanical checks.

- `build` plans and builds, including small scoped edits.
- `build-hard` takes over after a failed build.
- `review` does the first review. Its first option is the second reviewer.
- `helper` reads, summarizes, and leaves files alone.

The shipped map is `plugins/automate-me/skills/outcome/references/default-role-map.toml`. The user map is `~/.automate-me/role-map.toml`. Set `AUTOMATE_ME_ROLE_MAP` to change its path. The project map is `.automate-me/role-map.toml` at the git root. Set `AUTOMATE_ME_PROJECT_ROLE_MAP` to change its path. The project wins over user, and user wins over default, per role.

Before each handoff, run `python3 "$SKILL_DIR"/check/check_roles.py --builder <builder> --reviewer <reviewer>`. Pass the chosen models or vendors. The check prints the layer each role came from. It prints STOP if a role is missing or unknown, lacks a default or effort, or gives helper permission to edit. It also stops if build-hard or review lists a light model. If the builder and reviewer share a vendor or family, it prints STOP on a map with multiple vendors and WARN on a map with one vendor.

The default map follows the Nov 2026 model routing research. See the [Antigravity model guide](https://antigravity.google/docs/models/).

## Iterate

A later message often changes the ask: "actually carpet only in bedrooms", "peek the next 100 up". Update the brief in place. Show only the lines that changed, marked old and new, and rerun the brief check. Do not rebuild the whole brief or re-ask questions already answered.

## Learn

When a run teaches something, offer once to save it. Examples are a filter that dropped good results, or a better proof source (photos over descriptions). Use the steps in [learn-from-run](../shared/playbooks/learn-from-run.md). A person approves each saved rule. A one-off fact stays out of shared rules and goes to the user's own notes, if they want it kept.

## Why

A spoken idea holds the goal, but the limits come out half-said ("we can go up to 4k if it's really good"). The tangents sound as firm as the decisions. An agent handed the raw ramble guesses the missing limits and acts on the tangents. Sorting first, then marking gaps as questions, makes the user's answers the only source for what was left unsaid.
