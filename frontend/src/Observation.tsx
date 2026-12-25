import { useEffect, useState } from "react";
type Session = {
  active: boolean;
  owned: boolean;
  awake: boolean;
  start?: number;
  counts?: Record<string, number>;
  expected?: number;
  total?: number;
  power: string;
  sleep: [number, number][];
};
export default function Observation({
  lifetime,
}: {
  lifetime: {
    [key: string]: unknown;
    issued?: unknown;
    opportunities?: unknown;
    issuer?: unknown;
    review?: unknown;
  };
}) {
  const [d, set] = useState<Session>(),
    [error, warn] = useState(""),
    [busy, wait] = useState(false);
  async function refresh(action?: string) {
    try {
      const r = await fetch("/api/observation" + (action ? "/" + action : ""), {
        method: action ? "POST" : "GET",
        headers: { "X-Aurum-Action": "observation" },
        cache: "no-store",
      });
      if (!r.ok) throw Error((await r.json()).detail || "Unavailable");
      set(await r.json());
      warn("");
    } catch (e) {
      warn(String(e));
    }
  }
  useEffect(() => {
    void refresh();
    const t = setInterval(() => void refresh(), 15000);
    return () => clearInterval(t);
  }, []);
  const stats = (n: number, t: number) =>
    t
      ? n + " / " + t + " · " + ((100 * n) / t).toFixed(1) + "%"
      : "No recorded opportunities";
  return (
    <section>
      <h2>
        Observation Session Mode ·{" "}
        {d ? (d.active ? "Active" : "Inactive") : "Unknown"}
      </h2>
      <p>
        {d?.power} ·{" "}
        {d?.awake ? "Idle sleep prevention requested" : "Normal power policy"} ·
        Closing the lid can still interrupt collection.
      </p>
      <p>
        Lifetime{" "}
        {stats(Number(lifetime.issued), Number(lifetime.opportunities))} ·
        Issuer {String(lifetime.issuer ?? "unknown")} · Review{" "}
        {String(lifetime.review ?? "unknown")}
      </p>
      {d?.start && (
        <p>
          Started {new Date(d.start * 1000).toISOString()} ·{" "}
          {Math.floor(Date.now() / 1000 - d.start)} s · Session{" "}
          {stats(d.counts?.ISSUED ?? 0, d.expected ?? 0)} expected · {d.total ?? 0} logged · Late{" "}
          {d.counts?.LATE ?? 0} · Missed {d.counts?.MISSED ?? 0}
        </p>
      )}
      <p>
        Session denominator includes stored M15 origins only. Missing source bars can
        suppress an opportunity.
      </p>
      <button
        disabled={busy || !d || (d.active && !d.owned)}
        onClick={async () => {
          wait(true);
          await refresh(d?.owned ? "stop" : "start");
          wait(false);
        }}
      >
        {d?.owned
          ? "Stop observation"
          : d?.active
            ? "Managed in terminal"
            : "Start observation"}
      </button>
      <p role="status">
        {error ||
          "Only temporary idle sleep prevention changes. Existing workers keep running."}
      </p>
      <details>
        <summary>Recent sleep intervals · last local audit</summary>
        {d?.sleep?.length
          ? d.sleep.map(([a, b]) => (
              <p key={a}>
                {new Date(a * 1000).toISOString()} · {b - a}s
              </p>
            ))
          : "No imported sleep evidence"}
      </details>
    </section>
  );
}
