import { chromium } from "playwright";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
const base = process.env.AURUM_URL || "http://127.0.0.1:5173";
mkdirSync("../data/reports/phase101", { recursive: true });
const browser = await chromium.launch({ channel: "chrome" });
try {
  for (const width of [1440, 390]) {
    const p = await browser.newPage({
      viewport: { width, height: width === 390 ? 844 : 1000 },
    });
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto(base + "/#robustness");
    await p.locator(".btmetrics").waitFor();
    assert.equal(
      await p.evaluate(() => document.documentElement.scrollWidth),
      width,
    );
    await p.screenshot({ path: "../data/reports/phase101/" + width + ".png" });
    await p.getByRole("button", { name: "M1", exact: true }).click();
    await p.getByLabel("Strategy", { exact: true }).selectOption("gap");
    assert.match(await p.locator(".btmetrics").innerText(), /-59\.21/);
    await p.getByLabel("Group", { exact: true }).selectOption("regime");
    await p.getByRole("button", { name: "M5", exact: true }).click();
    await p.getByLabel("Cooldown").selectOption("1");
    assert.match(await p.locator("main").innerText(), /-13\.36/);
    assert.equal(await p.locator("a[download]").count(), 2);
    assert.equal(
      await p.evaluate(() => document.documentElement.scrollWidth),
      width,
    );
    assert.deepEqual(errors, []);
    console.log(width, "passed");
    await p.close();
  }
} finally {
  await browser.close();
}
