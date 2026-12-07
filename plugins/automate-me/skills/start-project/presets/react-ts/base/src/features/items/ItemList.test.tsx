// done: d1
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ItemList } from "./ItemList";

vi.mock("../../api/items", () => ({
  fetchItems: vi.fn().mockResolvedValue([{ id: "1", title: "First item" }]),
}));

afterEach(() => {
  cleanup();
});

describe("ItemList", () => {
  it("renders items returned by the api", async () => {
    const queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <ItemList />
      </QueryClientProvider>,
    );

    expect(await screen.findByText("First item")).toBeTruthy();
  });
});
