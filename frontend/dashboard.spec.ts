import { test, expect } from "@playwright/test";
test("historical workflow", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/#preview");
  await expect(page.getByText("Synthetic demo")).toBeVisible();
  await expect(page.locator("canvas").first()).toBeVisible();
  await page.getByTitle("Zoom in").click();
  await page.getByTitle("Fit all").click();
  const upload = async (csv: string) => {
    await page.getByText("Import CSV").click();
    await page.locator("input").setInputFiles({
      name: "test.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(csv),
    });
  };
  await upload("time,open,high,low,close\n2025-01-01T00:00:00Z,2,3,1,2");
  await expect(page.getByText("Unverified CSV")).toBeVisible();
  await upload("broken");
  await expect(page.getByRole("alert")).toContainText(
    "Previous snapshot retained",
  );
  await expect(page.getByText("Unverified CSV")).toBeVisible();
  await page.getByText("Load demo").click();
  await expect(page.getByText("Synthetic demo")).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
  expect(errors).toEqual([]);
});

test("replay reveals only the selected prefix", async ({ page }) => {
  await page.goto("/#preview");
  await expect(page.getByText("Synthetic demo")).toBeVisible();
  await page.getByRole("button", { name: "Replay" }).click();
  const rows = page.locator("main>section tbody tr");
  await expect(rows).toHaveCount(1);
  await expect(page.getByText(/23:55:00/)).toHaveCount(0);
  await page.getByText("Next candle").click();
  await expect(rows).toHaveCount(2);
  await page.getByText("Play", { exact: true }).click();
  await expect(rows).toHaveCount(3);
  await page.getByText("Pause").click();
  await page.getByText("Reset").click();
  await expect(rows).toHaveCount(1);
  await page.getByText("Exit replay").click();
  await page.getByText("Market data").click();
  await expect(page.getByLabel("Timeframe")).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
});

test("database fixture is isolated from MT5", async ({ page }) => {
  await page.goto("/#preview");
  await page.getByText("Market data").click();
  await page.getByLabel("Source").selectOption("true");
  await page.getByLabel("Timeframe").selectOption("M5");
  await page.getByLabel("From · UTC").fill("2025-02-03");
  await page.getByLabel("Through · UTC").fill("2025-02-03");
  await page.getByText("Load history").click();
  await expect(
    page.getByText("Synthetic fixture", { exact: true }),
  ).toBeVisible();
  await expect(page.getByText(/M1 data quality/)).toBeVisible();
  await expect(page.getByText("LIVE")).toHaveCount(0);
  await page.getByText("Replay", { exact: true }).click();
  await expect(page.getByText(/SYNTHETIC · 1 visible/)).toBeVisible();
  await page.getByText("Next candle").click();
  await expect(page.getByText(/SYNTHETIC · 2 visible/)).toBeVisible();
  await expect(page.getByText(/M1 data quality/)).toHaveCount(0);
  await expect(page.getByText(/04:40:00/)).toHaveCount(0);
});

test("stream stays isolated from synthetic history and D1 is disabled", async ({
  page,
}) => {
  await page.goto("/#stream");
  await expect(page.getByRole("button", { name: "D1" })).toBeDisabled();
  await expect(page.getByText("Database · Connected")).toBeVisible();
  await expect(page.getByTestId("status")).not.toHaveText("LIVE");
  await expect(page.getByTestId("Bid")).toHaveText("—");
  await page.getByRole("button", { name: "M5" }).click();
  await expect(page.getByText("LAST CLOSED · M5")).toBeVisible();
  await expect(page.getByText("Database · Connected")).toBeVisible();
  await expect(page.locator("canvas")).toHaveCount(0);
});

test("reliability panel excludes synthetic fixture history", async ({
  page,
}) => {
  await page.goto("/#stream");
  const panel = page.getByRole("region", { name: "Data reliability" });
  await expect(panel.getByText("M1 · Unavailable")).toBeVisible();
  await expect(panel.getByText("D1 · Withheld")).toBeVisible();
  await expect(panel.getByText("No fresh heartbeat")).toBeVisible();
});

