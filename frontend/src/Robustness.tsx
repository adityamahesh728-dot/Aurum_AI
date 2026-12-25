import { useEffect, useState } from "react";
import "./backtests.css";
import "./robustness.css";
type Cell = {
  closed: number;
  total: number;
  grossR: number;
  expectancy: number | null;
  category: string;
  signals: number;
  entered: number;
  ci: { expectancy?: number[]; drawdown?: number[]; factor?: number[] };
  drawdown: number;
  profitFactor: number | null;
  counts: Record<string, number>;
  targetHits: number;
  stopHits: number;
  medianMinutes: number | null;
  timeout: number;
  spreadR?: number;
  commissionR?: number;
  slipR?: number;
  meanCostR?: number;
  converted?: number;
  grossWinners?: number;
  retained: number;
  original: number;
  excluded: number;
  newlyAdmitted: number;
  reduction: number;
  grossMean: number | null;
  adverse?: Cell;
  exposure: number;
  costs: Record<string, number>;
  median: number;
  trimmed: number;
  withoutOne: number;
  withoutFive: number;
  positiveSequences: number;
  sequences: number;
  equity: [number, number][];
  freeR: number | null;
  independentProxy: number;
};
type Group = Record<string, Cell>;
type Study = {
  baseline: Cell;
  rules: Group;
  holds: Group;
  targets: Group;
  cuts: Group;
  filters: Group;
  exits: Group;
  portfolio: Group;
  stability: Group;
  paired: { pairs: number; delta: number; pairedCI: number[] };
  block2: { expectancy: number[] };
};
type Report = {
  runs: number;
  protocol: { budget: number; version: string };
  reports: Record<string, Study>;
};
const names: Record<string, string> = {
  all: "All hypotheses",
  pull: "Trend pullback",
  ema: "EMA continuation",
  momentum: "Momentum",
  retest: "Breakout retest",
  triangle: "Triangle breakout",
  range: "Range breakout",
  reject: "S/R rejection",
  double: "Double top / bottom",
  shift: "CHoCH + BOS",
  bands: "Bollinger",
  sweep: "Liquidity sweep",
  gap: "FVG retracement",
  block: "Order block",
  london: "London",
  ny: "New York",
};
const n = (x?: number | null, d = 2) => (x == null ? "—" : x.toFixed(d));
const pct = (x?: number | null) => (x == null ? "—" : n(x * 100, 1) + "%");
const ci = (v?: number[]) =>
  v ? v.map((x) => n(x, 3)).join(" … ") : "Withheld";
