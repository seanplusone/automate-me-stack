---
name: start-project
description: Start a new project with generated boilerplate, a role for each folder, bounds on what each folder may do, and one check per bound. A script plants a break for each bound and fails if a check misses it. Use for "start a project", "new project", "set up a starter repo", or "add folder guardrails".
---

# Start project

A role is a folder's job. A bound is what that folder may and may not do. This skill ships no template, no scaffolder and no per-framework code. It works for any framework, stack and coding agent. The generated codebase and its checks are the source of truth.

## Run

1. **Ask which framework.** One question. Skip it if the user already named one.
2. **Generate the starter.** Have a strong model write the boilerplate, a role for each folder, the bounds, and one lint rule or test per bound.
3. **Write `bounds.json`.** Put it in the project root. Each bound has a plant, the text that breaks it, and the command that checks it.

```json
{
  "framework": "your framework",
  "roles": { "src/api": "server calls", "src/ui": "views only" },
  "bounds": [
    {
      "id": "only-api-fetches",
      "folder": "src/ui",
      "rule": "Only src/api may call fetch.",
      "plant": { "file": "src/ui/list.js", "text": "fetch('/items');\n" },
      "check": "! grep -rq 'fetch(' src/ui"
    }
  ]
}
```

4. **Offer a review.** The person may review the roles, bounds and checks, or write the checks themselves.
5. **Prove every check.** Run `python3 "$SKILL_DIR"/check_bounds.py <project dir>`. It plants each break in a copy and prints `CAUGHT` or `MISSED`. Fix each `MISSED` check and rerun until none is missed.

## Practice case

`cases/tiny-app` has one working check and one flawed check.