test("technical view respects historical cutoffs and mobile bounds", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#technical");
  const view = page.locator(".tech");
  await expect(
    view.getByText("Insufficient history", { exact: true }),
  ).toBeVisible();
  await expect(view.getByRole("button", { name: "D1" })).toBeDisabled();
  await expect(view.locator("canvas")).toHaveCount(0);
  await view.locator("input").fill("2025-02-03T01:00");
  await expect(view.getByText("HISTORICAL", { exact: true })).toBeVisible();
  await view.getByRole("button", { name: "H4", exact: true }).first().click();
  await expect(view.getByText("Study values · H4")).toBeVisible();
  await expect(view.getByText("Insufficient closed history.")).toBeVisible();
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test("technical mode and signal remain explicit", async ({ page }) => {
  await page.goto("/#technical");
  const view = page.locator(".tech");
  await expect(view.getByLabel("Continuity")).toHaveValue("strict");
  await view.getByLabel("Continuity").selectOption("research");
  await expect(view.getByText(/RESEARCH ONLY/)).toBeVisible();
  await view.getByLabel("MACD signal").selectOption("sma");
  await view.getByText(/Indicator availability/).click();
  await expect(view.getByText("EMA200", { exact: true }).last()).toBeVisible();
  await view.getByLabel("Continuity").selectOption("strict");
  await expect(view.getByText(/RESEARCH ONLY/)).toHaveCount(0);
});

test("zone page isolates synthetic data and replays only historical cutoffs", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#zones");
  const v = page.locator(".zones");
  await expect(v.getByLabel("Continuity")).toHaveValue("strict");
  await expect(v.getByText("Insufficient closed history")).toBeVisible();
  await expect(v.getByRole("button", { name: "D1" })).toBeDisabled();
  await v.getByLabel("Replay UTC").fill("2025-02-03T00:30");
  await expect(v.getByText(/XAUUSD · HISTORICAL/)).toBeVisible();
  await v.getByRole("button", { name: "Next", exact: true }).click();
  await expect(v.getByLabel("Replay UTC")).toHaveValue("2025-02-03T00:45");
  await v.getByLabel("Clustering").selectOption("distance");
  await v.getByLabel("Continuity").selectOption("research");
  await expect(v.getByText(/RESEARCH ONLY/)).toBeVisible();
  await v.getByRole("button", { name: "Save snapshot" }).click();
  await expect(v.getByRole("link", { name: /Snapshot/ })).toBeVisible();
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test("readiness separates protected and acquired counts", async ({ page }) => {
  await page.route("**/api/readiness", (route) =>
    route.fulfill({
      json: {
        policy: "fixture",
        acquired: 12,
        verified: 4,
        research: 8,
        protected: 3,
        quarantined: 0,
        first: "2026-01-01",
        last: "2026-01-02",
        audited: "2026-01-02",
        gaps: [],
        frames: { M1: 4, D1: 0 },
        months: { "2026-01": { acquired: 12, verified: 4 } },
      },
    }),
  );
  await page.goto("/#readiness");
  await expect(page.getByText("Monthly M1 coverage")).toBeVisible();
  await expect(page.getByText("Protected subset")).toBeVisible();
  await expect(page.getByText("ML training blocked")).toBeVisible();
});

test("pattern scanner isolates fixtures and draws selected coordinates after resize", async ({
  page,
}) => {
  await page.goto("/#patterns");
  await expect(page.getByText("Multi-timeframe scanner")).toBeVisible();
  await expect(
    page.getByText("No eligible pattern detected.").first(),
  ).toBeVisible();
  await expect(page.getByLabel("Pattern frame")).toHaveValue("M15");
  await expect(page.getByLabel("Pattern mode")).toHaveValue("strict");
  // Local browser-only synthetic response to test drawing without market data.
  const bars = Array.from({ length: 60 }, (_, i) => ({
    time: 1700000000 + 60 * i,
    end: 1700000060 + 60 * i,
    open: 100,
    close: 101,
    low: 99,
    high: 102,
  }));
  const item = {
    id: "fixture",
    frame: "M1",
    family: "Reversal",
    name: "Synthetic double",
    state: "Awaiting confirmation",
    active: true,
    formation: bars[16].time,
    detected: bars[36].end,
    duration: 21,
    levels: [102, 99],
    pad: 0.1,
    one_way: true,
    anchors: [],
    evidence: {},
    events: [],
    zones: { breaks: [] },
    agrees: [],
    conflicts: [],
    links: [],
    score: { parts: {}, possible: {}, value: 40 },
    drawing: {
      first: bars[16].time,
      last: bars[36].time,
      through: bars[48].time,
      left: [102, 99],
      right: [102, 99],
      projected: [102, 99],
    },
  };
  await page.route("**/api/patterns?*", (route) =>
    route.fulfill({
      json: {
        version: "fixture",
        as_of: bars[59].end,
        status: "DISCONNECTED",
        frame: "M1",
        mode: "strict",
        scanner: [],
        patterns: [item],
        bars,
        gaps: [],
        evaluation: { types: {} },
      },
    }),
  );
  await page.getByLabel("Pattern frame").selectOption("M1");
  const layer = page.getByLabel("Pattern geometry");
  await expect(layer).toHaveAttribute("data-inside", "true");
  await page.setViewportSize({ width: 390, height: 844 });
  await expect
    .poll(() => layer.evaluate((el) => (el as HTMLCanvasElement).width))
    .toBeLessThan(390);
  await expect(layer).toHaveAttribute("data-inside", "true");
  expect(
    await layer.evaluate((el) => {
      const c = el as HTMLCanvasElement;
      return c
        .getContext("2d")!
        .getImageData(0, 40, c.width, c.height - 40)
        .data.some((v) => v > 0);
    }),
  ).toBeTruthy();
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.getByText("Reversal", { exact: true }).click();
  await expect(page.getByText("Synthetic double", { exact: true })).toHaveCount(
    0,
  );
});

test("structure controls, closed replay, evidence and mobile chart", async ({
  page,
}) => {
  await page.goto("/#structure");
  await expect(page.getByLabel("Structure timeframe")).toHaveValue("M15");
  await expect(page.getByLabel("Structure mode")).toHaveValue("strict");
  await expect(page.getByText("No eligible closed candles.")).toBeVisible();
  const bars = Array.from({ length: 44 }, (_, i) => ({
    time: 1700000040 + 60 * i,
    end: 1700000100 + 60 * i,
    open: 100,
    high: 102,
    low: 99,
    close: 101,
  }));
  const e = {
    id: "fixture",
    origin: bars[20].time,
    time: bars[35].time,
    at: bars[35].end,
    layer: "internal",
    kind: "BOS",
    side: 1,
    close: 101,
    level: 100,
    threshold: 100.1,
    atr: 1,
  };
  await page.route("**/api/structure?*", (route) => {
    const q = new URL(route.request().url()).searchParams;
    return route.fulfill({
      json: {
        frame: q.get("frame"),
        mode: q.get("mode"),
        as_of: Number(q.get("as_of")),
        status: "HISTORICAL",
        events: [e],
        marks: [e],
        bars,
        total: 1,
        zones: [],
        matrix: [],
        gaps: [],
        interpretation: [],
        summary: "Fictional structure fixture",
      },
    });
  });
  await page.locator("input[type=datetime-local]").fill("2025-02-03T12:00");
  await page.getByText("Apply cutoff").click();
  await page.getByText("Full liquidity analysis").click();
  await page.getByRole("button", { name: /BOS/ }).first().click();
  await expect(page.getByText(/Close threshold 100.10/)).toBeVisible();
  const canvas = page.getByLabel("Structure overlays");
  await expect
    .poll(async () => Number(await canvas.getAttribute("data-targets")))
    .toBeGreaterThan(0);
  await page.getByText("Next bar").click();
  await expect(page.getByText(/12:15 UTC/).first()).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByText("Clean price action").click();
  await expect(page.getByRole("button", { name: "Swings" })).toHaveAttribute(
    "aria-pressed",
    "false",
  );
  await page.getByLabel("Structure mode").selectOption("research");
  await expect(page.getByText(/Research only/)).toBeVisible();
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(390);
});

test("intelligence landing, controls and advanced navigation", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(page.locator(".ic-brief")).toContainText("No eligible");
  await expect(page.locator(".ic-tools .picked")).toHaveText("M15");
  await expect(page.getByLabel("Analysis mode")).toHaveValue("strict");
  await page.getByLabel("Chart preset").selectOption("Technical Analysis");
  await page.getByTitle("Overlays", { exact: true }).click();
  await expect(page.getByLabel("RSI", { exact: true })).toBeChecked();
  await page.getByLabel("EMA", { exact: true }).uncheck();
  await page.getByTitle("Fullscreen chart").click();
  await expect(page.locator(".ic-full")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.keyboard.press("1");
  await expect(page.locator(".ic-tools .picked")).toHaveText("M1");
  await page.reload();
  await expect(page.getByLabel("Chart preset")).toHaveValue("Custom");
  await page.getByTitle("Analysis pages").click();
  await page.getByRole("link", { name: "CSV & demo" }).click();
  await expect(page.getByText("Synthetic demo")).toBeVisible();
  await page.goBack();
  await expect(page.locator(".ic-brief")).toBeVisible();
  expect(errors).toEqual([]);
});

test("unified historical isolation and narrow screen", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.locator("input[type=datetime-local]").fill("2025-02-03T00:15");
  await page.getByRole("button", { name: "Apply" }).click();
  await expect(page.locator(".ic-market")).toContainText("HISTORICAL");
  await expect(page.locator(".ic-market")).not.toContainText("bid", {
    ignoreCase: true,
  });
  await page.getByLabel("Time zone").selectOption("IST");
  await expect(page.locator(".ic-market")).toContainText("05:45");
  await page.getByRole("button", { name: "Next bar" }).click();
  await expect(page.locator(".ic-market")).toContainText("06:00");
  await expect(page.locator(".ic-brief")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
});

test("ML lab is read-only, searchable and isolates unavailable datasets", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByTitle("Analysis pages").click();
  await page.getByRole("link", { name: "Machine Learning Lab" }).click();
  await expect(
    page.getByRole("heading", { name: "Machine Learning Lab" }),
  ).toBeVisible();
  await expect(page.getByText("Training blocked")).toBeVisible();
  await expect(page.getByText(/No audited publication/)).toBeVisible();
  await page.getByLabel("Search features").fill("ema_atr_200");
  await page.locator("summary").filter({ hasText: "ema_atr_200" }).click();
  await expect(page.getByText(/lookback ≥ 200/)).toBeVisible();
  await page.getByLabel("Calculation mode").selectOption("research");
  await page.getByRole("button", { name: "H4" }).click();
  await expect(page.getByText(/XAUUSD · H4 · research/)).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toEqual(390);
  await expect(page.getByText(/accuracy/i)).toHaveCount(0);
});

test("operations notifications suppress duplicates and respect acknowledgement", async ({
  page,
}) => {
  await page.goto("/#settings");
  const checks = await page.evaluate(async () => {
    const path = "/src/Operations.tsx";
    const { notifyKey } = await import(path);
    const now = Date.now();
    const first = notifyKey("a", now);
    localStorage.opsSent = "a";
    localStorage.opsWhen = String(now);
    localStorage.opsAck = "b";
    return [
      first,
      notifyKey("a", now + 500000),
      notifyKey("b", now + 500000),
      notifyKey("c", now + 2000),
      notifyKey("c", now + 500000),
    ];
  });
  expect(checks).toEqual([true, false, false, false, true]);
});

test("trader controls inherit frame and keep research separate", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 844 });
  await page.goto("/");
  await page.getByLabel("Analysis mode").selectOption("research");
  await page.getByRole("button", { name: "M5", exact: true }).first().click();
  await expect(page.locator(".ic-brief")).toBeVisible();
  const request = page.waitForRequest((r) =>
    r.url().endsWith("/api/assistant"),
  );
  await page.getByText("Explain trend", { exact: true }).click();
  expect((await request).postDataJSON().context).toMatchObject({
    mode: "research",
    frame: "M5",
    cutoff: null,
  });
  await page.getByText("Close ×").click();
  await page.getByText("Compare strategies", { exact: true }).click();
  await expect(page.locator(".desk13 details")).toHaveCount(30);
  await expect(page.locator(".desk13")).toContainText("Study unavailable");
  await expect(page.locator(".read13")).toContainText("NO TRADE");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    360,
  );
});

