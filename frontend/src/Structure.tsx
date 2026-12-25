import { useEffect, useRef, useState } from "react";
import {
  createChart,
  ColorType,
  CandlestickSeries,
  type Logical,
  type UTCTimestamp,
} from "lightweight-charts";
import { Activity, ScanLine } from "lucide-react";

type Bar = {
  time: UTCTimestamp;
  end: number;
  open: number;
  high: number;
  low: number;
  close: number;
};
type Mark = {
  id: string;
  time: number;
  at: number;
  kind: string;
  layer: string;
  level?: number;
  side: number;
  origin?: number;
};
type RecordEvent = Mark & {
  close: number;
  atr: number;
  parent?: string;
  low?: number;
  high?: number;
  threshold?: number;
};
type Area = {
  id: string;
  kind: string;
  low: number;
  high: number;
  side: number;
  time: number;
  state: string;
  fill?: number;
  source?: string;
  visits: number;
  age: number;
  distance: number;
  aligned: string[];
};
type Break = { level: number; side: number; at: number };
type Row = {
  frame: string;
  trend: number;
  external: number;
  last: number | null;
  bars: number;
  late: boolean;
  events: number;
  sequence: string[];
  bos?: Break;
  choch?: Break;
  position?: number;
  buy?: number;
  sell?: number;
  bull?: number;
  bear?: number;
  blocks: number;
};
type Report = {
  as_of: number;
  status: string;
  frame: string;
  version: string;
  mode: string;
  matrix: Row[];
  summary: string;
  interpretation: string[];
  total: number;
  offset: number;
  events: RecordEvent[];
  marks: Mark[];
  bars: Bar[];
  zones: Area[];
  dealing?: {
    high: number;
    low: number;
    position: number;
    mid: number;
    region: string;
    outside: boolean;
    anchors: number[];
  };
  gaps: object[];
  protected: object[];
  features: object;
  levels?: { day: string; high: number; low: number };
};
type Study = {
  events: number;
  independent: number;
  skipped: number;
  unresolved: number;
  metrics: Record<
    string,
    { mean: number; count: number; interval: number[] | null }
  >;
};
const frames: Record<string, number> = {
  M1: 60,
  M5: 300,
  M15: 900,
  H1: 3600,
  H4: 14400,
};
const fmt = (n?: number | null) => (n == null ? "—" : n.toFixed(2));
const clock = (t?: number | null) =>
  t ? new Date(t * 1000).toISOString().slice(0, 16).replace("T", " ") : "—";
const dir = (s: number) =>
  s > 0 ? "Bullish" : s < 0 ? "Bearish" : "Unresolved";
const controls = [
  "Swings",
  "Connections",
  "Breaks",
  "Liquidity",
  "Sweeps",
  "FVG",
  "Blocks",
  "Range",
  "External",
  "Displacement",
];
const presets = [
  "Clean price action",
  "Market structure",
  "Full liquidity analysis",
];
const pivot = ["High", "Low", "HH", "LL", "HL", "LH", "EQH", "EQL"];
const gold = "#f4c576",
  mint = "#59dec0",
  red = "#ff8885";
