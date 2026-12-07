import axios from "axios";

export function AxiosInComponent() {
  const load = () => axios.get("/items");
  return <button onClick={load}>Load</button>;
}
