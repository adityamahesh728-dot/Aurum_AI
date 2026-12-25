import { ResearchGuide } from "./Context18";
import Forward from "./Forward";
import Reliability from "./ResearchReliability";
import Comparison from "./Comparison";
import Experiments from "./Experiments";
import { useState, useEffect } from "react";
import { ChevronLeft, Database, ShieldCheck, FlaskConical } from "lucide-react";
import "./intel.css";
import "./lab.css";
type Counts = Record<string, number>;
type Spec = {
  formula: string;
  definition: string;
  source: string;
  lookback: number;
  dtype: string;
  range: (number | null)[];
  frame: string;
  availability: string;
  missing: string;
  quality: string;
  version: string;
};
type Info = {
  candles: number;
  sequences: number;
  usable_sequences: number;
  eligible: number;
  labeled: number;
  training: number;
  start: number;
  end: number;
};
type Stats = {
  observed: number;
  missing: number | null;
  constant: boolean;
  near_constant: boolean;
  outliers: number | null;
};
type Summary = {
  quality: {
    fields: Record<string, Stats>;
    missing: number | null;
    usable: number;
    nonempty: number;
    heatmap: Record<string, Counts>;
    high_pairs: [string, string, number][];
    duplicates: string[][];
  };
  regimes: Counts;
  labels: Record<string, Counts>;
  outcomes: Counts;
  imbalance: Counts;
  folds: {
    history: number;
    purged: number;
    validation: number;
    last_outcome: number;
    first_validation: number;
  }[];
};
type LabData = {
  mode: string;
  frame: string;
  registry: Record<string, Spec>;
  progress?: { status: string; completed: number; total: number };
  report?: {
    id: string;
    cutoff: number;
    schema: string;
    overview: Record<string, Info>;
    acquisition: Counts;
    targets?: { neutral: number; reward: number; risk: number };
    checks: { available: number; labels: number; passed: boolean };
    selected: Summary;
  };
};
const date = (t: number) =>
  t ? new Date(t * 1000).toISOString().slice(0, 16).replace("T", " ") : "—";