test("journal preserves original candles and withholds future notes", async ({
  page,
}) => {
  // A fictional completed bar for journal rendering only. The fixture DB deliberately has no broker bars.
  await page.route("**/api/workspace?*", async (route) => {
    const response = await route.fetch();
    const data = await response.json();
    if (!data.quote?.connected && data.status !== "HISTORICAL") {
      data.status = "SYNTHETIC";
      data.bars = [
        {
          time: 1738540800,
          end: 1738541700,
          open: 5,
          high: 6,
          low: 4,
          close: 5,
        },
      ];
      data.brief.summary = "Synthetic fixture";
    }
    await route.fulfill({ response, json: data });
  });
  await page.goto("/");
  await page.getByText("Journal", { exact: true }).click();
  await page.getByLabel("Interpretation").fill("Fixture thesis");
  await page.getByText("Save observation").click();
  await page.locator(".journal13 summary").first().click();
  const original = await page.evaluate(() =>
    localStorage.getItem("aurum.journal.13"),
  );
  expect(JSON.parse(original!)[0].chart.length).toBeGreaterThan(0);
  await page
    .getByLabel("Outcome", { exact: true })
    .fill("Later fixture observation");
  await page.getByText("Attach outcome").click();
  await expect(page.locator(".journal13")).toContainText(
    "Later fixture observation",
  );
  expect(
    await page.evaluate(() => localStorage.getItem("aurum.journal.13")),
  ).toBe(original);
  await page.locator("input[type=datetime-local]").fill("2025-02-03T00:15");
  await page.getByRole("button", { name: "Apply" }).click();
  await page.getByText("Journal", { exact: true }).click();
  await expect(page.locator(".journal13 summary")).toHaveCount(0);
});

