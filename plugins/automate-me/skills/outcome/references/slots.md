# Slots, traps and the fix-or-ask rule

## Score the slots

Show a small table: ✅ clear, ⚠️ vague, ❌ missing.

1. Before you start (big or ambiguous tasks only): ask questions and
   show a plan first?
2. Goal: what to do AND what decision the user will make with the result.
3. Must-haves / Check: each rule is checkable, has an id (`[m1]`),
   and names a command as its proof.
4. Output: what comes back, how many, which fields.
5. Verify: one ``m1: `command` `` line per id. Every claim names the
   run or file:line behind it, or says guess. The check cannot run
   the command or know that it passes.
6. If stuck: what to do when the goal can't be met. Loops need a cap.

A brief saved under `briefs/` also needs a `Workstream:` field that matches its folder and the project's `briefs/WORKSTREAMS` list. Pasted prompts and breakdown `--prompt` output need no Workstream field.

## Your decisions

For big build or design work (`Kind` is `build` or `design`, and `Plan first` starts with `yes`), the brief needs a `Your decisions` slot. For each big choice (an architecture or a pattern), the bot lists 2 or 3 options with trade-offs. The user picks one and writes a one-line why. The bot never writes the why.

```
- Your decisions:
  - <name>: Options: <A (trade-off)>; <B (trade-off)>; <C (trade-off)>. Pick: <option>. Why: <user's one-line why>
```

The brief check fails until each why is in. That failure is the point, so the bot stops and asks instead of filling it in. A why fails when it is empty, a bracketed template such as `<why>`, a marker such as tbd, only a note such as `ask the user`, or under 3 words. The options must differ, and the pick must name one of them. If two share a name, repeat one complete option in the pick, including its exact parenthetical note, such as `Postgres (RDS)`. The check cannot tell who typed the why. A reviewer reads it. Sign-off covers the recorded choices and reasons alongside Must-haves. Editing either requires a fresh yes. The build's report names the decision followed.

## Check for traps

One line each, only if present.

- Adjective with no proof: modern, valid, correct, clean. Turn it
  into a visible signal or an example.
- Judgment call with no example: suggest one yes and one no example,
  described in words (links go stale).
- Unknown treated as no: rules need yes / no / unknown (flag it).
- Hard rule vs taste: taste should be "flag, don't filter."
- Side effects with no guardrail: if the agent could push, comment,
  message, or edit, add "Report only" unless the user wants action.
- Vague scope: "the PRs," "the spec." Name links, branches, paths.
- Tool not named: if a check needs a browser, a test run, or images,
  say so, and check the tool actually works first.
- Stale context: facts that may have changed since they were written.

## Fix and run, or ask

Mechanical gaps (fix them yourself):
- Missing slot labels or structure
- Missing id or Verify command for a rule, when the user already gave the proof
- Missing evidence rule (slot 5)
- Missing "Report only" guardrail
- Missing output format, when the right one is obvious

Gaps only the user can fill (stop and ask):
- Which decision the result is for
- Scope: which PRs, files, spec, or branch
- Limits: budget, caps, deadlines
- Missing Verify command for a rule, when the user gave no proof
- Your decisions: which option, and why
- Anything that would make you guess at intent

If every gap is mechanical:
1. Show the table and the top fixes in 3 lines or fewer.
2. Show the fixed prompt.
3. Run it.

If any gap needs the user:
1. Show the table.
2. Ask only the questions you need, numbered, in one message.
3. Wait. After they answer, fix the prompt and run it.

Never fill a gap only the user can fill with a guess.
