import { useState, useEffect } from "react";
import { Dashboard } from "./Dashboard";
import { type Bar } from "./Chart";

type Archive = {
  server: string;
  records: number;
  verified: number;
  staged: number;
  first: string;
  last: string;
  missing_wall_minutes: number;
  wall_density: number;
  tail_verified: boolean;
  frames?: Record<string, number>;
  correction?: { original: number; completed: number; ticks: number };
  session_coverage?: {
    scheduled: number;
    weekend: number;
    unresolved: number;
    expected: number;
    percent: number;
  };
  gaps: {
    previous: string;
    following: string;
    minutes: number;
    pattern: string;
    classification: string;
  }[];
  bars: Omit<Bar, "time">[];
};

export function Native() {
  const [data, set] = useState<Archive>();
  const [problem, fail] = useState("");
  useEffect(() => {
    const abort = new AbortController();
    async function read() {
      try {
        const res = await fetch("/api/native", {
          signal: abort.signal,
          cache: "no-store",
        });
        const result = await res.json();
        if (!res.ok) throw Error(result.detail);
        set(result);
      } catch (e) {
        if (!abort.signal.aborted) fail(String(e));
      }
    }
    void read();
    return () => abort.abort();
  }, []);
  if (problem)
    return (
      <section className="p-6" role="alert">
        Database · {problem}
      </section>
    );
  if (!data) return <p>Reading native MT5 history…</p>;
  // Use ordered chart keys only. No clock offset or Unix timestamp is inferred.
  const bars = data.bars.map((r, i) => ({
    ...r,
    time: (i + 1) as Bar["time"],
  }));
  return (
    <>
      <section className="p-5 mb-4">
        <div className="flex gap-4 justify-between flex-wrap items-center">
          <div>
            <small>NATIVE MT5 · {data.server} · M1</small>
            <h2 className="mt-1">Historical archive</h2>
          </div>
          <span className="up text-sm">Database connected</span>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 my-5">
          {Object.entries({
            "Archive rows": data.records.toLocaleString("en-US"),
            Staged: data.staged.toLocaleString("en-US"),
            "Verified imports": data.verified.toLocaleString("en-US"),
            Timezone: data.correction
              ? "UTC+02 · winter"
              : data.verified === 0
                ? "Unverified"
                : data.staged
                  ? "Partly verified"
                  : "Verified",
          }).map(([k, v]) => (
            <div key={k}>
              <p>{k}</p>
              <strong className="text-lg">{v}</strong>
            </div>
          ))}
        </div>
        <p>
          {data.first} — {data.last} · Broker time
        </p>
        <p className="mt-2 text-amber-200">
          {data.correction
            ? `Completed MT5 bar replaces the partial final minute. Close ${data.correction.original} → ${data.correction.completed} · ${data.correction.ticks} ticks. Original preserved.`
            : data.tail_verified
              ? "Final bar verified."
              : "Final bar may be incomplete."}{" "}
          {data.staged > 0 &&
            "Pending rows are excluded from UTC history, aggregation and replay."}
        </p>
        {data.frames && (
          <div className="mt-5">
            <small>COMPLETE CANDLES · REVIEWED PERIOD</small>
            <div className="grid grid-cols-3 md:grid-cols-6 gap-3 mt-2">
              {Object.entries(data.frames).map(([k, v]) => (
                <div key={k} className="bg-zinc-900 p-3 rounded-lg">
                  <p>{k}</p>
                  <strong>{v.toLocaleString("en-US")}</strong>
                </div>
              ))}
            </div>
            {data.frames.D1 === 0 && (
              <p className="mt-2">
                D1 withheld · The reported weekday session starts at 00:00.
                Observations begin at 01:00.
              </p>
            )}
          </div>
        )}
        <details className="mt-4 text-sm">
          <summary className="cursor-pointer">
            Data quality · {data.gaps.length} intervals ·{" "}
            {data.session_coverage
              ? `${data.session_coverage.percent}% provisional session coverage`
              : `${data.wall_density}% of wall-clock minutes observed`}
          </summary>
          <p className="my-3">
            {data.missing_wall_minutes.toLocaleString("en-US")} absent minutes.
            {data.session_coverage
              ? `Provisional breakdown · ${data.session_coverage.weekend.toLocaleString("en-US")} weekend minutes, ${data.session_coverage.scheduled.toLocaleString("en-US")} outside weekday hours and ${data.session_coverage.unresolved.toLocaleString("en-US")} unresolved. Holiday hours remain unconfirmed.`
              : "Scheduled trading coverage is unknown."}{" "}
            All displayed records passed timestamp ordering, OHLC and volume
            checks.
          </p>
          <div className="overflow-x-auto">
            <table className="w-full whitespace-nowrap text-left">
              <thead>
                <tr>
                  {[
                    "Previous · broker",
                    "Next · broker",
                    "Minutes",
                    "Pattern",
                    "Assessment",
                  ].map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.gaps.map((g) => (
                  <tr key={g.previous}>
                    <td>{g.previous}</td>
                    <td>{g.following}</td>
                    <td>{g.minutes}</td>
                    <td>{g.pattern}</td>
                    <td>{g.classification}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      </section>
      <Dashboard data={{ source: "native", frame: "M1", bars }} />
    </>
  );
}
