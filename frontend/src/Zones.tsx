import { useEffect, useMemo, useRef, useState } from "react";
import {
  createChart,
  CandlestickSeries,
  LineSeries,
  LineStyle,
  ColorType,
  type Logical,
  type UTCTimestamp,
} from "lightweight-charts";
import { Layers, History, SlidersHorizontal } from "lucide-react";

type Bar = {
  time: UTCTimestamp;
  end: number;
  open: number;
  high: number;
  low: number;
  close: number;
  [k: string]: number | null;
};
type Event = {
  zone: string;
  frame: string;
  time: number;
  state: string;
  previous: string;
  reason: string;
  buffer: number;
  invalidation: string;
  candle: Bar;
};
type Zone = {
  id: string;
  frame: string;
  frames: string[];
  role: string;
  lower: number;
  upper: number;
  center: number;
  distance: number;
  percent: number;
  atr_distance: number | null;
  inside: boolean;
  approaching: boolean;
  state: string;
  score: number;
  grade: string;
  touches: number;
  formed: number;
  confirmed: number;
  last: number;
  invalidation: string;
  events: Event[];
  reactions: { time: number; rejection: number; origin: string }[];
  contributions: Record<string, number>;
};
type Evaluation = {
  eligible: number;
  skipped: number;
  resolved: number;
  unresolved: number;
  complete: number;
  minutes: number | null;
  adverse: number | null;
  favorable: number | null;
  reaction_atr: number | null;
  outcomes: Record<
    string,
    { count: number; rate: number | null; interval: number[] | null }
  >;
};
type Report = {
  frame: string;
  mode: string;
  as_of: number;
  end: number;
  status: string;
  close: number;
  atr: number;
  samples: number;
  warnings: string[];
  bars: Bar[];
  active: Zone[];
  events: Event[];
  nearest: Record<string, string[] | string | null>;
  interpretation: string[] | null;
  evaluation: Record<string, Evaluation>;
  references: {
    round: number[];
    fibonacci: {
      levels: Record<string, number>;
      end: { confirmed: number };
    } | null;
    rolling: { low: number; high: number } | null;
    consolidation: { low: number; high: number } | null;
    weekly: unknown;
    previous_session: unknown;
  };
};
const clock = (n: number) =>
  n ? new Date(n * 1000).toISOString().slice(0, 16).replace("T", " ") : "—";
const fmt = (n: number | null | undefined) => (n == null ? "—" : n.toFixed(2));
const suspended = (z: Zone) =>
  ["Broken", "Retest pending", "Retested"].includes(z.state);
const color = (z: Zone) =>
  suspended(z) ? "#d4a457" : z.role === "support" ? "#4ac69b" : "#ef787e";
const band = (z: Zone) => fmt(z.lower) + " – " + fmt(z.upper);
const frames: Record<string, number> = {
  M1: 1,
  M5: 5,
  M15: 15,
  H1: 60,
  H4: 240,
};
const indicators = [
  "Support",
  "Resistance",
  "Round",
  "EMA20",
  "EMA50",
  "Bands",
  "Fib",
  "Range",
  "All zones",
];

