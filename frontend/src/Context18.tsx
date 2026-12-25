import { useEffect, useState } from "react";
import type { Data } from "./Forward";

export function useReport<T>(url: string) {
  const [result, set] = useState<{ url: string; value: T }>();
  useEffect(() => {
    set(undefined);
    if (!url) return;
    const c = new AbortController();
    async function read() {
      try {
        const r = await fetch(url, { signal: c.signal });
        if (!r.ok) throw Error();
        const value = await r.json();
        if (!c.signal.aborted) set({ url, value });
      } catch {
        if (!c.signal.aborted) set(undefined);
      }
    }
    read();
    const timer = setInterval(read, 60000);
    return () => {
      clearInterval(timer);
      c.abort();
    };
  }, [url]);
  return result?.url === url ? result.value : undefined;
}
export function useFeed(enabled: boolean) {
  return useReport<{
    feed: { latest_close?: string; status: string; tick_time?: string };
  }>(enabled ? "/api/ops" : "")?.feed;
}
export function ResearchGuide({
  cutoff,
  strict,
}: {
  cutoff?: number;
  strict: boolean;
}) {
  const feed = useFeed(strict);
  const data = useReport<Data>(strict ? "/api/ml/forward" : "");
  const review = data?.checkpoints?.find((q) => q.n === 50);
  return (
    <section className="guide18">
      <h2>Will gold rise, fall or stay near its closing price?</h2>
      <p>
        Strict M15 study · Four consecutive bars (one hour). UP above +0.05%,
        DOWN below −0.05%, NEUTRAL between those thresholds, including both
        boundaries. Returns exclude costs.
      </p>
      <p>
        <b>Development</b> · Chronological walk-forward comparisons of logistic
        regression, Random Forest and Extra Trees against simple baselines.
        Frozen feature snapshot through{" "}
        {cutoff ? new Date(cutoff * 1000).toISOString() : "unavailable"}.{" "}
        {strict && (
          <>
            Canonical M1 close · {feed?.latest_close || "checking…"}. New
            candles do not change the frozen study.
          </>
        )}
      </p>
      <p>
        <b>Forward testing</b> · Each model issues one forecast at the same
        origin, before the outcome arrives. Deployment stays blocked until
        independent evidence spans enough days and regimes and shows a
        consistent advantage over class frequency.
      </p>
      {strict ? (
        data?.outcomes ? (
          <>
            <div className="counts18">
              {[
                [data.forecasts, "individual model forecasts"],
                [data.issued, "origins · unique forecast times"],
                [
                  data.outcomes.RESOLVED ?? 0,
                  "resolved origins · outcome observed",
                ],
              ].map(([v, k]) => (
                <div key={k}>
                  <strong>{v}</strong> {k}
                </div>
              ))}
            </div>
            {review && (
              <details>
                <summary>
                  Prospective review · first {review.n} resolved origins only
                </summary>
                <div className="matrix18">
                  <table>
                    <thead>
                      <tr>
                        <th>Model</th>
                        <th>Accuracy ↑</th>
                        <th>Macro F1 ↑</th>
                        <th>Log loss ↓</th>
                        <th>Calibration error ↓</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(review.models).map(([k, m]) => (
                        <tr key={k}>
                          <td>{k}</td>
                          {[m.accuracy, m.macro, m.loss, m.ece].map((v, i) => (
                            <td key={i}>
                              {v == null ? (
                                "—"
                              ) : (
                                <>
                                  <meter
                                    value={v}
                                    max={
                                      i === 2
                                        ? Math.max(
                                            1,
                                            ...Object.values(review.models).map(
                                              (x) => x.loss,
                                            ),
                                          )
                                        : 1
                                    }
                                  />{" "}
                                  {v.toFixed(3)}
                                </>
                              )}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            )}
            <a href="#forward">
              View authorized confusion matrices and calibration bins →
            </a>
          </>
        ) : (
          <p>Forward counts unavailable or loading</p>
        )
      ) : (
        <p>Strict prospective results withheld in research mode.</p>
      )}
    </section>
  );
}