const num = (n: number) => n.toLocaleString("en-US");
const targetDefs: Record<string, string> = {
  direction: "Forward close return",
  long: "Long path · next open",
  short: "Short path · next open",
  volatility: "Square root of summed squared future log returns",
  plus_one: "High reaches +1% from the close",
  minus_one: "Low reaches −1% from the close",
  breakout: "Confirmed structural break · continuation, retest or failure",
  support: "Support contact · rejection or breakthrough",
  resistance: "Resistance contact · rejection or breakthrough",
};
function Bars({ counts }: { counts: Counts }) {
  const sum = Object.values(counts).reduce((s, v) => s + v, 0);
  return sum ? (
    <div>
      {Object.entries(counts).map(([key, n]) => (
        <div className="lab-bar" key={key}>
          <span>{key.replaceAll("_", " ")}</span>
          <meter min={0} max={sum} value={n} />
          <b>{num(n)}</b>
        </div>
      ))}
    </div>
  ) : (
    <p>No eligible samples</p>
  );
}
export default function Lab() {
  const [frame, setFrame] = useState("M15"),
    [mode, setMode] = useState("strict"),
    [data, set] = useState<LabData>(),
    [error, fail] = useState(""),
    [search, query] = useState(""),
    [source, group] = useState("All"),
    [page, go] = useState(0),
    [target, choose] = useState("direction_1"),
    [revision, tick] = useState(0);
  useEffect(() => {
    const ctrl = new AbortController();
    fail("");
    fetch("/api/ml/lab?" + new URLSearchParams({ frame, mode }), {
      signal: ctrl.signal,
    })
      .then(async (r) => {
        const j = await r.json();
        if (!r.ok) throw Error(j.detail);
        if (!ctrl.signal.aborted) set(j);
      })
      .catch((e) => {
        if (!ctrl.signal.aborted) fail(String(e));
      });
    return () => ctrl.abort();
  }, [mode, frame, revision]);
  const d =
    data?.mode === mode && data.frame === frame && !error ? data : undefined;
  const busy = d?.progress?.status === "Generating";
  useEffect(() => {
    if (!busy) return;
    const id = setInterval(() => tick((n) => n + 1), 4000);
    return () => clearInterval(id);
  }, [busy]);
  const r = d?.report,
    s = r?.selected,
    q = s?.quality;
  const items = Object.entries(d?.registry || {});
  const list = items.filter(
    ([k, v]) =>
      (source === "All" || source === v.source) &&
      (k + " " + v.definition + " " + v.formula)
        .toLowerCase()
        .includes(search.toLowerCase()),
  );
  const heat = q?.heatmap || {};
  const labels = s?.labels[target] || {};
  return (
    <div className="intel lab">
      <div className="ic-top">
        <a href="#assistant">Ask AURUM</a>
        <a href="/">
          <ChevronLeft /> AURUM AI
        </a>
        <span className="ic-push" />
        <b className="amber">{r ? "Deployment blocked" : "Training blocked"}</b>
        <button onClick={() => tick((v) => v + 1)}>Refresh</button>
      </div>
      <div className="ic-wrap">
        <div className="ic-tools">
          <h1>
            <FlaskConical />
            Machine Learning Lab
          </h1>
          <div className="ic-push" />
          {["M1", "M5", "M15", "H1", "H4"].map((f) => (
            <button
              key={f}
              className={f === frame ? "picked" : ""}
              onClick={() => setFrame(f)}
            >
              {f}
            </button>
          ))}
          <select
            aria-label="Calculation mode"
            value={mode}
            onChange={(e) => setMode(e.target.value)}
          >
            <option value="strict">Strict</option>
            <option value="research">Research</option>
          </select>
        </div>
        <ResearchGuide cutoff={r?.cutoff} strict={mode === "strict"} />
        {error && <p role="alert">{error}</p>}
        {!d && !error && <p>Reading local report…</p>}
        {d && (
          <>
            <div className="ic-panel">
              <h2>
                <Database /> Dataset overview{" "}
                <em>
                  XAUUSD · {frame} · {mode}
                </em>
              </h2>
              {d.progress && (
                <p>
                  {d.progress.status}　
                  <progress
                    value={d.progress.completed}
                    max={d.progress.total}
                  />
                  　{num(d.progress.completed)} / {num(d.progress.total)}{" "}
                  vectors
                </p>
              )}
              {!r ? (
                <p>
                  No audited publication for this mode. Run the offline
                  generator.
                </p>
              ) : (
                <>
                  <p>
                    {r.schema} · {r.id.slice(0, 12)} · Through {date(r.cutoff)}{" "}
                    UTC · independent sequences reset after gaps
                  </p>
                  <div className="ic-scroll">
                    <table>
                      <thead>
                        <tr>
                          {[
                            "Frame",
                            "First open UTC",
                            "Last close UTC",
                            "Verified",
                            "Usable runs",
                            "Eligible vectors",
                            "Direction · 1",
                            "Deployment",
                          ].map((k) => (
                            <th key={k}>{k}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {["M1", "M5", "M15", "H1", "H4"].map((f) => {
                          const a = r.overview[f];
                          return (
                            <tr
                              key={f}
                              className={f === frame ? "current" : ""}
                            >
                              <td>{f}</td>
                              <td>{date(a.start)}</td>
                              <td>{date(a.end)}</td>
                              <td>{num(a.candles)}</td>
                              <td>
                                {a.usable_sequences}/{a.sequences}
                              </td>
                              <td>{num(a.eligible)}</td>
                              <td>{num(a.labeled)}</td>
                              <td>{a.training}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                  <p>
                    Frozen M1 acquisition · {num(r.acquisition.acquired)}{" "}
                    acquired · {num(r.acquisition.verified)} verified matches ·{" "}
                    {num(r.acquisition.research)} research only including{" "}
                    {num(r.acquisition.protected)} protected ·{" "}
                    {r.acquisition.quarantined} quarantined
                  </p>
                </>
              )}
            </div>
            {r && s && q && (
              <>
                {mode === "strict" && frame === "M15" && (
                  <>
                    <Forward />
                    <Reliability dataset={r.id} />
                    <Comparison dataset={r.id} />
                    <Experiments dataset={r.id} />
                  </>
                )}
                <div className="ic-risk">
                  <ShieldCheck />
                  Holdout excluded · {num(r.checks.available)} available values
                  and {num(r.checks.labels)} label records audited across all
                  frames. Deployment needs an approved protocol and independent
                  forward evaluation.
                </div>
                <div className="ic-bottom">
                  <div className="ic-panel">
                    <h2>
                      Label distribution <em>{frame}</em>
                    </h2>
                    <div className="ic-row">
                      <select
                        aria-label="Target"
                        value={target}
                        onChange={(e) => choose(e.target.value)}
                      >
                        {[
                          ...new Set(["direction_1", ...Object.keys(s.labels)]),
                        ].map((k) => (
                          <option key={k}>{k}</option>
                        ))}
                      </select>
                    </div>
                    <p>
                      {targetDefs[target.replace(/_\d+$/, "")]} ·{" "}
                      {r.targets && target.startsWith("direction_") && (
                        <>
                          Neutral ±
                          {Number((r.targets.neutral * 100).toFixed(6))}% ·{" "}
                        </>
                      )}
                      {r.targets && /^(long|short)_/.test(target) && (
                        <>
                          Target {r.targets.reward} ATR / stop {r.targets.risk}{" "}
                          ATR ·{" "}
                        </>
                      )}
                      {target.split("_").at(-1)}{" "}
                      {target.endsWith("_1") ? "bar" : "bars"} · gross price
                      path
                    </p>
                    <Bars counts={labels} />
                    {s.imbalance[target] != null && (
                      <p>
                        Largest resolved class ·{" "}
                        {(s.imbalance[target] * 100).toFixed(1)}%
                      </p>
                    )}
                  </div>
                  <div className="ic-panel">
                    <h2>Market regimes</h2>
                    <Bars counts={s.regimes} />
                    <h2>Outcome quality · all targets</h2>
                    <Bars counts={s.outcomes} />
                  </div>
                </div>
                <div className="ic-panel">
                  <h2>
                    Chronological folds <em>Direction · 1</em>
                  </h2>
                  <p>
                    Expanding development simulation · gold history / red purge
                    / green validation. No fitting.
                  </p>
                  {s.folds.map((v, i) => (
                    <div key={i} className="lab-fold">
                      <span>
                        {v.history} / {v.purged} / {v.validation}
                      </span>
                      <div>
                        {[v.history, v.purged, v.validation].map((n, j) => (
                          <i key={j} style={{ flex: n }} />
                        ))}
                      </div>
                      <span>{date(v.first_validation)} UTC</span>
                    </div>
                  ))}
                  {!s.folds.length && (
                    <p>Insufficient eligible history for a fold</p>
                  )}
                </div>
              </>
            )}
            <div className="ic-panel">
              <h2>
                Feature registry <em>{items.length} candidates</em>
              </h2>
              {q && (
                <p>
                  {q.usable} varying · {q.nonempty} observed ·{" "}
                  {q.missing == null
                    ? "No eligible observations"
                    : q.missing + "% missing across applicable fields"}{" "}
                  · {q.duplicates.length} duplicate pairs
                </p>
              )}
              <div className="ic-row">
                <input
                  placeholder="Search features"
                  aria-label="Search features"
                  value={search}
                  onChange={(e) => {
                    query(e.target.value);
                    go(0);
                  }}
                />
                <select
                  aria-label="Feature source"
                  value={source}
                  onChange={(e) => {
                    group(e.target.value);
                    go(0);
                  }}
                >
                  {["All", ...new Set(items.map(([, v]) => v.source))].map(
                    (k) => (
                      <option key={k}>{k}</option>
                    ),
                  )}
                </select>
                <button disabled={!page} onClick={() => go(page - 1)}>
                  Previous
                </button>
                <button
                  disabled={(page + 1) * 8 >= list.length}
                  onClick={() => go(page + 1)}
                >
                  Next
                </button>
                {list.length} matches
              </div>
              {list.slice(page * 8, page * 8 + 8).map(([k, v]) => {
                const a = q?.fields[k];
                return (
                  <details key={k}>
                    <summary>
                      {k}
                      <span>
                        {a?.missing != null ? (
                          <>
                            <meter min={0} max={100} value={a.missing} />{" "}
                            {a.missing.toFixed(1)}% missing
                          </>
                        ) : (
                          "—"
                        )}
                      </span>
                    </summary>
                    <p>
                      {v.formula} · {v.source} · {v.dtype} · lookback ≥{" "}
                      {v.lookback} · {v.availability} · {v.missing} ·{" "}
                      {v.quality}
                    </p>
                    {a && (
                      <p>
                        {a.observed} available ·{" "}
                        {a.constant
                          ? "Constant"
                          : a.near_constant
                            ? "Near constant"
                            : ""}{" "}
                        · {a.outliers ?? "—"} outliers
                      </p>
                    )}
                  </details>
                );
              })}
            </div>
            {q && (
              <div className="ic-panel">
                <h2>
                  Development correlations{" "}
                  <em>{q.high_pairs.length} pairs |r| ≥ 0.95</em>
                </h2>
                <p>
                  Pearson · 30 or more paired observations · selected fields
                  only
                </p>
                <div className="ic-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Feature</th>
                        {Object.keys(heat).map((k) => (
                          <th key={k}>{k}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(heat).map(([k, row]) => (
                        <tr key={k}>
                          <td>{k}</td>
                          {Object.entries(row).map(([col, v]) => (
                            <td
                              key={col}
                              style={{
                                backgroundColor:
                                  v == null
                                    ? "transparent"
                                    : (v > 0
                                        ? "rgba(37,158,123,"
                                        : "rgba(195,82,83,") +
                                      Math.abs(v) * 0.65 +
                                      ")",
                              }}
                            >
                              {v?.toFixed(2) ?? "—"}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {!Object.keys(heat).length && (
                  <p>Insufficient paired observations</p>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
