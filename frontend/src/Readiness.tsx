import { useEffect, useState } from "react";

type Report = {
  policy: string;
  acquired: number;
  verified: number;
  research: number;
  quarantined: number;
  protected: number;
  first: string;
  last: string;
  audited: string;
  months: Record<string, { acquired: number; verified?: number }>;
  frames: Record<string, number>;
  gaps: { start: string; stop: string; minutes: number; category: string }[];
};
type Studies = {
  frame: string;
  availability: Record<string, { initialized: boolean }>;
};

export function Readiness() {
  const [r, set] = useState<Report>();
  const [matrix, studies] = useState<Studies[]>([]);
  const [error, fail] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    const get = async (path: string) => {
      const res = await fetch("/api/" + path, { signal: controller.signal });
      if (!res.ok) throw Error();
      return res.json();
    };
    get("readiness")
      .then(set)
      .catch(() => {
        if (!controller.signal.aborted) fail(true);
      });
    get("technical/availability?mode=strict")
      .then((x) => studies(x.matrix))
      .catch(() => {});
    return () => controller.abort();
  }, []);
  if (!r)
    return (
      <section className="p-6">
        {error
          ? "Local reconciliation unavailable. Check the broker and run the readiness audit."
          : "Loading archive…"}
      </section>
    );
  const metrics = {
    Acquired: r.acquired,
    "Verified overlap": r.verified,
    "Research only": r.research,
    Quarantined: r.quarantined,
    "Protected subset": r.protected,
  };
  const max = Math.max(...Object.values(r.months).map((x) => x.acquired));
  const types = [...new Set(r.gaps.map((g) => g.category))];
  return (
    <div className="space-y-4">
      <section className="p-5">
        <small>HISTORICAL · {r.policy} · BROKER TIME</small>
        <p className="mt-2">
          {r.first.replace("T", " ")} – {r.last.replace("T", " ")}
        </p>
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 my-5">
          {Object.entries(metrics).map(([key, value]) => (
            <div key={key}>
              <div className="text-zinc-400">{key}</div>
              <em className="text-2xl">{value.toLocaleString()}</em>
            </div>
          ))}
        </div>
        <p className="text-sm text-zinc-400">
          Protected minutes are included in the archive totals. Audit snapshot{" "}
          {r.audited.slice(0, 19).replace("T", " ")} UTC.
        </p>
      </section>
      <section className="p-5">
        <h2>Monthly M1 coverage</h2>
        <p className="text-zinc-400 text-sm my-2">
          Brighter gold indicates more acquired minutes. Each tile shows
          acquired and verified counts. Both endpoint months are partial.
        </p>
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
          {Object.entries(r.months).map(([m, x]) => (
            <div
              key={m}
              className="p-3 rounded-lg"
              style={{
                backgroundColor:
                  "rgba(207,157,57," + (0.04 + (0.39 * x.acquired) / max) + ")",
              }}
            >
              {m}
              <div className="font-semibold text-xl">
                {x.acquired.toLocaleString()}
              </div>
              <div className="text-xs">
                {(x.verified ?? 0).toLocaleString()} verified
              </div>
            </div>
          ))}
        </div>
      </section>
      <div className="grid lg:grid-cols-2 gap-4">
        <section className="p-5">
          <h2>Canonical history · current</h2>
          <p className="text-sm text-zinc-400 my-2">
            Closed candles across all dates · strict indicators initialized
          </p>
          {Object.entries(r.frames).map(([f, n]) => {
            const a = matrix.find((x) => x.frame === f)?.availability;
            return (
              <div
                key={f}
                className="grid grid-cols-3 border-b border-zinc-800 py-2"
              >
                <em>{f}</em>
                {n.toLocaleString()}
                <span>
                  {a
                    ? Object.values(a).filter((x) => x.initialized).length +
                      " / " +
                      Object.keys(a).length
                    : f === "D1"
                      ? "Restricted"
                      : "Unavailable"}
                </span>
              </div>
            );
          })}
        </section>
        <section className="p-5 space-y-3">
          <h2>Session evidence</h2>
          <p>
            European DST mapping · winter +02 observed, summer +03 inferred.
            Historical session hours partially documented.
          </p>
          <p>
            {r.gaps.length} gaps ·{" "}
            {r.gaps.reduce((n, g) => n + g.minutes, 0).toLocaleString()} absent
            wall minutes including closures.
          </p>
          {types.map((t) => (
            <details key={t}>
              <summary className="cursor-pointer text-amber-200">
                {t} · {r.gaps.filter((g) => g.category === t).length}
              </summary>
              <div className="max-h-48 overflow-auto text-xs">
                {r.gaps
                  .filter((g) => g.category === t)
                  .map((g) => (
                    <p className="py-1" key={g.start}>
                      {g.start} → {g.stop} · {g.minutes} min
                    </p>
                  ))}
              </div>
            </details>
          ))}
          <p className="border-t border-zinc-700 pt-3">
            <em>ML training blocked</em> · 0 eligible training records. Preserve
            the sealed holdout.
          </p>
        </section>
      </div>
    </div>
  );
}
