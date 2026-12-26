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
