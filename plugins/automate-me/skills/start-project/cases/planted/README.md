# Planted files

Each file breaks one lint rule of the react-ts preset. `check/test_start_project.py` copies each one into a fresh scaffold and expects lint to fail on it.

- `FetchInComponent.tsx`, `WindowFetch.tsx` and `AxiosInComponent.tsx`: a network call outside `src/api`.
- `rtkQuery.ts` and `rtkQueryCore.ts`: an RTK Query import.
- `serverSlice.ts`: a slice that imports from `src/api`.
