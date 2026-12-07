---
name: start-project
description: Scaffold a new app or repo with feature folders, one api folder, one config place, tests beside the code, lint rules and CI from day one. Ships the react-ts preset with TanStack Query for server data and optional Redux Toolkit slices for complex client state. Use when starting a new app or repo, or when the user says "start a project", "kickoff", or "new app".
---

# start-project

Give every new app the same layout at kickoff. Each app gets feature folders, one api folder for all network calls, and one config place for environment values. Tests sit beside the code. Typecheck, lint, test scripts and CI work from day one.

The structure is stack-neutral. A preset maps that layout to concrete files. Only `presets/react-ts/` ships today. To add another stack, add a folder under `presets/` with a `preset.json` file plus `base/` and optional `shared-state/` files. The `manifest` block in `preset.json` is how a preset for another stack declares its manifest file, scripts key, dependencies key and skip folders.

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
- RTK Query is not offered. Lint blocks its static import, its string-literal dynamic `import()` and its `require()`.
- On a `yes`, Redux Toolkit slices with `createEntityAdapter` hold client state only, such as drafts, editor state and UI state.
- Slices never import from `src/api` and never hold server data.
- Query keys come only from `src/api/queryKeys.ts`.

## Lint rules

| Rule | Scope | What it blocks |
|---|---|---|
| Network calls only in `src/api` | All linted files outside `src/api/**` | Direct `fetch`, `window.fetch`, `self.fetch`, `globalThis.fetch`, and static imports of the `axios` package |
| No RTK Query | Every linted file, including `src/api` and slices | Static `import`, string-literal dynamic `import()` and `require()` of `@reduxjs/toolkit/query` or `@reduxjs/toolkit/query/*` |
| No api imports in slices | `src/store/**` and `src/**/*Slice.*` | Static `import`, string-literal dynamic `import()` and `require()` of `src/api` |

Lint checks `.ts`, `.tsx`, `.js`, `.jsx`, `.mjs` and `.cjs` files, and ignores `dist`, `node_modules` and `coverage`.

## Limits

Lint does not catch these. Review them by hand:

- A dynamic `import("axios")`.
- An axios subpath import, such as `axios/dist/node/axios.cjs`.
- A template-literal dynamic import, such as ``import(`@reduxjs/toolkit/query`)``.
- Aliasing, for example `const f = Reflect.get(window, "fetch")`.
- An import path built from a variable.

## What it does not do

- It does not change an existing app.
- It does not ship presets for stacks other than `react-ts`.
- `scaffold.py` writes files only. It never runs `npm` or touches the network.

## Tests

- `check/test_check_kickoff.py`, `check/test_non_npm_preset.py` and `check/test_scaffold_guards.py` run without Node.
- `check/test_start_project.py` and `check/test_lint_gaps.py` require Node `^22.22.2`, `^24.15.0` or `26` and later. They print `SKIP` outside that range, and fail instead with `--require-node`.
