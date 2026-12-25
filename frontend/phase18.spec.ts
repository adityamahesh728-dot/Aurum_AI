import { expect, test } from "@playwright/test";

test("stale fixture, abnormal spread, labels and explicit historical fallback", async ({
  page,
}) => {
  await page.route("**/api/stream?*", (r) => r.abort());
  await page.route("**/api/workspace/verified-cutoff?*", (r) =>
    r.fulfill({ json: { cutoff: 1738541700 } }),
  );
  await page.route("**/api/workspace?*", async (r) => {
    if (r.request().url().includes("as_of=")) return r.continue();
    const res = await r.fetch(),
      d = await res.json();
    if (d.status !== "HISTORICAL") {
      d.status = "DELAYED";
      d.spread_median = 0.2;
      d.quote = { status: "DELAYED", age: 7300, spread: 2 };
      d.bars = Array.from({ length: 20 }, (_, i) => ({
        time: 1738523700 + i * 900,
        open: 5,
        close: 6,
        high: 7,
        low: 4,
      }));
      d.marks = ["CHoCH", "Sweep"].map((kind) => ({
        kind,
        time: d.bars[10].time,
        level: 5,
        side: 1,
        layer: "internal",
      }));
    }
    await r.fulfill({ response: res, json: d });
  });
  await page.goto("/");
  await expect(page.locator(".ic-brief")).toContainText(
    "No eligible current analysis",
  );
  await expect(page.locator(".review18")).toContainText("SESSION UNVERIFIED");
  await expect(page.locator("[data-event]")).toHaveCount(1);
  await page.getByText("View Last Verified Analysis").click();
  await expect(page.locator(".review18")).toContainText(
    "LAST VERIFIED HISTORICAL ANALYSIS",
  );
  await expect(page.locator(".ic-market")).not.toContainText("bid");
  await page.getByLabel("Historical demonstration").selectOption("0");
  await expect(page.locator(".review18")).toContainText(
    "HISTORICAL DEMONSTRATION",
  );
  await expect(page.getByLabel("Analysis mode")).toHaveValue("strict");
});
test("wide spread uses recorded median and blocks stale readings", async ({
  page,
}) => {
  await page.addInitScript(() => {
    window.EventSource = class {
      onmessage?: Function;
      constructor() {
        setTimeout(
          () =>
            this.onmessage?.({
              data: JSON.stringify({ status: "DELAYED", age: 7300, spread: 2 }),
              lastEventId: "1",
            }),
          100,
        );
      }
      close() {}
    } as unknown as typeof EventSource;
  });
  await page.route("**/api/workspace?*", async (r) => {
    const response = await r.fetch();
    await r.fulfill({
      response,
      json: { ...(await response.json()), spread_median: 0.2 },
    });
  });
  await page.goto("/");
  await expect(page.locator(".review18")).toContainText("10.0×");
  await expect(page.locator(".clock13")).toContainText("2h 1m");
});
test("mobile drawer, contextual assistant, comparison and lab provenance", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 810 });
  await page.goto("/");
  await page.getByLabel("Toggle navigation").click();
  await page.getByRole("link", { name: "AI Assistant", exact: true }).click();
  await expect(page.getByLabel(/Optional local lens/)).toBeDisabled();
  await page.locator(".review18 a").click();
  await expect(page.locator(".matrix18 tbody tr")).toHaveCount(30);
  await page.getByLabel("Sort by").selectOption("Strategy");
  await page.locator(".matrix18 tbody button").first().click();
  await page.goto("/#lab");
  await expect(page.locator(".guide18")).toContainText(
    "Frozen feature snapshot",
  );
  await expect(page.locator(".guide18")).toContainText("Canonical M1 close");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    360,
  );
});
