import { useEffect, useState } from "react";
type Counts = Record<string, number>;
type Bin = {
  n: number;
  x: number | null;
  y: number | null;
  ci: number[] | null;
};
type Score = {
  loss: number;
  brier: number;
  ece: number;
  mce: number;
  curves: { bins: Bin[]; slope: number | null }[];
};
type Shap = {
  method: string;
  base: number[];
  error: number;
  columns: string[];
  features: Record<string, { magnitude: number }>;
  groups: Record<string, { magnitude: number }>;
  correlations: [string, string, number][];
};
type Model = {
  shap: Shap[];
  scores: Record<string, Score>;
  ranks: { features: number[] };
};
type Report = {
  meta: { dataset: string };
  models: Record<string, Model>;
  clocks: number[];
  votes: {
    state: string;
    agreement: number;
    entropy: number;
    js: number;
    margin: number;
  }[];
  risk: {
    n: number;
    q: number;
    loss: number;
    accuracy: number;
    withheld: number;
  }[];
  drift: {
    fields: Record<
      string,
      {
        missing: number;
        psi?: number;
        ks?: number;
        wasserstein?: number;
        outside?: number;
      }
    >;
  }[];
  review: { reasons: Counts };
  matched: Score;
  folds: { train: { n: number }; calibration: { n: number } }[];
};
type Local = {
  time: number;
  inputs: Record<string, number | null>;
  contributions: number[][];
  combined?: Record<string, number[]>;
  output: number[];
  probabilities: number[];
};
const f = (n?: number | null) => (n == null ? "—" : n.toFixed(4));
const date = (n: number) =>
  new Date(n * 1000).toISOString().slice(0, 16).replace("T", " ");
