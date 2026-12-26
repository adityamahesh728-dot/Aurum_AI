import AgentActivity from "./AgentActivity";
import { useFeed, useReport } from "./Context18";
import { useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  Copy,
  Sun,
  Moon,
  Diamond,
  Download,
  Square,
} from "lucide-react";
import {
  createChart,
  CandlestickSeries,
  ColorType,
  type UTCTimestamp,
} from "lightweight-charts";
import "./assistant.css";

type Context = {
  frame: string;
  mode: string;
  cutoff: number | null;
  reference?: string;
  topics?: string[];
  strategy?: string;
};
type Card = {
  title: string;
  id: string;
  module: string;
  frame: string;
  kind: string;
  value: Record<string, unknown>;
  explanation: string;
  observed: number | null;
  available: number;
  quality: string;
  version: string;
  unit: string;
  highlight: number | null;
  record: string;
};
type Reply = {
  snapshot_id?: string;
  summary: string;
  context: Context;
  as_of: number;
  status: string;
  inference: string;
  bars: {
    time: UTCTimestamp;
    open: number;
    high: number;
    low: number;
    close: number;
  }[];
  evidence: Card[];
  expanded: boolean;
};
type Turn = { question: string; a: Reply };
const initial: Context = { frame: "M15", mode: "strict", cutoff: null };
const utc = (t: number) =>
  new Date(t * 1000).toISOString().slice(0, 19).replace("T", " ");
const fmt = (v: unknown) =>
  typeof v === "number"
    ? Number(v.toFixed(4)).toString()
    : String(v ?? "unavailable");
