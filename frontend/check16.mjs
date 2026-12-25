import { chromium } from "playwright";
import assert from "node:assert/strict";
import fs from "node:fs";
const browser = await chromium.launch({ channel: "chrome" });
const dir = "../data/reports/phase16";
fs.mkdirSync(dir, { recursive: true });
try {
  for (const width of [1440, 390]) {
    const page = await browser.newPage({ viewport: { width, height: 900 } });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const url = "http://127.0.0.1:8120/";
    await page.route("http://localhost:8120/link", (r) =>
      r.fulfill({
        contentType: "text/html",
        body: '<a href="' + url + '">Open</a>',
      }),
    );
    await page.goto("http://localhost:8120/link");
    await page.click("a");
    for (const reload of [false, true]) {
      if (reload) await page.reload();
      await page.locator(".ic-plot canvas").first().waitFor({ timeout: 20000 });
      assert.match(await page.innerText("body"), /XAUUSD/i);
      assert.equal(
        await page.evaluate(
          () => document.documentElement.scrollWidth > innerWidth + 1,
        ),
        false,
      );
    }
    await page.screenshot({ path: dir + "/" + width + ".png" });
    console.log(
      width,
      "SW",
      await page.evaluate(
        async () => (await navigator.serviceWorker.getRegistrations()).length,
      ),
    );
    for (const route of "validation settings health forward assistant robustness backtests strategies lab structure patterns readiness zones technical native stream preview intelligence".split(
      " ",
    )) {
      await page.goto(url + "#" + route);
      await page.waitForFunction(
        () =>
          document.body.innerText.length > 100 &&
          !document.body.innerText.includes("Loading…"),
        null,
        { timeout: 12000 },
      );
      await page.waitForTimeout(500);
      console.log(
        width,
        route,
        await page.evaluate(() => [
          document.querySelector("h1,h2")?.textContent,
          document.body.innerText.length,
          document.documentElement.scrollWidth - innerWidth,
        ]),
      );
    }
    assert.deepEqual(errors, []);
    await page.close();
  }
} finally {
  await browser.close();
}
