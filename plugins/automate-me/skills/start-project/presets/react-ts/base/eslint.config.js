import js from "@eslint/js";
import globals from "globals";
import tseslint from "typescript-eslint";

const networkMessage =
  "Network calls live in src/api. Call a function from src/api through a TanStack Query hook.";
const rtkQueryMessage =
  "RTK Query is not used. Server data goes through TanStack Query in src/api.";
const sliceApiMessage =
  "A slice holds client state only and cannot import src/api.";

const rtkQueryPaths = [
  { name: "@reduxjs/toolkit/query", message: rtkQueryMessage },
];
const rtkQueryPatterns = [
  { group: ["@reduxjs/toolkit/query/*"], message: rtkQueryMessage },
];
const axiosPaths = [{ name: "axios", message: networkMessage }];
const sliceApiPatterns = [
  { group: ["**/api", "**/api/**"], message: sliceApiMessage },
];

export default [
  { ignores: ["dist", "node_modules"] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: ["**/*.{ts,tsx,js,jsx}"],
    languageOptions: {
      globals: globals.browser,
    },
    rules: {
      "no-restricted-imports": [
        "error",
        {
          paths: rtkQueryPaths,
          patterns: rtkQueryPatterns,
        },
      ],
    },
  },
  {
    files: ["src/**/*.{ts,tsx,js,jsx}"],
    ignores: ["src/api/**"],
    rules: {
      "no-restricted-globals": [
        "error",
        { name: "fetch", message: networkMessage },
      ],
      "no-restricted-properties": [
        "error",
        { object: "window", property: "fetch", message: networkMessage },
        { object: "globalThis", property: "fetch", message: networkMessage },
      ],
      "no-restricted-imports": [
        "error",
        {
          paths: [...rtkQueryPaths, ...axiosPaths],
          patterns: rtkQueryPatterns,
        },
      ],
    },
  },
  {
    files: ["src/store/**/*.{ts,tsx,js,jsx}", "src/**/*Slice.{ts,tsx,js,jsx}"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          paths: [...rtkQueryPaths, ...axiosPaths],
          patterns: [...rtkQueryPatterns, ...sliceApiPatterns],
        },
      ],
    },
  },
];
