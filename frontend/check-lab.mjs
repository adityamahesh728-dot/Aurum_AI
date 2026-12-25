/** Local smoke test requiring the real frozen registry and running services. */
import { chromium } from "@playwright/test";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome" });
try {
  const page = await browser.newPage();
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("http://127.0.0.1:5173/#lab");
  await page.getByText("RESEARCH ONLY — NOT DEPLOYMENT VALIDATED").waitFor();
  await page.getByText("EXPERIMENTAL RESEARCH ONLY", { exact: true }).waitFor();
  await page
    .getByText("NO VALIDATED PREDICTIVE ADVANTAGE", { exact: true })
    .waitFor();
  await page.getByLabel("Explanation model").selectOption("LR");
  await page.getByLabel("Explanation fold").selectOption("2");
  await page.getByLabel("Historical explanation UTC").selectOption("209");
  await page.getByLabel("Explained class").selectOption("2");
  await page.getByText(/Expected .*Output .*Probability/).waitFor();
  await page.getByLabel("Calibration method").selectOption("sigmoid");
  await page.getByLabel("Probability bin").selectOption("2");
  await page
    .getByRole("img", { name: "Class reliability and histogram" })
    .waitFor();
  await page.getByText(/Feature drift · training/).click();
  await page.getByText("Wasserstein", { exact: true }).waitFor();
  await page.getByText(/Feature writer .*Captured/).waitFor();
  await page.getByText("SHADOW RESEARCH ONLY", { exact: true }).waitFor();
  await page.getByLabel("Shadow model").selectOption("RF-T");
  await page.getByText(/Collection history ·/).click();
  await page.getByText(/Forecast delay in seconds/).waitFor();
  const windows = page.getByLabel("Comparison window");
  assert.equal(await windows.locator("option").count(), 10);
  await page.getByLabel("Compare 1").selectOption("Extra-E");
  await page.getByLabel("Compare 2").selectOption("LR");
  await page.getByRole("columnheader", { name: "Extra-E loss" }).waitFor();
  await windows.selectOption("9");
  await page.getByRole("columnheader", { name: "RF-G loss" }).waitFor();
  await page.getByText(/Feature collector ·/).click();
  await page.getByText("feature_s", { exact: true }).waitFor();
  const select = page.getByLabel("Experiment", { exact: true });
  assert.equal(await select.locator("option").count(), 13);
  await page.getByText("LR · Combined", { exact: true }).click();
  await page.getByText(/Fold 3 ·/).click();
  await select.selectOption("12");
  await page.getByText(/Train 1249 .*Validate 261/).waitFor();
  await page.getByRole("img", { name: "Confidence calibration" }).waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  console.log(
    "Mobile width",
    await page.evaluate(() => document.documentElement.scrollWidth),
  );
  assert.equal(
    await page.evaluate(() => document.documentElement.scrollWidth),
    390,
  );
  await page.getByLabel("Calculation mode").selectOption("research");
  await select.waitFor({ state: "detached" });
  await windows.waitFor({ state: "detached" });
  assert.deepEqual(errors, []);
  console.log("Experiment rendering and mode isolation passed");
} finally {
  await browser.close();
}
