# Planted files

Most files break one lint rule of the react-ts preset. `lazyFeature.ts` is the exception: it is a dynamic `import()` that lint should allow. `check/test_start_project.py` and `check/test_lint_gaps.py` copy each file into a fresh scaffold. They expect lint to fail on each file except `lazyFeature.ts`.

- `FetchInComponent.tsx`, `WindowFetch.tsx` and `AxiosInComponent.tsx`: a network call outside `src/api`.
- `rtkQuery.ts` and `rtkQueryCore.ts`: an RTK Query import.
- `serverSlice.ts`: a slice that imports from `src/api`.

Second round:

- `SelfFetch.ts`, `fetchInScript.mjs`: a network call through `self` or in a file outside `src/`.
- `dynamicRtk.mjs`, `requireRtk.cjs`: a dynamic `import()` or `require()` of RTK Query.
- `dynamicSlice.ts`: a slice that loads `src/api` with a dynamic `import()`.
- `lazyFeature.ts`: a lazy import of a feature. Lint allows it.
