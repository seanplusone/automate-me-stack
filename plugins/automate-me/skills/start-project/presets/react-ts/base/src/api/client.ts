import { config } from "../config/env";

export async function getJson<T>(path: string): Promise<T> {
  const url = new URL(path, config.apiUrl).toString();
  const response = await fetch(url, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}
