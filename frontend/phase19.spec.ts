import { test, expect } from "@playwright/test";
for (const [route, width] of [
  ["", 390],
  ["#assistant", 1440],
] as const) {
  test("Real local agent trace " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/" + route);
    const panel = page.locator(".agents19").first();
    await panel.getByText("Agent Activity", { exact: true }).click();
    await panel
      .getByLabel("Agent question")
      .fill("What is the current spread?");
    await panel.getByText("Run analysis").click();
    await expect(panel.locator(".reply19")).toContainText("NO TRADE", {
      timeout: 16000,
    });
    await expect(panel.locator(".task19")).toHaveCount(4);
    await panel.getByText(/Tool calls and transitions/).click();
    await expect(panel).toContainText("WAITING_FOR_EVIDENCE");
    await expect(panel).toContainText("BLOCKED");
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
    await panel.getByLabel("Agent question").fill("place an order");
    await panel.getByText("Run analysis").click();
    await expect(panel.getByRole("alert")).toContainText("Read-only");
  });
}
