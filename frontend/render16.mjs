import { chromium } from "playwright";
import assert from "node:assert/strict";

const browser = await chromium.launch({ channel: "chrome" });
try {
  const p = await browser.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.name));
  await p.route("**/*", (route) =>
    new URL(route.request().url()).origin === "http://127.0.0.1:8120"
      ? route.continue()
      : route.abort(),
  );
  const r = await p.goto("http://127.0.0.1:8120/", { timeout: 6000 });
  assert.equal(r.status(), 200);
  assert.match(r.headers()["content-type"], /^text\/html/);
  await p.locator(".ic-plot canvas").first().waitFor({ timeout: 15000 });
  assert.ok(await p.locator(".opsmenu summary").isVisible());
  assert.match(await p.innerText("#root"), /XAUUSD/i);
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
