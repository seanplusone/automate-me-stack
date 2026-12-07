import { useQuery } from "@tanstack/react-query";
import { fetchItems } from "../../api/items";
import { queryKeys } from "../../api/queryKeys";

export function useItems() {
  return useQuery({
    queryKey: queryKeys.items.all,
    queryFn: fetchItems,
  });
}
