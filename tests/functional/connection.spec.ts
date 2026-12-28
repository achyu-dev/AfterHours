import { readFile, writeFile } from "node:fs/promises";
import { expect } from "@playwright/test";
import { test } from "../support/local-api";

test("a local preview can be declined or applied and survives reload", async ({
  page,
  startApi,
}) => {
  await startApi("demo");
  const response = await page.goto("/demo");
  expect(response?.headers()["content-security-policy"]).toContain(
    "frame-ancestors 'none'",
  );
  const propose = page.getByRole("button", { name: "Preview format change" });
  const screening = page.getByText("A Lantern at Dusk");
  await expect(screening).toBeVisible();
  await expect(page.getByText("9:30 PM", { exact: true })).toBeVisible();
  await propose.click();
  await expect(page.getByText(/24-hour · 21:30/)).toBeVisible();
  await page.getByRole("button", { name: "Cancel" }).click();
  await expect(page.getByRole("status")).toContainText("Cancelled");
  await expect(page.getByText("9:30 PM", { exact: true })).toBeVisible();
  await propose.click();
  await page.getByRole("button", { name: "Confirm change" }).click();
  await expect(page.getByRole("status")).toContainText("Saved");
  await page.reload();
  await expect(page.getByText("21:30", { exact: true })).toBeVisible();
});

test("a keyboard user can recover from an offline API without reloading", async ({
  page,
  startApi,
}) => {
  await page.goto("/");
  const status = page.getByRole("status");
  await expect(
    status,
    "Stop the local API on port 8000 before testing",
  ).toHaveText("Local API offline");

  await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: "Setup guide" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.keyboard.press("Tab");

  const retry = page.getByRole("button", { name: "Retry connection" });
  await expect(retry).toBeFocused();
  await startApi();
  await page.keyboard.press("Enter");
  await expect(status).toHaveText("Local API connected");
  await expect(
    page.getByRole("button", { name: "Check connection again" }),
  ).toBeFocused();
});

test("an interrupted check on a phone keeps retry and instructions in view", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 640 });
  await page.route("**/api/health", (route) => route.abort());
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Retry connection" }),
  ).toBeInViewport();
  await page.getByRole("button", { name: "Setup guide" }).click();
  await expect(page.getByRole("dialog")).toContainText("uv sync --locked");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    360,
  );
});

test("a local profile reload keeps the last valid display and preserves the file", async ({
  startApi,
  profileFile,
  page,
}) => {
  await startApi("demo");
  await page.goto("/chat");
  await page.getByRole("button", { name: "Settings" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("Bengaluru");
  const edited =
    (await readFile(profileFile, "utf8")).replace("Bengaluru", "Sample City") +
    "\n## Notes\n\n- fictional-only-note\n";
  await writeFile(profileFile, edited);
  const reload = dialog.getByRole("button", { name: "Reload profile" });
  await reload.click();
  await expect(dialog).toContainText("Sample City");
  await expect(dialog).not.toContainText("fictional-only-note");
  expect(await readFile(profileFile, "utf8")).toBe(edited);
  const bad = edited
    .replace("Asia/Kolkata", "Invalid/Example")
    .replace("Sample City", "New Place");
  await writeFile(profileFile, bad);
  await reload.click();
  await expect(dialog).toContainText("Keeping last valid settings");
  await expect(dialog).toContainText("Sample City");
  await expect(dialog).not.toContainText("New Place");
  expect(await readFile(profileFile, "utf8")).toBe(bad);
});

test("offline chat resolves an ordinal, corrects a draft date and clears context", async ({
  startApi,
  page,
}) => {
  await startApi("demo");
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("/chat");
  const log = page.getByRole("log");
  const message = page.getByRole("textbox", { name: "Message" });
  async function say(text: string) {
    await message.fill(text);
    await message.press("Enter");
    await expect(message).toHaveValue("");
  }
  await say("show ideas");
  await expect(
    log.getByRole("button", { name: /A Lantern at Dusk/ }),
  ).toBeVisible();
  await say("tomorrow");
  await expect(log).toContainText("Which item");
  await say("the first one");
  await expect(log).toContainText("A Lantern at Dusk selected");
  await say("what about tomorrow?");
  await expect(log).toContainText("Draft only");
  await say("Actually, move that to Friday");
  await expect(log).toContainText("A Lantern at Dusk · Friday");
  await page.getByRole("button", { name: "Cancel" }).click();
  await expect(log).toContainText("Cleared the selection");
  await say("the first one");
  await expect(log).toContainText("Which result?");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    360,
  );
});

test("structured timer and text correction share one approval", async ({
  startApi,
  page,
}) => {
  await startApi("demo");
  await page.goto("/chat");
  await page.getByRole("button", { name: "Timer", exact: true }).click();
  await page.getByLabel("Minutes").fill("2");
  await page.getByRole("button", { name: "Preview timer" }).click();
  await expect(page.getByText("Set session timer to 2 min?")).toBeVisible();
  await expect(page.getByRole("timer")).toHaveCount(0);
  await page
    .getByRole("textbox", { name: "Message" })
    .fill("timer for 3 minutes");
  await page.getByRole("button", { name: "Send message" }).click();
  await expect(page.getByText("Set session timer to 3 min?")).toBeVisible();
  await page.getByRole("button", { name: "Confirm timer" }).click();
  await expect(page.getByRole("log")).toContainText("Started a 3-minute timer");
  await page.reload();
  await expect(page.getByRole("timer")).toContainText("left");
});

test("history previews a scope, cancels and forgets only references", async ({
  startApi,
  page,
}) => {
  await startApi("demo");
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("/chat");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await button("Timer").click();
  await button("Preview timer").click();
  await button("Confirm timer").click();
  await button("Sample plan").click();
  await expect(page.getByText(/Selected · Screening/)).toBeVisible();
  await page.route(
    "**/local/history",
    (route) => route.fulfill({ status: 503 }),
    { times: 1 },
  );
  await button("History").click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("alert")).toContainText("Couldn’t verify");
  await button("Refresh history").click();
  await expect(dialog).toContainText(
    "Temporary folder · demo/afterhours.sqlite3",
  );
  await button("Preview clear").click();
  await expect(dialog).toContainText("Clear 1 record");
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await expect(dialog).toContainText("Cancelled. Nothing cleared.");
  await expect(dialog).toContainText("Conversation · 1 linked");
  await button("Preview clear").click();
  await button("Confirm clear").click();
  await expect(dialog).toContainText("Cleared 1 record.");
  await expect(dialog).toContainText("No records");
  await dialog.getByRole("combobox").selectOption("actions");
  await expect(dialog).toContainText("Session timer · applied");
  await button("Close history").click();
  await expect(page.getByRole("timer")).toBeVisible();
  await expect(page.getByRole("log")).not.toContainText("Screening");
  const input = page.getByRole("textbox", { name: "Message" });
  await input.fill("tomorrow");
  await input.press("Enter");
  await expect(page.getByRole("log")).toContainText("Which item");
});
