import { useState, useEffect, useRef } from "react";
import {
  createChart,
  CandlestickSeries,
  ColorType,
  type Logical,
  type UTCTimestamp,
} from "lightweight-charts";
import { ScanLine, Activity } from "lucide-react";
type Bar = {
  time: UTCTimestamp;
  end: number;
  open: number;
  high: number;
  low: number;
  close: number;
};
type Pair = [number, number];
type Zone = {
  lower: number;
  upper: number;
  distance_atr: number;
  near: boolean;
  upper_overlap: boolean;
  lower_overlap: boolean;
  touches: number;
};
type Context = { support?: Zone; resistance?: Zone; breaks: string[] };
type Item = {
  id: string;
  name: string;
  frame: string;
  family: string;
  state: string;
  bias: number;
  direction: number;
  active: boolean;
  formation: number;
  detected: number;
  duration: number;
  confirmation: number | null;
  levels: Pair;
  pad: number;
  approaching?: boolean;
  expires_after: number;
  invalidation?: number;
  one_way: boolean;
  break_level?: number;
  anchors: { time: number; price: number; kind: string; confirmed: number }[];
  drawing: {
    first: number;
    last: number;
    through: number;
    left: Pair;
    right: Pair;
    projected: Pair;
    pole?: number[];
    curve?: Pair[];
  };
  events: {
    at: number;
    time: number;
    state: string;
    close: number;
    quality: number;
  }[];
  evidence: Record<string, number | null>;
  features: Record<string, unknown>;
  score: {
    value: number;
    grade: string;
    parts: Record<string, number | null>;
    possible: Record<string, number | null>;
  };
  zones: Context;
  at_break?: Context;
  explanation?: string;
  agrees: string[];
  conflicts: string[];
  links: string[];
};
type Summary = {
  frame: string;
  count: number;
  late: boolean;
  forming: number;
  confirmed: number;
  active: Item[];
};
type Stats = {
  candidates: number;
  bias_agreed: number;
  counter_bias: number;
  pre_break_expired: number;
  retest_expired: number;
  failed_lifecycle: number;
  confirmed: number;
  invalidated: number;
  expired: number;
  resolved: number;
  unresolved: number;
  up: number;
  down: number;
  skipped: number;
  formation_bars: number;
  confirmation_minutes: number | null;
  failed: { count: number; rate: number | null; interval: Pair | null };
  mfe: number | null;
  mae: number | null;
  reaction: number | null;
};
type Report = {
  total?: number;
  offset?: number;
  frame: string;
  mode: string;
  status: string;
  late: boolean;
  version: string;
  summary: string;
  as_of: number;
  scanner: Summary[];
  bars: Bar[];
  patterns: Item[];
  gaps: { kind: string; bridged: boolean }[];
  settings: object;
  rejected: object;
  evaluation: {
    types: Record<string, Stats>;
    baseline_n: number;
    baseline_absolute_atr: number | null;
  };
};
const stamp = (t: number) =>
  new Date(t * 1000).toISOString().slice(0, 16).replace("T", " ");
const num = (n: number | null | undefined) => (n == null ? "—" : n.toFixed(2));
const sign = (n: number) => (n > 0 ? "Up" : n < 0 ? "Down" : "Neutral");
const families = ["Reversal", "Continuation", "Candlestick"];
const minutes: Record<string, number> = {
  M1: 1,
  M5: 5,
  M15: 15,
  H1: 60,
  H4: 240,
};

