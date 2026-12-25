import { useEffect, useState } from "react";
type Metrics = {
  loss: number;
  accuracy: number;
  macro: number;
  ece: number;
  brier: number;
};
type Summary = Metrics & {
  sd: number;
  gap?: number;
  seconds?: number;
  rss?: number;
  stability?: Record<string, number[]>;
  paired: Record<string, number[]>;
};
type Result = {
  scores: Metrics & { matrix: number[][] };
  regimes: Record<string, number[]>;
};
type Run = {
  key: string;
  scheme: string;
  classes: string[];
  summary: Record<string, Summary>;
  folds: {
    models: Record<string, Result>;
    train: { n: number };
    validation: { n: number; start: string };
  }[];
};
type Health = {
  state: string;
  quality: Record<string, number>;
  gaps: number;
  latest: { end: number; total_s: number };
  latency: Record<
    string,
    { p50: number; p95: number | null; max: number; n: number }
  >;
};
const fmt = (n?: number | null) => (n == null ? "—" : n.toFixed(3));
const ordered = ["loss", "accuracy", "macro", "brier", "ece"] as const;
function Collector() {
  const [h, set] = useState<Health>();
  useEffect(() => {
    let active = true;
    function refresh() {
      fetch("/api/ml/collector")
        .then((r) => r.json())
        .then((x) => {
          if (active) set(x);
        })
        .catch(() => {
          if (active) set(undefined);
        });
    }
    refresh();
    const id = setInterval(refresh, 15000);
    return () => {
      active = false;
      clearInterval(id);
    };
  }, []);
  if (!h?.latest) return <p>Collector telemetry unavailable</p>;
  return (
    <details>
      <summary>
        Feature collector · {h.state} ·{" "}
        {new Date(h.latest.end * 1000).toISOString().slice(0, 16)} UTC ·{" "}
        {fmt(h.latest.total_s)} s
      </summary>
      <p>
        {Object.entries(h.quality)
          .map(([k, v]) => k + " " + v)
          .join(" · ")}{" "}
        · {h.gaps} gaps · Deadline 120 s
      </p>
      <div className="ic-scroll">
        <table>
          <thead>
            <tr>
              {["Stage (s)", "Samples", "p50", "p95", "Max"].map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(h.latency).map(([k, v]) => (
              <tr key={k}>
                <td>{k}</td>
                <td>{v.n}</td>
                <td>{fmt(v.p50)}</td>
                <td>{fmt(v.p95)}</td>
                <td>{fmt(v.max)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
function ComparisonCard({
  run,
  name,
  fold,
}: {
  run: Run;
  name: string;
  fold: number;
}) {
  const s = run.summary[name],
    m = run.folds[fold].models[name];
  return (
    <div style={{ minWidth: 0 }}>
      <h2>
        {name}
        <em>Fold {fold + 1}</em>
      </h2>
      <p>
        Loss {fmt(m.scores.loss)} · Macro F1 {fmt(m.scores.macro)} · ECE{" "}
        {fmt(m.scores.ece)}
      </p>
      <div className="ic-scroll">
        <table>
          <thead>
            <tr>
              <th>Actual ↓</th>
              {run.classes.map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {m.scores.matrix.map((row, i) => (
              <tr key={i}>
                <td>{run.classes[i]}</td>
                {row.map((x, j) => (
                  <td key={j}>{x}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        <table>
          <thead>
            <tr>
              <th>Regime</th>
              <th>Rows</th>
              <th>Loss</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(m.regimes).map(([k, [n, sum]]) => (
              <tr key={k}>
                <td>{k}</td>
                <td>{n}</td>
                <td>{n ? fmt(sum / n) : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        All folds · paired loss Δ vs frequency
        <br />
        {fmt(s.paired.frequency[0])} · 95% interval [
        {fmt(s.paired.frequency[1])}, {fmt(s.paired.frequency[2])}]
      </p>
      {s.stability && (
        <>
          <p>Mean permutation loss change</p>
          {Object.entries(s.stability)
            .filter(([k]) => k.length > 1)
            .sort((a, b) => Math.abs(b[1][1]) - Math.abs(a[1][1]))
            .slice(0, 5)
            .map(([k, [, v]]) => (
              <div key={k} className="lab-bar">
                {k}
                <meter
                  min={0}
                  max={Math.max(
                    0.0001,
                    ...Object.values(s.stability!).map((x) => Math.abs(x[1])),
                  )}
                  value={Math.abs(v)}
                />
                {v.toFixed(5)}
              </div>
            ))}
        </>
      )}
    </div>
  );
}
export default function Comparison({ dataset }: { dataset: string }) {
  const [runs, set] = useState<Run[]>([]),
    [idx, select] = useState(0),
    [left, a] = useState("RF-G"),
    [right, b] = useState("frequency"),
    [fold, move] = useState(0);
  useEffect(() => {
    fetch("/api/ml/comparison")
      .then((r) => r.json())
      .then((x) => set(x.dataset === dataset ? x.runs : []))
      .catch(() => set([]));
  }, [dataset]);
  const run = runs[idx];
  if (!run) return <Collector />;
  const rows = Object.entries(run.summary).sort(
    (a, b) => a[1].loss - b[1].loss,
  );
  return (
    <section className="ic-panel">
      <h2>
        Model comparison <em>EXPERIMENTAL RESEARCH ONLY</em>
      </h2>
      <Collector />
      <div className="ic-row">
        <select
          aria-label="Comparison window"
          value={idx}
          onChange={(e) => {
            select(+e.target.value);
            move(0);
            a("RF-G");
            b("frequency");
          }}
        >
          {runs.map((v, i) => (
            <option key={i} value={i}>
              {v.key} · {v.scheme}
            </option>
          ))}
        </select>
        Three folds · nine validation sequences
      </div>
      <p>
        Ranked by mean log loss. G is the compact comparison. Extra A–F are
        feature probes. Gap measures validation minus training loss. RSS is
        process peak.
      </p>
      <div className="ic-scroll">
        <table>
          <thead>
            <tr>
              {[
                "Method",
                "Loss ↓",
                "Accuracy",
                "Macro F1",
                "Brier ↓",
                "ECE ↓",
                "Loss SD",
                "Gap",
                "Fit s",
                "MiB",
              ].map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(([k, s]) => (
              <tr key={k}>
                <td>{k}</td>
                {ordered.map((m) => (
                  <td key={m}>
                    {fmt(s[m])}
                    <br />
                    <meter
                      aria-label={k + " " + m}
                      value={s[m]}
                      max={Math.max(0.001, ...rows.map(([, t]) => t[m]))}
                    />
                  </td>
                ))}
                {[s.sd, s.gap, s.seconds, s.rss].map((x, i) => (
                  <td key={i}>{fmt(x)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="ic-row">
        {[left, right].map((name, i) => (
          <select
            key={i}
            aria-label={"Compare " + (i + 1)}
            value={name}
            onChange={(e) => (i ? b : a)(e.target.value)}
          >
            {rows.map(([k]) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        ))}
      </div>
      <div className="ic-scroll">
        <table>
          <thead>
            <tr>
              <th>Inspect</th>
              <th>Train / test</th>
              <th>{left} loss</th>
              <th>{right} loss</th>
              <th>Δ</th>
            </tr>
          </thead>
          <tbody>
            {run.folds.map((f, i) => (
              <tr key={i}>
                <td>
                  <button
                    className={fold === i ? "picked" : ""}
                    onClick={() => move(i)}
                  >
                    {f.validation.start.slice(0, 10)}
                  </button>
                </td>
                <td>
                  {f.train.n} / {f.validation.n}
                </td>
                <td>{fmt(f.models[left].scores.loss)}</td>
                <td>{fmt(f.models[right].scores.loss)}</td>
                <td>
                  {fmt(
                    f.models[left].scores.loss - f.models[right].scores.loss,
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="ic-bottom">
        <ComparisonCard run={run} name={left} fold={fold} />
        <ComparisonCard run={run} name={right} fold={fold} />
      </div>
      <p>
        Compression overlaps the other regimes. Classification metrics measure
        gross outcomes. No deployment or trading signals.
      </p>
    </section>
  );
}
