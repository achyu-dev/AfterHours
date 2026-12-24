import js from "@eslint/js";
import next from "@next/eslint-plugin-next";
import { defineConfig, includeIgnoreFile } from "eslint/config";
import { fileURLToPath } from "node:url";
import hooks from "eslint-plugin-react-hooks";
import globals from "globals";
import tseslint from "typescript-eslint";

export default defineConfig(
  includeIgnoreFile(fileURLToPath(new URL(".gitignore", import.meta.url))),
  {
    files: ["**/*.{js,cjs,mjs,jsx,ts,tsx}"],
    extends: [js.configs.recommended, tseslint.configs.recommendedTypeChecked],
    languageOptions: {
      globals: globals.node,
      parserOptions: {
        project: "./frontend/tsconfig.json",
        tsconfigRootDir: import.meta.dirname,
      },
    },
    rules: { "no-console": "warn" },
  },
  {
    files: ["frontend/**/*.{js,jsx,ts,tsx}", "tests/**/*.{jsx,tsx}"],
    extends: [hooks.configs.flat.recommended, next.configs["core-web-vitals"]],
    languageOptions: { globals: globals.browser },
    settings: { next: { rootDir: "frontend/" } },
  },
);
