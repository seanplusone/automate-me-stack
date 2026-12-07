// done: d2
import { describe, expect, it } from "vitest";
import {
  draftAdded,
  draftRemoved,
  draftsReducer,
  draftsSelectors,
  draftUpdated,
} from "./draftsSlice";

describe("draftsSlice", () => {
  it("adds, updates, and removes drafts", () => {
    const initial = draftsReducer(undefined, { type: "@@INIT" });

    const afterAdd = draftsReducer(
      initial,
      draftAdded({
        id: "d1",
        title: "Notes",
        body: "First line",
        updatedAt: "2026-01-01T00:00:00Z",
      }),
    );
    expect(draftsSelectors.selectAll(afterAdd)).toHaveLength(1);
    expect(draftsSelectors.selectById(afterAdd, "d1")?.title).toBe("Notes");

    const afterUpdate = draftsReducer(
      afterAdd,
      draftUpdated({
        id: "d1",
        changes: {
          title: "Updated notes",
          updatedAt: "2026-01-02T00:00:00Z",
        },
      }),
    );
    expect(draftsSelectors.selectById(afterUpdate, "d1")?.title).toBe(
      "Updated notes",
    );

    const afterRemove = draftsReducer(afterUpdate, draftRemoved("d1"));
    expect(draftsSelectors.selectAll(afterRemove)).toHaveLength(0);
  });
});