function ZoneChart({
  data,
  pick,
  selected,
  show,
}: {
  data: Report;
  pick: (id: string) => void;
  selected: string;
  show: string[];
}) {
  const ref = useRef<HTMLDivElement>(null);
  const layer = useRef<HTMLCanvasElement>(null);
  const [hover, setHover] = useState<Bar>();
  useEffect(() => {
    const host = ref.current!,
      canvas = layer.current!;
    const chart = createChart(host, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: "#101215" },
        textColor: "#abb1ba",
      },
      grid: {
        vertLines: { color: "#1b1e21" },
        horzLines: { color: "#22252a" },
      },
      timeScale: { timeVisible: true, secondsVisible: false },
    });
    const s = chart.addSeries(CandlestickSeries, {
      upColor: "#3dae8c",
      downColor: "#e56772",
      wickUpColor: "#3dae8c",
      wickDownColor: "#e56772",
      borderVisible: false,
    });
    const bars = data.bars;
    s.setData(
      bars.map(({ time, open, high, low, close }) => ({
        time,
        open,
        high,
        low,
        close,
      })),
    );
    for (const [k, c] of [
      ["ema20", "#ecc471"],
      ["ema50", "#96b9e1"],
      ["upper", "#858899"],
      ["lower", "#858899"],
    ]) {
      if (show.includes(k.startsWith("ema") ? k.toUpperCase() : "Bands"))
        chart
          .addSeries(LineSeries, {
            color: c,
            lineWidth: 1,
            lastValueVisible: false,
            priceLineVisible: false,
          })
          .setData(
            bars.flatMap((b) =>
              b[k] == null ? [] : [{ time: b.time, value: b[k]! }],
            ),
          );
    }
    const line = (price: number, title: string) =>
      s.createPriceLine({
        price,
        title,
        lineStyle: LineStyle.Dashed,
        lineWidth: 1,
        color: "#ad9564",
        axisLabelVisible: false,
      });
    if (show.includes("Round"))
      data.references.round.forEach((n) => line(n, "Round"));
    const range = data.references.rolling;
    if (range && show.includes("Range")) {
      line(range.low, "Low");
      line(range.high, "High");
    }
    const fib = data.references.fibonacci;
    if (fib && show.includes("Fib"))
      for (const price of Object.values(fib.levels)) {
        chart
          .addSeries(LineSeries, {
            color: "#947959",
            lineWidth: 1,
            lineStyle: LineStyle.Dashed,
            lastValueVisible: false,
            priceLineVisible: false,
            crosshairMarkerVisible: false,
          })
          .setData(
            bars
              .filter((b) => b.end >= fib.end.confirmed)
              .map((b) => ({ time: b.time, value: price })),
          );
      }
    const zones = data.active
      .filter((z) =>
        show.includes(z.role === "support" ? "Support" : "Resistance"),
      )
      .filter(
        (z, i) => show.includes("All zones") || i < 6 || z.id === selected,
      );
    const regions = zones.map((z) => {
      const since =
        z.events.filter((e) => e.state === "Role reversed").at(-1)?.time ??
        z.confirmed;
      const idx = bars.findIndex((b) => b.end >= since);
      return { z, idx: idx < 0 ? bars.length : idx };
    });
    const scale = chart.timeScale();
    const old = host.dataset.range;
    if (
      old &&
      host.dataset.frame === data.frame &&
      host.dataset.count === String(bars.length)
    )
      scale.setVisibleLogicalRange(JSON.parse(old));
    else
      scale.setVisibleLogicalRange({
        from: Math.max(-1, bars.length - 100),
        to: bars.length + 3,
      });
    let raf = 0;
    function draw() {
      const ctx = canvas.getContext("2d")!,
        ratio = window.devicePixelRatio || 1;
      const width = scale.width(),
        height = chart.panes()[0].getHeight();
      canvas.width = width * ratio;
      canvas.height = height * ratio;
      canvas.style.width = width + "px";
      canvas.style.height = height + "px";
      ctx.scale(ratio, ratio);
      let labels: number[] = [];
      for (const { z, idx } of regions) {
        const x = Math.max(
          0,
          scale.logicalToCoordinate(idx as Logical) ?? width,
        );
        const top = s.priceToCoordinate(z.upper),
          bottom = s.priceToCoordinate(z.lower);
        if (
          top == null ||
          bottom == null ||
          x >= width ||
          bottom < 0 ||
          top > height
        )
          continue;
        ctx.fillStyle = color(z) + (z.id === selected ? "55" : "22");
        ctx.fillRect(x, top, width - x, Math.max(2, bottom - top));
        ctx.strokeStyle = color(z) + (z.id === selected ? "ff" : "99");
        ctx.setLineDash(suspended(z) ? [4, 4] : []);
        ctx.strokeRect(x, top, width - x, Math.max(2, bottom - top));
        if (width - x > 152 && labels.every((y) => Math.abs(y - top) > 15)) {
          ctx.font = "11px system-ui";
          ctx.fillStyle = color(z);
          ctx.fillText(z.frame + "  " + band(z), x + 5, Math.max(top - 3, 12));
          labels.push(top);
        }
      }
    }
    const redraw = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(draw);
    };
    scale.subscribeVisibleLogicalRangeChange(redraw);
    const resize = new ResizeObserver(redraw);
    resize.observe(host);
    chart.subscribeCrosshairMove((p) =>
      setHover(bars.find((b) => b.time === p.time)),
    );
    chart.subscribeClick((e) => {
      if (!e.point) return;
      const price = s.coordinateToPrice(e.point.y);
      if (price == null) return;
      const hit = regions.find(
        ({ z, idx }) =>
          price >= z.lower &&
          price <= z.upper &&
          e.point!.x >= (scale.logicalToCoordinate(idx as Logical) ?? Infinity),
      );
      if (hit) pick(hit.z.id);
    });
    host.addEventListener("pointermove", redraw);
    host.addEventListener("wheel", redraw);
    redraw();
    return () => {
      const range = scale.getVisibleLogicalRange();
      if (range) host.dataset.range = JSON.stringify(range);
      host.dataset.frame = data.frame;
      host.dataset.count = String(bars.length);
      cancelAnimationFrame(raf);
      resize.disconnect();
      host.removeEventListener("pointermove", redraw);
      host.removeEventListener("wheel", redraw);
      chart.remove();
      setHover(undefined);
    };
  }, [data, pick, selected, show]);
  const b = hover ?? data.bars.at(-1)!;
  return (
    <>
      <p className="mt-4 mb-2">
        {clock(b.end)} UTC · O {fmt(b.open)} · H {fmt(b.high)} · L {fmt(b.low)}{" "}
        · C {fmt(b.close)}
      </p>
      <div className="relative">
        <div ref={ref} className="h-[420px]" />
        <canvas
          className="absolute top-0 left-0 pointer-events-none z-10"
          ref={layer}
        />
      </div>
    </>
  );
}

