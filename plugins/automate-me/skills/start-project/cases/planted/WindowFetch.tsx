export function WindowFetch() {
  const load = () => window.fetch("/items");
  return <button onClick={load}>Load</button>;
}