test("overlay presets, gated daily frame and conditional range", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByLabel("Chart preset").selectOption("Strategy Research");
  await page.getByTitle("Overlays", { exact: true }).click();
  await expect(page.getByLabel("Scenarios", { exact: true })).toBeChecked();
  await expect(page.getByLabel("History", { exact: true })).toBeChecked();
  await page.getByLabel("Chart preset").selectOption("Clean Chart");
  await expect(page.locator(".ic-menu input:checked")).toHaveCount(0);
  await page.getByTitle("Overlays", { exact: true }).click();
  await page.getByRole("button", { name: "Scenarios", exact: true }).click();
  await page.getByText("Range continuation").first().click();
  await expect(page.locator(".desk13")).toContainText("Insufficient evidence");
  await expect(
    page.getByText("Restricted · session validation pending"),
  ).toBeVisible();
});

for (const width of [390, 1440])
  test("Independent validation centre " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/#validation");
    await expect(
      page.getByRole("heading", { name: "Validation Centre" }),
    ).toBeVisible();
    await expect(page.getByText("Begin", { exact: true })).toHaveCount(0);
    const d = page.waitForEvent("download");
    await page.getByText("Download CSV").click();
    expect((await d).suggestedFilename()).toBe("audit.csv");
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.getByRole("checkbox").check();
    await expect(page.getByRole("button", { name: "Begin" })).toBeDisabled();
    await page.getByLabel("Participant code").fill("syntheticQA");
    await page.route("**/api/workspace?*", (r) =>
      r.fulfill({
        json: {
          frame: "M15",
          status: "HISTORICAL",
          mode: "strict",
          as_of: 1798044420,
          bars: [{ end: 1798044421 }],
        },
      }),
    );
    await page.getByRole("button", { name: "Begin" }).click();
    await expect(page.getByText(/Eligible replay unavailable/)).toBeVisible();
  });

