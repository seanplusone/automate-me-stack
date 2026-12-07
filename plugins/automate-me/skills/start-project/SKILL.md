---
name: start-project
description: Scaffold a new app or repo with feature folders, one api folder, one config place, tests beside the code, lint rules and CI from day one. Ships the react-ts preset with TanStack Query for server data and optional Redux Toolkit slices for complex client state. Use when starting a new app or repo, or when the user says "start a project", "kickoff", or "new app".
---

# start-project

Give every new app the same layout at kickoff. Each app gets feature folders, one api folder for all network calls, and one config place for environment values. Tests sit beside the code. Typecheck, lint, test scripts and CI work from day one.

The structure is stack-neutral. A preset maps that layout to concrete files. Only `presets/react-ts/` ships today. To add another stack, add a folder under `presets/` with a `preset.json` file plus `base/` (and optional `shared-state/`) files.

`$SKILL_DIR` is this skill's directory.

## Steps

1. Confirm the target folder is new or empty.
2. Pick the preset. Use `react-ts` for a React and TypeScript app.
3. Ask one size question, with suggested answer `no`: "Will many screens share complex client state, like editors or offline drafts?"
4. Run the scaffolder with `no` or `yes` from step 3:

```bash
python3 "$SKILL_DIR"/scaffold.py <target> --preset react-ts --name <name> --shared-state no
```

5. In `<target>`, install dependencies and run the scripts. `npm install` creates `package-lock.json`; commit that lockfile.

```bash
npm install
npm run typecheck
npm run lint
npm test
```

6. Verify the kickoff layout. The last line must be `KICKOFF: OK`.

```bash
python3 "$SKILL_DIR"/check/check_kickoff.py <target> --preset react-ts --shared-state no
```

## React and TypeScript rules

- TanStack Query owns server data.
- RTK Query is not offered, and lint blocks it.
- On a `yes`, Redux Toolkit slices with `createEntityAdapter` hold client state only, such as drafts, editor state and UI state.
- Slices never import from `src/api` and never hold server data.
- Query keys come only from `src/api/queryKeys.ts`.

## Lint rules

| Rule | Scope | What it blocks |
|---|---|---|
| Network calls only in `src/api` | `src/**` outside `src/api/**` | `fetch`, `window.fetch`, `globalThis.fetch`, `axios` |
| No RTK Query | Everywhere, including `src/api` | `@reduxjs/toolkit/query` and `@reduxjs/toolkit/query/*` |
| No api imports in slices | `src/store/**`, `*Slice.ts`, `*Slice.tsx` | Any import from `**/api` or `**/api/**` |

## What it does not do

- It does not change an existing app.
- It does not ship presets for stacks other than `react-ts`.
- `scaffold.py` writes files only. It never runs `npm` or touches the network.

## Tests

- `check/test_check_kickoff.py` checks `scaffold.py` and `check/check_kickoff.py` on both cases without Node.
- `check/test_start_project.py` runs `npm install`, typecheck, lint, tests and planted lint failures. It prints `SKIP` without Node 22.12 or later, and fails instead with `--require-node`.
