import { chromium } from "playwright";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
const root = process.env.AURUM_URL || "http://127.0.0.1:5173";
const browser = await chromium.launch({ channel: "chrome" });
mkdirSync("../data/reports/phase10", { recursive: true });
try {
  for (const width of [1440, 390]) {
    const p = await browser.newPage({
      viewport: { width, height: width === 390 ? 844 : 1000 },
    });
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto(root + "/#backtests");
    await p.locator(".btmetrics").waitFor();
    await p.getByRole("img", { name: "Equity" }).hover();
    assert.equal(
      await p.evaluate(() => document.documentElement.scrollWidth),
      width,
    );
    await p.screenshot({ path: "../data/reports/phase10/" + width + ".png" });
    await p.locator("tr[tabindex]").first().click();
    await p.locator("[role=dialog] canvas").first().waitFor();
    await p.getByText("Close ×").click();
    await p.getByLabel("Compare by").selectOption("score");
    assert.equal(await p.locator("a[download]").count(), 1);
    assert.deepEqual(errors, []);
    console.log(width, await p.locator(".btmetrics").innerText());
    await p.close();
  }
} finally {
  await browser.close();
}
