import { useEffect, useMemo, useState } from "react";
import { Chart, type Bar } from "./Chart";
import "./strategies.css";
type Facts = Record<string, number | string | number[] | null>;
type Row = {
  id: string;
  name: string;
  family: string;
  status: string;
  side: number;
  score: number;
  explanation: string;
  points: Facts;
  passed: string[];
  missing: string[];
  risks: string[];
  contradictions: string[];
  boundary: number | null;
  invalidation: number | null;
  scenario: Facts | null;
  optional: string;
  support: boolean | null;
  group: string;
  trigger: string[];
  retestAbsent: boolean;
};
type Scan = {
  analysis: number;
  quality: string;
  stamp: number;
  regime: string;
  brief: string;
  eligible: number;
  original: { regime: string };
  rows: Row[];
  values: Facts[];
  bars: Bar[];
  warnings: string[];
  levels: { role: string; lower: number; upper: number }[];
  definitions: {
    rules: {
      id: string;
      regimes: string[];
      geometry: string[];
      entry: string;
      stop: string;
      target: string;
    }[];
    parameters: Facts;
  };
  timeline: {
    at: number;
    available: number;
    events: { id: string; side: number; status: string }[];
  }[];
};
const seconds: Record<string, number> = {
  M1: 60,
  M5: 300,
  M15: 900,
  H1: 3600,
  H4: 14400,
};
const utc = (n: number) =>
  n ? new Date(n * 1000).toISOString().slice(0, 16) : "";
const show = (x: Facts[string]) =>
  x == null
    ? "—"
    : typeof x === "number"
      ? Number(x.toFixed(4))
      : String(x) || "—";
