import { useEffect, useState } from "react";

type Report = {
  last_import: string | null;
  duplicates: number;
  stored_duplicates: number;
  missing: number;
  through: string;
  exporter: string;
  native: boolean;
  frames: Record<string, number>;
};

export function Reliability({
  feed,
  age,
  database,
}: {
  feed?: string;
  age?: number;
  database?: string;
}) {
  const [report, set] = useState<Report>();
  const [error, fail] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    let timer: number;
    async function refresh() {
      try {
        const r = await fetch("/api/reliability", {
          signal: AbortSignal.any([
            controller.signal,
            AbortSignal.timeout(8000),
          ]),
        });
        if (!r.ok) throw Error();
        set(await r.json());
        fail(false);
      } catch {
        if (!controller.signal.aborted) {
          set(undefined);
          fail(true);
        }
      } finally {
        if (!controller.signal.aborted)
          timer = window.setTimeout(refresh, 10000);
      }
    }
    void refresh();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, []);
  const utc = (s: string) =>
    new Date(s).toISOString().slice(0, 19).replace("T", " ") + " UTC";
  const items = {
    "Feed health": feed,
    "Tick latency": age == null ? null : age + " s",
    Database: database,
    Exporter: report?.exporter,
    "Last M1 insertion": report?.last_import ? utc(report.last_import) : null,
    "Missing M1 · 24h": report?.missing,
    "Duplicate rows stored": report?.stored_duplicates,
    "Duplicate inputs skipped": report?.duplicates,
    "Forming source": report
      ? report.native
        ? "Native M1"
        : "No current native bar"
      : null,
  };
  return (
    <section className="mt-5 p-5" aria-label="Data reliability">
      <small>Data reliability</small>
      {error && <p role="alert">Reliability checks unavailable</p>}
      <dl className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 my-4">
        {Object.entries(items).map(([k, v]) => (
          <div key={k}>
            <dt className="text-zinc-400 text-sm">{k}</dt>
            <dd className="mt-1 font-medium">{v ?? "—"}</dd>
          </div>
        ))}
      </dl>
      <div className="flex flex-wrap gap-3">
        {Object.entries(report?.frames ?? {}).map(([k, n]) => (
          <span className="text-amber-200" key={k}>
            {k} · {n ? n.toLocaleString() : "Unavailable"}
          </span>
        ))}
        <span>D1 · Withheld</span>
      </div>
      <p className="mt-3">
        Closed candles only. Missing minutes use the configured schedule
        {report ? " up to " + utc(report.through) : ""}, allowing one minute for
        publication. Session exceptions remain under review.
      </p>
    </section>
  );
}