const money = (v: Cell) => (v.closed ? n(v.total) : "—");
function heat(x: number | null) {
  return (
    <span
      style={
        x == null
          ? {}
          : {
              display: "block",
              background: x < 0 ? "#7b3939" : "#22584f",
              opacity: 0.65 + Math.min(0.35, Math.abs(x) * 2),
              padding: "2px 6px",
              borderRadius: 4,
              color: "white",
            }
      }
    >
      {n(x, 3)}
    </span>
  );
}
function Table({
  rows,
  cols,
  choose,
}: {
  rows: Group;
  cols: Record<string, (x: Cell) => React.ReactNode>;
  choose?: (s: string) => void;
}) {
  return (
    <div className="btwrap">
      <table>
        <thead>
          <tr>
            <th>Observation</th>
            {Object.keys(cols).map((k) => (
              <th key={k}>{k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Object.entries(rows).map(([id, v]) => (
            <tr
              key={id}
              tabIndex={choose ? 0 : undefined}
              onClick={() => choose?.(id)}
              onKeyDown={(e) => {
                if (e.key === "Enter") choose?.(id);
              }}
            >
              <td>{names[id] || id}</td>
              {Object.entries(cols).map(([k, fn]) => (
                <td key={k}>{fn(v)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
const core = {
  Closed: (v: Cell) => v.closed,
  "Net R": money,
  "Mean R": (v: Cell) => heat(v.expectancy),
  "95% range": (v: Cell) => ci(v.ci.expectancy),
};
const path = {
  ...core,
  Targets: (v: Cell) => v.targetHits,
  Stops: (v: Cell) => v.stopHits,
  Timeout: (v: Cell) => v.timeout,
  Censored: (v: Cell) => v.counts.censored || 0,
  Ambiguous: (v: Cell) => v.counts.ambiguous || 0,
  "Median hit · min": (v: Cell) => n(v.medianMinutes, 1),
};
function Curve({ points }: { points: number[][] }) {
  const values = points.map((x) => x[1]);
  const hi = Math.max(0, ...values),
    lo = Math.min(0, ...values);
  return (
    <svg
      role="img"
      aria-label="Portfolio realized R"
      width="100%"
      height="125"
      viewBox="0 0 700 125"
      preserveAspectRatio="none"
    >
      <path
        d={`M0 ${5 + (115 * hi) / (hi - lo || 1)}h700`}
        stroke="#69675e"
        strokeDasharray="4 4"
      />
      <polyline
        points={points
          .map(
            (v, i) =>
              (700 * i) / points.length +
              "," +
              (5 + (115 * (hi - v[1])) / (hi - lo || 1)),
          )
          .join(" ")}
        fill="none"
        stroke="#e3bb76"
        strokeWidth="1.5"
      />
    </svg>
  );
}
export default function Robustness() {
  const [data, set] = useState<Report>(),
    [error, fail] = useState(""),
    [frame, F] = useState("M15"),
    [strategy, S] = useState("all"),
    [dim, D] = useState("regime"),
    [cool, C] = useState("0");
  useEffect(() => {
    fetch("/api/robustness")
      .then(async (r) => {
        if (!r.ok)
          throw Error("Pinned study unavailable. See STRATEGY_ROBUSTNESS.md.");
        set(await r.json());
      })
      .catch((e) => fail(String(e)));
  }, []);
  if (!data)
    return <main className="bt">{error || "Reading frozen experiments…"}</main>;
  const d = data.reports[frame],
    x = strategy === "all" ? d.baseline : d.rules[strategy],
    p = d.portfolio[cool],
    e = d.exits.E;
  const cuts = Object.fromEntries(
    Object.entries(d.cuts)
      .filter(([k]) => k.startsWith(strategy + "/" + dim + "/"))
      .map(([k, v]) => [k.split("/").at(-1)!, v]),
  );
  return (
    <main className="bt rob">
      <div className="bthead">
        <a href="#assistant">Ask AURUM</a><a href="#backtests">◆ AURUM AI &nbsp; / &nbsp; Backtesting Lab</a>
        <small>STRICT · HISTORICAL SIMULATION · NO LIVE TRADING</small>
        <div>
          <a href="/api/robustness/csv" download>
            CSV ↓
          </a>{" "}
          &nbsp;{" "}
          <a href="/api/robustness" download="robustness.json">
            JSON ↓
          </a>
        </div>
      </div>
      <div className="bthead">
        <h1>Strategy Robustness</h1>
        <div className="btform">
          {Object.keys(data.reports).map((k) => (
            <button key={k} aria-pressed={frame === k} onClick={() => F(k)}>
              {k}
            </button>
          ))}
        </div>
      </div>
      <p>
        {data.protocol.version} &nbsp; / &nbsp; 23 Nov – 22 Dec 2026 UTC &nbsp;
        / &nbsp; {data.runs} of {data.protocol.budget} planned run slots ·
        Development data only
      </p>
      <div className="bthead">
        <select
          aria-label="Strategy"
          value={strategy}
          onChange={(ev) => S(ev.target.value)}
        >
          {Object.entries(names).map(([id, name]) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
        <small>
          {x.category} · {x.closed} closes across {x.sequences} sequences
        </small>
      </div>
      <div className="btmetrics">
        {[
          ["Gross R", x.closed ? n(x.grossR) : "—"],
          ["Spread R", n(x.spreadR)],
          ["Slippage R", n(x.slipR)],
          ["Commission R", n(x.commissionR)],
          ["Net R", money(x)],
          ["Mean R", n(x.expectancy, 3)],
        ].map(([k, v]) => (
          <article key={k}>
            <small>{k}</small>
            <strong>{v}</strong>
          </article>
        ))}
      </div>
      <p>
        Gross uses the same price path. Observed M1 candle median 0.15 · Assumed
        spread floor 0.15, slippage 0.02 per side, fee 0.08. Financing unknown.
        No account returns.
      </p>
      <div className="btgrid">
        <article>
          <div className="bthead">
            <h3>{names[strategy]} · breakdown</h3>
            <select
              aria-label="Group"
              value={dim}
              onChange={(ev) => D(ev.target.value)}
            >
              {[
                "regime",
                "side",
                "score",
                "volatility",
                "medianSpread",
                "structure",
                "riskATR",
              ].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </div>
          {Object.keys(cuts).length ? (
            <Table rows={cuts} cols={core} />
          ) : (
            <p>No eligible observations.</p>
          )}
        </article>
        <article>
          <h3>Uncertainty · {frame}</h3>
          <p>Mean R &nbsp; {ci(x.ci.expectancy)}</p>
          <p>Drawdown R &nbsp; {ci(x.ci.drawdown)}</p>
          <p>Profit factor &nbsp; {ci(x.ci.factor)}</p>
          <p>Non-overlap proxy &nbsp; {x.independentProxy}</p>
          <small>
            500 sequence draws · Withheld below 30 settlements or 10 represented
            sequences. No independent validation.
          </small>
        </article>
      </div>
      <article>
        <h3>Independent strategies · select a row</h3>
        <Table
          rows={d.rules}
          choose={(k) => {
            S(k);
            window.scrollTo(0, 0);
          }}
          cols={{
            "Gross R": (v) => (v.closed ? n(v.grossR) : "—"),
            "Cost / risk": (v) => pct(v.meanCostR),
            ...core,
            Evidence: (v) => v.category,
          }}
        />
      </article>
      <h2>Controlled comparisons · {frame} · all strategies</h2>
      <article>
        <h3>Holding cap · elapsed minutes · 2R exit</h3>
        <Table rows={d.holds} cols={path} />
        <p>
          Interrupted paths stay censored. No complete 24-hour observation
          window was available.
        </p>
      </article>
      <article>
        <h3>Underlying price objective · two-hour cap</h3>
        <Table
          rows={d.targets}
          cols={{
            ...path,
            "Hit rate": (v) => pct(v.closed ? v.targetHits / v.closed : null),
            "Adverse mean": (v) => heat(v.adverse!.expectancy),
          }}
        />
      </article>
      <article>
        <h3>Exit sensitivity · cumulative R</h3>
        <Table
          rows={d.exits}
          cols={{
            ...core,
            ...Object.fromEntries(
              Object.keys(e.costs).map((k) => [
                k,
                (v: Cell) => heat(v.costs[k]),
              ]),
            ),
          }}
        />
        <p>
          A · 2R &nbsp; B · ATR &nbsp; C · 1% &nbsp; D · Structure &nbsp; E ·
          Trailing. Original eight-bar horizons.
        </p>
      </article>
      <article>
        <h3>Trailing exit · concentration</h3>
        <p>
          Original {money(e)} R · Without largest winner {n(e.withoutOne, 4)} R
          · Without top five {n(e.withoutFive)} R · Median {n(e.median, 3)} R ·
          Trimmed mean {n(e.trimmed, 3)} R
        </p>
        {frame === "M5" && <Table rows={d.stability} cols={core} />}
        <small>
          Sensitivity only · No trades removed from the original sample
        </small>
      </article>
      <article>
        <h3>One filter at a time · shared entries and replacements</h3>
        <Table
          rows={d.filters}
          cols={{
            Original: (v) => v.original,
            Retained: (v) => v.retained,
            Excluded: (v) => v.excluded,
            New: (v) => v.newlyAdmitted,
            Reduction: (v) => pct(v.reduction),
            "Gross mean": (v) => n(v.grossMean, 3),
            ...core,
          }}
        />
      </article>
      <article>
        <div className="bthead">
          <h3>Portfolio · one open position</h3>
          <select
            aria-label="Cooldown"
            value={cool}
            onChange={(ev) => C(ev.target.value)}
          >
            <option value="0">Immediate re-entry</option>
            <option value="1">One-bar cooldown</option>
          </select>
        </div>
        <Curve points={p.equity} />
        <p>
          {money(p)} R · {p.closed} settled · {pct(p.exposure)} exposure ·{" "}
          {n(p.drawdown)} R drawdown · Mean interval {ci(p.ci.expectancy)}
        </p>
        <small>
          Realized R by observed bar · Gaps compressed · {p.category}
        </small>
      </article>
      <p>
        Independent sleeves · {d.paired.pairs} paired settlements vs opposite
        direction · mean difference {n(d.paired.delta, 3)} R · interval{" "}
        {ci(d.paired.pairedCI)}. Two-sequence interval for original mean{" "}
        {ci(d.block2.expectancy)}.
      </p>
      <small>
        Past performance does not guarantee future results. No parameter
        selection or deployment.
      </small>
    </main>
  );
}
