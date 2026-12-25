import { useState, useEffect } from "react";
type Counts = Record<string, number>;
type WindowInfo = { n: number; start: string; end: string; classes: Counts };
type Score = {
  accuracy: number;
  balanced: number;
  macro: number;
  loss: number;
  brier: number;
  ece: number;
  matrix: number[][];
  bins: number[][];
};
type Fold = {
  train: WindowInfo;
  validation: WindowInfo;
  purged: number;
  scores: Record<string, Score>;
  importance: Record<string, Counts>;
};
type Run = {
  id: string;
  target: string;
  scheme: string;
  classes: string[];
  folds: Fold[];
};
type Registry = {
  meta: { dataset: string; limits: string; audit: string };
  runs: Run[];
  coverage: Record<string, WindowInfo>;
  waterfall: (string | number)[][];
};
const labels: Record<string, string> = {
  A: "LR · Price",
  B: "LR · Technical",
  C: "LR · Structure",
  D: "LR · Combined",
};
const stamp = (s: string) => s.slice(0, 16).replace("T", " ");
export default function Experiments({ dataset }: { dataset: string }) {
  const [data, set] = useState<Registry>(),
    [index, select] = useState(0),
    [step, move] = useState(0),
    [model, show] = useState("D"),
    [error, fail] = useState(false);
  useEffect(() => {
    fetch("/api/ml/experiments")
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then(set)
      .catch(() => fail(true));
  }, []);
  if (error) return <p role="alert">Experiment registry unavailable</p>;
  if (!data?.meta || data.meta.dataset !== dataset) return null;
  const run = data.runs[index],
    fold = run.folds[step],
    score = fold.scores[model],
    coverage = data.coverage[run.target],
    losses = data.waterfall.find((a) => a[0] === "M15" && a[1] === run.target);
  return (
    <section className="ic-panel">
      <h2>
        Experiment registry <em>RESEARCH ONLY — NOT DEPLOYMENT VALIDATED</em>
      </h2>
      <p>
        Preparation · {data.meta.audit}　 Training · Experimental research　
        Validation · Walk-forward only　 Forward test · Pending　 Deployment ·
        Blocked
      </p>
      <div className="ic-row">
        <select
          aria-label="Experiment"
          value={index}
          onChange={(e) => {
            select(+e.target.value);
            move(0);
            show("D");
          }}
        >
          {data.runs.map((a, i) => (
            <option key={a.id} value={i}>
              {a.target} · {a.scheme}
            </option>
          ))}
        </select>
        <small>{run.id.slice(0, 12)}</small>
      </div>
      <p>
        {coverage.n} eligible ·{" "}
        {Object.entries(coverage.classes)
          .map(([k, v]) => k + " " + v)
          .join(" / ")}{" "}
        · {losses?.[3]} warm-up excluded · {losses?.[5]} censored ·{" "}
        {losses?.[6]} ambiguous
      </p>
      <div className="ic-row">
        {run.folds.map((f, i) => (
          <button
            key={i}
            className={i === step ? "picked" : ""}
            onClick={() => move(i)}
          >
            Fold {i + 1} · {stamp(f.validation.start).slice(0, 10)}
          </button>
        ))}
      </div>
      <p>
        Train {fold.train.n} · {stamp(fold.train.start)} –{" "}
        {stamp(fold.train.end)} UTC　 Purged {fold.purged}　 Validate{" "}
        {fold.validation.n} · {stamp(fold.validation.start)} –{" "}
        {stamp(fold.validation.end)} UTC
      </p>
      <div className="ic-scroll">
        <table>
          <thead>
            <tr>
              {[
                "Inspect model",
                "Accuracy",
                "Balanced",
                "Macro F1",
                "Log loss ↓",
                "Brier ↓",
                "ECE ↓",
              ].map((s) => (
                <th key={s}>{s}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(fold.scores).map(([k, v]) => (
              <tr key={k}>
                <td>
                  <button
                    className={model === k ? "picked" : ""}
                    onClick={() => show(k)}
                  >
                    {labels[k] || k}
                  </button>
                </td>
                {[v.accuracy, v.balanced, v.macro, v.loss, v.brier, v.ece].map(
                  (x, i) => (
                    <td key={i}>{x.toFixed(3)}</td>
                  ),
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,290px),1fr))",
        }}
      >
        <div>
          <p>{labels[model] || model} · Actual ↓ / predicted →</p>
          <table>
            <thead>
              <tr>
                <th />
                {run.classes.map((c) => (
                  <th key={c}>{c}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {score.matrix.map((row, i) => (
                <tr key={i}>
                  <td>{run.classes[i]}</td>
                  {row.map((x, j) => (
                    <td key={j}>{x}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div>
          <p>Calibration · Confidence → / accuracy ↑</p>
          <svg
            width="100%"
            height="145"
            viewBox="-20 -10 160 130"
            role="img"
            aria-label="Confidence calibration"
          >
            <path d="M0 0V100H100 M0 100L100 0" stroke="#888" fill="none" />
            {score.bins.map(([n, x, y], i) => (
              <circle
                key={i}
                cx={x * 100}
                cy={100 - y * 100}
                r={3}
                fill="var(--gold)"
              >
                <title>
                  {n} rows · {x.toFixed(3)} vs {y.toFixed(3)}
                </title>
              </circle>
            ))}
          </svg>
        </div>
        <div>
          <p>Permutation · change in log loss</p>
          {Object.entries(fold.importance[model] || {})
            .sort((a, b) => b[1] - a[1])
            .slice(0, 5)
            .map(([k, v]) => (
              <div className="lab-bar" key={k}>
                {k}
                <meter
                  min={0}
                  max={Math.max(
                    0.001,
                    ...Object.values(fold.importance[model]),
                  )}
                  value={Math.max(v, 0)}
                />
                {v.toFixed(4)}
              </div>
            ))}
          {!labels[model] && <p>Fixed rule · no fitted coefficients</p>}
        </div>
      </div>
      <p>{data.meta.limits}. No trading signals.</p>
    </section>
  );
}
