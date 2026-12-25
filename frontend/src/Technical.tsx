import { useEffect, useRef, useState } from "react";
import {
  createChart,
  ColorType,
  CandlestickSeries,
  LineSeries,
  HistogramSeries,
  type UTCTimestamp,
} from "lightweight-charts";
import { Activity, SlidersHorizontal } from "lucide-react";

type Point = Record<string, number | null> & {
  time: UTCTimestamp;
  end: number;
  open: number;
  high: number;
  low: number;
  close: number;
};
type StudyStatus = {
  required: number | null;
  initialized: boolean;
  available: number;
  additional: number | null;
  reason: string | null;
};
type Summary = {
  availability: Record<string, StudyStatus>;
  last_gap: {
    kind: string;
    start: number;
    end: number;
    missing: number;
    bridged: boolean;
  } | null;
  bridged: number;
  frame: string;
  values: Point | null;
  samples: number;
  reset: boolean;
  late: boolean;
  trend: string | null;
  strength: string | null;
  momentum: string | null;
  regime: string | null;
  votes?: Record<string, number | null>;
};
type Pivot = { time: number; confirmed: number; price: number };
type Report = Summary & {
  broker: string;
  status: string;
  series: Point[];
  matrix: Summary[];
  interpretation: string[] | null;
  settings: Record<string, number>;
  events: {
    id: string;
    name: string;
    time: number;
    evidence: Record<string, unknown>;
  }[];
  fibonacci: {
    start: Pivot;
    end: Pivot;
    direction: string;
    levels: Record<string, number>;
  } | null;
};
const time = (t?: number) =>
  t ? new Date(t * 1000).toISOString().slice(0, 16).replace("T", " ") : "—";
const format = (n?: number | null) =>
  n == null
    ? "—"
    : typeof n === "boolean"
      ? n
        ? "Yes"
        : "No"
      : n.toLocaleString("en-US", {
          minimumFractionDigits: 2,
          maximumFractionDigits: 3,
        });
const tint = (s?: string | null) =>
  /bullish|positive|upward/i.test(s ?? "")
    ? "text-emerald-400"
    : /bearish|negative|downward/i.test(s ?? "")
      ? "text-rose-400"
      : "text-zinc-300";
