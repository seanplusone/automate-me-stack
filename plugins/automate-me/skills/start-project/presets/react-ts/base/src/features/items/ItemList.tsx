import { useItems } from "./useItems";

export function ItemList() {
  const { data, isPending, isError } = useItems();

  if (isPending) {
    return <p>Loading items...</p>;
  }

  if (isError) {
    return <p>Could not load items.</p>;
  }

  return (
    <ul>
      {data.map((item) => (
        <li key={item.id}>{item.title}</li>
      ))}
    </ul>
  );
}
