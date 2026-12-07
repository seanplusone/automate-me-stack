# Planted files

Each file breaks one lint rule of the react-ts preset. `check/test_start_project.py` copies each one into a fresh scaffold and expects lint to fail on it.

- `FetchInComponent.tsx`, `WindowFetch.tsx` and `AxiosInComponent.tsx`: a network call outside `src/api`.
- `rtkQuery.ts` and `rtkQueryCore.ts`: an RTK Query import.
- `serverSlice.ts`: a slice that imports from `src/api`.

Second round:

- `SelfFetch.ts`, `fetchInScript.mjs`: a network call through `self` or in a file outside `src/`.
- `dynamicRtk.mjs`, `requireRtk.cjs`: a dynamic `import()` or `require()` of RTK Query.
- `dynamicSlice.ts`: a slice that loads `src/api` with a dynamic `import()`.
- `lazyFeature.ts`: a dynamic `import()` that lint allows.
