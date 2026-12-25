import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome" });
try {
  for (const width of [1440, 390]) {
    const p = await browser.newPage({ viewport: { width, height: 900 } });
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto("http://127.0.0.1:8120/#health");
    await p.getByText("Broker specifications").waitFor();
    assert.match(await p.locator(".ops").innerText(), /Validated snapshot/);
    assert.equal(
      await p.evaluate(() => document.documentElement.scrollWidth),
      width,
    );
    await p.locator('.ops a[href="#settings"]').click();
    await p.getByLabel("Theme").selectOption("light");
    await p.reload();
    await p.locator(".ops.light").waitFor();
    await p.goBack();
    await p.getByText("Broker specifications").waitFor();
    assert.equal(await p.locator(".opsmenu a").count(), 17);
    for (const id of [
      "assistant",
      "forward",
      "intelligence",
      "stream",
      "technical",
      "zones",
      "patterns",
      "structure",
      "strategies",
      "lab",
      "backtests",
      "robustness",
      "readiness",
    ]) {
      await p.locator(".opsmenu summary").click();
      await p.locator('.opsmenu a[href="#' + id + '"]').click();
      await p.waitForFunction(() => document.body.innerText.length > 90);
      await p.waitForTimeout(300);
      assert.deepEqual(errors, [], id);
    }
    console.log(width, "navigation passed");
    await p.close();
  }
} finally {
  await browser.close();
}