test("SSE duplicate, disconnect and replacement reconcile the fixture", async ({
  page,
}) => {
  await page.addInitScript(() => {
    class SyntheticStream {
      onmessage?: (e: MessageEvent) => void;
      onerror?: () => void;
      constructor() {
        Object.assign(window, {
          push15: (id: string, status: string) => {
            if (!id) this.onerror?.();
            else
              this.onmessage?.(
                new MessageEvent("message", {
                  lastEventId: id,
                  data: JSON.stringify({
                    frame: "M1",
                    status,
                    bars: [],
                    database: "Connected",
                  }),
                }),
              );
          },
        });
      }
      close() {}
    }
    Object.assign(window, { EventSource: SyntheticStream });
  });
  await page.goto("/#stream");
  const send = (id: string, status: string) =>
    page.evaluate(
      ([id, status]) =>
        (
          window as Window & { push15?: (a: string, b: string) => void }
        ).push15?.(id, status),
      [id, status],
    );
  await page.waitForFunction(() => "push15" in window);
  await send("A:1", "SYNTHETIC");
  await expect(page.getByTestId("status")).toHaveText("SYNTHETIC");
  await send("A:1", "DELAYED");
  await expect(page.getByTestId("status")).toHaveText("SYNTHETIC");
  await send("", "");
  await expect(page.getByTestId("status")).toHaveText("DISCONNECTED");
  await send("B:1", "SYNTHETIC");
  await expect(page.getByTestId("status")).toHaveText("SYNTHETIC");
});

test("React initialization, navigation and visible chart survive refresh", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  for (const reload of [false, true]) {
    if (reload) await page.reload();
    await expect(page.locator(".opsmenu summary")).toBeVisible();
    await expect(page.locator("#root")).toContainText("XAUUSD");
    await expect(page.locator(".ic-brief")).toBeVisible();
    await page.locator("input[type=datetime-local]").fill("2025-02-03T00:15");
    await page.getByRole("button", { name: "Apply" }).click();
    await expect(page.locator(".ic-plot canvas").first()).toBeVisible();
  }
  expect(errors).toEqual([]);
});
