import { useEffect, useMemo, useState } from "react";
import { Chart, type Bar } from "./Chart";
import "./backtests.css";
const api = "/api/backtests";
const stamp = (t?: number) =>
  t ? new Date(t * 1000).toISOString().slice(0, 16) : "—";
const num = (v?: number | null) => (v == null ? "—" : v.toFixed(2));
const names: Record<string, string> = {
  all: "All strategies",
  pull: "Trend pullback",
  ema: "EMA continuation",
  momentum: "Momentum",
  retest: "Breakout retest",
  triangle: "Triangle",
  range: "Range breakout",
  reject: "S/R rejection",
  double: "Double top / bottom",
  shift: "CHoCH + BOS",
  bands: "Bollinger reversion",
  sweep: "Sweep reversal",
  gap: "FVG retracement",
  block: "Order block",
  london: "London",
  ny: "New York",
};
const initial = {
  frame: "M15",
  mode: "strict",
  start: 1795392000,
  end: 1797973200,
  method: "A",
  cost: "reference",
  strategy: "all",
  side: 0,
  hold: 8,
  delay: 0,
  capacity: 1,
  pooled: false,
  spread_floor: 0.15,
  fee: 0.08,
  slip: 0.02,
  account_units: null as number | null,
};
type Config = typeof initial;
type Stats = {
  signals: number;
  entered: number;
  closed: number;
  wins: number;
  losses: number;
  flat: number;
  total: number;
  grossR: number;
  drawdown: number;
  expectancy: number | null;
  profitFactor: number | null;
  winRate: number | null;
  exposure: number;
  optimisticR: number;
  independentProxy: number;
  breakEvenCost: number | null;
  counts: Record<string, number>;
  reasons: Record<string, number>;
};
type Trade = {
  strategy: string;
  side: number;
  state: string;
  confirmation: number;
  entryTime?: number;
  exitTime?: number;
  reason: string;
  score: number;
  entry?: number;
  exitPrice?: number;
  stop?: number;
  target?: number;
  grossR?: number;
  R?: number;
  upperR?: number;
  charges?: number;
};
type Run = {
  id: string;
  request: Config;
  created: string;
  seconds: number;
  summary: Stats & { curve: number[][]; months: Record<string, number> };
  ledger: Trade[];
  quality: {
    bars: number;
    coreEligible: number;
    sequences: number;
    gaps: unknown[];
    evaluations: number;
    warm: Record<string, number>;
    checks: Record<string, Record<string, number>>;
  };
  strategies: Record<string, Stats>;
  scenarios: Record<string, Record<string, Stats>>;
  score: Record<string, Stats>;
  regime: Record<string, Stats>;
  direction: Record<string, Stats>;
  volatility: Record<string, Stats>;
  walk: {
    at: number;
    expanding: number;
    rolling: number;
    purged: number;
    test: Stats;
  }[];
  statistics: { status: string; intervals?: Record<string, number[]> };
  baseline: Stats;
};
type Evidence = {
  signal: {
    row: { passed: string[]; explanation: string };
    levels: { lower: number; upper: number; role: string }[];
  };
  bars: Bar[];
};
async function read<T>(url: string, options?: RequestInit): Promise<T> {
  const r = await fetch(api + url, options);
  const x = await r.json();
  if (!r.ok) throw Error(JSON.stringify(x.detail));
  return x;
}
function Curve({ points }: { points: number[][] }) {
  const [hover, H] = useState<number>();
  const n = points.length;
  if (!n) return <p>No resolved simulations in this selection.</p>;
  const k = Math.min(hover ?? n - 1, n - 1);
  return (
    <>
      <div className="bthead">
        <h3>Realized equity</h3>
        <b>
          Exit {k + 1} · {num(points[k][0])} R
        </b>
      </div>
      {[0, 1].map((i) => {
        const raw = [0, ...points.map((v) => (i ? -v[i] : v[i]))],
          hi = Math.max(0, ...raw),
          lo = Math.min(0, ...raw),
          y = (x: number) => 8 + (100 * (hi - x)) / (hi - lo || 1);
        const line = raw.map((v, j) => (j * 760) / n + "," + y(v)).join(" ");
        const color = i ? "#ed8479" : "#edc376";
        return (
          <div key={i}>
            {i === 1 && (
              <div className="bthead">
                <h3>Drawdown</h3>
                <span>{num(points[k][1])} R</span>
              </div>
            )}
            <svg
              role="img"
              aria-label={i ? "Drawdown" : "Equity"}
              onPointerMove={(e) =>
                H(
                  Math.max(
                    0,
                    Math.round(
                      ((e.clientX -
                        e.currentTarget.getBoundingClientRect().left) *
                        n) /
                        e.currentTarget.clientWidth,
                    ) - 1,
                  ),
                )
              }
              onPointerLeave={() => H(undefined)}
              viewBox="0 0 760 118"
              preserveAspectRatio="none"
              style={{ width: "100%", height: i ? 84 : 180 }}
            >
              {[8, 33, 58, 83, 108].map((a) => (
                <path key={a} d={`M0 ${a}H760`} stroke="#272a31" />
              ))}
              <polygon
                fill={color}
                opacity=".1"
                points={`0,${y(0)} ${line} 760,${y(0)}`}
              />
              <polyline
                fill="none"
                stroke={color}
                strokeWidth="1.6"
                points={line}
              />
              <path
                stroke="#dcd4b6"
                strokeDasharray="3 3"
                d={`M${((k + 1) * 760) / n} 0v118`}
              />
            </svg>
            <div className="bthead">
              <span>{num(lo)} R min</span>
              <span>{num(hi)} R max</span>
            </div>
          </div>
        );
      })}
    </>
  );
}
function Table({ data }: { data: Record<string, Stats> }) {
  return (
    <div className="btwrap">
      <table>
        <thead>
          <tr>
            {[
              "Group",
              "Signals",
              "Entered",
              "Closed",
              "Net R",
              "Mean R",
              "PF",
              "Max DD",
            ].map((x) => (
              <th key={x}>{x}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Object.entries(data).map(([k, x]) => (
            <tr key={k}>
              <td>{names[k] || k}</td>
              <td>{x.signals}</td>
              <td>{x.entered}</td>
              <td>{x.closed}</td>
              <td className={x.total < 0 ? "neg" : "pos"}>
                {x.closed ? num(x.total) : "—"}
              </td>
              <td>{num(x.expectancy)}</td>
              <td>{num(x.profitFactor)}</td>
              <td>{x.closed ? num(x.drawdown) : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Inspect({ id, index, t }: { id: string; index: number; t: Trade }) {
  const [e, set] = useState<Evidence>();
  useEffect(() => {
    read<Evidence>(`/${id}/trade/${index}`).then(set);
  }, [id, index]);
  const lines = useMemo(
    () => [
      ...(e?.signal.levels || []).map((z) => ({
        price: (z.lower + z.upper) / 2,
        title: z.role,
        color: "#98876c",
      })),
      ...(
        [
          ["Entry", t.entry, "#edc376"],
          ["Stop", t.stop, "#ed8479"],
          ["Target", t.target, "#66c4ac"],
          ["Exit", t.exitPrice, "#b5c7e1"],
        ] as const
      ).flatMap(([title, price, color]) =>
        price == null ? [] : [{ title, price, color }],
      ),
    ],
    [e, t],
  );
  return (
    <article>
      <h3>
        {names[t.strategy]} · {t.side === 1 ? "Bullish" : "Bearish"} · {t.score}
        /100
      </h3>
      <p>
        {e?.signal.row.explanation} {e?.signal.row.passed.join(" · ")}
      </p>
      <p>
        UTC confirmation {stamp(t.confirmation)} · Entry {stamp(t.entryTime)} at{" "}
        {num(t.entry)} · Stop {num(t.stop)} · Target {num(t.target)} · Exit{" "}
        {stamp(t.exitTime)} at {num(t.exitPrice)} · {t.reason}
      </p>
      <p>
        Gross {num(t.grossR)} R · Charges {num(t.charges)} price units · Net{" "}
        {num(t.R)} R · Upper bound {num(t.upperR)} R
      </p>
      {e && <Chart lines={lines} bars={e.bars} />}
    </article>
  );
}
function Results({ r }: { r: Run }) {
  const [index, setIndex] = useState<number>(),
    [group, G] = useState<
      "strategies" | "regime" | "volatility" | "direction" | "score"
    >("strategies");
  const m = r.summary,
    q = r.request,
    quality = r.quality;
  return (
    <>
      <div className="bthead">
        <h2>
          {q.frame} · {q.mode} · {names[q.strategy]} / Exit {q.method} /{" "}
          {q.cost}
        </h2>
        <div>
          <a href={api + "/" + r.id + "/csv"}>CSV ↓</a> &nbsp;{" "}
          <a download="research.json" href={api + "/" + r.id + "/report"}>
            JSON ↓
          </a>
        </div>
      </div>
      <p>
        {stamp(q.start)} – {stamp(q.end)} UTC ·{" "}
        {q.pooled ? "Capped pool" : "Independent sleeves"} · {q.hold} bars ·{" "}
        {num(r.seconds)}s · {r.id.slice(0, 8)}
      </p>
      {q.account_units != null && (
        <p>
          Hypothetical fixed-risk account · {q.account_units} →{" "}
          {num(q.account_units + m.total)} risk units
        </p>
      )}
      <div className="btmetrics">
        {[
          ["Closed / entered", m.closed + " / " + m.entered],
          ["Gross · R", m.closed ? num(m.grossR) : "—"],
          ["Modeled net · R", m.closed ? num(m.total) : "—"],
          ["Expectancy · R", num(m.expectancy)],
          ["Profit factor", num(m.profitFactor)],
          ["Max drawdown · R", m.closed ? num(m.drawdown) : "—"],
        ].map(([k, v]) => (
          <article key={k}>
            <small>{k}</small>
            <strong>{v}</strong>
          </article>
        ))}
      </div>
      <div className="btgrid">
        <article>
          <Curve points={m.curve} />
        </article>
        <article>
          <h3>Outcome distribution</h3>
          <p>
            Win rate {m.winRate == null ? "—" : num(100 * m.winRate) + "%"} ·
            Ambiguity uses adverse bound
          </p>
          {[
            ["Wins", m.wins],
            ["Losses", m.losses],
            ["Flat", m.flat],
            ...Object.entries(m.counts),
          ].map(([k, n]) => (
            <div key={k} className="btbar">
              {k}
              <meter min="0" max={m.signals || 1} value={n} />
              {n}
            </div>
          ))}
          <h3>Monthly realized R</h3>
          <div className="btmonths">
            {Object.entries(m.months).map(([k, v]) => (
              <div
                style={{ background: v < 0 ? "#472828" : "#163c32" }}
                key={k}
              >
                {k}
                <br />
                {num(v)} R
              </div>
            ))}
          </div>
          <p>
            Exposure {num(m.exposure * 100)}% · Non-overlap proxy{" "}
            {m.independentProxy} · Optimistic {num(m.optimisticR)} R
          </p>
          <small>
            {r.statistics.status} · Overlapping observations and multiple
            comparisons limit inference.
          </small>
        </article>
      </div>
      <article>
        <div className="bthead">
          <h3>Historical comparison</h3>
          <select
            aria-label="Compare by"
            value={group}
            onChange={(e) => G(e.target.value as typeof group)}
          >
            {["strategies", "direction", "regime", "score", "volatility"].map(
              (v) => (
                <option key={v}>{v}</option>
              ),
            )}
          </select>
        </div>
        <Table data={r[group]} />
        <p>
          Opposite-direction benchmark · {r.baseline.closed} closes ·{" "}
          {num(r.baseline.expectancy)} R mean
        </p>
      </article>
      <article>
        <h3>Transaction cost sensitivity · Exit {q.method}</h3>
        <Table data={r.scenarios[q.method]} />
        <p>
          Same-path break-even cost {num(m.breakEvenCost)} price units · Assumed
          bid OHLC · 0.01 grid · Reference floor {q.spread_floor} · Per-side
          slippage {q.slip} · Round trip fee {q.fee}
        </p>
      </article>
      <article>
        <h3>Exit comparison · {q.cost}</h3>
        <Table
          data={Object.fromEntries(
            Object.entries(r.scenarios).map(([k, v]) => [k, v[q.cost]]),
          )}
        />
      </article>
      <article>
        <h3>Walk-forward · mean R</h3>
        <div className="btwrap">
          <table>
            <thead>
              <tr>
                {[
                  "Sequence UTC",
                  "Purged",
                  "Expanding",
                  "Rolling",
                  "Test n",
                  "Test R",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {r.walk.map((w) => (
                <tr key={w.at}>
                  <td>{stamp(w.at)}</td>
                  <td>{w.purged}</td>
                  <td>{num(w.expanding)}</td>
                  <td>{num(w.rolling)}</td>
                  <td>{w.test.closed}</td>
                  <td>{num(w.test.expectancy)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
      <article>
        <h3>Monte Carlo · 2.5% / median / 97.5%</h3>
        {r.statistics.status}
        {Object.entries(r.statistics.intervals || {}).map(([k, x]) => (
          <div key={k} className="bthead">
            <span>{k}</span>
            <b>{x.map((v) => num(v)).join(" / ")}</b>
          </div>
        ))}
      </article>
      <article>
        <h3>Data quality</h3>
        <p>
          {quality.bars} candles · {quality.coreEligible} initialized ·{" "}
          {quality.sequences} sequences · {quality.gaps.length} gaps ·{" "}
          {quality.evaluations} rule checks
        </p>
        <details>
          <summary>Warm-up and directional gates</summary>
          <pre>{JSON.stringify(quality, null, 2)}</pre>
        </details>
      </article>
      <article>
        <h3>Simulation ledger · select a row to inspect</h3>
        <div className="btwrap">
          <table>
            <thead>
              <tr>
                {[
                  "Confirmed UTC",
                  "Hypothesis",
                  "Entry",
                  "Exit",
                  "Outcome",
                  "Gross R",
                  "Net R",
                ].map((v) => (
                  <th key={v}>{v}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {r.ledger.map((v, i) => (
                <tr
                  key={i}
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") setIndex(i);
                  }}
                  onClick={() => setIndex(i)}
                >
                  <td>{stamp(v.confirmation)}</td>
                  <td>
                    {names[v.strategy]} {v.side === 1 ? "↑" : "↓"}
                  </td>
                  <td>{num(v.entry)}</td>
                  <td>{num(v.exitPrice)}</td>
                  <td>{v.reason}</td>
                  <td>{num(v.grossR)}</td>
                  <td>{num(v.R)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
      {index != null && (
        <div role="dialog" className="btmodal">
          <div>
            <button onClick={() => setIndex(undefined)}>Close ×</button>
            <Inspect key={index} id={r.id} index={index} t={r.ledger[index]} />
          </div>
        </div>
      )}
    </>
  );
}
export default function Backtests() {
  const [q, Q] = useState(initial),
    [runs, list] = useState<(Config & { id: string })[]>([]),
    [r, R] = useState<Run>(),
    [job, J] = useState(""),
    [message, M] = useState(""),
    [percent, P] = useState(0);
  async function open(id: string) {
    const x = await read<Run>("/" + id + "/report");
    R(x);
    Q(x.request);
  }
  useEffect(() => {
    read<(Config & { id: string })[]>("")
      .then((x) => {
        list(x);
        const first =
          x.find((v) =>
            Object.entries(initial).every(
              ([k, value]) => v[k as keyof Config] === value,
            ),
          ) || x[0];
        if (first) return open(first.id);
      })
      .catch((e) => M(String(e)));
  }, []);
  useEffect(() => {
    if (!job) return;
    const timer = setInterval(async () => {
      try {
        const s = await read<{
          stage: string;
          percent: number;
          error?: string;
        }>("/" + job);
        M(s.stage + " " + (s.error || ""));
        P(s.percent);
        if (["Busy", "Failed", "Cancelled", "Complete"].includes(s.stage)) {
          J("");
          if (s.stage === "Complete") {
            await open(job);
            list(await read(""));
          }
        }
      } catch (e) {
        M(String(e));
        J("");
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [job]);
  async function submit() {
    try {
      P(0);
      M("Starting");
      const x = await read<{ id: string }>("", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(q),
      });
      J(x.id);
    } catch (e) {
      M(String(e));
    }
  }
  function select(k: keyof Config, opts: Record<string, string>) {
    return (
      <label>
        {k}
        <select
          value={String(q[k])}
          onChange={(e) =>
            Q({ ...q, [k]: k === "side" ? +e.target.value : e.target.value })
          }
        >
          {Object.entries(opts).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>
      </label>
    );
  }
  function choices(...a: string[]) {
    return Object.fromEntries(a.map((v) => [v, v]));
  }
  return (
    <main className="bt">
      <div className="bthead">
        <a href="#assistant">Ask AURUM</a>
        <a href="#strategies">◆ AURUM AI &nbsp; / &nbsp; Strategies</a>
        <a href="#robustness">Strategy Robustness ↗</a>
        <small>XAUUSD &nbsp; · &nbsp; HISTORICAL SIMULATION</small>
      </div>
      <div className="bthead">
        <h1>Backtesting Lab</h1>
        <select
          aria-label="Saved studies"
          disabled={!!job}
          value={r?.id || ""}
          onChange={(e) => open(e.target.value)}
        >
          <option disabled value="">
            Saved studies
          </option>
          {runs.map((v) => (
            <option key={v.id} value={v.id}>
              {v.frame} · {v.mode} / {v.method} · {v.id.slice(0, 8)}
            </option>
          ))}
        </select>
      </div>
      <small>
        NOT LIVE TRADING · PAST PERFORMANCE DOES NOT GUARANTEE FUTURE RESULTS
      </small>
      <article>
        <div className="btform">
          {select("strategy", names)}
          {select("frame", choices("M15", "M5", "M1", "H1", "H4"))}
          {select("mode", choices("strict", "research"))}
          {select("side", { "0": "Both", "1": "Bullish", "-1": "Bearish" })}
          {select("method", {
            A: "A · 2R",
            B: "B · ATR",
            C: "C · 1%",
            D: "D · Structure",
            E: "E · Trailing",
          })}
          {select(
            "cost",
            choices("reference", "gross", "spread", "slippage", "adverse"),
          )}
          {(["start", "end"] as const).map((k) => (
            <label key={k}>
              {k} UTC
              <input
                type="datetime-local"
                min={stamp(initial.start)}
                max={stamp(initial.end)}
                value={stamp(q[k])}
                onChange={(e) => {
                  if (e.target.value)
                    Q({ ...q, [k]: Date.parse(e.target.value + "Z") / 1000 });
                }}
              />
            </label>
          ))}
          <button disabled={!!job} onClick={submit}>
            Run study →
          </button>
          {job && (
            <button
              onClick={() => read("/" + job + "/cancel", { method: "POST" })}
            >
              Cancel
            </button>
          )}
        </div>
        <details>
          <summary>Execution and exposure assumptions</summary>
          <div className="btform">
            {(
              [
                "hold",
                "delay",
                "spread_floor",
                "slip",
                "fee",
                "capacity",
                "account_units",
              ] as const
            ).map((k) => (
              <label key={k}>
                {k}
                <input
                  type="number"
                  step="any"
                  value={q[k] ?? ""}
                  onChange={(e) =>
                    Q({
                      ...q,
                      [k]: e.target.value === "" ? null : +e.target.value,
                    })
                  }
                />
              </label>
            ))}
            <label>
              Pool positions
              <input
                type="checkbox"
                checked={q.pooled}
                onChange={(e) => Q({ ...q, pooled: e.target.checked })}
              />
            </label>
          </div>
        </details>
        {message && (
          <p role="status">
            {message} <progress value={percent} max={100} />
          </p>
        )}
      </article>
      {r &&
        Object.keys(initial).some(
          (k) => q[k as keyof Config] !== r.request[k as keyof Config],
        ) && (
          <p>
            Inputs changed · showing the last saved study until the new run
            completes.
          </p>
        )}
      {r && <Results key={r.id} r={r} />}
      <a href="https://www.tradingview.com/">Charts by TradingView</a>
    </main>
  );
}
