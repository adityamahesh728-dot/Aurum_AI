import Observation from "./Observation";
import { useState, useEffect } from "react";
import "./operations.css";

type Values = Record<string, string | number | boolean | null>;
type Incident = {
  utc: string;
  event: string;
  component: string;
  correlation: string;
  duration_s?: number;
};
type State = {
  state: string;
  at: number;
  version: string;
  git: string;
  issues: Record<string, number>;
  processes: Values[] | string;
  forward: Values & {
    collector: Values;
    outcomes: Values;
    reasons: Values;
    latency: Values;
  };
  diagnostic: Values & { spec: Values };
  feed: Values;
  incidents: Incident[];
  backups: Values[];
  timing: object;
  restarts: Values;
  docker: string;
  postgres: string;
  connections: number;
  database_MB: number;
  disk_GB: number;
  logs_bytes: number;
  memory: string;
  export_age_s: number;
  clock_delta_s: number;
};
const preferences: Record<string, string[]> = {
  intelTheme: ["dark", "light"],
  intelFrame: ["M15", "M1", "M5", "H1", "H4"],
  detail12: ["Simple", "Advanced"],
  intelPreset: [
    "Smart Overview",
    "Clean Chart",
    "Technical Analysis",
    "Price Action",
    "Market Structure and Liquidity",
  ],
  clock12: ["UTC", "Local"],
  age12: ["Seconds", "Minutes"],
  backup12: ["Manual", "Daily reminder", "Weekly reminder"],
  logs12: ["All events", "Incidents only"],
  lens12: ["Deterministic", "Optional local lens"],
};
const labels = [
  "Theme",
  "Default timeframe",
  "Analysis detail",
  "Default chart",
  "Health timestamps",
  "Feed age",
  "Backup preference",
  "Log display",
  "Assistant",
];
const show = (v: unknown) =>
  v == null
    ? "UNKNOWN"
    : typeof v === "number"
      ? Number(v.toFixed(3)).toLocaleString()
      : String(v);
