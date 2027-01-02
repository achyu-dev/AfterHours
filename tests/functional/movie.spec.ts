import { expect, type Page } from "@playwright/test";
import { test } from "../support/local-api";

async function say(page: Page, text: string) {
  const input = page.getByRole("textbox", { name: "Message" });
  await input.fill(text);
  await expect(
    page.getByRole("button", { name: "Send message" }),
  ).toBeEnabled();
  await input.press("Enter");
  await expect(input).toHaveValue("");
}

test("an indirect clue becomes one approved agenda entry across restart", async ({
  page,
  startApi,
}) => {
  await startApi("movie");
  await page.goto("/chat");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const log = page.getByRole("log");
  await say(
    page,
    "Can you tell me a detective movie starring the guy who plays Iron Man?",
  );
  await expect(log).toContainText("Iron Man → Robert Downey Jr.");
  const first = log.getByRole("article").first();
  await expect(first).toContainText("Sherlock Holmes");
  await expect(first).toContainText("2009");
  await expect(first).toContainText("128 min · Local (demo) · Unwatched");
  await expect(first.getByRole("link", { name: "BFI" })).toHaveAttribute(
    "href",
    /^https:\/\/www.bfi.org.uk\//,
  );
  await first.getByRole("link", { name: "Library item" }).click();
  await expect(first).toContainText("Demo library · Sherlock Holmes");
  await say(page, "the first one");
  await say(page, "why did you choose this?");
  await expect(log).toContainText("Explain choice");
  await say(page, "Can I watch it tonight?");
  const preview = page.getByRole("region", { name: "Movie preview" });
  await expect(preview).toContainText("21:30–23:38");
  await expect(preview).toContainText(
    "15-minute gap applies between activities only",
  );
  await button("Agenda").click();
  await expect(page.getByRole("dialog")).toContainText("No confirmed plans");
  await button("Close agenda").click();
  await button("Confirm plan").click();
  await expect(log).toContainText("Added to the local agenda");
  await startApi("movie");
  await page.reload();
  await button("Agenda · 1").click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("article")).toHaveCount(1);
  await expect(dialog).toContainText("21:30–23:38");
  await button("Why this plan?").click();
  await expect(log).toContainText("Robert Downey Jr. played Iron Man");
  await expect(log).toContainText("128 minutes fit");
  await button("Agenda · 1").click();
  await button("Move to tomorrow").click();
  await button("Confirm move").click();
  await button("Agenda · 1").click();
  await expect(dialog).toContainText("Tue 29");
  await button("Cancel plan").click();
  await button("Confirm cancellation").click();
  await button("Agenda").click();
  await expect(dialog).toContainText("No confirmed plans");
});

test("mobile ambiguity, a different runtime and a booked evening do not create holds", async ({
  page,
  startApi,
}) => {
  await startApi("booked");
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("/chat");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const log = page.getByRole("log");
  await say(page, "A mystery starring the masked pilot");
  await expect(log).toContainText("Which actor");
  await say(page, "Find a sleuth film with Tony Stark's actor");
  await expect(log).toContainText("Sherlock Holmes");
  await say(page, "Una película de misterio con Capitana Lumen");
  await expect(log).toContainText(
    "83 min · Availability unknown · Watch status unknown",
  );
  await button("Choose La última pista").click();
  await button("Watch tonight").click();
  const preview = page.getByRole("region", { name: "Movie preview" });
  await expect(preview).toContainText("No fit on the requested day");
  await expect(preview).toContainText("Tue 29 Dec 2026 · 21:30–22:53");
  await button("Another time").click();
  await expect(preview).toContainText("Wed 30 Dec");
  await button("Save for later").click();
  await button("Confirm save").click();
  await button("Agenda").click();
  await expect(page.getByRole("dialog")).toContainText("No confirmed plans");
  await button("La última pista · 83 min").click();
  await button("Dismiss").click();
  await button("Confirm dismissal").click();
  await button("Agenda").click();
  await expect(page.getByRole("dialog")).toContainText("No saved films");
  await expect(page.getByRole("dialog")).toContainText("No confirmed plans");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    360,
  );
});

test("a Jellyfin link opens the matched edition and a failed refresh loses the status", async ({
  page,
  startApi,
  context,
}) => {
  await startApi("providers");
  await page.clock.install();
  await context.route("https://library.example.invalid/web/**", (route) =>
    route.fulfill({
      contentType: "text/html",
      body: "<h1>Fictional viewer</h1>",
    }),
  );
  await page.goto("/chat");
  const clue = "A mystery starring Tony Stark's actor";
  await say(page, clue);
  const card = page.getByRole("article").last();
  await expect(card).toContainText("129 min · In Jellyfin · Unwatched");
  const opened = page.waitForEvent("popup");
  await card.getByRole("link", { name: "Open in Jellyfin" }).click();
  const viewer = await opened;
  await expect(viewer).toHaveURL(
    `https://library.example.invalid/web/#/details?id=${"c".repeat(32)}&serverId=${"b".repeat(32)}`,
  );
  await viewer.close();
  await page.clock.fastForward(16 * 60 * 1000);
  await expect(card).toContainText(
    "Stale · search again · Watch status unknown",
  );
  await expect(
    card.getByRole("link", { name: "Open in Jellyfin" }),
  ).toHaveCount(0);
  await page.clock.setSystemTime(new Date());
  await say(page, clue);
  await expect(card).toContainText(
    "128 min · Jellyfin unavailable · Watch status unknown",
  );
  await expect(
    card.getByRole("link", { name: "Open in Jellyfin" }),
  ).toHaveCount(0);
});