function Plot({ bars, p, frame }: { bars: Bar[]; p?: Item; frame: string }) {
  const host = useRef<HTMLDivElement>(null),
    overlay = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const el = host.current!,
      canvas = overlay.current!;
    const chart = createChart(el, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: "#101215" },
        textColor: "#abb1ba",
      },
      grid: {
        vertLines: { color: "#1b1e21" },
        horzLines: { color: "#22252a" },
      },
      timeScale: { timeVisible: true, rightOffset: 5 },
    });
    const s = chart.addSeries(CandlestickSeries, {
      upColor: "#36bc99",
      downColor: "#ec716d",
      wickUpColor: "#36bc99",
      wickDownColor: "#ec716d",
      borderVisible: false,
    });
    s.setData(bars);
    const scale = chart.timeScale();
    const idx = (t: number) => bars.findIndex((b) => b.time === t);
    const x = (t: number) =>
      Number(scale.logicalToCoordinate(idx(t) as Logical));
    const y = (v: number) => Number(s.priceToCoordinate(v));
    const d = p?.drawing;
    const first = d ? idx(d.pole?.[0] ?? d.first) : bars.length - 70;
    const last = d ? idx(d.through) : bars.length - 1;
    const to = Math.min(bars.length + 3, Math.max(last + 9, first + 40));
    const focus = () =>
      scale.setVisibleLogicalRange({ from: Math.min(first - 10, to - 65), to });
    focus();
    const ctx = canvas.getContext("2d")!;
    canvas.width = 0;
    let raf = 0;
    function draw() {
      if (!d || !p) return;
      const w = scale.width(),
        h = el.clientHeight - scale.height(),
        ratio = window.devicePixelRatio;
      if (w < 1 || h < 1) return;
      canvas.dataset.inside = String(rightVisible());
      function rightVisible() {
        return !!d && x(d.last) > 0 && x(d.last) < w;
      }
      canvas.width = w * ratio;
      canvas.height = h * ratio;
      canvas.style.width = w + "px";
      canvas.style.height = h + "px";
      ctx.scale(ratio, ratio);
      const gold = "#f3ca74",
        mint = "#64ddbf",
        red = "#ff817a";
      const line = (points: Pair[], color: string, dash = false) => {
        ctx.strokeStyle = color;
        ctx.lineWidth = 2;
        ctx.setLineDash(dash ? [5, 5] : []);
        ctx.beginPath();
        points.forEach(([t, v], i) =>
          i ? ctx.lineTo(x(t), y(v)) : ctx.moveTo(x(t), y(v)),
        );
        ctx.stroke();
      };
      const left = x(d.first),
        right = x(d.last);
      ctx.fillStyle = "#efbf5226";
      ctx.beginPath();
      ctx.moveTo(left - 3, y(d.left[0]));
      ctx.lineTo(right + 3, y(d.right[0]));
      ctx.lineTo(right + 3, y(d.right[1]));
      ctx.lineTo(left - 3, y(d.left[1]));
      ctx.closePath();
      ctx.fill();
      for (const k of [0, 1]) {
        const color = p.one_way
          ? k === (p.bias > 0 ? 0 : 1)
            ? gold
            : red
          : k
            ? mint
            : gold;
        line(
          [
            [d.first, d.left[k]],
            [d.last, d.right[k]],
          ],
          color,
        );
        line(
          [
            [d.last, d.right[k]],
            [d.through, d.projected[k]],
          ],
          color,
          true,
        );
      }
      if (p.invalidation != null) {
        const origin =
          p.events.find((e) => e.state === "Confirmed")?.time ?? d.last;
        line(
          [
            [origin, p.invalidation],
            [d.through, p.invalidation],
          ],
          red,
          true,
        );
      }
      if (d.pole)
        line(
          [
            [d.pole[0], d.pole[1]],
            [d.first, d.pole[2]],
          ],
          gold,
        );
      if (d.curve) line(d.curve, gold);
      const dot = (t: number, v: number, color: string, r: number) => {
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(x(t), y(v), r, 0, Math.PI * 2);
        ctx.fill();
      };
      for (const a of p.anchors) dot(a.time, a.price, gold, 4);
      dot(d.last, d.right[0], gold, 4);
      for (const e of p.events) {
        if (
          [
            "Breakout",
            "Breakdown",
            "Invalidated",
            "Failed breakout",
            "Retest confirmed",
          ].includes(e.state)
        ) {
          const col =
            e.state === "Breakout" || e.state === "Retest confirmed"
              ? mint
              : red;
          dot(e.time, e.close, col, 5);
          ctx.font = "bold 13px system-ui";
          ctx.fillText(
            e.state === "Breakout"
              ? "▲"
              : e.state === "Breakdown"
                ? "▼"
                : e.state === "Retest confirmed"
                  ? "✓"
                  : "×",
            x(e.time) - 5,
            y(e.close) - 10,
          );
        }
      }
      ctx.font = "bold 12px system-ui";
      ctx.fillStyle = "#0b0c0eee";
      ctx.fillRect(8, 8, ctx.measureText(p.name).width + 20, 26);
      ctx.fillStyle = gold;
      ctx.fillText(p.name, 18, 26);
    }
    const redraw = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(draw);
    };
    scale.subscribeVisibleLogicalRangeChange(redraw);
    let resize = 0;
    const observer = new ResizeObserver(() => {
      cancelAnimationFrame(resize);
      resize = requestAnimationFrame(() => {
        focus();
        redraw();
      });
    });
    observer.observe(el);
    el.addEventListener("pointermove", redraw);
    el.addEventListener("wheel", redraw);
    el.addEventListener("dblclick", redraw);
    redraw();
    return () => {
      observer.disconnect();
      cancelAnimationFrame(resize);
      cancelAnimationFrame(raf);
      el.removeEventListener("pointermove", redraw);
      el.removeEventListener("wheel", redraw);
      el.removeEventListener("dblclick", redraw);
      chart.remove();
    };
  }, [bars, p, frame]);
  return (
    <div className="relative">
      <div ref={host} className="h-[360px] md:h-[455px]" />
      <canvas
        aria-label="Pattern geometry"
        className="pointer-events-none absolute left-0 top-0 z-10"
        ref={overlay}
      />
    </div>
  );
}