function Chart({
  report: r,
  options,
  chosen,
  pick,
}: {
  report: Report;
  options: string[];
  chosen?: RecordEvent;
  pick: (id: string) => void;
}) {
  const root = useRef<HTMLDivElement>(null),
    layer = useRef<HTMLCanvasElement>(null);
  const range = useRef<{
    from: Logical;
    to: Logical;
    start: number;
    frame: string;
    mode: string;
    follow: boolean;
  } | null>(null);
  useEffect(() => {
    const host = root.current!,
      canvas = layer.current!,
      ctx = canvas.getContext("2d")!;
    const chart = createChart(host, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: "#101215" },
        textColor: "#aab0b6",
      },
      grid: {
        vertLines: { color: "#1c1f22" },
        horzLines: { color: "#1c1f22" },
      },
      timeScale: { timeVisible: true, rightOffset: 5 },
    });
    const series = chart.addSeries(CandlestickSeries, {
      upColor: "#36bc99",
      downColor: "#ec716d",
      wickUpColor: "#36bc99",
      wickDownColor: "#ec716d",
      borderVisible: false,
    });
    series.setData(r.bars);
    const scale = chart.timeScale(),
      n = r.bars.length;
    const ids = new Map<number, number>(r.bars.map((b, i) => [b.time, i]));
    const x = (t: number) =>
      Number(scale.logicalToCoordinate((ids.get(t) ?? -1) as Logical));
    const y = (v: number) => Number(series.priceToCoordinate(v));
    const old = range.current;
    const visible =
      old &&
      old.frame === r.frame &&
      old.mode === r.mode &&
      old.start === r.bars[0]?.time;
    const width = visible
      ? old.to - old.from
      : host.clientWidth < 500
        ? 42
        : 88;
    const to = visible && !old.follow ? old.to : n + 4;
    const target = chosen && ids.get(chosen.time);
    const end =
      target != null && (target < to - width || target > to)
        ? target + width * 0.65
        : to;
    if (n) scale.setVisibleLogicalRange({ from: end - width, to: end });
    const enabled = (k: string) => options.includes(k);
    let raf = 0;
    let hits: { x: number; y: number; id: string }[] = [];
    function draw() {
      const w = scale.width(),
        h = host.clientHeight - scale.height(),
        ratio = window.devicePixelRatio;
      if (w <= 0 || h <= 0) return;
      canvas.width = w * ratio;
      canvas.height = h * ratio;
      canvas.style.width = w + "px";
      canvas.style.height = h + "px";
      ctx.scale(ratio, ratio);
      hits = [];
      if (!n) return;
      const line = (
        a: number,
        b: number,
        c: number,
        d: number,
        color: string,
        dash = false,
      ) => {
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.35;
        ctx.setLineDash(dash ? [5, 4] : []);
        ctx.beginPath();
        ctx.moveTo(a, b);
        ctx.lineTo(c, d);
        ctx.stroke();
      };
      const labels: { x: number; y: number; w: number }[] = [];
      function tag(
        px: number,
        py: number,
        text: string,
        color: string,
        id: string,
      ) {
        if (px < 0 || px > w || py < 0 || py > h) return;
        hits.push({ x: px, y: py, id });
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(px, py, 3, 0, 2 * Math.PI);
        ctx.fill();
        ctx.font = "bold 11px system-ui";
        const size = ctx.measureText(text).width + 8;
        const left = Math.max(0, Math.min(px - size / 2, w - size));
        for (const gap of [-23, 7, -42, 26]) {
          const top = py + gap;
          if (
            top < 0 ||
            top + 16 > h ||
            labels.some(
              (q) =>
                q.x < left + size &&
                left < q.x + q.w &&
                Math.abs(q.y - top) < 17,
            )
          )
            continue;
          labels.push({ x: left, y: top, w: size });
          ctx.fillStyle = "#0a0d10ee";
          ctx.fillRect(left, top, size, 16);
          ctx.fillStyle = color;
          ctx.fillText(text, left + 4, top + 12);
          hits.push({ x: left + size / 2, y: top + 8, id });
          break;
        }
      }
      if (r.dealing && enabled("Range")) {
        const a = r.dealing;
        const start = x(Math.max(...a.anchors));
        ctx.fillStyle = "#fb718515";
        ctx.fillRect(start, y(a.high), w - start, y(a.mid) - y(a.high));
        ctx.fillStyle = "#2dd4bf14";
        ctx.fillRect(start, y(a.mid), w - start, y(a.low) - y(a.mid));
        line(start, y(a.mid), w, y(a.mid), gold, true);
      }
      const zones = r.zones
        .filter((z) =>
          enabled(
            z.kind === "FVG"
              ? "FVG"
              : z.kind === "Block"
                ? "Blocks"
                : "Liquidity",
          ),
        )
        .slice(0, 10);
      for (const z of zones) {
        const start = x(z.time),
          top = y(z.high),
          bottom = y(z.low);
        const color = z.kind.startsWith("Potential")
          ? gold
          : z.side > 0
            ? mint
            : red;
        ctx.fillStyle = color + (z.kind === "Block" ? "40" : "23");
        ctx.fillRect(start, top, w - start, Math.max(2, bottom - top));
        ctx.strokeStyle = color;
        ctx.setLineDash(z.kind === "FVG" ? [3, 3] : []);
        ctx.strokeRect(start, top, w - start, Math.max(2, bottom - top));
        tag(
          Math.max(start, w - 55),
          (top + bottom) / 2,
          z.kind.startsWith("Potential")
            ? z.side > 0
              ? "Buy-side"
              : "Sell-side"
            : z.kind,
          color,
          z.id,
        );
      }
      const marks = r.marks.filter(
        (m) => m.layer !== "external" || enabled("External"),
      );
      for (const layer of ["internal", "external"]) {
        const seq = marks.filter(
          (m) => m.layer === layer && pivot.includes(m.kind),
        );
        if (enabled("Connections"))
          seq
            .slice(1)
            .forEach((m, i) =>
              line(
                x(seq[i].origin!),
                y(seq[i].level!),
                x(m.origin!),
                y(m.level!),
                layer === "external" ? gold : "#a1aabbaa",
                true,
              ),
            );
      }
      for (const m of [...marks].reverse()) {
        const color = m.side > 0 ? mint : red;
        if (pivot.includes(m.kind)) {
          if (enabled("Swings"))
            tag(
              x(m.origin!),
              y(m.level!),
              m.kind,
              m.layer === "external" ? gold : "#d0d6e3",
              m.id,
            );
        } else if (
          [
            "BOS",
            "CHoCH",
            "MSS",
            "Range break",
            "Trend confirmed",
            "Retest",
          ].includes(m.kind)
        ) {
          if (!enabled("Breaks")) continue;
          if (m.origin)
            line(x(m.origin), y(m.level!), x(m.time), y(m.level!), color);
          tag(x(m.time), y(m.level!), m.kind, color, m.id);
        } else if (m.kind === "Sweep" && enabled("Sweeps"))
          tag(
            x(m.time),
            y(m.level!),
            m.side > 0 ? "↗ Sweep" : "↘ Sweep",
            gold,
            m.id,
          );
        else if (m.kind === "Displacement" && enabled("Displacement"))
          tag(x(m.time), y(r.bars[ids.get(m.time)!].close), "D", color, m.id);
      }
      if (chosen) {
        const px = x(chosen.time),
          py = y(chosen.level ?? chosen.close);
        line(px, 0, px, h, gold, true);
        if (chosen.low != null && chosen.high != null) {
          ctx.fillStyle = "#efbd5240";
          ctx.fillRect(
            px - 5,
            y(chosen.high),
            10,
            y(chosen.low) - y(chosen.high),
          );
        }
        tag(px, py, chosen.kind, gold, chosen.id);
      }
      canvas.dataset.targets = String(hits.length);
    }
    const redraw = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(draw);
    };
    chart.subscribeClick((e) => {
      if (!e.point) return;
      const { x, y } = e.point;
      const hit = hits
        .map((h) => ({ ...h, d: Math.hypot(x - h.x, y - h.y) }))
        .sort((a, b) => a.d - b.d)[0];
      if (hit && hit.d < 18) pick(hit.id);
    });
    scale.subscribeVisibleLogicalRangeChange(redraw);
    const ro = new ResizeObserver(redraw);
    ro.observe(host);
    host.addEventListener("pointermove", redraw);
    host.addEventListener("wheel", redraw);
    redraw();
    return () => {
      const v = scale.getVisibleLogicalRange();
      if (v && n)
        range.current = {
          ...v,
          start: r.bars[0].time,
          frame: r.frame,
          mode: r.mode,
          follow: v.to >= n - 1,
        };
      ro.disconnect();
      cancelAnimationFrame(raf);
      host.removeEventListener("pointermove", redraw);
      host.removeEventListener("wheel", redraw);
      chart.remove();
    };
  }, [r, options, chosen, pick]);
  return (
    <div className="relative">
      <div ref={root} className="h-[390px] md:h-[480px]" />
      <canvas
        ref={layer}
        aria-label="Structure overlays"
        className="absolute left-0 top-0 z-10 pointer-events-none"
      />
    </div>
  );
}

