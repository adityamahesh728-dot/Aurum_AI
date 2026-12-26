import { useEffect, useState, useRef } from "react";
import "./agents.css";
type Event19 = {
  kind: string;
  sender: string;
  recipient: string;
  status: string;
  payload: string;
  timestamp: number;
  refs: string[];
};
type Run = {
  frame: string;
  mode: string;
  cutoff: number | null;
  freshness: string;
  as_of: number;
  elapsed_ms: number;
  style: string;
  snapshot: string;
  answer: string;
  events: Event19[];
  plan: { role: string; objective: string; depends: string[] }[];
  states: Record<string, string>;
  reviews: { verdict: string; reason: string; revise: string[] }[];
  findings: {
    role: string;
    summary: string;
    missing: string[];
    conflicts: string[];
    refs: string[];
  }[];
  evidence: {
    source: string;
    id: string;
    frame: string;
    observed: number;
    data: string;
  }[];
};
const utc = (n: number) =>
  new Date(n * 1000).toISOString().slice(0, 19).replace("T", " ") + " UTC";
const example = "Give me a complete market briefing";
export default function AgentActivity({
  context,
  advanced = false,
  prompt = "",
}: {
  context: {
    frame: string;
    mode: string;
    cutoff?: number | null;
    strategy?: string;
    reference?: string;
  };
  advanced?: boolean;
  prompt?: string;
}) {
  const [text, edit] = useState(prompt || example),
    [result, set] = useState<Run>(),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [asked, record] = useState("");
  const ref = useRef<AbortController | null>(null);
  const scope = JSON.stringify(context);
  useEffect(() => {
    set(undefined);
    fail("");
    wait(false);
    return () => ref.current?.abort();
  }, [scope]);
  async function analyze() {
    if (!text.trim() || busy) return;
    if (
      /password|secret|token|credential|account number|@|\d{12}/i.test(text)
    ) {
      fail("Keep private details out of questions.");
      return;
    }
    const c = new AbortController();
    ref.current = c;
    wait(true);
    fail("");
    record(text);
    set(undefined);
    try {
      const r = await fetch("/api/assistant/agents", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        signal: c.signal,
        body: JSON.stringify({ question: text, advanced, context }),
      });
      const d = await r.json();
      if (!r.ok)
        throw Error(
          typeof d.detail === "string"
            ? d.detail
            : "Unable to verify this request.",
        );
      if (!c.signal.aborted) set(d);
    } catch (e) {
      if (!c.signal.aborted)
        fail(e instanceof Error ? e.message : "Evidence unavailable");
    } finally {
      if (!c.signal.aborted) wait(false);
    }
  }
  return (
    <details className="agents19">
      <summary>Agent Activity</summary>
      <small>
        Local analysis · {context.frame} · {context.mode} ·{" "}
        {context.cutoff ? utc(context.cutoff) : "Fresh capture on request"}
      </small>
      <textarea
        aria-label="Agent question"
        value={text}
        maxLength={400}
        disabled={busy}
        onChange={(e) => edit(e.target.value)}
      />
      <button disabled={busy || !text.trim()} onClick={analyze}>
        Run analysis
      </button>
      {busy && (
        <button
          onClick={() => {
            ref.current?.abort();
            wait(false);
          }}
        >
          Cancel
        </button>
      )}
      {error && <p role="alert">{error}</p>}
      {result && (
        <>
          <p>{asked}</p>
          <small>
            {result.style} · {result.frame} · {result.mode} · {result.freshness}{" "}
            at {utc(result.as_of)} · {result.elapsed_ms} ms
          </small>
          <p className="reply19">{result.answer}</p>
          {result.reviews.map((v, i) => (
            <p key={i}>
              <b>{v.verdict}</b> · {v.reason} {v.revise.join(", ")}
            </p>
          ))}
          <h3>Execution graph</h3>
          {result.plan.map((t) => (
            <div className="task19" key={t.role}>
              <small>{t.depends.join(" + ") || "Question"} →</small>{" "}
              <b>{t.role}</b> · {result.states[t.role]}
              <p>{t.objective}</p>
            </div>
          ))}
          {result.findings.map((x) => (
            <div key={x.role}>
              <b>{x.role}</b> · {x.summary} [{x.refs.join(", ")}]
              {x.conflicts.map((c) => (
                <p key={c}>Disagreement · {c}</p>
              ))}
              {x.missing.length > 0 && <p>Missing · {x.missing.join(", ")}</p>}
            </div>
          ))}
          <h3>Reviewed sources</h3>
          {result.evidence.map((r) => (
            <details key={r.id}>
              <summary>
                {r.id} · {r.frame} · {utc(r.observed)}
              </summary>
              <small>{r.source}</small>
              <pre>{JSON.stringify(JSON.parse(r.data), null, 2)}</pre>
            </details>
          ))}
          <details>
            <summary>
              Tool calls and transitions · {result.events.length}
            </summary>
            <small>Snapshot {result.snapshot}</small>
            {result.events.map((e, i) => (
              <p key={i}>
                {utc(e.timestamp)} · {e.sender} → {e.recipient} · {e.status} ·{" "}
                {e.kind} · {e.payload}
              </p>
            ))}
          </details>
        </>
      )}
    </details>
  );
}
