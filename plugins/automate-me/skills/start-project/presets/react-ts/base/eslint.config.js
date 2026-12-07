import js from "@eslint/js";
import globals from "globals";
import tseslint from "typescript-eslint";

const allFiles = ["**/*.{ts,tsx,js,jsx,mjs,cjs}"];
const sliceFiles = [
  "src/store/**/*.{ts,tsx,js,jsx,mjs,cjs}",
  "src/**/*Slice.{ts,tsx,js,jsx,mjs,cjs}",
];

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

const rtkQuerySyntax = [
  {
    selector:
      "ImportExpression[source.value=/^@reduxjs\\/toolkit\\/query(\\/|$)/]",
    message: rtkQueryMessage,
  },
  {
    selector:
      "CallExpression[callee.name='require'][arguments.0.value=/^@reduxjs\\/toolkit\\/query(\\/|$)/]",
    message: rtkQueryMessage,
  },
];

const sliceApiSyntax = [
  {
    selector: "ImportExpression[source.value=/(^|\\/)api(\\/|$)/]",
    message: sliceApiMessage,
  },
  {
    selector:
      "CallExpression[callee.name='require'][arguments.0.value=/(^|\\/)api(\\/|$)/]",
    message: sliceApiMessage,
  },
];

export default [
  { ignores: ["dist", "node_modules", "coverage"] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: allFiles,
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
      "no-restricted-syntax": ["error", ...rtkQuerySyntax],
    },
  },
  {
    files: allFiles,
    ignores: ["src/api/**"],
    rules: {
      "no-restricted-globals": [
        "error",
        { name: "fetch", message: networkMessage },
      ],
      "no-restricted-properties": [
        "error",
        { object: "window", property: "fetch", message: networkMessage },
        { object: "self", property: "fetch", message: networkMessage },
        { object: "globalThis", property: "fetch", message: networkMessage },
      ],
      "no-restricted-imports": [
        "error",
        {
          paths: [...rtkQueryPaths, ...axiosPaths],
          patterns: rtkQueryPatterns,
        },
      ],
      "no-restricted-syntax": ["error", ...rtkQuerySyntax],
    },
  },
  {
    files: sliceFiles,
    rules: {
      "no-restricted-imports": [
        "error",
        {
          paths: [...rtkQueryPaths, ...axiosPaths],
          patterns: [...rtkQueryPatterns, ...sliceApiPatterns],
        },
      ],
      "no-restricted-syntax": ["error", ...rtkQuerySyntax, ...sliceApiSyntax],
    },
  },
];