function rule(e: RecordEvent) {
  if (e.threshold != null)
    return (
      "Close threshold " +
      fmt(e.threshold) +
      " · protected and continuation breaks use the trend before this candle."
    );
  if (pivot.includes(e.kind))
    return "Compare to the last same-side pivot only after right-hand confirmation.";
  if (e.kind === "Sweep")
    return "A later completed candle reclaimed the previously penetrated edge.";
  if (e.kind.startsWith("FVG"))
    return "Three consecutive closed candles define a non-overlapping outer range. A revisit is optional.";
  if (e.kind.startsWith("Block"))
    return "Opposing candle before displacement with a confirmed structural break. Price-action proxy only.";
  if (e.kind === "Displacement")
    return "Large body and expanded range against prior bars with a directional close.";
  return "Recorded at the eligible close. Potential liquidity describes price references only.";
}

export function Structure() {
  const [frame, F] = useState("M15"),
    [mode, M] = useState("strict"),
    [when, W] = useState(""),
    [cut, T] = useState<number>(),
    [play, P] = useState(false);
  const [options, O] = useState(controls.slice(0, 3)),
    [offset, page] = useState(0),
    [kind, K] = useState(""),
    [id, pick] = useState("");
  const [cfg, settings] = useState({
    sensitivity: "2",
    buffer: "0.15",
    closes: "1",
    block: "range",
    displacement_only: "false",
  });
  const [data, D] = useState<Report>(),
    [record, select] = useState<RecordEvent>(),
    [error, E] = useState(""),
    [status, A] = useState("CONNECTING"),
    [refresh, R] = useState(0);
  const [horizon, H] = useState("10"),
    [study, U] = useState<Record<string, Study>>();
  const args = new URLSearchParams({
    ...cfg,
    frame,
    mode,
    offset: String(offset),
  });
  if (cut != null) args.set("as_of", String(cut));
  if (kind) args.set("kind", kind);
  const query = args.toString();
  useEffect(() => {
    pick("");
    page(0);
  }, [frame, mode, cut, cfg, kind]);
  useEffect(() => {
    if (cut != null) return;
    let timer = 0,
      last = "";
    const stream = new EventSource("/api/stream?frame=M1");
    const lost = () => {
      last = "";
      A("DISCONNECTED");
    };
    stream.onerror = lost;
    stream.onmessage = (e) => {
      const s = JSON.parse(e.data);
      A(s.status);
      clearTimeout(timer);
      timer = window.setTimeout(lost, 5000);
      const key = s.latest?.time + "/" + s.status;
      if (last !== key) {
        last = key;
        R((v) => v + 1);
      }
    };
    return () => {
      clearTimeout(timer);
      stream.close();
    };
  }, [cut]);
  useEffect(() => {
    const c = new AbortController();
    E("");
    U(undefined);
    fetch("/api/structure?" + query, { signal: c.signal })
      .then(async (res) => {
        if (!res.ok)
          throw Error(
            res.status === 422
              ? "Check settings and UTC cutoff."
              : "Local data unavailable.",
          );
        const v = await res.json();
        if (!c.signal.aborted) D(v);
      })
      .catch((e) => {
        if (!c.signal.aborted) {
          E(e.message);
          P(false);
        }
      });
    return () => c.abort();
  }, [query, refresh]);
  const r =
    data?.frame === frame &&
    data.mode === mode &&
    (cut == null ? data.status !== "HISTORICAL" : data.as_of === cut)
      ? data
      : null;
  const chosen =
    r &&
    (r.events.find((e) => e.id === id) ??
      (record?.id === id ? record : undefined));
  useEffect(() => {
    if (!id || !r || r.events.some((e) => e.id === id)) return;
    const c = new AbortController();
    fetch(
      "/api/structure/details?" + query + "&event_id=" + encodeURIComponent(id),
      { signal: c.signal },
    )
      .then((x) => x.json())
      .then((x) => {
        if (!c.signal.aborted) select(x.event);
      })
      .catch(() => {});
    return () => c.abort();
  }, [id, r, query]);
  useEffect(() => {
    if (!r) return;
    const c = new AbortController();
    fetch("/api/structure/evaluation?" + query + "&horizon=" + horizon, {
      signal: c.signal,
    })
      .then((x) => x.json())
      .then((x) => {
        if (!c.signal.aborted) U(x.evaluation);
      })
      .catch(() => {});
    return () => c.abort();
  }, [r, horizon, query]);
  function step() {
    if (cut == null) return;
    const t = cut + frames[frame];
    if (t * 1000 > Date.now()) {
      P(false);
      return;
    }
    T(t);
    W(clock(t).replace(" ", "T"));
  }
  useEffect(() => {
    if (play && r && cut != null) {
      const timer = setTimeout(step, 1500);
      return () => clearTimeout(timer);
    }
  }, [play, r, cut, frame]);
  const valid = cut != null || (status === "LIVE" && r?.status === "LIVE");
  const row = r?.matrix.find((m) => m.frame === frame);
  return (
    <div className="tech zones space-y-4">
      <section className="p-4 space-y-3 text-sm">
        <div className="flex flex-wrap gap-2 items-end">
          <label>
            Timeframe
            <br />
            <select
              aria-label="Structure timeframe"
              value={frame}
              onChange={(e) => F(e.target.value)}
            >
              {Object.keys(frames).map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </label>
          <label>
            Mode
            <br />
            <select
              aria-label="Structure mode"
              value={mode}
              onChange={(e) => M(e.target.value)}
            >
              <option value="strict">Strict</option>
              <option value="research">Research</option>
            </select>
          </label>
          <label className="min-w-0">
            UTC cutoff
            <br />
            <input
              type="datetime-local"
              value={when}
              onChange={(e) => W(e.target.value)}
            />
          </label>
          <button
            disabled={!when}
            onClick={() => {
              P(false);
              T(Date.parse(when + "Z") / 1000);
            }}
          >
            Apply cutoff
          </button>
          <button disabled={cut == null} onClick={() => P(!play)}>
            {play ? "Pause" : "Play"}
          </button>
          <button disabled={cut == null || play} onClick={step}>
            Next bar
          </button>
          <button
            onClick={() => {
              P(false);
              T(undefined);
              W("");
              A("CONNECTING");
              R((x) => x + 1);
            }}
          >
            Current
          </button>
        </div>
        <details>
          <summary>Detection rules</summary>
          <div className="flex flex-wrap gap-3 mt-3">
            {Object.entries({
              sensitivity: ["1", "2", "3", "4"],
              buffer: ["0.10", "0.15", "0.25"],
              closes: ["1", "2", "3"],
              block: ["range", "body", "wick"],
              displacement_only: ["true", "false"],
            }).map(([k, values]) => (
              <label key={k}>
                {k.replaceAll("_", " ")}{" "}
                <select
                  value={cfg[k as keyof typeof cfg]}
                  onChange={(e) => settings({ ...cfg, [k]: e.target.value })}
                >
                  {values.map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
            ))}
          </div>
        </details>
      </section>
      {error ? (
        <p role="alert">{error}</p>
      ) : !r ? (
        <p>Reading eligible closes…</p>
      ) : (
        <>
          <section className="p-5 space-y-2">
            <small>
              {mode.toUpperCase()} · {cut != null ? "HISTORICAL" : status} ·{" "}
              {clock(r.as_of)} UTC · {row?.bars} bars
            </small>
            <h2 className="font-medium">
              {valid
                ? r.summary
                : "Interpretation withheld while feed is unavailable."}
            </h2>
            <p className="text-sm text-zinc-400">
              {mode === "research"
                ? "Research only. Midnight gaps may be bridged. "
                : ""}
              {r.gaps.length} boundary checks ·{" "}
              {row?.late ? "Overdue" : "Closed candles"} · Potential liquidity
              zones and blocks are price-action hypotheses. Orders cannot be
              observed.
            </p>
            {valid && r.interpretation.length > 4 && (
              <details>
                <summary>More evidence</summary>
                {r.interpretation.slice(4).map((x) => (
                  <p key={x}>{x}</p>
                ))}
              </details>
            )}
          </section>
          <div className="grid xl:grid-cols-[minmax(0,1fr)_330px] gap-4 items-start">
            <section className="overflow-hidden">
              <div className="p-4 space-y-3">
                <h2>
                  <ScanLine size={17} /> XAUUSD · {frame}{" "}
                  <em>{row && dir(row.trend)}</em>
                </h2>
                <div className="flex flex-wrap gap-2">
                  {presets.map((name, i) => (
                    <button
                      key={name}
                      onClick={() =>
                        O(
                          i === 0
                            ? []
                            : i === 1
                              ? controls.slice(0, 3)
                              : controls.slice(0, 8),
                        )
                      }
                    >
                      {name}
                    </button>
                  ))}
                </div>
                <div className="flex flex-wrap gap-2">
                  {controls.map((k) => (
                    <button
                      key={k}
                      aria-pressed={options.includes(k)}
                      onClick={() =>
                        O(
                          options.includes(k)
                            ? options.filter((x) => x !== k)
                            : [...options, k],
                        )
                      }
                    >
                      {k}
                    </button>
                  ))}
                </div>
              </div>
              {r.bars.length ? (
                <Chart
                  report={r}
                  options={options}
                  chosen={chosen ?? undefined}
                  pick={pick}
                />
              ) : (
                <p className="p-5">No eligible closed candles.</p>
              )}
              <p className="p-4 text-xs text-zinc-400">
                Swing labels mark source bars. Inspect events for confirmation
                times. Gold bands show potential liquidity. Green and red show
                directional price areas.
              </p>
            </section>
            <section className="p-4 space-y-3">
              <small>Evidence inspector</small>
              {chosen ? (
                <>
                  <h2>{chosen.kind}</h2>
                  <p className="text-sm">
                    {clock(chosen.at)} UTC · {chosen.layer}
                  </p>
                  <p className="text-sm text-zinc-300">{rule(chosen)}</p>
                  <pre className="text-xs overflow-auto max-h-96 text-amber-100">
                    {JSON.stringify(chosen, null, 2)}
                  </pre>
                  {chosen.parent && (
                    <button onClick={() => pick(chosen.parent!)}>
                      Source event
                    </button>
                  )}
                  <button onClick={() => pick("")}>Clear selection</button>
                </>
              ) : (
                <p className="text-zinc-400 text-sm">
                  Select a marker, zone or event for its original measurements.
                </p>
              )}
              <h2>Dealing range</h2>
              {r.dealing ? (
                <>
                  <p>
                    {fmt(r.dealing.low)} → {fmt(r.dealing.high)}
                  </p>
                  <em>
                    {r.dealing.region} · {fmt(100 * r.dealing.position)}%{" "}
                    {r.dealing.outside ? "outside" : ""}
                  </em>
                  <p>Equilibrium {fmt(r.dealing.mid)}</p>
                </>
              ) : (
                <p>Unresolved anchors</p>
              )}
              <p className="text-sm">
                {r.levels
                  ? "Verified session " +
                    r.levels.day +
                    " · " +
                    fmt(r.levels.low) +
                    " – " +
                    fmt(r.levels.high)
                  : "No verified prior session"}
              </p>
              <details>
                <summary>Protected anchors and features</summary>
                <pre className="overflow-auto text-xs">
                  {JSON.stringify(
                    [r.protected, r.features, r.dealing],
                    null,
                    2,
                  )}
                </pre>
              </details>
            </section>
          </div>
          <section className="p-4 space-y-3">
            <h2>
              <Activity size={18} />
              Structure alignment
            </h2>
            <div className="overflow-auto">
              <table className="text-left text-sm whitespace-nowrap">
                <thead>
                  <tr>
                    {[
                      "Frame",
                      "Internal",
                      "External",
                      "Sequence",
                      "BOS",
                      "CHoCH",
                      "Buy-side",
                      "Sell-side",
                      "FVG ↑",
                      "FVG ↓",
                      "Blocks",
                      "Position",
                      "Closes",
                      "Last UTC",
                    ].map((x) => (
                      <th key={x}>{x}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {r.matrix.map((m) => (
                    <tr key={m.frame} onClick={() => F(m.frame)}>
                      <td>
                        <em>{m.frame}</em>
                      </td>
                      <td>{dir(m.trend)}</td>
                      <td>{dir(m.external)}</td>
                      <td>{m.sequence.join(" ") || "—"}</td>
                      <td>{fmt(m.bos?.level)}</td>
                      <td>{fmt(m.choch?.level)}</td>
                      <td>{fmt(m.buy)}</td>
                      <td>{fmt(m.sell)}</td>
                      <td>{fmt(m.bull)}</td>
                      <td>{fmt(m.bear)}</td>
                      <td>{m.blocks}</td>
                      <td>{fmt(m.position)}</td>
                      <td>{m.bars}</td>
                      <td>
                        {clock(m.last)} {m.late ? "overdue" : ""}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <div className="grid lg:grid-cols-2 gap-4">
            <section className="p-4 space-y-3">
              <h2>Event timeline · {r.total}</h2>
              <select
                aria-label="Event kind"
                value={kind}
                onChange={(e) => K(e.target.value)}
              >
                <option value="">All events</option>
                {[
                  ...pivot,
                  "BOS",
                  "CHoCH",
                  "MSS",
                  "Retest",
                  "Failed break",
                  "Displacement",
                  "Sweep",
                  "Sweep candidate",
                  "FVG",
                  "Block",
                  "FVG revisit",
                  "Block revisit",
                  "Potential liquidity zone",
                ].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
              <div className="overflow-auto max-h-80 space-y-1">
                {r.events.map((e) => (
                  <button
                    className="w-full justify-between text-left"
                    key={e.id}
                    aria-pressed={id === e.id}
                    onClick={() => pick(e.id)}
                  >
                    <span>{clock(e.at)}</span>
                    {e.kind} <em>{fmt(e.level ?? e.close)}</em>
                  </button>
                ))}
              </div>
              <div className="flex gap-2 items-center">
                <button disabled={!offset} onClick={() => page(offset - 40)}>
                  Newer
                </button>
                <span>{offset}</span>
                <button
                  disabled={offset + 40 >= r.total}
                  onClick={() => page(offset + 40)}
                >
                  Older
                </button>
              </div>
            </section>
            <section className="p-4 space-y-3">
              <h2>Active price areas · {r.zones.length}</h2>
              <div className="max-h-96 overflow-auto space-y-1">
                {r.zones.map((z) => (
                  <button
                    className="w-full flex-col items-start text-left"
                    key={z.id}
                    onClick={() => pick(z.id)}
                  >
                    <em>
                      {z.kind} · {z.side > 0 ? "↑" : "↓"} {z.source}
                    </em>
                    {fmt(z.low)} – {fmt(z.high)} · {z.state}{" "}
                    {z.fill != null ? fmt(z.fill * 100) + "%" : ""}
                    <span className="text-xs text-zinc-400">
                      {z.age} bars · {z.visits} visits · {fmt(z.distance)} USD
                      away · {z.aligned.join(" ")}
                    </span>
                  </button>
                ))}
              </div>
            </section>
          </div>
          <section className="p-4 space-y-3">
            <h2>Observed reactions</h2>
            <label>
              Subsequent bars{" "}
              <select value={horizon} onChange={(e) => H(e.target.value)}>
                {[5, 10, 20].map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </select>
            </label>
            <p className="text-xs text-zinc-400">
              Non-overlapping windows within each row. Signed moves in ATR.
              Expand for sample counts and time-block uncertainty. Small samples
              are inconclusive.
            </p>
            {study &&
              Object.entries(study).map(([name, s]) => (
                <details key={name}>
                  <summary>
                    {name} · {s.independent} of {s.events} · mean move{" "}
                    {fmt(s.metrics.move?.mean)}
                  </summary>
                  <p>
                    {s.skipped} overlaps · {s.unresolved} unresolved
                  </p>
                  {Object.entries(s.metrics).map(([k, m]) => (
                    <p className="text-sm" key={k}>
                      {k} · {fmt(m.mean)} · n={m.count} ·{" "}
                      {m.interval
                        ? m.interval.map(fmt).join(" to ")
                        : "Insufficient time blocks"}
                    </p>
                  ))}
                </details>
              ))}
          </section>
        </>
      )}
    </div>
  );
}
