import { useEffect, useState } from "react";
type Counts = Record<string, number>;
type Timing = { p50: number; p95: number | null; max: number };
type Row = {
  reference: number;
  due: number;
  reason: string | null;
  status: string | null;
  latency: number;
  issued: number;
  explained: number | null;
};
type Metric = {
  accuracy: number;
  balanced: number;
  macro: number;
  brier: number;
  loss: number;
  ece: number;
  delta: number;
  interval: number[] | null;
  bins: number[][];
  matrix: number[][];
  precision: number[];
  recall: number[];
};
type Checkpoint = {
  n: number;
  nonoverlap: number;
  days: number;
  models: Record<string, Metric>;
  drift: {
    features: Record<string, { psi?: number; missing: number }>;
    changes?: Record<string, { loss_change: number }>;
    r84: Counts;
    js?: { psi?: number };
  };
};
export type Data = {
  version: string;
  activated: number;
  models: string[];
  session: boolean;
  issuer: string;
  review: string;
  collector: Counts & { latency: Timing };
  feed: boolean;
  coverage: number | null;
  reasons: Counts;
  opportunities: number;
  issued: number;
  forecasts: number;
  outcomes: Counts;
  latency: Timing | null;
  timeline: Row[];
  checkpoints: Checkpoint[];
};
type Prediction = {
  reference: number;
  issued: number;
  features: Record<string, string | number | null>;
  forecasts: Record<string, { p: number[]; top: string; entropy: number }>;
  result?: { label?: string; realized?: number };
  status?: string;
  explanations?: Record<
    string,
    {
      unit: string;
      method: string;
      values: Record<string, number[]>;
      base: number[];
      output: number[];
    }
  >;
};
const names = ["UP", "DOWN", "NEUTRAL"];
const fmt = (x?: number | null) => (x == null ? "—" : x.toFixed(4));
const utc = (v: number) =>
  new Date(v * 1000).toISOString().slice(0, 19).replace("T", " ");
const counts = (v: Counts) =>
  Object.entries(v)
    .map(([k, n]) => k + " " + n)
    .join(" · ");