function Plot({
  a,
  price,
  light,
}: {
  a: Reply;
  price?: number;
  light: boolean;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const chart = createChart(ref.current!, {
      height: 265,
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: light ? "#333" : "#aaa",
      },
      grid: { vertLines: { visible: false }, horzLines: { color: "#8882" } },
      timeScale: { timeVisible: true },
    });
    const series = chart.addSeries(CandlestickSeries, {
      upColor: "#39ad94",
      downColor: "#df7864",
      borderVisible: false,
    });
    series.setData(a.bars);
    if (price)
      series.createPriceLine({
        price,
        color: "#d3a541",
        lineWidth: 2,
        title: "Evidence",
      });
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [a, price, light]);
  return <div style={{ height: 265 }} ref={ref} />;
}
function excerpt(x: Card) {
  const v = x.value;
  const keys =
    x.module === "robustness"
      ? ["category", "closed", "grossR", "total", "expectancy", "withoutFive"]
      : x.module === "zones"
        ? ["lower", "upper", "distance", "atr_distance", "touches"]
        : Object.keys(v);
  return keys
    .filter(
      (k) =>
        k in v &&
        typeof v[k] !== "object" &&
        !["id", "time", "end", "tick", "explanation"].includes(k),
    )
    .slice(0, 6)
    .map((k) => k + " " + fmt(v[k]))
    .join(" · ");
}
function Evidence({
  x,
  show,
  advanced,
}: {
  x: Card;
  show?: (n: number) => void;
  advanced: boolean;
}) {
  return (
    <article data-source={x.id}>
      <small>
        {x.kind} / {x.frame} · {x.quality}
      </small>
      <h3>{x.title}</h3>
      <b>{excerpt(x)}</b>
      <p>{x.explanation}</p>
      {x.highlight != null && show && (
        <button onClick={() => show(x.highlight!)}>
          Show {fmt(x.highlight)} on chart
        </button>
      )}
      <details open={advanced}>
        <summary>
          [{x.id}] {x.module} · inspect evidence
        </summary>
        <p>
          XAUUSD · {x.version} · {x.record}
          <br />
          Observed {x.observed ? utc(x.observed) : "unavailable"} · available by{" "}
          {utc(x.available)} UTC
          <br />
          {x.unit}
        </p>
        <pre>{JSON.stringify(x.value, null, 2)}</pre>
      </details>
    </article>
  );
}
const key = "aurum.chat.1";
function restore(): Turn[] {
  try {
    const a = JSON.parse(localStorage.getItem(key) || "[]");
    return Array.isArray(a) ? a.slice(-8) : [];
  } catch {
    return [];
  }
}
export default function Assistant() {
  const [turns, set] = useState<Turn[]>(restore),
    last = turns.at(-1)?.a;
  const [ctx, context] = useState(last?.context || initial),
    [text, input] = useState(""),
    [busy, wait] = useState(false),
    [err, error] = useState(""),
    [light, theme] = useState(localStorage.intelTheme === "light"),
    [advanced, detail] = useState(localStorage.detail12 === "Advanced"),
    [model, lens] = useState(localStorage.lens12 === "Optional local lens"),
    [save, persist] = useState(!!localStorage.getItem(key)),
    [plot, chart] = useState(false),
    [price, line] = useState<number>();
  const enabled =
    useReport<{ available: boolean }>("/api/workspace/lens")?.available ===
    true;
  const feed = useFeed(!ctx.cutoff);
  useEffect(() => {
    const sync = () => theme(localStorage.intelTheme === "light");
    window.addEventListener("theme18", sync);
    return () => window.removeEventListener("theme18", sync);
  }, []);
  const pending = useRef<AbortController | null>(null),
    bottom = useRef<HTMLDivElement>(null);
  useEffect(() => () => pending.current?.abort(), []);
  useEffect(() => {
    if (save) {
      try {
        localStorage.setItem(key, JSON.stringify(turns));
      } catch {
        error("Storage full. Export this conversation.");
      }
    } else localStorage.removeItem(key);
  }, [save, turns]);
  function stop() {
    pending.current?.abort();
    pending.current = null;
    wait(false);
  }
  function reset(c: Context) {
    stop();
    set([]);
    context(c);
    input("");
    error("");
    line(undefined);
    chart(false);
  }
  async function ask(question: string) {
    if (busy || !question.trim()) return;
    if (
      /password|secret|api.key|credential|account number|@|\d{12}/i.test(
        question,
      )
    ) {
      error("Keep private information out of chat.");
      return;
    }
    const ctl = new AbortController();
    pending.current = ctl;
    wait(true);
    error("");
    try {
      const r = await fetch("/api/assistant", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          context: ctx,
          advanced,
          enhance: enabled && model,
        }),
        signal: ctl.signal,
      });
      const a = await r.json();
      if (ctl.signal.aborted) return;
      if (!r.ok)
        throw Error(
          typeof a.detail === "string"
            ? a.detail
            : "Check question and controls.",
        );
      const same =
        a.context.cutoff === ctx.cutoff && a.context.mode === ctx.mode;
      set([...(same ? turns.slice(-7) : []), { question, a }]);
      context(a.context);
      input("");
      line(undefined);
      setTimeout(() => bottom.current?.scrollIntoView({ block: "start" }), 40);
    } catch (e) {
      if (!ctl.signal.aborted)
        error(e instanceof Error ? e.message : "Service unavailable");
    } finally {
      if (pending.current === ctl) stop();
    }
  }
  const quote = last?.evidence.find((x) => x.module === "stream");
  return (
    <div className={"aa " + (light ? "day" : "")}>
      <nav>
        <a href="#intelligence">◆ AURUM AI</a>
        <a href="#strategies">Strategies</a>
        <a href="#robustness">Research</a>
        <button aria-label="Theme" onClick={() => theme(!light)}>
          {light ? <Moon /> : <Sun />}
        </button>
      </nav>
      <main>
        <aside>
          <small>WORKSPACE / XAUUSD</small>
          <h2>
            {last?.status === "LIVE"
              ? "Live at capture"
              : last?.status || "Awaiting question"}
          </h2>
          {last && (
            <p>
              {utc(last.as_of)} UTC
              <br />
              {quote ? excerpt(quote) : "No quote in this snapshot"}
            </p>
          )}
          <div className="tools">
            <select
              aria-label="Frame"
              value={ctx.frame}
              onChange={(e) => {
                stop();
                context({ ...ctx, frame: e.target.value, reference: "" });
              }}
            >
              {["M1", "M5", "M15", "H1", "H4"].map((f) => (
                <option key={f}>{f}</option>
              ))}
            </select>
            <select
              aria-label="Continuity"
              value={ctx.mode}
              onChange={(e) =>
                reset({
                  ...initial,
                  frame: ctx.frame,
                  cutoff: ctx.cutoff,
                  mode: e.target.value,
                })
              }
            >
              <option value="strict">Strict</option>
              <option value="research">Research</option>
            </select>
          </div>
          <label>
            Replay cutoff · UTC
            <input
              type="datetime-local"
              aria-label="Replay UTC"
              value={
                ctx.cutoff ? utc(ctx.cutoff).slice(0, 16).replace(" ", "T") : ""
              }
              onChange={(e) =>
                reset({
                  ...initial,
                  frame: ctx.frame,
                  mode: ctx.mode,
                  cutoff: e.target.value
                    ? Date.parse(e.target.value + "Z") / 1000
                    : null,
                })
              }
            />
          </label>
          {ctx.cutoff && (
            <button onClick={() => reset({ ...initial, frame: ctx.frame })}>
              Return to current
            </button>
          )}
          <p>Changing replay or continuity clears this thread.</p>
          <label>
            <input
              type="checkbox"
              checked={advanced}
              onChange={(e) => detail(e.target.checked)}
            />{" "}
            Advanced evidence
          </label>
          <label>
            <input
              type="checkbox"
              disabled={!enabled}
              checked={enabled && model}
              onChange={(e) => lens(e.target.checked)}
            />{" "}
            Optional local lens {!enabled && "· disabled or model unavailable"}
          </label>
          <label>
            <input
              type="checkbox"
              checked={save}
              onChange={(e) => persist(e.target.checked)}
            />{" "}
            Remember on this device
          </label>
          <div className="tools">
            <button onClick={() => reset(initial)}>New</button>
            <button
              onClick={() =>
                reset({
                  ...initial,
                  frame: ctx.frame,
                  cutoff: ctx.cutoff,
                  mode: ctx.mode,
                })
              }
            >
              Clear
            </button>
            <button
              onClick={() => {
                persist(false);
                reset(initial);
              }}
            >
              Delete
            </button>
            <a
              download="aurum-chat.json"
              href={
                "data:application/json;charset=utf-8," +
                encodeURIComponent(JSON.stringify(turns))
              }
            >
              <Download size={16} /> Export
            </a>
          </div>
        </aside>
        <div className="thread">
          <small>
            <Diamond size={14} /> PRIVATE · LOCAL /{" "}
            {last?.inference || "Deterministic"}
          </small>
          <h1>AURUM AI Assistant</h1>
          <AgentActivity
            key={JSON.stringify(ctx)}
            context={ctx}
            advanced={advanced}
            prompt={text || turns.at(-1)?.question}
          />
          <div className="review18">
            XAUUSD · {ctx.frame} · {ctx.mode} ·{" "}
            {ctx.cutoff
              ? "Historical replay · " + utc(ctx.cutoff) + " UTC"
              : (feed?.status || "Checking feed") +
                " · tick " +
                (feed?.tick_time || "unavailable")}
            <a
              href="#strategies"
              onClick={() => {
                sessionStorage.s9 = JSON.stringify({
                  frame: ctx.frame,
                  mode: ctx.mode,
                  at: ctx.cutoff || 0,
                });
              }}
            >
              Strategy conditions →
            </a>
          </div>
          <details>
            <summary>Explore this context</summary>
            <div className="tools">
              {[
                "Explain this pattern",
                "Show nearest levels",
                "Compare timeframes",
                "Explain conflicting evidence",
                "Explain strategy conditions",
                "Show historical performance",
                "Why is analysis unavailable?",
              ].map((s) => (
                <button key={s} disabled={busy} onClick={() => ask(s)}>
                  {s}
                </button>
              ))}
            </div>
          </details>
          {!last && (
            <>
              <p>
                Explore gold through completed candles, rule checks and
                historical studies. Each answer includes its sources.
              </p>
              <div className="tiles">
                {[
                  "Give me a complete market briefing",
                  "Where is the nearest resistance?",
                  "What changed in the last hour?",
                  "Which strategies satisfy their rules?",
                  "Why did M1 strategies lose money?",
                  "Is the ML model reliable?",
                ].map((s) => (
                  <button key={s} onClick={() => ask(s)}>
                    {s} ↗
                  </button>
                ))}
              </div>
            </>
          )}
          {turns.map(({ a, question }, i) => {
            const active = i === turns.length - 1;
            const info = a.evidence;
            return (
              <section key={i + "-" + a.as_of} ref={active ? bottom : null}>
                <h2>{question}</h2>
                <small>
                  {a.context.frame} / {a.context.mode} · {utc(a.as_of)} UTC ·{" "}
                  {a.status} at capture
                  {i > 0 &&
                    a.snapshot_id &&
                    turns[i - 1].a.snapshot_id &&
                    a.snapshot_id !== turns[i - 1].a.snapshot_id &&
                    " · Snapshot changed since previous answer"}
                  {a.snapshot_id && (
                    <span title={a.snapshot_id}>
                      {" "}
                      · Evidence {a.snapshot_id.slice(-8)}
                    </span>
                  )}
                </small>
                <p>
                  {a.summary
                    .split(/(\[E\d+\]|[-+]?\d+(?:\.\d+)?%?)/)
                    .map((s, k) =>
                      /^\[E\d+\]$/.test(s) ? (
                        <button
                          key={k}
                          className="cite"
                          onClick={(e) => {
                            const item = e.currentTarget
                              .closest("section")
                              ?.querySelector<HTMLElement>(
                                '[data-source="' + s.slice(1, -1) + '"]',
                              );
                            const outer = item?.closest("details");
                            if (outer) outer.open = true;
                            const detail = item?.querySelector("details");
                            if (detail) detail.open = true;
                            item?.scrollIntoView({ block: "center" });
                          }}
                        >
                          {s}
                        </button>
                      ) : /^[+\-\d]/.test(s) ? (
                        <b key={k}>{s}</b>
                      ) : (
                        s
                      ),
                    )}
                </p>
                {active && a.bars.length > 0 && (
                  <>
                    <button onClick={() => chart(!plot)}>
                      Candle chart {plot ? "−" : "+"}
                    </button>
                    {plot && <Plot a={a} price={price} light={light} />}
                  </>
                )}
                <div className="cards">
                  {info.slice(0, active ? 4 : 0).map((x) => (
                    <Evidence
                      key={x.id}
                      x={x}
                      advanced={a.expanded}
                      show={(n) => {
                        line(n);
                        chart(true);
                        bottom.current?.scrollIntoView();
                      }}
                    />
                  ))}
                </div>
                {info.length > (active ? 4 : 0) && (
                  <details>
                    <summary>
                      All remaining observations ·{" "}
                      {info.length - (active ? 4 : 0)}
                    </summary>
                    <div className="cards">
                      {info.slice(active ? 4 : 0).map((x) => (
                        <Evidence
                          key={x.id}
                          x={x}
                          advanced={a.expanded}
                          show={
                            active
                              ? (n) => {
                                  line(n);
                                  chart(true);
                                  bottom.current?.scrollIntoView();
                                }
                              : undefined
                          }
                        />
                      ))}
                    </div>
                  </details>
                )}
                <button
                  onClick={() =>
                    navigator.clipboard
                      .writeText(JSON.stringify(a, null, 2))
                      .catch(() => error("Clipboard unavailable. Use Export."))
                  }
                >
                  <Copy size={14} /> Copy response
                </button>
              </section>
            );
          })}
          <div className="compose">
            {last && (
              <div className="tools">
                {[
                  "What about M5?",
                  ctx.reference
                    ? "Has price tested it before?"
                    : "Nearest support",
                  "What would invalidate bullish structure?",
                ].map((s) => (
                  <button key={s} onClick={() => ask(s)}>
                    {s}
                  </button>
                ))}
              </div>
            )}
            <p role="status">
              {busy
                ? "Checking local evidence…"
                : err ||
                  "Read-only · No trade instructions · Never enter credentials"}
            </p>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                ask(text);
              }}
            >
              <input
                aria-label="Question"
                maxLength={400}
                value={text}
                onChange={(e) => input(e.target.value)}
                placeholder={
                  "Ask about " +
                  ctx.frame +
                  " · " +
                  (ctx.cutoff ? "Replay" : "Current")
                }
              />
              {busy ? (
                <button type="button" aria-label="Cancel" onClick={stop}>
                  <Square />
                </button>
              ) : (
                <button aria-label="Send">
                  <ArrowUp />
                </button>
              )}
            </form>
          </div>
        </div>
      </main>
    </div>
  );
}
