import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:3105";

export default defineConfig({
  // Each case owns the fixed loopback API port, including its offline phases.
  workers: 1,
  testDir: "./tests/functional",
  testMatch: "**/*.spec.ts",
  use: { baseURL },
  webServer: {
    command: "npm run dev -- --port 3105",
    url: baseURL,
    timeout: 120_000,
  },
});
