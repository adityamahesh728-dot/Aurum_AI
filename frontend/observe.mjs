// Live-environment check, intentionally separate from deterministic regressions.
import { chromium, expect } from "@playwright/test";
import { mkdirSync, appendFileSync } from "node:fs";
const browser = await chromium.launch({ channel: "chrome" });
const folder = "../data/monitor";
mkdirSync(folder, { recursive: true });
const log = folder + "/browser_" + Date.now() + ".jsonl";
try {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("http://127.0.0.1:5173/#stream");
  await expect(page.locator("canvas").first()).toBeVisible({ timeout: 18000 });
  const ticks = new Set();
  const completed = new Set();
  let last = null;
  const end = Date.now() + 410000;
  while (completed.size < 6 && Date.now() < end) {
    const state = await page.evaluate(() => {
      const el = document.querySelector('[data-testid="heartbeat"]');
      const panels = [
        ...document.querySelectorAll("main>div.grid section"),
      ].map((s) => s.innerText);
      return {
        heartbeat: el?.innerText,
        tick: document.querySelector('[data-testid="tick"]')?.innerText,
        spread: document.querySelector('[data-testid="Spread · USD"]')
          ?.innerText,
        bid: document.querySelector('[data-testid="Bid"]')?.innerText,
        ask: document.querySelector('[data-testid="Ask"]')?.innerText,
        status: document.querySelector('[data-testid="status"]')?.innerText,
        forming: panels[0],
        closed: panels[1],
      };
    });
    if (state.heartbeat !== last) {
      appendFileSync(
        log,
        JSON.stringify({ ...state, seen: Date.now() }) + "\n",
      );
      last = state.heartbeat;
      ticks.add(state.tick);
      if (state.closed?.includes(" UTC") && !completed.has(state.closed)) {
        completed.add(state.closed);
        console.log(new Date().toISOString(), completed.size, state);
      }
    }
    await page.waitForTimeout(500);
  }
  expect(completed.size).toBe(6);
  expect(ticks.size).toBeGreaterThan(10);
  expect(errors).toEqual([]);
  console.log("Browser observations", ticks.size, log);
} finally {
  await browser.close();
}
