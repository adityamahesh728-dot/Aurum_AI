import { chromium } from "playwright";
import assert from "node:assert/strict";
import fs from "node:fs";
const b = await chromium.launch({ channel: "chrome" });
const dir = "../data/reports/phase14";
fs.mkdirSync(dir, { recursive: true });
try {
  for (const width of [1440, 390]) {
    const p = await b.newPage({ viewport: { width, height: 900 } });
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto("http://127.0.0.1:8120/#validation");
    await p.getByRole("heading", { name: "Validation Centre" }).waitFor();
    await p.screenshot({
      path: dir + "/" + width + "-validation.png",
      fullPage: true,
    });
    await p.getByRole("checkbox").check();
    await p.getByLabel("Participant code").fill("QA-only");
    for (const mode of ["blind", "guided"]) {
      await p.getByLabel("Study", { exact: true }).selectOption(mode);
      await p.getByText("Begin", { exact: true }).click();
      await p.getByLabel("Completed candles only").waitFor({ timeout: 12000 });
      assert.equal(
        await p.evaluate(
          () => document.documentElement.scrollWidth - innerWidth,
        ),
        0,
      );
      await p.getByText("Cancel", { exact: true }).click();
    }
    assert.deepEqual(errors, []);
    assert.equal(
      await p.evaluate(() =>
        Object.keys(localStorage).some((k) =>
          k.startsWith("aurum.validation14."),
        ),
      ),
      false,
    );
    console.log(width, "PASS blind and guided, no responses saved");
    await p.close();
  }
} finally {
  await b.close();
}
