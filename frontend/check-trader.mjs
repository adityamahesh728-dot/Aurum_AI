import { chromium } from "playwright";
import assert from "node:assert/strict";
import fs from "node:fs";
const b = await chromium.launch({ channel: "chrome" });
const dir = "../data/reports/phase13/after";
fs.mkdirSync(dir, { recursive: true });
try {
  for (const width of [1440, 390, 360, 768, 1280, 1920]) {
    const p = await b.newPage({
      viewport: { width, height: width < 500 ? 844 : 960 },
    });
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    const click = (name) =>
      p.getByRole("button", { name, exact: true }).first().click();
    const start = Date.now();
    await p.addInitScript(() => {
      let last = 0;
      const source = window.EventSource;
      window.EventSource = class extends source {
        constructor(...args) {
          super(...args);
          this.addEventListener("message", () => {
            const t = performance.now();
            if (last) window.interval13 = t - last;
            last = t;
            requestAnimationFrame(() => {
              window.frame13 = performance.now() - t;
            });
          });
        }
      };
      new MutationObserver(() => {
        if (!window.canvas13 && document.querySelector(".ic-plot canvas"))
          requestAnimationFrame(() => (window.canvas13 = performance.now()));
      }).observe(document, { childList: true, subtree: true });
    });
    await p.goto("http://127.0.0.1:8120/");
    await p.locator(".ic-plot canvas").first().waitFor({ timeout: 15000 });
    await p.waitForTimeout(200);
    const metrics = await p.evaluate(() => {
      const api = performance
        .getEntriesByType("resource")
        .find((r) => r.name.includes("/api/workspace?"));
      return {
        load: performance.getEntriesByType("navigation")[0].loadEventEnd,
        api: api?.duration,
        canvas: window.canvas13,
        renderAfterResponse: window.canvas13 - api?.responseEnd,
        bytes: api?.encodedBodySize,
        heap: performance.memory?.usedJSHeapSize,
        overflow: document.documentElement.scrollWidth - innerWidth,
      };
    });
    console.log(width, Date.now() - start, metrics);
    await p.screenshot({ path: dir + "/" + width + "-dark.png" });
    await p.getByTitle("Switch theme").click();
    await p.waitForTimeout(200);
    await p.screenshot({ path: dir + "/" + width + "-light.png" });
    assert.equal(metrics.overflow, 0);
    if (width === 1440 || width === 390) {
      const t = Date.now();
      await p.getByLabel("Chart preset").selectOption("Liquidity Analysis");
      await p.evaluate(
        () =>
          new Promise((r) =>
            requestAnimationFrame(() => requestAnimationFrame(r)),
          ),
      );
      console.log("preset ms", Date.now() - t);
      await click("Compare strategies");
      await p.locator(".desk13 details summary").first().click();
      await click("Explain rule");
      await p.locator(".ask13 details").first().waitFor({ timeout: 10000 });
      await click("Close ×");
      await click("Journal");
      await p.getByLabel("Interpretation").fill("Local QA observation");
      await click("Save observation");
      await p.getByText("Observation saved locally").waitFor();
      await click("What changed?");
      await p.locator(".desk13 p").first().waitFor();
      await click("Scenarios");
      await click("Range continuation");
      await p.locator("input[type=datetime-local]").fill("2026-12-23T16:47");
      await click("Apply");
      await p
        .locator(".ic-market")
        .getByText(/HISTORICAL/)
        .waitFor();
      await p.locator(".ic-brief").waitFor();
      console.log("replay", await p.locator(".ic-brief strong").innerText());
      await p.screenshot({ path: dir + "/" + width + "-replay.png" });
    }
    assert.deepEqual(errors, []);
    console.log("SSE interval ms", await p.evaluate(() => window.interval13));
    console.log("SSE to next frame ms", await p.evaluate(() => window.frame13));
    await p.close();
  }
} finally {
  await b.close();
}
