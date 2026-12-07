import { createEntityAdapter, createSlice } from "@reduxjs/toolkit";

export interface Draft {
  id: string;
  title: string;
  body: string;
  updatedAt: string;
}

const draftsAdapter = createEntityAdapter<Draft>({
  sortComparer: (a, b) => b.updatedAt.localeCompare(a.updatedAt),
});

const draftsSlice = createSlice({
  name: "drafts",
  initialState: draftsAdapter.getInitialState(),
  reducers: {
    draftAdded: draftsAdapter.addOne,
    draftUpdated: draftsAdapter.updateOne,
    draftRemoved: draftsAdapter.removeOne,
  },
});

export const { draftAdded, draftUpdated, draftRemoved } = draftsSlice.actions;
export const draftsReducer = draftsSlice.reducer;
export const draftsSelectors = draftsAdapter.getSelectors();