function Evidence({ timestamp, model }: { timestamp: number; model: string }) {
  const [record, show] = useState<Prediction>();
  const [side, select] = useState(0);
  useEffect(() => {
    const a = new AbortController();
    function update() {
      fetch("/api/ml/forward/" + timestamp, { signal: a.signal })
        .then((x) => x.json())
        .then((x) => {
          if (!a.signal.aborted) show(x);
        })
        .catch(() => {});
    }
    update();
    const id = setInterval(update, 30000);
    return () => {
      a.abort();
      clearInterval(id);
    };
  }, [timestamp]);
  if (!record || record.reference !== timestamp)
    return <p>Waiting for historical evidence</p>;
  const p = record.forecasts[model],
    e = record.explanations?.[model];
  return (
    <div>
      <p>
        {utc(timestamp)} UTC · {model} · Issued {utc(record.issued)} UTC ·{" "}
        {names.map((k, i) => k + " " + fmt(p.p[i])).join(" / ")} · Entropy{" "}
        {fmt(p.entropy)}
      </p>
      <p>
        Actual {record.result?.label || record.status || "Pending"} · Return{" "}
        {fmt(record.result?.realized)}
      </p>
      {e ? (
        <>
          <div className="ic-row">
            <select
              aria-label="Shadow explanation class"
              value={side}
              onChange={(v) => select(+v.target.value)}
            >
              {names.map((k, i) => (
                <option key={k} value={i}>
                  {k}
                </option>
              ))}
            </select>
            {e.method} · {e.unit} · {fmt(e.base[side])} → {fmt(e.output[side])}
          </div>
          <p>
            Positive contributions support this class output. Negative
            contributions reduce it.
          </p>
          <div className="ic-scroll">
            <table>
              <tbody>
                {Object.entries(e.values)
                  .sort((a, b) => Math.abs(b[1][side]) - Math.abs(a[1][side]))
                  .map(([k, v]) => (
                    <tr key={k}>
                      <td>{k}</td>
                      <td>{fmt(v[side])}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </>
      ) : (
        <p>Explanation pending in the background</p>
      )}
      <details>
        <summary>Frozen feature values</summary>
        <div className="ic-scroll">
          <table>
            <tbody>
              {Object.entries(record.features).map(([k, v]) => (
                <tr key={k}>
                  <td>{k}</td>
                  <td>{v ?? "Missing"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}
function Scores({ q, model }: { q: Checkpoint; model: string }) {
  const s = q.models[model];
  return (
    <>
      <p>
        {q.n} matched origins · {q.nonoverlap} non-overlapping horizons ·{" "}
        {q.days} UTC days
      </p>
      <div className="ic-scroll">
        <table>
          <thead>
            <tr>
              {[
                "Model",
                "Accuracy",
                "Balanced",
                "Macro F1",
                "Loss",
                "Δ vs frequency",
                "Brier",
                "ECE",
              ].map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(q.models).map(([k, v]) => (
              <tr key={k}>
                <td>{k}</td>
                {[
                  v.accuracy,
                  v.balanced,
                  v.macro,
                  v.loss,
                  v.delta,
                  v.brier,
                  v.ece,
                ].map((x, i) => (
                  <td key={i}>{fmt(x)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="ic-bottom">
        <div>
          <p>{model} · Actual ↓ predicted →</p>
          <div className="ic-scroll">
            <table>
              <thead>
                <tr>
                  <th />{" "}
                  {names.map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                  <th>Precision</th>
                  <th>Recall</th>
                </tr>
              </thead>
              <tbody>
                {s.matrix.map((row, i) => (
                  <tr key={i}>
                    <td>{names[i]}</td>
                    {row.map((x, j) => (
                      <td key={j}>{x}</td>
                    ))}
                    <td>{fmt(s.precision[i])}</td>
                    <td>{fmt(s.recall[i])}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            95% paired loss interval ·{" "}
            {s.interval?.map(fmt).join(" to ") || "Insufficient days"}
          </p>
        </div>
        <div>
          <p>Confidence → / observed accuracy ↑</p>
          <svg
            role="img"
            aria-label="Shadow reliability"
            width="100%"
            height="135"
            viewBox="-10 -10 120 120"
          >
            <path d="M0 0V100H100 M0 100L100 0" stroke="#999" fill="none" />
            {s.bins.map(([n, x, y], i) => (
              <circle
                key={i}
                cx={100 * x}
                cy={100 - 100 * y}
                r={3}
                fill="var(--gold)"
              >
                <title>
                  {n} observations · {fmt(x)} vs {fmt(y)}
                </title>
              </circle>
            ))}
          </svg>
        </div>
      </div>
      <details>
        <summary>Drift and distribution checks</summary>
        <p>
          {counts(q.drift.r84)} · Loss change{" "}
          {fmt(q.drift.changes?.[model].loss_change)} · Disagreement PSI{" "}
          {fmt(q.drift.js?.psi)}
        </p>
        {Object.entries(q.drift.features).map(([k, v]) => (
          <p key={k}>
            {k} · PSI {fmt(v.psi)} · missing Δ {fmt(v.missing)}
          </p>
        ))}
      </details>
    </>
  );
}
export default function Forward() {
  const [data, set] = useState<Data>(),
    [model, choose] = useState("frequency"),
    [n, point] = useState(0),
    [time, inspect] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    function refresh() {
      fetch("/api/ml/forward", { signal: controller.signal })
        .then((r) => r.json())
        .then((d) => {
          if (!controller.signal.aborted) set(d);
        })
        .catch(() => set(undefined));
    }
    refresh();
    const id = setInterval(refresh, 15000);
    return () => {
      controller.abort();
      clearInterval(id);
    };
  }, []);
  if (!data?.version)
    return (
      <div className="ic-panel">
        <h2>Forward Testing</h2>
        <p>No active shadow report available.</p>
      </div>
    );
  const c = data.collector;
  return (
    <section className="ic-panel forward84">
      <h2>
        Forward Testing <em>SHADOW RESEARCH ONLY</em>
      </h2>
      <p className="amber">
        NO VALIDATED PREDICTIVE ADVANTAGE · Insufficient evidence · Deployment
        blocked
      </p>
      <p>
        {data.version} · Activated {utc(data.activated)} UTC · M15 · 4 completed
        bars · 120 s deadline
      </p>
      <div className="tiles84">
        {Object.entries({
          Forecasts: data.forecasts,
          "Matched origins": data.issued,
          "Resolved origins": data.outcomes.RESOLVED ?? 0,
          "Pending origins": data.outcomes.PENDING ?? 0,
          "Missed origins": data.reasons.MISSED ?? 0,
          "Eligible coverage":
            data.coverage == null
              ? "—"
              : (100 * data.coverage).toFixed(1) + "%",
        }).map(([k, v]) => (
          <div key={k}>
            {k}
            <strong>{v}</strong>
          </div>
        ))}
      </div>
      <p>
        Session supervisor {data.session ? "active" : "off"} · Issuer{" "}
        {data.issuer} · Background review {data.review} · Feed{" "}
        {data.feed ? "fresh" : "stale or closed"} · Collector{" "}
        {c.collector ? "active" : "inactive"}
      </p>
      <p>
        Frozen panel · {data.models.join(" / ")}
        <br />
        Forecast delay in seconds · median {fmt(data.latency?.p50)} · p95{" "}
        {fmt(data.latency?.p95)} · max {fmt(data.latency?.max)}
      </p>
      <details>
        <summary>
          Collection history · includes earlier feature-only sessions
        </summary>
        <p>
          Captured {c.captured}/{c.expected} · Missed {c.missed} · Late {c.late}{" "}
          · Warm-up {c.warmup} · Eligible {c.eligible} · Censored {c.censored} ·
          Pending {c.pending}
        </p>
        <p>
          Seconds · median {fmt(c.latency?.p50)} · p95 {fmt(c.latency?.p95)} ·
          max {fmt(c.latency?.max)}
        </p>
      </details>
      <div className="ic-row">
        <select
          aria-label="Shadow model"
          value={model}
          onChange={(e) => choose(e.target.value)}
        >
          {data.models.map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
        {data.checkpoints.map((q, i) => (
          <button
            key={i}
            onClick={() => point(i)}
            className={i === n ? "picked" : ""}
          >
            {q.n} resolved
          </button>
        ))}
      </div>
      {data.checkpoints[n] ? (
        <Scores q={data.checkpoints[n]} model={model} />
      ) : (
        <p>
          Model comparison, reliability curves, confusion matrices and drift
          await 50 resolved origins. Later reviews at 100, 250 and 500.
        </p>
      )}
      <h2>
        Forecast timeline <em>UTC</em>
      </h2>
      {data.timeline.length ? (
        <>
          <p>
            {counts(data.reasons)} {counts(data.outcomes)}
          </p>
          <div className="ic-scroll" style={{ maxHeight: 260 }}>
            <table>
              <thead>
                <tr>
                  {["Reference", "Recorded", "Due", "Status", "Evidence"].map(
                    (k) => (
                      <th key={k}>{k}</th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody>
                {data.timeline.map((row) => (
                  <tr key={row.reference}>
                    <td>{utc(row.reference)}</td>
                    <td>{utc(row.issued)}</td>
                    <td>{utc(row.due)}</td>
                    <td>{row.reason || row.status || "Pending"}</td>
                    <td>
                      {!row.reason && row.status ? (
                        <button onClick={() => inspect(row.reference)}>
                          Inspect
                        </button>
                      ) : (
                        "—"
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {time > 0 && <Evidence timestamp={time} model={model} />}
        </>
      ) : (
        <p>
          Waiting for the first new verified close. No historical forecasts have
          been generated.
        </p>
      )}
    </section>
  );
}
