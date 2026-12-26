import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import { once } from "node:events";
import { expect, test as base } from "@playwright/test";

// Start only on request so the recovery test can observe an offline API.
export const test = base.extend<{ startApi: (mode?: "demo") => Promise<void> }>(
  {
    startApi: async ({ request }, use) => {
      let server: ChildProcess | undefined;
      try {
        await use(async (mode) => {
          const python = execFileSync("uv", ["python", "find"], {
            encoding: "utf8",
          }).trim();
          server = spawn(
            python,
            mode === "demo"
              ? ["-m", "tests.support.demo_server"]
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
        if (server && server.exitCode === null && server.signalCode === null) {
          const exited = once(server, "exit");
          server.kill();
          await exited;
        }
      }
    },
  },
);
