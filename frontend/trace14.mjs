// Isolated browser profile. Transfer one recent bar in memory for local reconciliation.
import { chromium } from "playwright";
const browser = await chromium.launch({ channel: "chrome" });
try {
  const page = await browser.newPage();
  await page.addInitScript(() => {
    localStorage.intelFrame = "M1";
    new MutationObserver(() => {
      if (!window.new14 || window.dom14) return;
      const value =
        document.querySelectorAll(".ic-market strong")[1]?.textContent;
      if (value && Number(value.replaceAll(",", "")) === window.new14.bar.close)
        window.dom14 = Date.now();
    }).observe(document, {
      subtree: true,
      childList: true,
      characterData: true,
    });
    const ES = window.EventSource;
    window.EventSource = class extends ES {
      constructor(...args) {
        super(...args);
        this.addEventListener("message", (e) => {
          const v = JSON.parse(e.data);
          if (v.status !== "LIVE" || !v.latest) return;
          if (!window.first14) window.first14 = v.latest.time;
          if (
            !window.new14 &&
            v.latest.time > window.first14 &&
            v.latest.close !== window.previous14
          )
            window.new14 = { bar: v.latest, sse: Date.now() };
          window.previous14 = v.latest.close;
        });
      }
    };
  });
  console.error("profile opened");
  await page.goto("http://127.0.0.1:8120/");
  console.error("page loaded");
  await page.waitForFunction(() => window.new14, null, { timeout: 90000 });
  const trace = await page.evaluate(() => window.new14);
  console.error("SSE received");
  const close = (trace.bar.time + 60) * 1000;
  const response = await page
    .waitForResponse(
      async (r) =>
        r.url().includes("/api/workspace?") &&
        r.ok() &&
        (await r.json()).latest?.end === close / 1000,
      { timeout: 12000 },
    )
    .catch(() => null);
  const api = await page.evaluate(
    () =>
      performance
        .getEntriesByType("resource")
        .filter((r) => r.name.includes("/api/workspace?"))
        .at(-1)?.responseEnd + performance.timeOrigin,
  );
  const shown = await page.locator(".ic-market strong").nth(1).innerText();
  console.error("DOM checked");
  const q = await page.request.post("http://127.0.0.1:8120/api/assistant", {
    timeout: 7000,
    data: {
      question: "M1 last candle",
      context: {
        frame: "M1",
        mode: "strict",
        cutoff: Math.floor(Date.now() / 1000),
      },
    },
  });
  const a = q.ok() ? (await q.json()).bars?.at(-1) : null;
  console.log(
    JSON.stringify({
      ...trace,
      api,
      ui: await page.evaluate(() => window.dom14),
      matched: Number(shown.replaceAll(",", "")) === trace.bar.close,
      assistant: a?.end === close / 1000 && a.close === trace.bar.close,
      apiMatch: !!response,
    }),
  );
} finally {
  await browser.close();
}
