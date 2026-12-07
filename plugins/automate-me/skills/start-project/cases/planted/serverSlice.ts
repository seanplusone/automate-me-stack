import { createSlice } from "@reduxjs/toolkit";
import { fetchItems } from "../../api/items";

export const serverSlice = createSlice({
  name: "server",
  initialState: { loader: fetchItems },
  reducers: {},
});
