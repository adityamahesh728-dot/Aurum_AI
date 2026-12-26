import AgentActivity from "./AgentActivity";
import { lazy, Suspense, useEffect, useState, useRef } from "react";
import { type Snapshot, type Level, fmt } from "./intelligenceTypes";
const Journal = lazy(() => import("./Journal"));
type Props = {
  d: Snapshot;
  current: boolean;
  advanced: boolean;
  focus: (n: number, label: string) => void;
  ask: (prompt: string, rule?: string) => void;
};
export type Prompt = { prompt: string; rule?: string; level?: Level };
const utc = (n: number) =>
  new Date(n * 1000).toISOString().slice(0, 19).replace("T", " ");
export function Clock({
  age,
  connected,
}: {
  age?: number;
  connected?: boolean;
}) {
  const [t, set] = useState(new Date());
  useEffect(() => {
    const i = setInterval(() => set(new Date()), 1000);
    return () => clearInterval(i);
  }, []);
  return (
    <div className="clock13">
      <span>
        {t.toISOString().slice(11, 19)} UTC · {t.toLocaleTimeString()} local
      </span>
      <span>
        Broker{" "}
        {connected == null
          ? "unknown"
          : connected
            ? "connected"
            : "disconnected"}{" "}
        · Quote age{" "}
        {age == null
          ? "unknown"
          : age >= 3600
            ? Math.floor(age / 3600) +
              "h " +
              Math.floor((age % 3600) / 60) +
              "m"
            : age >= 60
              ? Math.floor(age / 60) + "m " + Math.floor(age % 60) + "s"
              : Math.floor(age) + "s"}
      </span>
    </div>
  );
}
type Reply = {
  summary: string;
  context: Record<string, unknown>;
  as_of: number;
  evidence: { id: string; title: string; record: string; value: unknown }[];
};
export function Ask({
  d,
  selection,
  close,
}: {
  d: Snapshot;
  selection: Prompt;
  close: () => void;
}) {
  const [question, type] = useState(selection.prompt),
    [reply, set] = useState<Reply>(),
    [message, status] = useState("");
  const ctl = useRef<AbortController | null>(null);
  async function send(q: string) {
    ctl.current?.abort();
    const c = new AbortController();
    ctl.current = c;
    status("Checking evidence…");
    const context = {
      ...reply?.context,
      frame: d.frame,
      mode: d.mode,
      cutoff: d.status === "HISTORICAL" ? d.as_of : null,
      ...(selection.rule ? { strategy: selection.rule } : {}),
      ...(selection.level
        ? { reference: selection.level.id, role: selection.level.role }
        : {}),
    };
    try {
      const r = await fetch("/api/assistant", {
        method: "POST",
        signal: c.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q, context }),
      });
      const x = await r.json();
      if (!r.ok)
        throw Error(typeof x.detail === "string" ? x.detail : "Check question");
      if (
        x.context.frame !== d.frame ||
        x.context.mode !== d.mode ||
        x.context.cutoff !== context.cutoff
      )
        throw Error(
          "Change the chart controls first to keep evidence aligned.",
        );
      if (!c.signal.aborted) {
        if (
          x.snapshot_id &&
          d.snapshot_id &&
          x.snapshot_id !== d.snapshot_id &&
          d.status === "HISTORICAL"
        )
          throw Error(
            "Replay evidence differs. Refresh the chart before comparing.",
          );
        set(x);
        type("");
        status(
          x.snapshot_id && d.snapshot_id && x.snapshot_id !== d.snapshot_id
            ? "Different capture. Compare timestamps before using this answer."
            : "",
        );
      }
    } catch (e) {
      if (!c.signal.aborted) status(String(e));
    }
  }
  useEffect(() => {
    if (selection.prompt) send(selection.prompt);
    return () => ctl.current?.abort();
  }, []);
  return (
    <div
      role="dialog"
      aria-label="Contextual assistant"
      className="ask13"
      onKeyDown={(e) => {
        if (e.key === "Escape") close();
      }}
    >
      <div className="strip13">
        <strong>Ask AURUM</strong>
        <button onClick={close}>Close ×</button>
      </div>
      <p>
        {d.frame} · {d.mode} ·{" "}
        {d.status === "HISTORICAL"
          ? utc(d.as_of) + " UTC"
          : "Refreshed evidence"}{" "}
        · Deterministic
      </p>
      {selection.level && (
        <p>
          {selection.level.id} · {selection.level.invalidation}
        </p>
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(question);
        }}
      >
        <input
          autoFocus
          required
          maxLength={400}
          aria-label="Chart question"
          placeholder="Ask about this chart"
          value={question}
          onChange={(e) => type(e.target.value)}
        />
        <button>Ask</button>
      </form>
      <p role="status">{message}</p>
      {reply && (
        <>
          <p>{utc(reply.as_of)} UTC</p>
          <strong>{reply.summary}</strong>
          {reply.evidence.map((x) => (
            <details key={x.id}>
              <summary>
                [{x.id}] {x.title}
              </summary>
              <p>{x.record}</p>
              <pre>{JSON.stringify(x.value, null, 2)}</pre>
            </details>
          ))}
        </>
      )}
      <a href="#assistant">Full assistant ↗</a>
    </div>
  );
}
export function Narrative({ d, ask, current, advanced }: Props) {
  const m = d.matrix.find((x) => x.frame === d.frame)!,
    f = d.families;
  const split = f.up.length > 0 && f.down.length > 0;
  return (
    <div className="ic-brief">
      <AgentActivity
        context={{
          frame: d.frame,
          mode: d.mode,
          cutoff: d.status === "HISTORICAL" ? d.as_of : null,
        }}
        advanced={advanced}
      />
      <strong>
        {!current
          ? "No eligible current analysis. " +
            (d.latest
              ? "Last " + d.frame + " close was " + fmt(d.latest.close) + ". "
              : "") +
            "Structure cannot be confirmed."
          : d.brief.summary}
      </strong>
      {!current && (
        <p className="amber">
          Historical readings only ·{" "}
          {d.latest?.end ? utc(d.latest.end) + " UTC" : "close unavailable"}
        </p>
      )}
      {current && <p>Change · {d.brief.observations[1]}</p>}
      {advanced && d.snapshot_id && (
        <details>
          <summary>Snapshot provenance</summary>
          <p>{d.snapshot_id}</p>
          {d.candle_audit && (
            <p>
              {d.candle_audit.version} · independent body check ·{" "}
              {d.candle_audit.name ?? "No matching doji or spinning top"} ·{" "}
              {d.candle_audit.body_ticks}/{d.candle_audit.range_ticks} ticks.
              Strategy features retain P5.1.
            </p>
          )}
        </details>
      )}
      {m.technical.trend && (
        <small title="ADX describes trend strength independently of direction">
          Strength · {m.technical.strength || "Unavailable"} · ADX{" "}
          {fmt(m.values.adx)}
        </small>
      )}
      <p>
        {m.technical.trend ? m.technical.trend + " trend" : "Trend unavailable"}{" "}
        · {m.technical.momentum || "Unknown"} momentum ·{" "}
        {m.volatility || "Unknown"} volatility
      </p>
      <p className="amber">
        {split
          ? "Mixed evidence · " +
            f.up.join(", ") +
            " ↑ / " +
            f.down.join(", ") +
            " ↓"
          : d.brief.conflicts?.join(" · ") ||
            "No opposing direction in the available observations"}
      </p>
      <p>
        {m.pattern
          ? m.pattern.name + " · " + m.pattern.state
          : "No active pattern"}{" "}
        · {m.latest?.kind || "No confirmed break"}
      </p>
      <p>
        {current
          ? f.eligible.length
            ? f.eligible.length +
              (f.eligible.length === 1 ? " rule match" : " rule matches") +
              " · unvalidated"
            : "No eligible setup"
          : "NO TRADE · check feed and candle freshness (" +
            d.status +
            " at snapshot)"}
      </p>
      <details open={advanced}>
        <summary>Why · confirmation and limits</summary>
        {d.brief.observations.map((x) => (
          <p key={x}>{x}</p>
        ))}
        <p>{d.brief.conflicts?.join(" · ")}</p>
        <p>
          {current && d.brief.monitor.length
            ? d.brief.monitor.join(" / ")
            : "Continuation evidence incomplete"}
        </p>
        <p>{d.brief.invalid.join(" / ")}</p>
        <p>
          {m.technical.reason} {d.warnings.join(" · ")} · News unavailable
        </p>
      </details>
      {m.pattern && (
        <details>
          <summary>Pattern evidence · {m.pattern.name}</summary>
          <p>
            {m.pattern.id} · {m.pattern.state} ·{" "}
            {m.pattern.levels.map(fmt).join(" / ")}
          </p>
        </details>
      )}
      <div className="strip13">
        <button onClick={() => ask("Explain trend and structure")}>
          Explain trend
        </button>
        <button onClick={() => ask("Which patterns are forming?")}>
          Pattern
        </button>
      </div>
    </div>
  );
}
function Compare({ d, current, focus, ask }: Props) {
  const [group, choose] = useState(""),
    [side, filter] = useState(0);
  const visible = d.comparison.filter(
    (r) =>
      (!side || r.side === side) &&
      (!group || r.status === group || d.study[r.id]?.category === group),
  );
  return (
    <>
      <p>
        Current rule agreement is independent of historical profitability.
        R10.1.0 combines both directions per rule. No validated edge. Replay and
        research exclude this study.
      </p>
      <div className="strip13">
        <select
          aria-label="Rule group"
          onChange={(e) => choose(e.target.value)}
        >
          <option value="">All rule states</option>
          {[
            ...new Set([
              ...d.comparison.map((r) => r.status),
              ...Object.values(d.study).map((h) => h.category),
            ]),
          ].map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
        <select
          aria-label="Direction"
          onChange={(e) => filter(+e.target.value)}
        >
          <option value="0">Both hypotheses</option>
          <option value="1">Bullish</option>
          <option value="-1">Bearish</option>
        </select>
        <a href="#strategies">Strategy Intelligence ↗</a>
      </div>
      {visible.map((r) => {
        const h = d.study[r.id];
        return (
          <details key={r.id + r.side}>
            <summary>
              {r.name} {r.side === 1 ? "↑" : "↓"} ·{" "}
              {current ? r.status : "Data quality blocked"} ·{" "}
              {h?.category || "Study unavailable"}
            </summary>
            <p>
              {r.explanation} · Rule score {r.score} points, no probability
              implied
            </p>
            <p>
              Matched · {r.passed.join(", ") || "None"} / Missing ·{" "}
              {r.missing.join(", ") || "None listed"}
            </p>
            <p>
              Confirmation · {r.trigger.join(", ")} · Invalidation{" "}
              {fmt(r.invalidation)} · {r.risks.join(" · ")}{" "}
              {r.contradictions.join(" · ")}
            </p>
            {h && (
              <p>
                {h.closed} closed · Net expectancy {fmt(h.expectancy)} R ·
                Bootstrap interval{" "}
                {h.ci?.expectancy?.map(fmt).join(" to ") || "unavailable"} ·
                Mean modeled cost {fmt(h.meanCostR)} R · Gross {fmt(h.grossR)} R
                → net {fmt(h.total)} R
              </p>
            )}
            <div className="strip13">
              {r.boundary != null && (
                <button onClick={() => focus(r.boundary!, r.name)}>
                  Chart boundary
                </button>
              )}
              <button
                onClick={() =>
                  ask("Explain this strategy and missing rules", r.id)
                }
              >
                Explain rule
              </button>
              {h && (
                <button
                  onClick={() =>
                    ask("How did this strategy perform historically?", r.id)
                  }
                >
                  Historical evidence
                </button>
              )}
            </div>
          </details>
        );
      })}
    </>
  );
}
type Delta = {
  id: string;
  at: number;
  before: unknown;
  after: unknown;
  why: string;
  level?: number;
};
function Changes({ d, focus, ask }: Props) {
  const [windowSize, choose] = useState("15"),
    [result, set] = useState<{
      rows: Delta[];
      start: number;
      partial: boolean;
    }>(),
    [error, fail] = useState("");
  useEffect(() => {
    const c = new AbortController();
    fail("");
    set(undefined);
    fetch(
      "/api/workspace/changes?" +
        new URLSearchParams({
          frame: d.frame,
          mode: d.mode,
          until: String(d.as_of),
          window: windowSize,
        }),
      { signal: c.signal },
    )
      .then((r) => r.json())
      .then((x) => {
        if (!x.rows) throw Error(x.detail || "Unavailable");
        if (!c.signal.aborted) set(x);
      })
      .catch((e) => {
        if (!c.signal.aborted) fail(String(e));
      });
    return () => c.abort();
  }, [windowSize, d]);
  return (
    <>
      <div className="strip13">
        {["bar", "15", "60", "240"].map((k, i) => (
          <button
            key={k}
            className={windowSize === k ? "picked" : ""}
            onClick={() => choose(k)}
          >
            {["Previous bar", "15 minutes", "1 hour", "4 hours"][i]}
          </button>
        ))}
        <button onClick={() => ask("What changed in the last hour?")}>
          Explain last hour
        </button>
      </div>
      {result ? (
        <>
          <p>
            {utc(result.start)} → {utc(d.as_of)} UTC ·{" "}
            {result.partial ? "Partial event list · " : ""}Endpoint states and
            recorded events. Timestamps mark observation or comparison time.
          </p>
          {result.rows.map((x) => (
            <details key={x.id}>
              <summary>
                {utc(x.at)} · {x.why}
              </summary>
              <p>
                {JSON.stringify(x.before)} → {JSON.stringify(x.after)} · {x.id}
              </p>
              {x.level != null && (
                <button onClick={() => focus(x.level!, x.id)}>
                  Show {fmt(x.level)}
                </button>
              )}
            </details>
          ))}
          {!result.rows.length && <p>No recorded change in this comparison.</p>}
        </>
      ) : (
        <p>{error || "Reconstructing available history…"}</p>
      )}
    </>
  );
}
const scenarios = [
  "Bullish continuation",
  "Bearish continuation",
  "Bullish reversal",
  "Bearish reversal",
  "Range continuation",
  "Breakout failure",
];
function Scenarios({ d, current, focus }: Props) {
  const [i, set] = useState(0),
    s = d.scenarios[i === 4 || i === 5 ? 2 : i % 2];
  const m = d.matrix.find((x) => x.frame === d.frame)!;
  return (
    <>
      <div className="strip13">
        {scenarios.map((name, n) => (
          <button
            className={n === i ? "picked" : ""}
            key={name}
            onClick={() => set(n)}
          >
            {name}
          </button>
        ))}
      </div>
      <p>
        {i === 5
          ? m.latest?.kind === "BOS"
            ? "Break recorded. Check for re-entry."
            : "Prior break unconfirmed."
          : i === 4
            ? m.direction === 0
              ? "No established direction"
              : "Range requires confirmation"
            : m.direction == null
              ? "Structure unavailable"
              : (i < 2 ? 1 : -1) * (i % 2 === 0 ? 1 : -1) === m.direction
                ? "Prior direction supports this hypothesis"
                : "Required prior direction absent"}
      </p>
      {!current || !s?.condition ? (
        <p>
          Insufficient evidence ·{" "}
          {current
            ? s?.missing || "Structural anchors unavailable"
            : "Fresh data required"}
        </p>
      ) : (
        <>
          <p>
            {i === 5
              ? "Requires a previously confirmed break and return inside the anchors. "
              : i === 2 || i === 3
                ? "Requires opposing prior structure and a confirmed shift. "
                : i === 4
                  ? "Requires price to remain between the anchors. "
                  : "Requires an established trend in this direction. "}
            {s.condition}
          </p>
          <p>
            {m.technical.trend} · {s.support} · {s.context}
          </p>
          <p>
            Conflicts · {s.contradiction?.join(" / ") || "None reported"} ·
            Missing · {s.missing}
          </p>
          <p>Invalidation · {s.invalidation}</p>
          {[
            ...new Set(
              [s.condition, s.invalidation].flatMap(
                (x) => x?.match(/\d+\.\d+/g) || [],
              ),
            ),
          ].map((v) => (
            <button key={v} onClick={() => focus(+v, scenarios[i])}>
              Highlight {v}
            </button>
          ))}
        </>
      )}
      <p>
        Related rule families ·{" "}
        {
          [
            "Trend pullback",
            "Momentum continuation",
            "CHoCH reversal",
            "CHoCH reversal",
            "Bollinger reversion",
            "Liquidity sweep reversal",
          ][i]
        }{" "}
        · No matched scenario study. {d.warnings.join(" · ")}
      </p>
    </>
  );
}
export function Desk(props: Props) {
  const [tab, set] = useState(
    location.hash === "#journal" ? "Journal" : "Evidence",
  );
  useEffect(() => {
    if (location.hash === "#journal")
      document.querySelector(".desk13")?.scrollIntoView();
  }, []);
  const { d, advanced, ask, focus } = props,
    f = d.families;
  return (
    <div className="ic-panel desk13">
      <div className="strip13">
        {[
          "Evidence",
          "What changed?",
          "Scenarios",
          "Compare strategies",
          "Journal",
        ].map((k) => (
          <button
            key={k}
            className={tab === k ? "picked" : ""}
            onClick={() => set(k)}
          >
            {k}
          </button>
        ))}
      </div>
      {tab === "Evidence" ? (
        <>
          <p>
            Upward · {f.up.join(", ") || "None"}　 Downward ·{" "}
            {f.down.join(", ") || "None"}　 Strength ·{" "}
            {f.strength || "Unavailable"}　 Volatility ·{" "}
            {f.volatility || "Unavailable"}
          </p>
          <p>
            Structure ↑ {f.frames["1"].join(", ") || "None"} / ↓{" "}
            {f.frames["-1"].join(", ") || "None"} ·{" "}
            {d.brief.conflicts?.join(" / ") || "No reported conflicts"}
          </p>
          <button
            onClick={() =>
              ask("Compare trend and conflicting market structure")
            }
          >
            What contradicts this?
          </button>
          <details open={advanced}>
            <summary>Family rules and structural references</summary>
            <p>
              One trend classification covers related moving averages. Momentum
              uses MACD histogram sign. Structure uses internal swings. Pattern
              requires confirmation. Last sweep is historical context. Nearby
              zones within 0.25 ATR constrain interpretation. Volatility, rule
              matches and timeframe agreement are displayed separately without a
              combined score.
            </p>
            <div className="strip13">
              {d.marks
                .filter((x) =>
                  ["High", "Low", "Sweep", "CHoCH", "BOS"].includes(x.kind),
                )
                .slice(-8)
                .map((x, i) => (
                  <button key={i} onClick={() => focus(x.level, x.kind)}>
                    {x.kind} {fmt(x.level)}
                  </button>
                ))}
            </div>
            <pre>
              {JSON.stringify(
                {
                  families: f,
                  frame: d.matrix.find((m) => m.frame === d.frame),
                  asOfUTC: utc(d.as_of),
                },
                null,
                2,
              )}
            </pre>
          </details>
        </>
      ) : tab === "What changed?" ? (
        <Changes {...props} />
      ) : tab === "Scenarios" ? (
        <Scenarios {...props} />
      ) : tab === "Compare strategies" ? (
        <Compare {...props} />
      ) : (
        <Suspense fallback="Opening journal">
          <Journal d={d} status={props.current ? d.status : "Unavailable"} />
        </Suspense>
      )}
    </div>
  );
}