const lines: Record<string, string> = {
  ema9: "#80bfff",
  ema20: "#efc275",
  ema50: "#b69af4",
  ema100: "#f5948a",
  ema200: "#fcfaf1",
  sma20: "#43cdaf",
  sma50: "#ec9b6e",
  sma200: "#e887b8",
  upper: "#788ca8",
  lower: "#788ca8",
  supertrend: "#c2da77",
};
function Studies({ data, enabled }: { data: Report; enabled: string[] }) {
  const ref = useRef<HTMLDivElement>(null);
  const [hover, setHover] = useState<Point>();
  useEffect(() => {
    setHover(undefined);
    const chart = createChart(ref.current!, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: "#101215" },
        textColor: "#a7adb5",
        panes: { separatorColor: "#343941" },
      },
      grid: {
        vertLines: { color: "#1b1e22" },
        horzLines: { color: "#202429" },
      },
      timeScale: { timeVisible: true, secondsVisible: false },
      rightPriceScale: { borderVisible: false },
    });
    const series = chart.addSeries(CandlestickSeries, {
      upColor: "#43b797",
      downColor: "#e36b73",
      wickUpColor: "#43b797",
      wickDownColor: "#e36b73",
      borderVisible: false,
    });
    const rows = data.series;
    series.setData(
      rows.map(({ time, open, high, low, close }) => ({
        time,
        open,
        high,
        low,
        close,
      })),
    );
    function line(k: string, color: string, pane = 0) {
      if (!rows.some((p) => p[k] != null)) return;
      const s = chart.addSeries(
        LineSeries,
        {
          color,
          lineWidth: 1,
          title: pane ? k.toUpperCase() : "",
          priceLineVisible: false,
          lastValueVisible: !!pane,
        },
        pane,
      );
      s.setData(
        rows.map((p) =>
          p[k] == null ? { time: p.time } : { time: p.time, value: p[k]! },
        ),
      );
      return s;
    }
    for (const [k, color] of Object.entries(lines))
      if (enabled.includes(["upper", "lower"].includes(k) ? "bands" : k))
        line(k, color);
    const fib = data.fibonacci;
    if (enabled.includes("fib") && fib) {
      for (const [label, price] of Object.entries(fib.levels)) {
        const start = rows.findIndex((p) => p.end >= fib.end.confirmed);
        if (start < 0) continue;
        const s = chart.addSeries(LineSeries, {
          color: "#bc985c",
          lineStyle: 2,
          lineWidth: 1,
          priceLineVisible: false,
          lastValueVisible: false,
          crosshairMarkerVisible: false,
        });
        s.setData(
          rows.slice(start).map((p) => ({ time: p.time, value: price })),
        );
      }
    }
    let pane = 0;
    if (enabled.includes("rsi") && data.values?.rsi != null) {
      const s = line("rsi", "#c4aeff", ++pane);
      for (const price of [data.settings.low_rsi, data.settings.high_rsi])
        s?.createPriceLine({
          price,
          color: "#696278",
          lineWidth: 1,
          lineStyle: 2,
          axisLabelVisible: true,
        });
    }
    if (enabled.includes("macd") && data.values?.macd != null) {
      const hist = chart.addSeries(
        HistogramSeries,
        { priceLineVisible: false, lastValueVisible: false },
        ++pane,
      );
      hist.setData(
        rows.flatMap((p) =>
          p.histogram == null
            ? []
            : [
                {
                  time: p.time,
                  value: p.histogram,
                  color: p.histogram >= 0 ? "#357b69" : "#8b444f",
                },
              ],
        ),
      );
      line("macd", "#82bdff", pane);
      line("signal", "#eac67a", pane);
    }
    chart
      .panes()
      .slice(1)
      .forEach((p) => p.setHeight(128));
    chart.timeScale().setVisibleLogicalRange({
      from: Math.max(-1, rows.length - 100),
      to: rows.length + 2,
    });
    chart.subscribeCrosshairMove((p) =>
      setHover(rows.find((r) => r.time === p.time)),
    );
    return () => chart.remove();
  }, [data.series, enabled]);
  const point = hover ?? data.values;
  return (
    <>
      <div className="flex gap-x-4 gap-y-1 flex-wrap text-xs mt-4 mb-2 text-zinc-300">
        <span>{time(point?.end)} UTC close</span>
        {["open", "high", "low", "close", "rsi", "macd"].map((k) => (
          <span key={k}>
            {k.toUpperCase()} {format(point?.[k])}
          </span>
        ))}
      </div>
      <div ref={ref} className="h-[570px]" />
    </>
  );
}