function Grid({ values }: { values?: Record<string, unknown> }) {
  return (
    <div className="opgrid">
      {Object.entries(values || {})
        .filter(
          ([, v]) => v !== undefined && (v === null || typeof v !== "object"),
        )
        .map(([k, v]) => (
          <div key={k}>
            <small>{k.replaceAll("_", " ")}</small>
            <b>{show(v)}</b>
          </div>
        ))}
    </div>
  );
}
export function notifyKey(id: string, now: number) {
  return (
    !!id &&
    localStorage.opsAck !== id &&
    localStorage.opsSent !== id &&
    now - Number(localStorage.opsWhen || 0) > 300000
  );
}
function advisory(d: State) {
  const last = d.backups?.filter((x) => x.status === "VERIFIED").at(-1);
  const days =
    localStorage.backup12 === "Daily reminder"
      ? 1
      : localStorage.backup12 === "Weekly reminder"
        ? 7
        : 0;
  if (!days) return "";
  const stamp = String(last?.name || "").slice(0, 8);
  return !stamp ||
    stamp <
      new Date(Date.now() - days * 86400000)
        .toISOString()
        .slice(0, 10)
        .replaceAll("-", "")
    ? "Backup reminder · run ./backup.sh"
    : "";
}
export default function Operations({ settings }: { settings: boolean }) {
  const [d, set] = useState<State>(),
    [filter, find] = useState(""),
    [rev, update] = useState(0);
  useEffect(() => {
    let active = true,
      timer: number;
    async function refresh() {
      try {
        const r = await fetch("/api/ops", {
          signal: AbortSignal.timeout(6000),
        });
        if (!r.ok) throw Error();
        const x: State = await r.json();
        if (!active) return;
        set(x);
        const item = x.incidents?.[0];
        if (
          item &&
          localStorage.alert12 === "on" &&
          "Notification" in window &&
          Notification.permission === "granted" &&
          notifyKey(item.correlation, Date.now())
        ) {
          new Notification("AURUM operations", {
            body: item.component + " · " + item.event,
            tag: "aurum-ops",
          });
          localStorage.opsSent = item.correlation;
          localStorage.opsWhen = String(Date.now());
        }
      } catch {
        if (active) set(undefined);
      } finally {
        if (active) timer = window.setTimeout(refresh, 15000);
      }
    }
    refresh();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, []);
  const date = (t: number) =>
    localStorage.clock12 === "Local"
      ? new Date(t * 1000).toLocaleString()
      : new Date(t * 1000).toISOString();
  const f = d?.forward,
    c = f?.collector,
    q = d?.feed,
    age = Number(q?.age_seconds);
  return (
    <div className={"ops " + localStorage.intelTheme}>
      <main>
        <div className="opbar">
          <small>OPERATIONS / LOCAL ONLY</small>
          <a href={settings ? "#health" : "#settings"}>
            {settings ? "System Health" : "Settings"} ↗
          </a>
        </div>
        <h1>{settings ? "Settings" : "System Health"}</h1>
        {!settings && d?.forward && (
          <>
            <Observation lifetime={d.forward} />
            <p role="status">
              {d.forward.issuer === "online" &&
              d.forward.review === "online" &&
              q?.status === "LIVE" &&
              c?.worker &&
              c?.collector
                ? "Collection services reporting · eligibility checked at each close"
                : "Collection unavailable or unconfirmed · check feed, issuer and feature workers"}
            </p>
          </>
        )}
        <p>
          {d?.at
            ? date(d.at) + " · v" + d.version + " · " + d.git
            : "No recent supervisor sample · run ./doctor.sh"}
        </p>
        {settings ? (
          <section>
            <h2>Workspace preferences</h2>
            <p>Stored in this browser. Strict analysis remains the default.</p>
            {Object.entries(preferences).map(([k, opts], i) => (
              <label key={k}>
                {labels[i]}
                <select
                  value={localStorage[k] || opts[0]}
                  onChange={(e) => {
                    localStorage[k] = e.target.value;
                    if (k === "intelPreset")
                      localStorage.removeItem("intelLayers");
                    update(rev + 1);
                  }}
                >
                  {opts.map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              </label>
            ))}
            <button
              onClick={async () => {
                localStorage.alert12 =
                  localStorage.alert12 !== "on" &&
                  "Notification" in window &&
                  (await Notification.requestPermission()) === "granted"
                    ? "on"
                    : "off";
                update(rev + 1);
              }}
            >
              Browser notifications · {localStorage.alert12 || "off"}
            </button>
            <p>
              Only while Health or Settings is open. No trade alerts. Backup
              reminders appear in Health. Local lens requires separate runtime
              approval.
            </p>
          </section>
        ) : (
          d?.at && (
            <>
              <div className="opbar">
                <strong>{d.state}</strong>
                <a
                  download="aurum-diagnostics.json"
                  href={
                    "data:application/json," +
                    encodeURIComponent(
                      JSON.stringify(
                        { ...d, diagnostic: d.diagnostic.status },
                        null,
                        2,
                      ),
                    )
                  }
                >
                  Export diagnostics ↓
                </a>
              </div>
              {advisory(d) && <p>{advisory(d)}</p>}
              {Object.entries(d.issues).map(([k, t]) => (
                <p key={k}>
                  ⚠ {k} · since {date(t)} · check ./doctor.sh and
                  TROUBLESHOOTING.md
                </p>
              ))}
              <section>
                <h2>Core services</h2>
                <Grid
                  values={{
                    Backend: "HEALTHY",
                    Frontend: "HEALTHY",
                    PostgreSQL: d.postgres,
                    Docker: d.docker,
                    Exporter:
                      d.export_age_s == null
                        ? "OFFLINE"
                        : d.issues.exporter
                          ? "STALE"
                          : "Recent file",
                    Ingestion: c?.worker,
                    Collector: c?.collector,
                    Issuer: f?.issuer,
                    Review: f?.review,
                    Assistant: "Loaded · unprobed",
                  }}
                />
              </section>
              <section>
                <h2>Market continuity</h2>
                <Grid
                  values={{
                    ...q,
                    age_seconds: undefined as never,
                    "Bid / ask timestamp": q?.tick_time,
                    "Feed age":
                      q?.age_seconds == null
                        ? "UNKNOWN"
                        : localStorage.age12 === "Minutes"
                          ? (age / 60).toFixed(2) + " min"
                          : age.toFixed(1) + " s",
                  }}
                />
                <p>
                  Sample at capture. Gaps count nonconsecutive closes in the
                  last 61 M1 bars, including possible scheduled closures.
                </p>
              </section>
              <section>
                <h2>Forward testing · {f?.version}</h2>
                <Grid
                  values={{
                    ...f,
                    protocol: undefined as never,
                    ...f?.outcomes,
                    ...f?.reasons,
                  }}
                />
                <h3>Collector · separate population</h3>
                <Grid values={c} />
                <h3>Issuance latency · seconds</h3>
                <Grid values={f?.latency} />
                <details>
                  <summary>End-to-end timing and recent origins</summary>
                  <pre>{JSON.stringify(d.timing, null, 2)}</pre>
                </details>
              </section>
              <section>
                <h2>Broker specifications</h2>
                <p>
                  {d.diagnostic.status} · {d.diagnostic.utc} UTC ·{" "}
                  {d.diagnostic.source}
                </p>
                <Grid values={d.diagnostic.spec} />
                <p>
                  Current snapshot only. Contract and tick values are per lot.
                  Commission unverified. Saturday zero-length session ambiguous.
                  Historical simulations retain their frozen assumptions.
                </p>
                <details>
                  <summary>Quote, session seconds and source digest</summary>
                  <pre>{JSON.stringify(d.diagnostic, null, 2)}</pre>
                </details>
              </section>
              <section>
                <h2>Resource use</h2>
                <Grid
                  values={{
                    Disk_GB: d.disk_GB,
                    Database_MB: d.database_MB,
                    Connections: d.connections,
                    Logs_bytes: d.logs_bytes,
                    Memory: d.memory,
                    Clock_delta_s: d.clock_delta_s,
                  }}
                />
                {Array.isArray(d.processes) &&
                  d.processes.map((p) => (
                    <p key={String(p.pid)}>
                      {p.component} · PID {p.pid} · {p.cpu_pct}% CPU ·{" "}
                      {show(p.rss_MB)} MiB · {p.uptime}
                    </p>
                  ))}
                <h3>Managed restarts</h3>
                <pre>{JSON.stringify(d.restarts)}</pre>
              </section>
              <section>
                <h2>Incident history</h2>
                <input
                  placeholder="Search events"
                  value={filter}
                  onChange={(e) => find(e.target.value)}
                />
                {d.incidents
                  .filter(
                    (i) =>
                      (localStorage.logs12 !== "Incidents only" ||
                        i.event !== "started") &&
                      JSON.stringify(i)
                        .toLowerCase()
                        .includes(filter.toLowerCase()),
                  )
                  .map((i) => (
                    <p key={i.correlation}>
                      {i.utc} · {i.component} / {i.event}{" "}
                      {i.duration_s != null ? show(i.duration_s) + " s" : ""}
                    </p>
                  ))}
                {d.incidents.length > 0 && (
                  <button
                    onClick={() => {
                      localStorage.opsAck = d.incidents[0].correlation;
                      update(rev + 1);
                    }}
                  >
                    {localStorage.opsAck === d.incidents[0].correlation
                      ? "Acknowledged"
                      : "Acknowledge latest"}
                  </button>
                )}
              </section>
              <section>
                <h2>Backup history</h2>
                <p>Run ./backup.sh --test-restore to verify a new archive.</p>
                <pre>{JSON.stringify(d.backups, null, 2)}</pre>
              </section>
            </>
          )
        )}
      </main>
    </div>
  );
}
