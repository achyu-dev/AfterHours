import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:3105";

export default defineConfig({
  testDir: "./tests/functional",
  testMatch: "**/*.spec.ts",
  use: { baseURL },
  webServer: {
    command: "npm run dev -- --port 3105",
    url: baseURL,
    timeout: 120_000,
  },
});
