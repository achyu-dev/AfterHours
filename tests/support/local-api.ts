import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import { once } from "node:events";
import { copyFile, mkdtemp, rm } from "node:fs/promises";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { expect, test as base } from "@playwright/test";

// Start only on request so the recovery test can observe an offline API.
export const test = base.extend<{
  startApi: (mode?: "demo" | "movie" | "booked" | "providers") => Promise<void>;
  profileFile: string;
}>({
  profileFile: async ({ browserName }, use) => {
    const folder = await mkdtemp(
      join(tmpdir(), `afterhours-${browserName}-profile-`),
    );
    try {
      const file = join(folder, "USER.example.md");
      await copyFile("USER.example.md", file);
      await use(file);
    } finally {
      await rm(folder, { recursive: true, force: true });
    }
  },
  startApi: async ({ request, profileFile }, use) => {
    let server: ChildProcess | undefined;
    async function stop() {
      if (server && server.exitCode === null && server.signalCode === null) {
        const exited = once(server, "exit");
        server.kill();
        await exited;
      }
    }
    try {
      await use(async (mode) => {
        await stop();
        // Fail before sending requests if a developer's API is still running.
        const probe = createServer();
        probe.listen(8000, "127.0.0.1");
        await once(probe, "listening");
        await new Promise<void>((resolve) => probe.close(() => resolve()));
        const python = execFileSync("uv", ["python", "find"], {
          encoding: "utf8",
        }).trim();
        server = spawn(
          python,
          mode
            ? [
                "-m",
                "tests.support.demo_server",
                "--test-profile",
                profileFile,
                "--scenario",
                mode,
              ]
            : [
                "-m",
                "uvicorn",
                "backend.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
                "--no-access-log",
              ],
          { stdio: "inherit" },
        );
        await expect
          .poll(
            async () => {
              if (server?.exitCode != null)
                throw new Error("Test API exited during startup");
              const response = await request
                .get("http://127.0.0.1:8000/health", {
                  timeout: 1000,
                })
                .catch(() => undefined);
              return response?.ok();
            },
            { message: "Waiting for the test API on port 8000" },
          )
          .toBe(true);
      });
    } finally {
      await stop();
    }
  },
});