function ContextView({ z }: { z: Context }) {
  return (
    <div>
      {(["support", "resistance"] as const).map((k) => {
        const a = z[k];
        return (
          <p key={k} className="mt-1 capitalize">
            {k} ·{" "}
            {a ? (
              <>
                {" "}
                {num(a.lower)}–{num(a.upper)} · {num(a.distance_atr)} ATR ·{" "}
                {a.touches} contacts {a.near ? " · nearby" : ""}
                {a.upper_overlap ? " · upper overlap" : ""}
                {a.lower_overlap ? " · lower overlap" : ""}
              </>
            ) : (
              "Unavailable"
            )}
          </p>
        );
      })}
      {z.breaks.length > 0 && <p>{z.breaks.length} coincident zone breaks</p>}
    </div>
  );
}

function Inspector({ p, valid }: { p: Item; valid: boolean }) {
  const e = p.evidence;
  return (
    <section className="p-5 text-sm space-y-4">
      <div>
        <small>
          {p.family} · {p.frame}
        </small>
        <h2 className="text-xl mt-1">{p.name}</h2>
        <em>{p.state}</em>
      </div>
      {valid && <p>{p.explanation}</p>}
      <div className="grid grid-cols-2 gap-2 text-zinc-300">
        <span>Formation UTC</span>
        <span>{stamp(p.formation)}</span>
        <span>First detected</span>
        <span>{stamp(p.detected)}</span>
        <span>Confirmed</span>
        <span>{p.confirmation ? stamp(p.confirmation) : "—"}</span>
        <span>Formation length</span>
        <span>{p.duration} bars</span>
        <span>Bias / break</span>
        <span>
          {sign(p.bias)} / {p.direction ? sign(p.direction) : "—"}
        </span>
      </div>
      <div>
        <small>Boundary rules</small>
        <p>
          Upper {num(p.levels[0])} · Lower {num(p.levels[1])} · buffer{" "}
          {num(p.pad)}
        </p>
        <p>
          {p.one_way
            ? "A close " +
              (p.bias > 0 ? "above the upper" : "below the lower") +
              " buffered edge confirms. Crossing the opposite buffered edge invalidates."
            : "Either buffered edge requires a closed break. A return through the broken edge by the buffer fails."}
        </p>
        <p>
          Timeout · {p.expires_after} eligible bars from{" "}
          {p.confirmation ? "confirmation" : "detection"}.
        </p>
        {p.approaching && (
          <p>Another zone lies within one ATR in the break direction.</p>
        )}
        {p.break_level != null && (
          <p>
            Frozen break {num(p.break_level)} · failure beyond{" "}
            {num(p.break_level - p.direction * p.pad)}
          </p>
        )}
      </div>
      <div>
        <small>Heuristic quality</small>
        <h2 className="text-xl">
          <em>{p.score.value} / 100</em> {p.score.grade}
        </h2>
        {Object.entries(p.score.parts).map(([k, v]) => (
          <div
            key={k}
            className="flex justify-between py-1 border-b border-zinc-800"
          >
            <span>{k}</span>
            <span>
              {v == null
                ? "Unavailable"
                : num(v) + " / " + num(p.score.possible[k])}
            </span>
          </div>
        ))}
        <p className="text-xs text-zinc-400 mt-2">
          Descriptive evidence only. No probability estimate.
        </p>
      </div>
      <div>
        <small>At detection · zones</small>
        <ContextView z={p.zones} />
      </div>
      {p.at_break && (
        <div>
          <small>At confirmation</small>
          <ContextView z={p.at_break} />
        </div>
      )}
      <div>
        <small>Current cross-frame evidence</small>
        <p>Aligned · {p.agrees.join(", ") || "—"}</p>
        <p>Conflicting · {p.conflicts.join(", ") || "—"}</p>
        {p.links.map((x, i) => (
          <p key={i}>{x}</p>
        ))}
      </div>
      <div>
        <small>Lifecycle · UTC</small>
        {p.events.map((x) => (
          <div className="flex justify-between text-xs py-1" key={x.state}>
            <span>{stamp(x.at)}</span>
            <span>
              {x.state} · {x.quality}
            </span>
          </div>
        ))}
      </div>
      <details open>
        <summary>Numerical evidence</summary>
        {Object.entries(e)
          .filter(([k]) => k !== "curve")
          .map(([k, v]) => (
            <div className="flex justify-between py-1" key={k}>
              <span>{k.replaceAll("_", " ")}</span>
              <em>{typeof v === "number" ? v.toFixed(4) : String(v ?? "—")}</em>
            </div>
          ))}
        {p.anchors.map((a) => (
          <p key={a.time}>
            {stamp(a.time)} · {a.kind} {num(a.price)} · known{" "}
            {stamp(a.confirmed)}
          </p>
        ))}
      </details>
      <details>
        <summary>Detection features</summary>
        <pre className="overflow-auto text-xs">
          {JSON.stringify(p.features, null, 2)}
        </pre>
      </details>
    </section>
  );
}
export function Patterns() {
  const [frame, F] = useState("M15"),
    [mode, M] = useState("strict"),
    [when, W] = useState(""),
    [cut, T] = useState<number>(),
    [play, P] = useState(false);
  const [min, Q] = useState(0),
    [horizon, H] = useState(10),
    [buffer, B] = useState(0.15),
    [tol, L] = useState(0.45);
  const [types, Y] = useState(families),
    [phase, S] = useState("All"),
    [chosen, C] = useState("");
  const [data, D] = useState<Report>(),
    [status, A] = useState("CONNECTING"),
    [error, E] = useState("");
  const [offset, page] = useState(0);
  useEffect(() => page(0), [types, phase, min, frame, mode, cut, tol, buffer]);
  const [refresh, R] = useState(0);
  useEffect(() => {
    if (cut != null) {
      A("HISTORICAL");
      return;
    }
    let timer = 0,
      key = "";
    const lost = () => {
      A("DISCONNECTED");
      key = "";
    };
    const source = new EventSource("/api/stream?frame=M1");
    source.onerror = lost;
    source.onmessage = (e) => {
      const s = JSON.parse(e.data);
      clearTimeout(timer);
      timer = window.setTimeout(lost, 5000);
      A(s.status);
      const next = s.latest?.time + "/" + s.status;
      if (next !== key) {
        key = next;
        R((x) => x + 1);
      }
    };
    return () => {
      source.close();
      clearTimeout(timer);
    };
  }, [cut]);
  useEffect(() => {
    const controller = new AbortController();
    const query = new URLSearchParams({
      frame,
      mode,
      horizon: String(horizon),
      offset: String(offset),
      families: types.join(","),
      minimum: String(min),
      phase,
      buffer: String(buffer),
      tolerance: String(tol),
    });
    if (cut != null) query.set("as_of", String(cut));
    E("");
    fetch("/api/patterns?" + query, { signal: controller.signal })
      .then(async (res) => {
        if (!res.ok)
          throw Error(
            res.status === 422
              ? "Check the UTC cutoff and settings."
              : "Pattern data unavailable.",
          );
        const x = await res.json();
        if (!controller.signal.aborted) D(x);
      })
      .catch((e) => {
        if (!controller.signal.aborted) {
          D(undefined);
          P(false);
          E(e.message);
        }
      });
    return () => controller.abort();
  }, [
    frame,
    mode,
    horizon,
    cut,
    tol,
    buffer,
    refresh,
    offset,
    types,
    min,
    phase,
  ]);
  const step = (t: number) => {
    if (t * 1000 > Date.now()) {
      P(false);
      return;
    }
    W(stamp(t).replace(" ", "T"));
    T(t);
    D(undefined);
  };
  useEffect(() => {
    if (play && cut != null && data?.as_of === cut) {
      const timer = setTimeout(() => step(cut + 60 * minutes[frame]), 1200);
      return () => clearTimeout(timer);
    }
  }, [data, play, cut, frame]);
  const d =
    data?.frame === frame &&
    data?.mode === mode &&
    (cut == null ? data.status !== "HISTORICAL" : data.as_of === cut)
      ? data
      : null;
  const list = (d?.patterns ?? []).filter(
    (p) =>
      types.includes(p.family) &&
      p.score.value >= min &&
      (phase === "All" ||
        (phase === "Confirmed"
          ? p.confirmation
          : phase === "Developing"
            ? p.active && !p.confirmation
            : p.active)),
  );
  const p = list.find((x) => x.id === chosen) ?? list[0];
  const valid =
    !!d &&
    !d.late &&
    (cut != null || (status === "LIVE" && d.status === "LIVE"));
  const cards = (items: Item[]) => (
    <div className="grid md:grid-cols-2 gap-2 max-h-64 overflow-auto mt-2">
      {items.length ? (
        items.map((x) => (
          <button
            key={x.id}
            aria-pressed={p?.id === x.id}
            onClick={() => C(x.id)}
            className="text-left justify-between"
          >
            <span>
              {x.name}
              <br />
              <span className="font-normal text-zinc-400">
                {stamp(x.detected)} · {x.state}
              </span>
            </span>
            <em>{x.score.value}</em>
          </button>
        ))
      ) : (
        <p className="text-sm text-zinc-400">No eligible pattern detected.</p>
      )}
    </div>
  );
  return (
    <div className="zones tech space-y-4">
      <section className="p-4 space-y-4">
        <div className="flex flex-wrap gap-2 items-end">
          <label>
            Frame
            <br />
            <select
              aria-label="Pattern frame"
              value={frame}
              onChange={(e) => F(e.target.value)}
            >
              {Object.keys(minutes).map((f) => (
                <option key={f}>{f}</option>
              ))}
            </select>
          </label>
          <label>
            Continuity
            <br />
            <select
              aria-label="Pattern mode"
              value={mode}
              onChange={(e) => M(e.target.value)}
            >
              <option value="strict">Strict</option>
              <option value="research">Research</option>
            </select>
          </label>
          <label className="min-w-0">
            Historical cutoff · UTC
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
              D(undefined);
            }}
          >
            Apply cutoff
          </button>
          <button disabled={cut == null} onClick={() => P(!play)}>
            {play ? "Pause" : "Play"}
          </button>
          <button
            disabled={cut == null || play}
            onClick={() => step(cut! + 60 * minutes[frame])}
          >
            Next bar
          </button>
          <button
            onClick={() => {
              P(false);
              T(undefined);
              W("");
              A("CONNECTING");
            }}
          >
            Current
          </button>
        </div>
        <div className="flex items-center gap-3 flex-wrap text-sm">
          {families.map((k) => (
            <label key={k}>
              <input
                type="checkbox"
                checked={types.includes(k)}
                onChange={() =>
                  Y(
                    types.includes(k)
                      ? types.filter((t) => t !== k)
                      : [...types, k],
                  )
                }
              />{" "}
              {k}
            </label>
          ))}
          <select
            aria-label="Lifecycle filter"
            value={phase}
            onChange={(e) => S(e.target.value)}
          >
            {["All", "Active", "Confirmed", "Developing"].map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
          <label>
            Minimum quality{" "}
            <input
              type="range"
              value={min}
              onChange={(e) => Q(+e.target.value)}
            />{" "}
            {min}
          </label>
        </div>
        <details>
          <summary>Detection settings</summary>
          <label>
            Fit tolerance · ATR{" "}
            <select value={tol} onChange={(e) => L(+e.target.value)}>
              {[0.3, 0.45, 0.6].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <label>
            {" "}
            Break buffer · ATR{" "}
            <select value={buffer} onChange={(e) => B(+e.target.value)}>
              {[0.1, 0.15, 0.25].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <pre className="text-xs overflow-auto">
            {JSON.stringify(d?.settings, null, 2)}
          </pre>
        </details>
        <details>
          <summary>Recent rejected checks</summary>
          <pre className="text-xs overflow-auto">
            {JSON.stringify(d?.rejected, null, 2)}
          </pre>
        </details>
      </section>
      {error ? (
        <p role="alert">{error}</p>
      ) : !d ? (
        <p>Loading eligible history…</p>
      ) : (
        <>
          <section className="p-4">
            <small>
              {d.version} · {mode.toUpperCase()} ·{" "}
              {cut != null ? "HISTORICAL" : status} · {stamp(d.as_of)} UTC
            </small>
            <p className="mt-1">
              {!d.patterns.some((x) => x.active) &&
                "No eligible pattern detected. "}
              {p && !p.active && "Historical selection · "}
              {!p
                ? d.patterns.some((x) => x.active)
                  ? "No eligible pattern detected."
                  : ""
                : valid
                  ? p.explanation
                  : "Interpretation withheld while feed or timeframe is overdue."}
            </p>
            <p className="text-zinc-400 text-sm mt-2">
              {d.bars.length} eligible closed bars · {d.gaps.length} boundary
              checks ·{" "}
              {mode === "research"
                ? "Research only. Recurring midnight gaps may be crossed."
                : "Strict resets apply."}{" "}
              {d.late ? "Frame overdue." : ""}
            </p>
          </section>
          <div className="grid xl:grid-cols-[minmax(0,1fr)_360px] gap-4 items-start">
            <div className="space-y-4 min-w-0">
              <section className="overflow-hidden">
                <div className="p-4">
                  <h2>
                    <ScanLine size={18} />
                    XAUUSD · {frame} <em>{p?.name}</em>
                  </h2>
                </div>
                {d.bars.length > 0 && (
                  <Plot bars={d.bars} frame={frame} p={p} />
                )}
                <p className="px-4 py-3 text-xs text-zinc-400">
                  Gold dots · pivots and detection. Dashed · projected
                  boundaries. ▲ / ▼ confirmed break. × failure. ✓ retest.
                </p>
              </section>
              <section className="p-4">
                <h2>
                  <Activity size={18} />
                  Multi-timeframe scanner
                </h2>
                <div className="grid sm:grid-cols-5 gap-2 mt-3">
                  {d.scanner.map((f) => (
                    <button
                      key={f.frame}
                      onClick={() => F(f.frame)}
                      aria-pressed={frame === f.frame}
                      className="flex-col items-start text-left"
                    >
                      <em>
                        {f.frame} · {f.count}
                      </em>
                      <span>
                        {f.forming} forming · {f.confirmed} confirmed
                      </span>
                      <span>
                        {f.late
                          ? "Overdue"
                          : (f.active[0]?.name ?? "No active pattern")}
                      </span>
                    </button>
                  ))}
                </div>
              </section>
              <section className="p-4 space-y-4">
                <div>
                  <small>Developing</small>
                  {cards(list.filter((x) => x.active && !x.confirmation))}
                </div>
                <div>
                  <small>Active confirmed</small>
                  {cards(list.filter((x) => x.active && x.confirmation))}
                </div>
                <div>
                  <small>Recent candlesticks</small>
                  {cards(
                    list
                      .filter((x) => x.family === "Candlestick")
                      .sort((a, b) => b.detected - a.detected)
                      .slice(0, 6),
                  )}
                </div>
                <details open>
                  <summary>
                    Historical detections ·{" "}
                    {list.filter((x) => !x.active).length}
                  </summary>
                  {cards(list.filter((x) => !x.active))}
                  <p className="text-xs">
                    Confirmation counts a break in either direction, including
                    later failures.
                  </p>
                </details>
                <div className="flex gap-2 items-center text-xs">
                  <button disabled={!offset} onClick={() => page(offset - 32)}>
                    Previous
                  </button>
                  {d.patterns.length ? offset + 1 : 0}–
                  {offset + d.patterns.length} of {d.total ?? d.patterns.length}
                  <button
                    disabled={offset + 32 >= (d.total ?? 0)}
                    onClick={() => page(offset + 32)}
                  >
                    Next page
                  </button>
                </div>
              </section>
            </div>
            {p && <Inspector p={p} valid={valid} />}
          </div>
          <section className="p-4">
            <h2>Descriptive evaluation · {mode}</h2>
            <p className="text-sm text-zinc-400 my-3">
              All detections in this prefix. Horizon{" "}
              <select
                aria-label="Outcome horizon"
                value={horizon}
                onChange={(e) => H(+e.target.value)}
              >
                {[5, 10, 20].map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </select>{" "}
              bars after confirmation. Excursions in ATR. Unconditional absolute
              move {num(d.evaluation.baseline_absolute_atr)} ATR across{" "}
              {d.evaluation.baseline_n} windows.
            </p>
            <div className="overflow-auto">
              <table className="text-xs text-left whitespace-nowrap">
                <thead>
                  <tr>
                    {[
                      "Pattern",
                      "Candidates",
                      "First break",
                      "With / against bias",
                      "Later failure",
                      "↑ / ↓",
                      "Invalid",
                      "Expired before / after break",
                      "Resolved",
                      "Unresolved",
                      "Skipped",
                      "Failed · 95% Wilson",
                      "Formation bars",
                      "Confirm min",
                      "MFE",
                      "MAE",
                      "Reaction",
                    ].map((k) => (
                      <th key={k}>{k}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(d.evaluation.types).map(([k, v]) => (
                    <tr key={k}>
                      <td>{k}</td>
                      <td>{v.candidates}</td>
                      <td>{v.confirmed}</td>
                      <td>
                        {v.bias_agreed} / {v.counter_bias}
                      </td>
                      <td>{v.failed_lifecycle}</td>
                      <td>
                        {v.up} / {v.down}
                      </td>
                      <td>{v.invalidated}</td>
                      <td>
                        {v.pre_break_expired} / {v.retest_expired}
                      </td>
                      <td>{v.resolved}</td>
                      <td>{v.unresolved}</td>
                      <td>{v.skipped}</td>
                      <td>
                        {v.failed.interval
                          ? num(v.failed.rate) +
                            " [" +
                            v.failed.interval.map(num).join(", ") +
                            "]"
                          : "—"}
                      </td>
                      <td>{num(v.formation_bars)}</td>
                      <td>{num(v.confirmation_minutes)}</td>
                      <td>{num(v.mfe)}</td>
                      <td>{num(v.mae)}</td>
                      <td>{num(v.reaction)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
