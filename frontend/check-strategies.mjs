import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome" });
try {
  for (const width of [1440, 390]) {
    const page = await browser.newPage({
      viewport: { width, height: width === 390 ? 844 : 1024 },
    });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.addInitScript(
      () =>
        (sessionStorage.s9 = JSON.stringify({
          frame: "M5",
          mode: "strict",
          at: 1797957300,
        })),
    );
    await page.goto(
      (process.env.AURUM_URL || "http://127.0.0.1:5173") + "/#strategies",
    );
    await page.locator(".s9cards").waitFor();
    assert.equal(await page.locator(".s9cards article").count(), 15);
    assert.equal(await page.locator(".s9cards button").count(), 30);
    await page.locator("canvas").first().waitFor();
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth),
      width,
    );
    await page.screenshot({
      path: "../data/reports/phase9/" + width + ".png",
      fullPage: true,
    });
    console.log(width, await page.locator(".s9brief").innerText());
    await page.getByLabel("Direction", { exact: true }).selectOption("-1");
    assert.equal(await page.locator(".s9cards button").count(), 15);
    await page.locator(".s9cards button").last().click();
    await page.getByText("Points & observed values").click();
    await page.getByText("Next →").click();
    await page.locator(".s9cards").waitFor();
    assert.deepEqual(errors, []);
    await page.close();
  }
} finally {
  await browser.close();
}