function Detail({ zone: z }: { zone: Zone }) {
  return (
    <section className="p-5 space-y-3 min-w-0">
      <small>
        {z.frame} · {z.role} / {z.state}
      </small>
      <h2 style={{ color: color(z) }}>{band(z)}</h2>
      <p>
        Formed {clock(z.formed)} · Confirmed {clock(z.confirmed)} · Last contact{" "}
        {clock(z.last)} UTC
      </p>
      <div>
        {z.grade} · {z.score.toFixed(1)} / 100
      </div>
      {Object.entries(z.contributions).map(([k, v]) => (
        <div key={k} className="flex items-center gap-3 text-sm">
          <span className="capitalize w-24">{k}</span>
          <div className="flex-1 bg-zinc-800 h-1.5 rounded">
            <div
              className="bg-amber-200/80 h-full rounded"
              style={{ width: Math.min(100, v * 4) + "%" }}
            />
          </div>
          {v.toFixed(1)}
        </div>
      ))}
      <p>
        {z.touches} independent reactions · {z.frames.join(" + ")} ·{" "}
        {z.invalidation}
      </p>
      <details>
        <summary>Reactions and lifecycle</summary>
        <div className="max-h-60 overflow-auto">
          {z.reactions.map((r, i) => (
            <p key={i}>
              {clock(r.time)} · {r.origin} · {fmt(r.rejection)} ATR
            </p>
          ))}
          {z.events.map((e, i) => (
            <p key={i}>
              {clock(e.time)} · {e.frame} · {e.state} · {e.reason}
            </p>
          ))}
        </div>
      </details>
    </section>
  );
}

