import { expect, test } from "@playwright/test";

test("a keyboard user can recover from an offline API without reloading", async ({
  page,
}) => {
  let available = false;
  await page.route("**/api/health", async (route) => {
    await route.fulfill({ status: available ? 204 : 503 });
  });
  await page.goto("/");
  const status = page.getByRole("status");
  await expect(status).toHaveText("Local API offline");

  await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: "Setup guide" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.keyboard.press("Tab");

  const retry = page.getByRole("button", { name: "Retry connection" });
  await expect(retry).toBeFocused();
  available = true;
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
