import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const stage = process.argv[2],
  dir = "../data/reports/phase18/" + stage;
fs.mkdirSync(dir, { recursive: true });
const b = await chromium.launch({ channel: "chrome" });
try {
  for (const width of [1440, 1280, 390, 360]) {
    const p = await b.newPage({
        viewport: { width, height: width > 500 ? 920 : 810 },
      }),
      errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    for (const theme of ["dark", "light"]) {
      for (const route of ["", "strategies", "assistant", "lab"]) {
        await p.goto("http://127.0.0.1:8120/" + (route ? "#" + route : ""));
        if (!route) {
          await p.evaluate((t) => (localStorage.intelTheme = t), theme);
          await p.reload();
          await p
            .locator(".ic-plot canvas")
            .first()
            .waitFor({ timeout: 20000 });
        }
        await p
          .locator(
            route
              ? { assistant: "h1", lab: "h1", strategies: "h1" }[route]
              : ".ic-brief",
          )
          .first()
          .waitFor({ timeout: 12000 });
        if (stage === "after") {
          await p.waitForFunction(
            (t) =>
              document.body.classList.contains("day18") === (t === "light"),
            theme,
          );
          if (route === "strategies")
            await p.locator(".matrix18 tbody tr").first().waitFor();
          if (route === "lab") await p.locator(".counts18").waitFor();
        }
        await p.waitForTimeout(800);
        assert.equal(
          await p.evaluate(
            () => document.documentElement.scrollWidth - innerWidth,
          ),
          0,
        );
        console.log(
          width,
          theme,
          route,
          await p.evaluate(
            () => document.documentElement.scrollWidth - innerWidth,
          ),
        );
        await p.screenshot({
          path:
            dir +
            "/" +
            (route || "overview") +
            "-" +
            theme +
            "-" +
            width +
            ".png",
        });
      }
    }
    assert.deepEqual(errors, []);
    await p.close();
  }
} finally {
  await b.close();
}
