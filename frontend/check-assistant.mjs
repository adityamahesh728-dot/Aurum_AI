import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome" });
try {
  for (const width of [1440, 390]) {
    const p = await browser.newPage({ viewport: { width, height: 920 } });
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto("http://127.0.0.1:5182/#assistant");
    const click = (name) => p.getByRole("button", { name }).first().click();
    await click(/nearest resistance/i);
    await p.locator("article").first().waitFor();
    await p.locator("summary").first().click();
    await p.locator("pre").first().waitFor();
    if (await p.getByText(/on chart/).count()) {
      await click(/on chart/);
      await p.locator("canvas").first().waitFor();
      await click(/tested it/);
      await p.locator("section").nth(1).waitFor();
    }
    await click("Theme");
    await p.getByLabel("Replay UTC").fill("2026-12-23T08:00");
    await p.getByLabel("Question").fill("M15 structure");
    await click("Send");
    await p.getByText(/HISTORICAL at capture/).waitFor();
    assert.equal(
      await p.evaluate(() => document.documentElement.scrollWidth),
      width,
    );
    await p.getByLabel("Replay UTC").fill("2026-08-11T08:00");
    await p.getByLabel("Question").fill("bid");
    await click("Send");
    await p.getByText(/eligible post-holdout/).waitFor();
    await click("Delete");
    assert.deepEqual(errors, []);
    console.log(width, "passed");
    await p.close();
  }
} finally {
  await browser.close();
}
