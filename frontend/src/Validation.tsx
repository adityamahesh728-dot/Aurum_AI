import { useState, useRef } from "react";
import type { Snapshot } from "./intelligenceTypes";
const partial = "PARTIALLY VERIFIED",
  pending = "PENDING HUMAN REVIEW",
  insufficient = "INSUFFICIENT EVIDENCE";
const audit = [
  [
    "Technical indicators",
    partial,
    275,
    "Synthetic prices · scalar reference",
    "Two signal modes · tolerance 1e-7",
    "VWAP unavailable. Native parity separate.",
    "INDICATOR_VALIDATION.md",
  ],
  [
    "Pattern detection",
    pending,
    43,
    "Synthetic detector families",
    "42/43 price translations stable. Spinning top failed at threshold.",
    "No independent real market accuracy",
    "PATTERN_INDEPENDENT_VALIDATION.md",
  ],
  [
    "Support and resistance",
    insufficient,
    13,
    "Stored M15 · matched pairs",
    "Four-bar signed movement by score group",
    "Retrospective sample. Sparse strata.",
    "INDEPENDENT_ENGINEERING_AUDIT.md",
  ],
  [
    "Market structure",
    partial,
    110,
    "Synthetic M1 · prefix replay",
    "Compare event history after append",
    "Liquidity intent unobservable",
    "MARKET_STRUCTURE_AUDIT.md",
  ],
  [
    "Assistant",
    partial,
    205,
    "Fixed questions · replay and controlled states",
    "165 exact intent matches",
    "41 prompts crossed with five frames",
    "ASSISTANT_INDEPENDENT_EVALUATION.md",
  ],
  [
    "ML readiness",
    "BLOCKED",
    1,
    "Frozen S8.4.1 · digest check",
    "Identity and split checks",
    "No model approval",
    "ML_VALIDATION_AUDIT.md",
  ],
  [
    "Forward reliability",
    "FAILED",
    57,
    "Ledger origins 50–106",
    "15 issued by original rules",
    "Selected observations. Causes partially unresolved.",
    "FORWARD_RELIABILITY_AUDIT.md",
  ],
  [
    "Backtest accounting",
    partial,
    132,
    "Synthetic long and short paths",
    "Compare gap, stop and target ordering",
    "Historical costs remain assumptions",
    "BACKTEST_ACCOUNTING_AUDIT.md",
  ],
  [
    "Data integrity",
    partial,
    3,
    "PostgreSQL M15 replay",
    "Match SQL close and ingestion cutoffs",
    "No complete tick-to-browser trace",
    "INDEPENDENT_ENGINEERING_AUDIT.md",
  ],
  [
    "Endurance",
    "FAILED",
    360,
    "Phase 13 interrupted run",
    "Inspect all scheduled samples",
    "New tests recorded separately in data/ops12",
    "PROJECT_LIMITATIONS.md",
  ],
  [
    "Human validation",
    pending,
    0,
    "Local consent only",
    "Timed tasks and blind annotation",
    "No participants in baseline",
    "HUMAN_EVALUATION_PROTOCOL.md",
  ],
].map(([area, status, n, source, method, limit, evidence]) => ({
  area,
  status,
  n,
  source,
  method,
  limit,
  evidence,
  version: "12ac382 · audit 14.1",
  reviewedUTC: "2026-12-24T11:45:00Z",
}));
function download(name: string, data: unknown, csv = false) {
  const body = csv
    ? [
        Object.keys(audit[0]).join(","),
        ...audit.map((row) =>
          Object.values(row)
            .map((x) => '"' + String(x).replaceAll('"', '""') + '"')
            .join(","),
        ),
      ].join("\n")
    : JSON.stringify(data, null, 2);
  const a = document.createElement("a");
  a.download = name;
  a.href = URL.createObjectURL(
    new Blob([body], { type: csv ? "text/csv" : "application/json" }),
  );
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const labels = [
  "Pattern present",
  "Pattern absent",
  "Ambiguous",
  "Incorrect boundaries",
  "Incorrect classification",
];
const key = "aurum.validation14.";
const tasks = [
  "Identify technical trend",
  "Nearest support lower edge",
  "Nearest resistance upper edge",
  "Identify active pattern",
  "Which frames oppose the selected structural direction?",
  "Name the first blocked rule",
  "Is the displayed feed warning stale?",
  "What invalidates the first scenario?",
];
function Study() {
  const [consent, allow] = useState(false),
    [id, setId] = useState(""),
    [mode, setMode] = useState("blind"),
    [index, select] = useState(0),
    [snapshot, set] = useState<Snapshot>(),
    [msg, say] = useState(""),
    [busy, wait] = useState(false);
  const start = useRef(0),
    answerTime = useRef(0),
    clicks = useRef(0);
  const blind = mode === "blind";
  async function open() {
    wait(true);
    say("");
    set(undefined);
    try {
      const t = 1798044420 - (blind ? index * 900 : 0);
      const response = await fetch(
        "/api/workspace?frame=M15&mode=strict&as_of=" + t,
      );
      if (!response.ok) throw Error();
      const d: Snapshot = await response.json();
      if (
        d.as_of !== t ||
        d.status !== "HISTORICAL" ||
        d.mode !== "strict" ||
        d.frame !== "M15" ||
        !d.bars.length ||
        d.bars.some((b) => !Number.isFinite(b.end) || b.end > t)
      )
        throw Error();
      clicks.current = 0;
      answerTime.current = 0;
      set(d);
      start.current = performance.now();
    } catch {
      say("Eligible replay unavailable. No result recorded.");
    } finally {
      wait(false);
    }
  }
  const bars = snapshot?.bars.slice(-48) ?? [],
    lo = Math.min(...bars.map((b) => b.low)),
    hi = Math.max(...bars.map((b) => b.high)),
    y = (v: number) => 155 - (150 * (v - lo)) / (hi - lo || 1);
  const m = snapshot?.matrix.find((x) => x.frame === "M15");
  const levels = (role: string) =>
    snapshot?.levels
      .filter((z) => z.role === role)
      .sort((a, b) => a.distance - b.distance)[0];
  const expected = [
    m?.technical.trend,
    levels("support")?.lower,
    levels("resistance")?.upper,
    m?.pattern?.name,
    snapshot?.matrix
      .filter((r) => m?.direction && r.direction === -m.direction && !r.late)
      .map((x) => x.frame)
      .join(" ") || "None",
    snapshot?.comparison.find((r) => r.status !== "Conditions satisfied")?.name,
    "Yes",
    snapshot?.scenarios[0]?.invalidation,
  ].map((x) => String(x ?? "Unavailable"));
  return (
    <section>
      <h2>Independent review</h2>
      <p>
        Anonymous, local browser storage only. Avoid identifying text. You may
        cancel before saving.
      </p>
      <label>
        <input
          type="checkbox"
          checked={consent}
          disabled={busy}
          onChange={(e) => {
            allow(e.target.checked);
            set(undefined);
            say("");
          }}
        />
        I consent to recording my responses locally
      </label>
      {consent && !snapshot && (
        <>
          <label>
            Participant code
            <input
              maxLength={24}
              disabled={busy}
              value={id}
              onChange={(e) => setId(e.target.value)}
            />
          </label>
          <select
            aria-label="Study"
            value={mode}
            disabled={busy}
            onChange={(e) => {
              setMode(e.target.value);
              select(0);
            }}
          >
            <option value="blind">Blind annotation</option>
            <option value="guided">Timed task</option>
          </select>
          <select
            aria-label="Example or task"
            value={index}
            disabled={busy}
            style={{ maxWidth: "100%" }}
            onChange={(e) => select(+e.target.value)}
          >
            {(blind
              ? Array.from({ length: 16 }, (_, i) => "Example " + (i + 1))
              : tasks
            ).map((t, i) => (
              <option key={t} value={i}>
                {t}
              </option>
            ))}
          </select>
          <button disabled={busy || !id.trim()} onClick={open}>
            Begin
          </button>
        </>
      )}
      {snapshot && consent && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const data = new FormData(e.currentTarget),
              response = String(data.get("response")).trim();
            if (!response) return;
            const result = {
              id,
              mode,
              index,
              cutoff: snapshot.as_of,
              response,
              correct: blind
                ? null
                : response.toLowerCase() === expected[index].toLowerCase(),
              evidenceId: snapshot.snapshot_id,
              group: data.get("group"),
              clarity: data.get("clarity"),
              confidence: data.get("confidence"),
              difficulty: data.get("difficulty"),
              feedback: data.get("feedback"),
              clicks: clicks.current,
              elapsedMs: Math.round(
                (answerTime.current || performance.now()) - start.current,
              ),
              utc: new Date().toISOString(),
            };
            try {
              localStorage.setItem(
                key + mode + "." + crypto.randomUUID(),
                JSON.stringify(result),
              );
              set(undefined);
              say("Saved locally");
            } catch {
              say("Storage unavailable. Response was not saved.");
            }
          }}
        >
          <b>{blind ? "Classify the visible formation" : tasks[index]}</b>
          <p>
            Historical · strict M15 ·{" "}
            {new Date(snapshot.as_of * 1000).toISOString()}
          </p>
          <svg
            viewBox="0 0 480 160"
            role="img"
            aria-label="Completed candles only"
          >
            {bars.map((b, i) => (
              <g
                key={b.time}
                stroke={b.close >= b.open ? "#79dbc2" : "#ff837c"}
              >
                <path
                  d={"M" + (i * 10 + 4) + " " + y(b.low) + "V" + y(b.high)}
                />
                <path
                  strokeWidth={6}
                  d={"M" + (i * 10 + 4) + " " + y(b.open) + "V" + y(b.close)}
                />
              </g>
            ))}
          </svg>
          {!blind && (
            <div onClick={() => clicks.current++}>
              <p>
                Trend · {expected[0]} · Pattern · {expected[3]}
              </p>
              <p>
                Support · {expected[1]} · Resistance · {expected[2]}
              </p>
              {index === 6 && <p>Controlled stale fixture · disconnected</p>}
              <details>
                <summary>Structure by frame</summary>
                {snapshot.matrix.map((r) => (
                  <p key={r.frame}>
                    {r.frame} · {r.late ? "Unavailable" : r.direction}
                  </p>
                ))}
              </details>
              <details>
                <summary>Strategy conditions</summary>
                {snapshot.comparison.map((r) => (
                  <p key={r.id + r.side}>
                    {r.name} · {r.status}
                  </p>
                ))}
              </details>
              <details>
                <summary>Scenario invalidation</summary>
                {expected[7]}
              </details>
              <small>
                Use exact displayed text, space-separated frames, None,
                Unavailable or Yes / No.
              </small>
            </div>
          )}
          <label>
            Response
            {blind ? (
              <select
                onChange={() => (answerTime.current = performance.now())}
                name="response"
                required
                defaultValue=""
              >
                <option disabled value="">
                  Choose label
                </option>
                {labels.map((l) => (
                  <option key={l}>{l}</option>
                ))}
              </select>
            ) : (
              <input
                onChange={() => (answerTime.current = performance.now())}
                name="response"
                required
              />
            )}
          </label>
          <label>
            Difficulty 1–5
            <select name="difficulty" required defaultValue="">
              <option disabled value="">
                Choose
              </option>
              {[1, 2, 3, 4, 5].map((i) => (
                <option key={i}>{i}</option>
              ))}
            </select>
          </label>
          <label>
            Participant group
            <select name="group">
              <option>Prefer not to say</option>
              <option>Beginner</option>
              <option>Experienced</option>
              <option>Engineering student</option>
            </select>
          </label>
          <label>
            Evidence clarity (1–5)
            <input type="number" min={1} max={5} name="clarity" />
          </label>
          <label>
            Answer confidence (1–5)
            <input type="number" min={1} max={5} name="confidence" />
          </label>
          <label>
            Optional feedback
            <input name="feedback" maxLength={300} />
          </label>
          <button>Save response</button>
          <button type="button" onClick={() => set(undefined)}>
            Cancel
          </button>
        </form>
      )}
      <p role="status">{msg}</p>
      {consent && (
        <button
          onClick={() =>
            download(
              "local-responses.json",
              Object.keys(localStorage)
                .filter((k) => k.startsWith(key))
                .map((k) => JSON.parse(localStorage.getItem(k)!))
                .filter((x) => x.id === id),
            )
          }
        >
          Export responses for this participant
        </button>
      )}
    </section>
  );
}
export default function Validation() {
  return (
    <div className="ops">
      <main>
        <small>AURUM / INDEPENDENT REVIEW · 14.1</small>
        <h1>Validation Centre</h1>
        <p>
          Frozen engineering review · 24 December 2026 UTC · counts use
          different units. <a href="#health">Current operations ↗</a>
        </p>
        <button onClick={() => download("audit.json", audit)}>
          Download JSON
        </button>
        <button onClick={() => download("audit.csv", audit, true)}>
          Download CSV
        </button>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit,minmax(min(310px,100%),1fr))",
            gap: 12,
          }}
        >
          {audit.map((r) => (
            <section key={r.area} style={{ margin: 0 }}>
              <small
                style={{
                  color: r.status === "FAILED" ? "#ff948a" : "var(--gold)",
                }}
              >
                {r.status}
              </small>
              <h2>{r.area}</h2>
              {r.method}
              <p>
                {r.source} · n = {r.n}
              </p>
              <p>{r.limit}</p>
              <details>
                <summary>Evidence</summary>
                {r.evidence}
                <p>
                  {r.version} · {r.reviewedUTC}
                </p>
              </details>
            </section>
          ))}
        </div>
        <Study />
      </main>
    </div>
  );
}