export function Technical() {
  const [frame, select] = useState("M15");
  const [asOf, cut] = useState("");
  const [snapshot, set] = useState<Report & { selection: string }>();
  const [mode, chooseMode] = useState("strict");
  const [signal, chooseSignal] = useState("");
  const selection = [frame, asOf, mode, signal].join("/");
  const data = snapshot?.selection === selection ? snapshot : undefined;
  const [age, latency] = useState<number | null>(null);
  const [error, fail] = useState("");
  const [health, status] = useState("Connecting");
  const [enabled, toggle] = useState(["ema20", "ema50", "rsi", "macd"]);
  useEffect(() => {
    set(undefined);
    fail("");
    status(asOf ? "HISTORICAL" : "Connecting");
    let controller: AbortController | undefined;
    let timer: number;
    let disposed = false;
    async function load() {
      controller?.abort();
      const c = (controller = new AbortController());
      try {
        const res = await fetch(
          "/api/technical?mode=" +
            mode +
            (signal ? "&signal=" + signal : "") +
            "&frame=" +
            frame +
            (asOf ? "&as_of=" + Date.parse(asOf + "Z") / 1000 : ""),
          { signal: c.signal },
        );
        if (!res.ok)
          throw Error(
            res.status === 422
              ? "Select a past UTC minute."
              : "Analysis unavailable. Check the database.",
          );
        const result: Report = await res.json();
        if (!disposed && !c.signal.aborted) {
          set((previous) => ({
            ...result,
            selection,
            series:
              previous?.selection === selection &&
              previous?.values?.end === result.values?.end &&
              previous?.samples === result.samples
                ? previous!.series
                : result.series,
          }));
          fail("");
        }
      } catch (e) {
        if (!disposed && !c.signal.aborted) {
          fail(String(e));
          set(undefined);
        }
      }
    }
    if (asOf) {
      void load();
      return () => {
        disposed = true;
        controller?.abort();
      };
    }
    let key = "";
    const stream = new EventSource("/api/stream?frame=M1");
    function lost() {
      status("DISCONNECTED");
      latency(null);
      key = "";
    }
    stream.onerror = lost;
    stream.onmessage = (e) => {
      const s = JSON.parse(e.data);
      clearTimeout(timer);
      timer = window.setTimeout(lost, 5000);
      status(s.status);
      latency(s.age);
      const version = [s.latest?.time, s.status].join("/");
      if (version !== key) {
        key = version;
        void load();
      }
    };
    return () => {
      disposed = true;
      stream.close();
      clearTimeout(timer);
      controller?.abort();
    };
  }, [frame, asOf, selection]);
  const b = data?.values;
  const fib = data?.fibonacci;
  return (
    <div className="tech space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 flex-wrap">
          {["M1", "M5", "M15", "H1", "H4", "D1"].map((f) => (
            <button
              disabled={f === "D1"}
              key={f}
              className={frame === f ? "gold" : ""}
              onClick={() => select(f)}
            >
              {f}
            </button>
          ))}
        </div>
        <label className="flex gap-2 flex-wrap items-center text-sm">
          As of UTC{" "}
          <input
            type="datetime-local"
            value={asOf}
            onChange={(e) => cut(e.target.value)}
          />
          {asOf && <button onClick={() => cut("")}>Current</button>}
        </label>
      </div>
      <section className="p-4 flex gap-4 items-center flex-wrap">
        <label>
          Continuity{" "}
          <select
            className="bg-zinc-800 p-2 rounded"
            value={mode}
            onChange={(e) => chooseMode(e.target.value)}
          >
            <option value="strict">Strict · verified</option>
            <option value="research">Research · observed bars</option>
          </select>
        </label>
        <label>
          MACD signal{" "}
          <select
            className="bg-zinc-800 p-2 rounded"
            value={signal}
            onChange={(e) => chooseSignal(e.target.value)}
          >
            <option value="">
              Server default{" "}
              {signal ? "" : "· " + (data?.settings.macd_signal ?? "")}
            </option>
            <option value="ema">EMA 9 · conventional</option>
            <option value="sma">SMA 9 · MT5</option>
          </select>
        </label>
        {mode === "research" && (
          <strong className="text-amber-300 text-sm">
            RESEARCH ONLY · {data?.bridged ?? "—"} unverified midnight intervals
            crossed on {frame}. Missing bars are omitted.
          </strong>
        )}
      </section>
      {error && <p role="alert">{error}</p>}
      <section className="p-5">
        <div className="flex gap-3 flex-wrap justify-between">
          <small>
            XAUUSD · {data?.broker} · {frame} / Closed bars
          </small>
          <span
            className={
              health === "LIVE" ? "text-emerald-400" : "text-amber-300"
            }
          >
            {mode === "research" ? "Feed · " : ""}
            {health}
            {!asOf && age != null ? " · " + age + " s tick age" : ""}
          </span>
        </div>
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 mt-3">
          {[
            ["Gold · USD", format(b?.close)],
            ["Direction", data?.trend],
            ["Strength", data?.strength],
            ["Momentum", data?.momentum],
            ["Regime", data?.regime],
          ].map(([k, v]) => (
            <div key={k}>
              <p>{k}</p>
              <strong className={"text-xl " + tint(v)}>{v ?? "—"}</strong>
            </div>
          ))}
        </div>
        <p className="mt-4">
          Last close {time(b?.end)} UTC · {data?.samples ?? "—"}{" "}
          {mode === "research" ? "observed" : "consecutive"}
          bars · D1 withheld ·{" "}
          {data?.reset
            ? "Warm-up restarted after a schedule gap"
            : "Closed history only"}
        </p>
        {data?.late && (
          <p className="text-amber-300">
            Missing recent completed bars. Check the last close before using
            this snapshot.
          </p>
        )}
      </section>
      <section className="p-4">
        <h2>
          <Activity size={17} /> Timeframe alignment
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left whitespace-nowrap text-sm">
            <thead>
              <tr>
                {[
                  "Frame",
                  "Direction",
                  "Strength",
                  "RSI",
                  "MACD",
                  "ADX",
                  "ATR",
                  "Regime",
                  "Momentum",
                  "Close · UTC",
                  "History",
                ].map((k) => (
                  <th key={k}>{k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data?.matrix.map((r) => (
                <tr
                  key={r.frame}
                  className={r.frame === frame ? "bg-amber-200/5" : ""}
                >
                  <td>
                    <button onClick={() => select(r.frame)}>{r.frame}</button>
                  </td>
                  <td className={tint(r.trend)}>{r.trend ?? "—"}</td>
                  <td>{r.strength ?? "—"}</td>
                  {["rsi", "macd", "adx", "atr"].map((k) => (
                    <td key={k}>{format(r.values?.[k])}</td>
                  ))}
                  <td>{r.regime ?? "—"}</td>
                  <td className={tint(r.momentum)}>{r.momentum ?? "—"}</td>
                  <td>{time(r.values?.end)}</td>
                  <td>
                    {r.samples} ·{" "}
                    {r.late
                      ? "Gap"
                      : !r.trend
                        ? "Insufficient"
                        : r.samples < 201
                          ? "Partial"
                          : "Ready"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          Direction and ADX strength are independent. A dash means unavailable.
          Select a row’s frame to inspect its studies.
        </p>
      </section>
      <section className="p-4">
        <div className="flex gap-2 items-center flex-wrap">
          <SlidersHorizontal size={15} className="text-amber-200" />
          {[
            ...Object.keys(lines).filter(
              (k) => !["upper", "lower"].includes(k),
            ),
            "bands",
            "fib",
            "rsi",
            "macd",
          ].map((k) => (
            <button
              key={k}
              aria-pressed={enabled.includes(k)}
              style={{
                color: enabled.includes(k)
                  ? (lines[k] ?? "#eac67a")
                  : "#9499a0",
              }}
              onClick={() =>
                toggle(
                  enabled.includes(k)
                    ? enabled.filter((v) => v !== k)
                    : [...enabled, k],
                )
              }
            >
              {k.toUpperCase()}
            </button>
          ))}
        </div>
        {data && b ? (
          <Studies data={data} enabled={enabled} />
        ) : (
          <p>{data ? "Insufficient history" : "Waiting for closed candles…"}</p>
        )}
      </section>
      <div className="grid lg:grid-cols-2 gap-4">
        <section className="p-5 space-y-3">
          <h2>Market interpretation</h2>
          {data?.interpretation &&
          (health === "HISTORICAL" || health === "LIVE") ? (
            data.interpretation.map((s) => (
              <div className="text-sm text-zinc-300" key={s}>
                {s}
              </div>
            ))
          ) : (
            <p>
              Current interpretation withheld. Use a historical cutoff to review
              completed observations.
            </p>
          )}
          <details>
            <summary>Directional evidence</summary>
            <p>
              {Object.entries(data?.votes ?? {})
                .map(
                  ([k, v]) =>
                    k +
                    " " +
                    (v == null ? "—" : v > 0 ? "↑" : v < 0 ? "↓" : "flat"),
                )
                .join(" · ")}
            </p>
          </details>
          <h2>Fibonacci retracement</h2>
          {fib ? (
            <>
              <p>
                {fib.direction} · {time(fib.start.time)} → {time(fib.end.time)}{" "}
                UTC · confirmed {time(fib.end.confirmed)}
              </p>
              <div className="flex flex-wrap gap-4">
                {Object.entries(fib.levels)
                  .sort(([a], [b]) => +a - +b)
                  .map(([k, v]) => (
                    <div key={k}>
                      <p>{k}</p>
                      {format(v)}
                    </div>
                  ))}
              </div>
            </>
          ) : (
            <p>Awaiting distinct confirmed swings.</p>
          )}
        </section>
        <section className="p-5">
          <h2>Technical events</h2>
          <p>Confirmation time · UTC · Descriptive only</p>
          <div className="max-h-96 overflow-y-auto">
            {data?.events
              .slice()
              .reverse()
              .map((e) => (
                <details
                  key={e.id}
                  className="py-3 border-b border-zinc-800 text-sm"
                >
                  <summary>
                    <span className="text-zinc-400 mr-4">{time(e.time)}</span>
                    {e.name}
                  </summary>
                  <pre className="overflow-auto text-xs text-zinc-400">
                    {JSON.stringify(e.evidence, null, 2)}
                  </pre>
                </details>
              ))}
            {!data?.events.length && <p>No confirmed events in this run.</p>}
          </div>
        </section>
      </div>
      <section className="p-5">
        <h2>Study values · {frame}</h2>
        {data && (
          <details className="my-4">
            <summary>
              Indicator availability · {mode} · {frame}
            </summary>
            <p>
              {data.last_gap
                ? data.last_gap.kind +
                  " · " +
                  time(data.last_gap.start) +
                  " to " +
                  time(data.last_gap.end) +
                  " UTC · " +
                  data.last_gap.missing +
                  " missing M1 · " +
                  (data.last_gap.bridged ? "crossed in research" : "reset")
                : "No unresolved gap within loaded history"}
            </p>
            <div className="overflow-x-auto">
              <table className="text-sm w-full text-left">
                <thead>
                  <tr>
                    {[
                      "Study",
                      "Required",
                      "Available",
                      "Status",
                      "More bars",
                    ].map((k) => (
                      <th key={k}>{k}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(data.availability).map(([k, v]) => (
                    <tr key={k}>
                      <td>{k.toUpperCase()}</td>
                      <td>{v.required ?? "—"}</td>
                      <td>{v.available}</td>
                      <td>{v.initialized ? "Ready" : v.reason}</td>
                      <td>{v.additional ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p>
              Additional bars assume valid consecutive inputs. Select another
              timeframe in the matrix to inspect its warm-up.
            </p>
          </details>
        )}
        <p>
          Tick volume measures broker activity only. VWAP is unavailable without
          verified session and volume assumptions.
        </p>
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4 mt-4">
          {Object.entries(b ?? {})
            .filter(([k]) => !["time", "end"].includes(k))
            .map(([k, v]) => (
              <div key={k}>
                <p>{k.toUpperCase().replaceAll("_", " ")}</p>
                {format(v)}
              </div>
            ))}
        </div>
        <details className="mt-5">
          <summary>Rule settings</summary>
          <p>
            {Object.entries(data?.settings ?? {})
              .map(([k, v]) => k.replaceAll("_", " ") + " " + v)
              .join(" · ")}
          </p>
        </details>
      </section>
    </div>
  );
}