export function Zones() {
  const [frame, choose] = useState("M15"),
    [mode, setMode] = useState("strict"),
    [method, algorithm] = useState("dbscan");
  const [stamp, cut] = useState(""),
    [playing, play] = useState(false);
  const [settings, adjust] = useState<Record<string, number>>({});
  const [selected, pick] = useState(""),
    [show, toggle] = useState(["Support", "Resistance", "Round", "EMA20"]);
  const [age, setAge] = useState<number | null>(null);
  const [health, status] = useState("Connecting"),
    [error, fail] = useState(""),
    [version, save] = useState("");
  const [payload, set] = useState<{ key: string; data: Report }>();
  const key = useMemo(
    () =>
      new URLSearchParams({
        frame,
        mode,
        method,
        ...Object.fromEntries(
          Object.entries(settings).map(([k, v]) => [k, String(v)]),
        ),
        ...(stamp ? { as_of: String(Date.parse(stamp + "Z") / 1000) } : {}),
      }).toString(),
    [frame, mode, method, stamp, settings],
  );
  const data = payload?.key === key ? payload.data : undefined;
  const step = (d: number) => {
    const next =
      (stamp
        ? Date.parse(stamp + "Z")
        : Math.floor(Date.now() / 60000) * 60000) +
      d * frames[frame] * 60000;
    if (next > Date.now()) {
      play(false);
      return;
    }
    cut(new Date(next).toISOString().slice(0, 16));
  };
  useEffect(() => {
    if (!playing || !data) return;
    const timer = setTimeout(() => step(1), 1200);
    return () => clearTimeout(timer);
  }, [playing, data]);
  useEffect(() => {
    let disposed = false,
      req: AbortController | undefined,
      watch: number,
      version = "";
    save("");
    fail("");
    status(stamp ? "HISTORICAL" : "Connecting");
    async function load() {
      req?.abort();
      const c = (req = new AbortController());
      try {
        const res = await fetch("/api/zones?" + key, { signal: c.signal });
        if (!res.ok)
          throw Error(
            res.status === 422
              ? "Choose a valid historical time or setting."
              : "Zone data unavailable.",
          );
        const result = await res.json();
        if (!disposed && !c.signal.aborted) {
          set({ key, data: result });
          fail("");
        }
      } catch (e) {
        if (!disposed && !c.signal.aborted) {
          fail(String(e));
          set(undefined);
          play(false);
        }
      }
    }
    let stream: EventSource | undefined;
    if (stamp) void load();
    else {
      stream = new EventSource("/api/stream?frame=M1");
      const lost = () => {
        status("DISCONNECTED");
        setAge(null);
        version = "";
      };
      stream.onerror = lost;
      stream.onmessage = (e) => {
        const s = JSON.parse(e.data);
        clearTimeout(watch);
        watch = window.setTimeout(lost, 5000);
        status(s.status);
        setAge(s.age);
        const id = s.status + s.latest?.time;
        if (id !== version) {
          version = id;
          void load();
        }
      };
    }
    return () => {
      disposed = true;
      clearTimeout(watch);
      req?.abort();
      stream?.close();
    };
  }, [key]);
  const zones = data?.active ?? [];
  const focus = zones.find((z) => z.id === selected) ?? zones[0];
  const lookup = (id: string) => zones.find((z) => z.id === id);
  const refs = data?.references;
  return (
    <div className="tech zones space-y-4">
      <section className="p-4 flex gap-3 flex-wrap items-center">
        <small>
          XAUUSD · {health}
          {!stamp && age != null ? " · tick " + age + " s" : ""}
        </small>
        {Object.keys(frames).map((f) => (
          <button
            className={frame === f ? "gold" : ""}
            key={f}
            onClick={() => choose(f)}
          >
            {f}
          </button>
        ))}
        <button disabled>D1</button>
        <select
          aria-label="Continuity"
          value={mode}
          onChange={(e) => setMode(e.target.value)}
        >
          <option value="strict">Strict · verified</option>
          <option value="research">Research · observed bars</option>
        </select>
        <select
          aria-label="Clustering"
          value={method}
          onChange={(e) => algorithm(e.target.value)}
        >
          <option value="dbscan">DBSCAN</option>
          <option value="distance">Distance baseline</option>
        </select>
        <details className="w-full">
          <summary>
            <SlidersHorizontal size={14} className="inline" /> Sensitivity
          </summary>
          <div className="flex flex-wrap gap-4 mt-3">
            {Object.entries({
              left: [2, 1, 8, 1],
              right: [2, 1, 8, 1],
              epsilon: [0.55, 0.1, 1.5, 0.05],
              touches: [2, 2, 6, 1],
              prominence: [0.35, 0, 3, 0.05],
            }).map(([k, [v, min, max, inc]]) => (
              <label className="capitalize" key={k}>
                {k} {settings[k] ?? v}
                <input
                  className="block"
                  type="range"
                  value={settings[k] ?? v}
                  min={min}
                  max={max}
                  step={inc}
                  onChange={(e) =>
                    adjust({ ...settings, [k]: +e.target.value })
                  }
                />
              </label>
            ))}
          </div>
        </details>
      </section>
      <div className="flex gap-2 flex-wrap items-center text-sm">
        <History size={17} /> Replay UTC
        <input
          type="datetime-local"
          aria-label="Replay UTC"
          value={stamp}
          onChange={(e) => {
            play(false);
            cut(e.target.value);
          }}
        />
        <button onClick={() => step(-1)}>Back</button>
        <button disabled={!stamp} onClick={() => play(!playing)}>
          {playing ? "Pause" : "Play"}
        </button>
        <button disabled={!stamp} onClick={() => step(1)}>
          Next
        </button>
        <button
          onClick={() => {
            play(false);
            cut("");
          }}
        >
          Current
        </button>
        <button
          disabled={!data || !stamp || playing}
          onClick={async () => {
            try {
              const res = await fetch("/api/zones/archive?" + key, {
                method: "POST",
              });
              if (!res.ok) throw Error();
              save((await res.json()).version);
            } catch {
              fail("Snapshot could not be saved");
            }
          }}
        >
          Save snapshot
        </button>
        {version && (
          <a
            className="text-amber-200 underline"
            href={"/api/zones/archive/" + version}
          >
            Snapshot {version.slice(0, 10)}
          </a>
        )}
      </div>
      {mode === "research" && (
        <p className="text-amber-300">
          RESEARCH ONLY · Observed bars can cross unverified midnight gaps.
        </p>
      )}
      {error ? (
        <p role="alert">{error}</p>
      ) : !data ? (
        <p>Calculating confirmed zones…</p>
      ) : (
        <>
          <div className="grid md:grid-cols-3 gap-3">
            <section className="p-5">
              <small>{frame} · Closed price / USD</small>
              <div className="text-3xl my-2">{fmt(data.close)}</div>
              <p>
                {clock(data.end)} UTC · ATR {fmt(data.atr)} · {data.samples}{" "}
                bars
              </p>
            </section>
            {["support", "resistance"].map((role) => {
              const ids = data.nearest[role] as string[];
              const best = lookup(data.nearest["strongest_" + role] as string);
              return (
                <section key={role} className="p-4">
                  <small
                    className={
                      role === "support" ? "text-emerald-400" : "text-rose-400"
                    }
                  >
                    Nearest {role}
                  </small>
                  {ids.map((id) => {
                    const z = lookup(id)!;
                    return (
                      <button
                        className="w-full justify-between text-xs mt-1"
                        key={id}
                        onClick={() => pick(id)}
                      >
                        <span>
                          {z.frame} · {band(z)}
                        </span>
                        <span>{fmt(z.atr_distance)} ATR</span>
                      </button>
                    );
                  })}
                  {!ids.length && <p className="mt-3">No eligible zone</p>}
                  {best && (
                    <button
                      className="mt-2 text-xs"
                      onClick={() => pick(best.id)}
                    >
                      Strongest nearby · {best.frame} {fmt(best.center)}
                    </button>
                  )}
                </section>
              );
            })}
          </div>
          <div className="grid xl:grid-cols-[2fr_1fr] gap-4">
            <section className="p-4 min-w-0">
              <h2>
                <Layers />
                Confirmed bands
              </h2>
              <div className="flex flex-wrap gap-2 my-3">
                {indicators.map((k) => (
                  <button
                    key={k}
                    aria-pressed={show.includes(k)}
                    className={show.includes(k) ? "text-amber-200" : ""}
                    onClick={() =>
                      toggle(
                        show.includes(k)
                          ? show.filter((x) => x !== k)
                          : [...show, k],
                      )
                    }
                  >
                    {k}
                  </button>
                ))}
              </div>
              {data.bars.length ? (
                <ZoneChart
                  data={data}
                  show={show}
                  selected={focus?.id ?? ""}
                  pick={pick}
                />
              ) : (
                <p>Insufficient closed history</p>
              )}
              <p className="mt-3">
                Green support · Red resistance · Amber suspended after break.
                Select a band or table row. Dashed references carry no evidence
                score.
              </p>
            </section>
            {focus ? (
              <Detail zone={focus} />
            ) : (
              <section className="p-5">
                Insufficient independent reactions to show a zone.
              </section>
            )}
          </div>
          <section className="p-5">
            <h2>Timeframe confluence</h2>
            <div className="overflow-x-auto">
              <table className="whitespace-nowrap w-full text-left text-sm">
                <thead>
                  <tr>
                    {[
                      "Source",
                      "Role",
                      "Band · USD",
                      "State",
                      "Score / 100",
                      "Touches",
                      "Distance",
                      "%",
                      "ATR",
                      "Position",
                      "Aligned frames",
                    ].map((k) => (
                      <th key={k}>{k}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {zones.map((z) => (
                    <tr
                      key={z.id}
                      className={
                        focus?.id === z.id
                          ? "bg-amber-100/10"
                          : "hover:bg-zinc-800"
                      }
                      onClick={() => pick(z.id)}
                    >
                      <td>
                        <button>{z.frame}</button>
                      </td>
                      <td style={{ color: color(z) }}>{z.role}</td>
                      <td>{band(z)}</td>
                      <td>{z.state}</td>
                      <td>{z.score}</td>
                      <td>{z.touches}</td>
                      <td>{fmt(z.distance)}</td>
                      <td>{fmt(z.percent)}</td>
                      <td>{fmt(z.atr_distance)}</td>
                      <td>
                        {z.inside
                          ? "Inside"
                          : z.approaching
                            ? "Near"
                            : "Outside"}
                      </td>
                      <td>{z.frames.join(" · ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-2">
              Evidence scores are heuristic. Distance uses the selected
              completed close. Overlapping frames retain independent histories.
            </p>
          </section>
          <div className="grid lg:grid-cols-2 gap-4">
            <section className="p-5 space-y-3">
              <h2>Interpretation</h2>
              {data.interpretation &&
              ["LIVE", "HISTORICAL"].includes(health) ? (
                data.interpretation.map((s, i) => (
                  <div className="text-sm" key={i}>
                    {s}
                  </div>
                ))
              ) : (
                <p>
                  Interpretation withheld. Check freshness or choose a
                  historical cutoff.
                </p>
              )}
              <h2>Mathematical references</h2>
              <p>
                Round · {refs?.round.join(" / ")} · Rolling ·{" "}
                {fmt(refs?.rolling?.low)} – {fmt(refs?.rolling?.high)} ·
                Consolidation · {fmt(refs?.consolidation?.low)} –{" "}
                {fmt(refs?.consolidation?.high)}
              </p>
              <p>
                Previous session ·{" "}
                {refs?.previous_session
                  ? JSON.stringify(refs.previous_session)
                  : "Unverified"}{" "}
                · Previous week ·{" "}
                {refs?.weekly ? JSON.stringify(refs.weekly) : "Unverified"}
              </p>
            </section>
            <section className="p-5">
              <h2>All frames · Confirmation timeline</h2>
              <div className="max-h-96 overflow-auto">
                {!data.events.length && <p>No confirmed events in this run.</p>}
                {data.events
                  .slice()
                  .reverse()
                  .map((e, i) => (
                    <details
                      className="py-2 border-b border-zinc-800 text-sm"
                      key={i}
                    >
                      <summary>
                        {clock(e.time)} · {e.frame} · {e.state}
                      </summary>
                      <p>
                        {e.previous} → {e.state} · {e.reason} · Close{" "}
                        {fmt(e.candle.close)} · Buffer {fmt(e.buffer)}
                      </p>
                      <p>{e.invalidation}</p>
                    </details>
                  ))}
              </div>
            </section>
          </div>
          <section className="p-5">
            <h2>Historical interactions · {frame}</h2>
            <p>
              Ten subsequent bars per independent window. Rates use resolved
              observations only. Brackets show approximate 95% Wilson intervals.
              Descriptive history only.
            </p>
            <div className="grid md:grid-cols-2 gap-4 my-4">
              {Object.entries(data.evaluation).map(([m, v]) => (
                <div key={m}>
                  <small>{m}</small>
                  <p>
                    {v.eligible} eligible · {v.resolved} resolved ·{" "}
                    {v.unresolved} unresolved · {v.skipped} overlaps skipped
                  </p>
                  {Object.entries(v.outcomes).map(([label, a]) => (
                    <div key={label} className="text-sm my-2 capitalize">
                      {label === "failed" ? "Failed break" : label} · {a.count}{" "}
                      {a.rate != null && a.interval
                        ? " · " +
                          fmt(100 * a.rate) +
                          "% [" +
                          a.interval.map((n) => fmt(n * 100)).join(", ") +
                          "]"
                        : ""}
                    </div>
                  ))}
                  <p>
                    Mean favorable / adverse · {fmt(v.favorable)} /{" "}
                    {fmt(v.adverse)} ATR ({v.complete} complete windows)
                  </p>
                  <p>
                    Mean reaction · {fmt(v.reaction_atr)} ATR in{" "}
                    {fmt(v.minutes)} min
                  </p>
                </div>
              ))}
            </div>
            <p className="text-amber-200">{data.warnings.join(" · ")}</p>
          </section>
        </>
      )}
    </div>
  );
}
