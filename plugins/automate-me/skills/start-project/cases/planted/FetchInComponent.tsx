import { useEffect, useState } from "react";

export function FetchInComponent() {
  const [count, setCount] = useState(0);
  useEffect(() => {
    fetch("/items").then((r) => r.json()).then((rows: unknown[]) => setCount(rows.length));
  }, []);
  return <p>{count}</p>;
}