const labels = ["UP", "DOWN", "NEUTRAL"];
function Curve({ before, after }: { before: Bin[]; after: Bin[] }) {
  const [bin, set] = useState(4);
  const colors = ["#86bbee", "#edc56a"];
  const max = Math.max(1, ...before.concat(after).map((b) => b.n));
  return (
    <div>
      <svg
        role="img"
        aria-label="Class reliability and histogram"
        viewBox="0 0 340 278"
        style={{ width: "100%", maxWidth: 460 }}
      >
        {[0, 0.25, 0.5, 0.75, 1].map((q) => (
          <g key={q}>
            <path d={"M32 " + (182 - 166 * q) + "h278"} stroke="#363943" />
            <text x="0" y={186 - 166 * q} fill="#acaeb5" fontSize="10">
              {q}
            </text>
            <text x={31 + 278 * q} y="197" fill="#acaeb5" fontSize="10">
              {q}
            </text>
          </g>
        ))}
        <path d="M32 182L310 16" stroke="#aaa" strokeDasharray="4 3" />
        {[before, after].map((bins, j) => (
          <g key={j} fill={colors[j]} stroke={colors[j]}>
            <path
              d={bins
                .map((b, i) =>
                  b.y == null
                    ? ""
                    : (bins[i - 1]?.y == null ? "M" : "L") +
                      (32 + 278 * b.x!) +
                      " " +
                      (182 - 166 * b.y),
                )
                .join(" ")}
              fill="none"
            />
            {bins.map((b, i) => (
              <g key={i}>
                {b.ci && (
                  <path
                    d={
                      "M" +
                      (32 + 278 * b.x!) +
                      " " +
                      (182 - 166 * b.ci[0]) +
                      "V" +
                      (182 - 166 * b.ci[1])
                    }
                  />
                )}
                {b.y != null && (
                  <circle cx={32 + 278 * b.x!} cy={182 - 166 * b.y} r={3} />
                )}
                <rect
                  x={34 + i * 27.8 + 11 * j}
                  y={256 - (46 * b.n) / max}
                  width={9}
                  height={(46 * b.n) / max}
                />
              </g>
            ))}
          </g>
        ))}
        {before.map((_, i) => (
          <rect
            key={i}
            x={32 + i * 27.8}
            y={16}
            width={27.8}
            height={240}
            fill={i === bin ? "#ffffff12" : "transparent"}
            onMouseEnter={() => set(i)}
            onClick={() => set(i)}
          />
        ))}
      </svg>
      <p>
        Observed frequency ↑ · Predicted probability →<br />
        Dashed line = ideal. Bars show bin sizes.
      </p>
      <div className="ic-row">
        <select
          aria-label="Probability bin"
          value={bin}
          onChange={(e) => set(+e.target.value)}
        >
          {before.map((_, i) => (
            <option value={i} key={i}>
              {i * 10}–{(i + 1) * 10}%
            </option>
          ))}
        </select>
      </div>
      {[before[bin], after[bin]].map((b, i) => (
        <p key={i} style={{ color: colors[i] }}>
          {i ? "After" : "Before"} · {b.n} rows · observed {f(b.y)}{" "}
          {b.ci ? "[" + b.ci.map(f).join(", ") + "]" : "· interval unavailable"}
        </p>
      ))}
    </div>
  );
}
function Capture() {
  const [x, set] = useState<{
    expected: number;
    captured: number;
    eligible: number;
    missed: number;
    censored: number;
    pending: number;
    collector: boolean;
    worker: boolean;
  }>();
  useEffect(() => {
    function refresh() {
      fetch("/api/ml/opportunities")
        .then((r) => r.json())
        .then(set)
        .catch(() => set(undefined));
    }
    refresh();
    const id = setInterval(refresh, 30000);
    return () => clearInterval(id);
  }, []);
  return (
    <p>
      {x?.expected != null
        ? "Feature writer " +
          (x.collector ? "active" : "inactive") +
          " · Worker " +
          (x.worker ? "active" : "inactive") +
          " · Captured " +
          x.captured +
          "/" +
          x.expected +
          " · Eligible " +
          x.eligible +
          " · Missed " +
          x.missed +
          " · Censored " +
          x.censored +
          " · Pending " +
          x.pending
        : "Observation counts unavailable"}
    </p>
  );
}
export default function Reliability({ dataset }: { dataset: string }) {
  const [r, set] = useState<Report>(),
    [name, model] = useState("Extra-G"),
    [fold, move] = useState(0),
    [step, jump] = useState(0),
    [side, choose] = useState(0),
    [method, cal] = useState("temperature"),
    [local, save] = useState<Local>(),
    [group, mode] = useState(false);
  useEffect(() => {
    fetch("/api/ml/reliability")
      .then((x) => x.json())
      .then((x) => {
        if (x.meta?.dataset === dataset) set(x);
      })
      .catch(() => set(undefined));
  }, [dataset]);
  const i = fold * 210 + step,
    t = r?.clocks[i];
  useEffect(() => {
    save(undefined);
    if (!t) return;
    const a = new AbortController();
    fetch(
      "/api/ml/attribution?" +
        new URLSearchParams({
          model: name,
          fold: String(fold),
          timestamp: String(t),
        }),
      { signal: a.signal },
    )
      .then((x) => {
        if (!x.ok) throw Error();
        return x.json();
      })
      .then((l) => {
        if (!a.signal.aborted) save(l);
      })
      .catch(() => {});
    return () => a.abort();
  }, [t, name, fold]);
  if (!r) return null;
  const m = r.models[name],
    s = m.shap[fold],
    v = r.votes[i],
    global = Object.entries(group ? s.groups : s.features).sort(
      (a, b) => b[1].magnitude - a[1].magnitude,
    );
  const parts = local
    ? Object.entries(
        local.combined ??
          Object.fromEntries(
            s.columns.map((k, j) => [k, local.contributions[j]]),
          ),
      )
        .map(([k, x]) => ({ k, value: x[side] as number }))
        .sort((a, b) => Math.abs(b.value) - Math.abs(a.value))
    : [];
  let running = s.base[side];
  const points = parts.map((p) => {
    const start = running;
    running += p.value;
    return { ...p, start, end: running };
  });
  const lo = Math.min(s.base[side], ...points.map((p) => p.end)),
    span = Math.max(s.base[side], ...points.map((p) => p.end)) - lo || 1;
  const curve = m.scores[method].curves[side + 1];
  return (
    <section className="ic-panel">
      <h2>
        Explainability & reliability <em>NO VALIDATED PREDICTIVE ADVANTAGE</em>
      </h2>
      <p>
        EXPERIMENTAL RESEARCH ONLY · Strict M15 · Historical development
        observations · Deployment blocked
      </p>
      <div className="ic-row">
        <select aria-label="Explanation target">
          <option>Direction · 4 bars</option>
        </select>
        <select
          aria-label="Explanation model"
          value={name}
          onChange={(e) => model(e.target.value)}
        >
          {Object.keys(r.models).map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
        <select
          aria-label="Explanation fold"
          value={fold}
          onChange={(e) => move(+e.target.value)}
        >
          {[0, 1, 2].map((k) => (
            <option key={k} value={k}>
              Window {k + 1}
            </option>
          ))}
        </select>
        <select
          aria-label="Historical explanation UTC"
          value={step}
          onChange={(e) => jump(+e.target.value)}
        >
          {r.clocks.slice(fold * 210, fold * 210 + 210).map((n, k) => (
            <option key={n} value={k}>
              {date(n)} UTC
            </option>
          ))}
        </select>
        <select
          aria-label="Explained class"
          value={side}
          onChange={(e) => choose(+e.target.value)}
        >
          {labels.map((n, k) => (
            <option key={n} value={k}>
              {n}
            </option>
          ))}
        </select>
      </div>
      <div className="ic-bottom">
        <div style={{ minWidth: 0 }}>
          <h2>
            Global SHAP <em>Window {fold + 1}</em>
          </h2>
          <p>
            {s.method} · Mean absolute contribution over 210 rows and three
            classes.
          </p>
          <div className="ic-row">
            <button onClick={() => mode(!group)}>
              {group ? "Show features" : "Show groups"}
            </button>
          </div>
          {global.slice(0, 10).map(([k, x]) => (
            <div className="lab-bar" key={k}>
              {k}
              <meter max={global[0][1].magnitude || 1} value={x.magnitude} />
              {f(x.magnitude)}
            </div>
          ))}
          <p>
            Rank correlations · {m.ranks.features.map(f).join(" / ")}
            <br />
            {s.correlations.length} strongly correlated pairs. Attribution can
            be shared between related inputs.
          </p>
        </div>
        <div style={{ minWidth: 0 }}>
          <h2>
            Contribution waterfall <em>{labels[side]}</em>
          </h2>
          {local ? (
            <>
              <p>
                Expected {f(s.base[side])} → Output {f(local.output[side])} ·
                Probability {f(local.probabilities[side])}
              </p>
              <div style={{ maxHeight: 315, overflow: "auto" }}>
                {points.map((p) => (
                  <div
                    className="lab-bar"
                    key={p.k}
                    title={"Input " + (local.inputs[p.k] ?? "missing")}
                  >
                    <span style={{ width: 120 }}>{p.k}</span>
                    <div style={{ flex: 1 }}>
                      <div
                        style={{
                          height: 7,
                          background: p.value >= 0 ? "#e5bc67" : "#87b4e7",
                          marginLeft:
                            (100 * (Math.min(p.start, p.end) - lo)) / span +
                            "%",
                          width: (100 * Math.abs(p.value)) / span + "%",
                        }}
                      />
                    </div>
                    {f(p.value)}
                  </div>
                ))}
              </div>
              <p>
                Gold raises the selected output. Blue lowers it. Missing
                indicators are combined with their feature. This explains the
                original model only.
              </p>
            </>
          ) : (
            <p>Historical explanation unavailable or loading</p>
          )}
        </div>
      </div>
      <h2>
        Calibration reliability <em>All 630 validation rows</em>
      </h2>
      <div className="ic-bottom">
        <div>
          <div className="ic-row">
            <select
              aria-label="Calibration method"
              value={method}
              onChange={(e) => cal(e.target.value)}
            >
              <option value="temperature">Temperature</option>
              <option value="sigmoid">Sigmoid</option>
            </select>
          </div>
          <Curve
            before={m.scores.raw.curves[side + 1].bins}
            after={curve.bins}
          />
        </div>
        <div style={{ minWidth: 0 }}>
          <p>
            Matched refits use {r.folds[fold].train.n} earlier rows, then{" "}
            {r.folds[fold].calibration.n} calibration rows in this window. Lower
            loss is better. Isotonic lacks support.
          </p>
          <div className="ic-scroll">
            <table>
              <thead>
                <tr>
                  {["Method", "Loss", "Brier", "ECE", "Max error"].map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {Object.entries({
                  frequency: r.matched,
                  raw: m.scores.raw,
                  temperature: m.scores.temperature,
                  sigmoid: m.scores.sigmoid,
                }).map(([k, x]) => (
                  <tr key={k}>
                    <td>{k}</td>
                    {[x.loss, x.brier, x.ece, x.mce].map((n, j) => (
                      <td key={j}>{f(n)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            Slope {f(curve.slope)} · Observed rates require 15 rows. Intervals
            require five sequences. Nine sequences limit confidence.
          </p>
          <h2>Model disagreement</h2>
          <p>
            {v.state.replaceAll("_", " ")} · {f(v.agreement)} vote share ·
            Entropy {f(v.entropy)} · Margin {f(v.margin)} · JS divergence{" "}
            {f(v.js)}. Related forecasts can agree and still be wrong.
          </p>
        </div>
      </div>
      <details>
        <summary>Abstention · confidence versus coverage</summary>
        {r.risk.map((a) => (
          <p key={a.q}>
            Internal percentile {a.q} · Kept {a.n} · Withheld {f(a.withheld)} ·
            Accuracy {f(a.accuracy)} · Loss {f(a.loss)}
          </p>
        ))}
      </details>
      <details>
        <summary>Feature drift · training versus validation</summary>
        <p>
          Descriptive comparisons only. Changes in inputs alone cannot establish
          a change in forecasting ability.
        </p>
        <div className="ic-scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Feature",
                  "PSI",
                  "KS",
                  "Wasserstein",
                  "Missing Δ",
                  "Outside range",
                ].map((k) => (
                  <th key={k}>{k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Object.entries(r.drift[fold].fields).map(([k, x]) => (
                <tr key={k}>
                  <td>{k}</td>
                  {[x.psi, x.ks, x.wasserstein, x.missing].map((n, j) => (
                    <td key={j}>{f(n)}</td>
                  ))}
                  <td>{x.outside ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
      <h2>Prospective coverage & readiness</h2>
      <Capture />
      <p>
        {Object.entries(r.review.reasons)
          .map(([k, v]) => k.replaceAll("_", " ") + " " + v)
          .join(" · ")}
      </p>
    </section>
  );
}
