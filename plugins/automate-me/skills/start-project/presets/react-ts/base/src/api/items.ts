import { getJson } from "./client";

export interface Item {
  id: string;
  title: string;
}

export function fetchItems(): Promise<Item[]> {
  return getJson<Item[]>("/items");
}
