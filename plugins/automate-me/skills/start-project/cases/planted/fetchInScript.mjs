export async function pull() {
  const res = await fetch("/items");
  return res.json();
}
