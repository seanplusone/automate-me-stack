import { createSlice } from "@reduxjs/toolkit";

export const dynamicSlice = createSlice({
  name: "dynamic",
  initialState: {},
  reducers: {},
});

export const loadItems = () => import("../../api/items");