const key = (r: Row) => r.id + r.side;
function FactsTable({ facts }: { facts: Facts }) {
  return (
    <dl>
      {Object.entries(facts).map(([k, v]) => (
        <div key={k}>
          <dt>{k.replace(/([a-z])([A-Z])/g, "$1 $2")}</dt>
          <dd>{show(v)}</dd>
        </div>
      ))}
    </dl>
  );
}
export default function Strategies() {
  const [init] = useState(() => JSON.parse(sessionStorage.s9 || "{}"));
  const [frame, setFrame] = useState<string>(init.frame || "M15"),
    [mode, setMode] = useState<string>(init.mode || "strict"),
    [at, setAt] = useState<number>(init.at || 0),
    [date, setDate] = useState(utc(init.at)),
    [selected, setSelected] = useState(""),
    [family, setFamily] = useState(""),
    [status, setStatus] = useState(""),
    [side, setSide] = useState(""),
    [score, setScore] = useState(0),
    [regime, setRegime] = useState(""),
    [data, set] = useState<Scan>(),
    [error, setError] = useState(""),
    [request, setRequest] = useState({ i: 0, save: false });
  useEffect(() => {
    sessionStorage.removeItem("s9");
  }, []);
  const url = `?frame=${frame}&mode=${mode}${at ? "&as_of=" + at : ""}`;
  useEffect(() => {
    const c = new AbortController();
    set(undefined);
    setError("");
    const save = request.save && request.i > 0;
    fetch("/api/strategies" + (save ? "/observe" : "") + url, {
      method: save ? "POST" : "GET",
      signal: c.signal,
    })
      .then(async (r) => {
        if (!r.ok)
          throw Error((await r.json()).detail || "Service unavailable");
        return r.json();
      })
      .then((x) => {
        if (!c.signal.aborted) set(x);
      })
      .catch((e) => {
        if (!c.signal.aborted) setError(String(e));
      });
    return () => c.abort();
  }, [url, request]);
  function query() {
    setRequest((q) => ({ i: q.i + 1, save: false }));
  }
  function jump(n: number) {
    query();
    setAt(n);
    setDate(utc(n));
  }
  useEffect(() => {
    if (at || !data) return;
    const timer = window.setTimeout(query, 30000);
    return () => window.clearTimeout(timer);
  }, [at, data]);
  const [sort, order] = useState("Score");
  const [study, publish] = useState<{
    frame: string;
    values: Record<string, import("./intelligenceTypes").Study13>;
  }>();
  useEffect(() => {
    if (at || mode !== "strict") return;
    const c = new AbortController();
    fetch("/api/workspace/study?frame=" + frame, { signal: c.signal })
      .then((r) => (r.ok ? r.json() : {}))
      .then((values) => publish({ frame, values }))
      .catch(() => publish(undefined));
    return () => c.abort();
  }, [frame, at, mode]);
  const rows =
    data?.rows.filter(
      (r) =>
        (!family || r.family === family) &&
        (!side || String(r.side) === side) &&
        (!status || r.status === status) &&
        r.score >= score &&
        (!regime ||
          data.definitions.rules
            .find((t) => t.id === r.id)
            ?.regimes.includes(regime)),
    ) || [];
  const r =
    rows.find((r) => key(r) === selected) ||
    rows.find((r) => r.status === "Conditions satisfied") ||
    rows.find((r) =>
      ["Developing", "Awaiting confirmation"].includes(r.status),
    ) ||
    rows[0];
  const rule = data?.definitions.rules.find((x) => x.id === r?.id);
  const lines = useMemo(() => {
    const out = (data?.levels || []).map((z) => ({
      price: (z.lower + z.upper) / 2,
      title: z.role,
      color: z.role === "support" ? "#419b91" : "#ba6870",
    }));
    if (r)
      for (const [title, v, color] of [
        ["Trigger", r.boundary, "#dfb460"],
        ["Invalidation", r.invalidation, "#ec8580"],
        ["ATR objective", r.scenario?.atrTarget, "#62c8bb"],
      ] as const)
        if (typeof v === "number") out.push({ price: v, title, color });
    return out;
  }, [data, r]);
  return (
    <main className="s9">
      <header>
        <a href="#assistant">Ask AURUM</a>
        <a href="#intelligence">◆ &nbsp; AURUM AI &nbsp; / &nbsp; Overview</a>
        <a href="#backtests">Backtesting Lab ↗</a>
        <span>XAUUSD &nbsp; · &nbsp; RESEARCH ONLY</span>
      </header>
      <section className="s9title">
        <div>
          <small>RESEARCH ONLY · RULE LIBRARY &nbsp; / &nbsp; S9.1</small>
          <h1>Strategy Intelligence</h1>
        </div>
        <div className="s9filters">
          <select
            aria-label="Timeframe"
            value={frame}
            onChange={(e) => {
              query();
              setFrame(e.target.value);
            }}
          >
            {Object.keys(seconds).map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
          <select
            aria-label="Continuity"
            value={mode}
            onChange={(e) => {
              query();
              setMode(e.target.value);
            }}
          >
            <option>strict</option>
            <option>research</option>
          </select>
          <label>
            UTC{" "}
            <input
              aria-label="Replay UTC"
              type="datetime-local"
              value={date}
              onChange={(e) => setDate(e.target.value)}
            />
          </label>
          <button
            disabled={!date}
            onClick={() => jump(Date.parse(date + "Z") / 1000)}
          >
            Replay
          </button>
          <button disabled={!at} onClick={() => jump(at + seconds[frame])}>
            Next →
          </button>
          <button onClick={() => jump(0)}>Latest</button>
        </div>
      </section>
      {error ? (
        <p role="alert">{error}</p>
      ) : !data ? (
        <p>Reading closed candles…</p>
      ) : (
        <>
          <section className="s9brief">
            <div>
              <small>
                {data.quality} · {utc(data.stamp).replace("T", " ")} UTC ·{" "}
                {mode}
              </small>
              <h2>{data.regime}</h2>Phase 3 ·{" "}
              {data.original.regime || "Insufficient history"}
            </div>
            <strong>{data.brief}</strong>
            <div>
              <small>ELIGIBLE DIRECTIONS</small>
              <h2>{data.eligible} / 30</h2>
            </div>
          </section>
          <details>
            <summary>Limitations · {data.warnings.length} warnings</summary>
            {data.warnings.map((w) => (
              <p key={w}>{w}</p>
            ))}{" "}
            · Session rules require verified days · No news feed
          </details>
          <div className="s9grid">
            <article>
              {data.bars.length ? (
                <Chart bars={data.bars} lines={lines} />
              ) : (
                <p>No closed bars</p>
              )}
            </article>
            <article className="s9detail">
              {r && rule ? (
                <>
                  <small>
                    {r.family} · {r.side === 1 ? "Bullish" : "Bearish"} /{" "}
                    {r.status}
                  </small>
                  <h2>{r.name}</h2>
                  <strong>{r.score} / 100 · RULE ALIGNMENT SCORE</strong>
                  <p>{r.explanation}</p>
                  {r.retestAbsent && (
                    <p>Breakout observed · no retest within tolerance</p>
                  )}
                  <div className="s9chips">
                    {r.passed.map((v) => (
                      <span key={v}>✓ {v}</span>
                    ))}
                    {r.missing.map((v) => (
                      <span className="wait" key={v}>
                        ○ {v}
                      </span>
                    ))}
                  </div>
                  <p>
                    Optional · {r.optional}{" "}
                    {r.support == null
                      ? "unavailable"
                      : r.support
                        ? "✓"
                        : "absent"}
                  </p>
                  <p>
                    Boundary {show(r.boundary)} · Invalid{" "}
                    {r.side === 1 ? "below" : "above"}{" "}
                    {show(r.invalidation)}{" "}
                  </p>
                  <p>{[...r.risks, ...r.contradictions].join(" · ")}</p>
                  {r.scenario && (
                    <details open>
                      <summary>Hypothetical scenario · unvalidated</summary>
                      <FactsTable facts={r.scenario} />
                    </details>
                  )}
                  <details>
                    <summary>Points & observed values</summary>
                    <FactsTable facts={r.points} />
                    <FactsTable facts={data.values[r.side === 1 ? 0 : 1]} />
                  </details>
                  <details>
                    <summary>Definition & shared evidence</summary>
                    <p>
                      {rule.regimes.join(" / ")} · {rule.geometry.join(" + ")} →{" "}
                      {r.trigger.join(" + ")}
                    </p>
                    <p>
                      {rule.entry} · {rule.stop} · {rule.target}
                    </p>
                    Group {r.group} ·{" "}
                    {data.rows.filter((x) => x.group === r.group).length}{" "}
                    hypotheses
                    <FactsTable facts={data.definitions.parameters} />
                  </details>
                  <details>
                    <summary>
                      Lifecycle · {data.timeline.length} saved scans
                    </summary>
                    {data.timeline.map((h) => (
                      <p key={h.at}>
                        {utc(h.at)} ·{" "}
                        {
                          h.events.find(
                            (x) => x.id === r.id && x.side === r.side,
                          )?.status
                        }{" "}
                        · saved {utc(h.available)}
                      </p>
                    ))}
                  </details>
                  <button
                    disabled={!data.stamp}
                    onClick={() =>
                      setRequest((q) => ({ i: q.i + 1, save: true }))
                    }
                  >
                    Record observation
                  </button>
                </>
              ) : (
                <p>No matching hypotheses</p>
              )}
            </article>
          </div>
          <section className="s9title">
            <div>
              <h2>Compatibility matrix</h2>Rule alignment only · No probability
              or profitability estimate
            </div>
            <div className="s9filters">
              {(
                [
                  ["Family", family, setFamily, data.rows.map((x) => x.family)],
                  ["Status", status, setStatus, data.rows.map((x) => x.status)],
                  [
                    "Regime",
                    regime,
                    setRegime,
                    data.definitions.rules.flatMap((x) => x.regimes),
                  ],
                ] as const
              ).map(([name, value, update, options]) => (
                <select
                  key={name}
                  aria-label={name}
                  value={value}
                  onChange={(e) => update(e.target.value)}
                >
                  <option value="">{name}</option>
                  {[...new Set([...options, value])]
                    .filter(Boolean)
                    .map((v) => (
                      <option key={v}>{v}</option>
                    ))}
                </select>
              ))}
              <select
                aria-label="Direction"
                value={side}
                onChange={(e) => setSide(e.target.value)}
              >
                <option value="">Direction</option>
                <option value="1">Bullish</option>
                <option value="-1">Bearish</option>
              </select>
              <label>
                Min score{" "}
                <input
                  type="number"
                  min={0}
                  max={100}
                  value={score}
                  onChange={(e) => setScore(+e.target.value)}
                />
              </label>
            </div>
          </section>
          <p>
            15 strategies × two directions = 30 hypotheses. Scores measure rule
            alignment. Historical net results pool both directions.
          </p>
          <label>
            Sort by{" "}
            <select value={sort} onChange={(e) => order(e.target.value)}>
              {["Score", "Strategy", "Status", "Missing"].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </label>
          <div className="matrix18">
            <table>
              <thead>
                <tr>
                  {[
                    "Strategy",
                    "Direction",
                    "Market",
                    "Alignment",
                    "Satisfied",
                    "Missing",
                    "Historical evidence",
                    "Status",
                  ].map((v) => (
                    <th key={v}>{v}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {[...rows]
                  .sort((a, b) =>
                    sort === "Score"
                      ? b.score - a.score
                      : sort === "Strategy"
                        ? a.name.localeCompare(b.name)
                        : sort === "Status"
                          ? a.status.localeCompare(b.status)
                          : a.missing.length - b.missing.length,
                  )
                  .map((x) => {
                    const h =
                      !at && mode === "strict" && study?.frame === frame
                        ? study.values[x.id]
                        : undefined;
                    return (
                      <tr key={key(x)} aria-selected={r === x}>
                        <td>
                          <button
                            onClick={() => {
                              setSelected(key(x));
                              document
                                .querySelector(".s9grid")
                                ?.scrollIntoView();
                            }}
                          >
                            {x.name}
                          </button>
                        </td>
                        <td>{x.side === 1 ? "Bullish" : "Bearish"}</td>
                        <td>
                          {x.points.Regime == null
                            ? "Unknown"
                            : x.points.Regime
                              ? "Matched"
                              : "Outside regime"}
                        </td>
                        <td>{x.score}/100</td>
                        {[x.passed, x.missing].map((list, i) => (
                          <td key={i}>
                            <details>
                              <summary>{list.length}</summary>
                              {list.join(" · ")}
                            </details>
                          </td>
                        ))}
                        <td>
                          {h
                            ? h.category +
                              " · " +
                              show(h.total) +
                              "R · n=" +
                              h.closed
                            : at || mode !== "strict"
                              ? "Withheld"
                              : "Insufficient evidence"}
                        </td>
                        <td>{x.status}</td>
                      </tr>
                    );
                  })}
              </tbody>
            </table>
          </div>
          <div className="s9cards">
            {[...new Set(rows.map((x) => x.id))].map((id) => (
              <article key={id}>
                <h3>{rows.find((x) => x.id === id)?.name}</h3>
                {rows
                  .filter((x) => x.id === id)
                  .map((x) => (
                    <button
                      className={r === x ? "chosen" : ""}
                      key={key(x)}
                      onClick={() => {
                        setSelected(key(x));
                        document.querySelector(".s9grid")?.scrollIntoView();
                      }}
                    >
                      <b>
                        {x.side === 1 ? "↑" : "↓"} {x.score}
                      </b>{" "}
                      {x.status}
                    </button>
                  ))}
              </article>
            ))}
          </div>
          <footer>
            Charts by <a href="https://www.tradingview.com/">TradingView</a> ·
            Liquidity and blocks are price proxies only
          </footer>
        </>
      )}
    </main>
  );
}
