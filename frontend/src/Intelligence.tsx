import { receiver } from "./feed15";
import { Ask, Clock, Narrative, Desk, type Prompt } from "./Trader";

import { lazy, Suspense, useState, useEffect, useRef } from "react";
import {
  FlaskConical,
  Activity,
  ChartCandlestick,
  Clock3,
  ChevronRight,
  Menu,
  RefreshCw,
  Sun,
  Moon,
  TriangleAlert,
  Layers3,
  BookOpen,
  Radio,
  AlignLeft,
  ShieldCheck,
} from "lucide-react";
import { IntelChart } from "./IntelChart";
import {
  fmt,
  type Quote,
  type Snapshot,
  type Level,
} from "./intelligenceTypes";
import "./intel.css";
import "./trader.css";
const AdvancedEvidence = lazy(() => import("./AdvancedEvidence"));
const frames = ["M1", "M5", "M15", "H1", "H4"];
const pages = [
  "lab",
  "stream",
  "technical",
  "zones",
  "patterns",
  "structure",
  "readiness",
  "native",
  "preview",
];
const names = [
  "Model studies",
  "Live stream",
  "Technicals",
  "Price zones",
  "Patterns",
  "Structure",
  "Readiness",
  "MT5 archive",
  "CSV & demo",
];
const icons = [
  FlaskConical,
  Radio,
  Activity,
  Layers3,
  ChartCandlestick,
  AlignLeft,
  ShieldCheck,
  BookOpen,
  Clock3,
];
const stamp = (t: number) => new Date(t * 1000).toISOString().slice(0, 16);
const tone = (n?: number | null) =>
  n == null || !n ? "" : n > 0 ? "bull" : "bear";
export default function Intelligence() {
  const [frame, setFrame] = useState(
    frames.includes(localStorage.intelFrame) ? localStorage.intelFrame : "M15",
  );
  const [mode, setMode] = useState("strict"),
    [advanced, setAdvanced] = useState(localStorage.detail12 === "Advanced"),
    [nav, setNav] = useState(false),
    [light, setLight] = useState(localStorage.intelTheme === "light");
  const [tz, setTz] = useState("UTC"),
    [asOf, setTime] = useState(0),
    [play, setPlay] = useState(false),
    [windowSize, setWindow] = useState(15),
    [offset, setOffset] = useState(0),
    [refresh, reload] = useState(0);
  const [q, tick] = useState<Quote>(),
    [data, receive] = useState<Snapshot>(),
    [error, fail] = useState(""),
    [busy, loading] = useState(true),
    [evidence, inspect] = useState(""),
    [prompt, question] = useState<Prompt>(),
    [pin, highlight] = useState<number>(),
    [expanded, expand] = useState(false),
    [selected, select] = useState<Level>();
  const clock = useRef<HTMLInputElement>(null);
  const step = [1, 5, 15, 60, 240][frames.indexOf(frame)] * 60;
  const d =
    data &&
    data.frame === frame &&
    data.mode === mode &&
    (asOf
      ? data.as_of === asOf && data.status === "HISTORICAL"
      : data.status !== "HISTORICAL")
      ? data
      : undefined;
  const zone =
    tz === "Broker"
      ? d?.broker_zone || "UTC"
      : tz === "IST"
        ? "Asia/Kolkata"
        : "UTC";
  const time = (n?: number, day = false) =>
    n
      ? new Date(n * 1000).toLocaleString("en-GB", {
          timeZone: zone,
          day: day ? "2-digit" : undefined,
          month: day ? "short" : undefined,
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        })
      : "—";
  const fallbackRequest = useRef<AbortController | null>(null);
  useEffect(() => () => fallbackRequest.current?.abort(), [asOf, frame, mode]);
  const [review, label] = useState("");
  const [fallback, notice] = useState("");
  const demos: [string, number][] = [
    ["Trend · M5", 1798114620],
    ["Range · M5", 1798044420],
    ["Conflict · M5 range vs M15 expansion", 1798044420],
    ["Confirmation · M5 shooting star", 1798044420],
    ["Failure · M1 spinning top", 1798022820],
    ["Sweep · M5", 1798015620],
    ["Strategy quality rejection", 1798040820],
  ];
  function seek(t: number) {
    fallbackRequest.current?.abort();
    label("");
    notice("");
    if (!t && review) {
      setFrame(localStorage.intelFrame || "M15");
      expand(false);
    }
    setTime(t);
    setOffset(0);
    setPlay(false);
    inspect("");
    select(undefined);
  }
  useEffect(() => {
    if (!asOf) localStorage.intelFrame = frame;
    localStorage.intelTheme = light ? "light" : "dark";
    window.dispatchEvent(new Event("theme18"));
  }, [frame, light, asOf]);
  useEffect(() => {
    const sync = () => setLight(localStorage.intelTheme === "light");
    window.addEventListener("theme18", sync);
    return () => window.removeEventListener("theme18", sync);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    loading(true);
    fail("");
    fetch(
      "/api/workspace?" +
        new URLSearchParams({
          frame,
          mode,
          minutes: String(windowSize),
          offset: String(offset),
          ...(asOf ? { as_of: String(asOf) } : {}),
        }),
      { signal: controller.signal },
    )
      .then(async (r) => {
        if (!r.ok)
          throw Error((await r.json()).detail || "Snapshot unavailable");
        return r.json();
      })
      .then((x) => {
        if (!controller.signal.aborted) receive(x);
      })
      .catch((e) => {
        if (!controller.signal.aborted) {
          fail(String(e));
          setPlay(false);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) loading(false);
      });
    return () => controller.abort();
  }, [asOf, frame, mode, windowSize, offset, refresh]);
  useEffect(() => {
    tick(undefined);
    if (asOf) return;
    const track = receiver();
    const source = new EventSource("/api/stream?frame=M1");
    let health: string | undefined;
    let prev: number | undefined,
      last = Date.now();
    const offline = () => {
      health = "DISCONNECTED";
      tick({ status: "DISCONNECTED" });
    };
    source.onerror = () => {
      track();
      offline();
    };
    source.onmessage = (e) => {
      const step = track(e.lastEventId);
      if (step === "duplicate") return;
      const v: Quote = JSON.parse(e.data);
      last = Date.now();
      tick(v);
      if (
        step === "gap" ||
        (prev !== undefined &&
          (prev !== (v.latest?.time || 0) || health !== v.status))
      )
        reload((n) => n + 1);
      health = v.status;
      prev = v.latest?.time || 0;
    };
    const watch = setInterval(() => {
      if (Date.now() - last > 6000) offline();
    }, 2000);
    return () => {
      clearInterval(watch);
      source.close();
    };
  }, [asOf]);
  useEffect(() => {
    if (!play || busy || !d) return;
    const id = setTimeout(() => {
      if (asOf + step <= Date.now() / 1000) {
        label("");
        setTime(asOf + step);
      } else setPlay(false);
    }, 1200);
    return () => clearTimeout(id);
  }, [play, busy, d, asOf, step]);
  useEffect(() => {
    function keys(e: KeyboardEvent) {
      if (
        e.ctrlKey ||
        e.metaKey ||
        e.altKey ||
        ["INPUT", "SELECT", "TEXTAREA"].includes(
          (e.target as HTMLElement).tagName,
        )
      )
        return;
      if (frames[+e.key - 1]) {
        label("");
        setFrame(frames[+e.key - 1]);
      }
      if (e.key === "r") reload((n) => n + 1);
      if (e.key === "a") setAdvanced((v) => !v);
      if (e.key === "Escape") {
        setNav(false);
        question(undefined);
      }
    }
    window.addEventListener("keydown", keys);
    return () => window.removeEventListener("keydown", keys);
  }, []);
  useEffect(() => {
    inspect("");
    select(undefined);
    setOffset(0);
    highlight(undefined);
    question(undefined);
  }, [frame, mode, asOf]);
  const live = asOf ? undefined : q || d?.quote;
  const status = asOf ? "HISTORICAL" : live?.status || "CONNECTING";
  const current =
    !!d?.latest &&
    !error &&
    (Boolean(asOf) || (status === "LIVE" && d?.status === "LIVE")) &&
    d.matrix.find((x) => x.frame === frame)?.late === false;
  const m = d?.matrix.find((x) => x.frame === frame);
  const example =
    d && review.startsWith("HISTORICAL DEMONSTRATION")
      ? asOf === 1798040820
        ? d.comparison.filter((x) => x.status === "Data quality blocked")
            .length + " / 30 hypotheses blocked"
        : review.includes("Confirmation") ||
            review.includes("Failure") ||
            review.includes("Sweep")
          ? d.timeline
              .filter(
                (x) =>
                  x.kind ===
                    (review.includes("Confirmation")
                      ? "Shooting star · Confirmed"
                      : review.includes("Failure")
                        ? "Spinning top · Failed breakout"
                        : "Sweep") &&
                  x.frame === (review.includes("Failure") ? "M1" : "M5"),
              )
              .slice(0, 1)
              .map(
                (x) =>
                  x.frame + " " + x.kind + " · " + time(x.at, true) + " " + tz,
              )
              .join("") || "Event unavailable on this page"
          : d.matrix
              .filter((x) => ["M5", "M15"].includes(x.frame) && !x.late)
              .map((x) => x.frame + " " + x.technical.regime)
              .join(" / ")
      : "";
  const active = d?.levels.find((l) => l.id === selected?.id);
  function focus(n: number, label: string) {
    if (Number.isFinite(n)) {
      highlight(n);
      select(undefined);
      inspect(label + " · " + fmt(n));
      document.querySelector(".ic-chart")?.scrollIntoView({ block: "center" });
    }
  }
  function ask(prompt: string, rule?: string) {
    question({ prompt, rule });
  }
  const props = { current, advanced, focus, ask };
  const base =
    current && live?.status === "LIVE" && live.bid
      ? live.bid
      : d?.latest?.close;
  function dist(z: Level) {
    return base ? Math.max(z.lower - base, base - z.upper, 0) : z.distance;
  }
  function levels(role: string) {
    return d?.levels
      .filter((z) => z.role === role)
      .sort((a, b) => dist(a) - dist(b))
      .slice(0, expanded || advanced ? 3 : 1)
      .map((z) => (
        <button
          className={"ic-level " + (active?.id === z.id ? "picked" : "")}
          key={z.id}
          onClick={() => {
            highlight(undefined);
            select(z);
            inspect(z.invalidation);
          }}
        >
          <span className={role === "support" ? "bull" : "bear"}>
            {fmt(z.lower)} – {fmt(z.upper)}
            <small>
              {z.frame} · {z.grade} · {z.touches} touches · {z.state} · last
              touch {time(z.last, true)} {tz}
            </small>
          </span>
          <span>
            ${fmt(dist(z))} · {base ? fmt((100 * dist(z)) / base) : "—"}%
            <small>
              {fmt(m?.values.atr ? dist(z) / m.values.atr : null)} ATR ·{" "}
              {z.state}
            </small>
          </span>
        </button>
      ));
  }
  return (
    <div className={"intel trader13 " + (light ? "light" : "")}>
      <div className="ic-top">
        <button title="Analysis pages" onClick={() => setNav(!nav)}>
          <Menu />
        </button>
        <button disabled={!d} onClick={() => ask("")}>
          Ask AURUM
        </button>
        <a href="/" className="ic-logo">
          <svg viewBox="0 0 36 34">
            <path
              fill="currentColor"
              d="M0 31 16 2h5L6 31zm12 0L23 11l12 20h-7l-5-9-5 9z"
            />
          </svg>
          AURUM <b>AI</b>
        </a>
        <span className="ic-title">Market Intelligence</span>
        <div className="ic-push" />
        <button
          onClick={() => setAdvanced(!advanced)}
          title="Toggle detail (A)"
        >
          {advanced ? "Advanced" : "Simple"}
        </button>
        <select
          aria-label="Analysis mode"
          value={mode}
          onChange={(e) => {
            label("");
            setMode(e.target.value);
          }}
        >
          <option value="strict">Strict</option>
          <option value="research">Research</option>
        </select>
        <select
          aria-label="Time zone"
          value={tz}
          onChange={(e) => setTz(e.target.value)}
        >
          <option>UTC</option>
          <option>IST</option>
          {d?.broker_zone && <option>Broker</option>}
        </select>
        <button title="Switch theme" onClick={() => setLight(!light)}>
          {light ? <Moon /> : <Sun />}
        </button>
        <button title="Refresh (R)" onClick={() => reload((n) => n + 1)}>
          <RefreshCw />
        </button>
      </div>
      {nav && (
        <nav>
          <strong>Analysis workspace</strong>
          {pages.map((x, i) => {
            const Icon = icons[i];
            return (
              <a key={x} href={"#" + x}>
                <Icon />
                {names[i]}
                <ChevronRight />
              </a>
            );
          })}
          <p>1–5 frames · R refresh · A details</p>
        </nav>
      )}
      <div className="ic-wrap">
        <div className="ic-market">
          <div>
            <small>Gold / US Dollar</small>
            <strong>
              XAUUSD <em>{frame}</em>
            </strong>
          </div>
          <div>
            <small title="Most recent completed candle">
              Last close · {time(d?.latest?.end)}
            </small>
            <strong>{fmt(d?.latest?.close)}</strong>
          </div>
          <div>
            <small>1 bar change</small>
            <b className={tone(d?.change)}>
              {d?.change != null
                ? (d.change > 0 ? "+" : "") + fmt(d.change) + "%"
                : "—"}
            </b>
          </div>
          {!asOf ? (
            <>
              <div>
                <small>{status === "LIVE" ? "Bid" : "Last bid"}</small>
                {fmt(live?.bid)}
              </div>
              <div>
                <small>{status === "LIVE" ? "Ask" : "Last ask"}</small>
                {fmt(live?.ask)}
              </div>
              <div>
                <small>Spread · USD</small>
                {fmt(live?.spread)}
              </div>
            </>
          ) : (
            <div>
              <small>Replay cutoff · {tz}</small>
              {time(asOf, true)}
            </div>
          )}
          <div className="ic-push" />
          <div>
            <small>
              Schedule ·{" "}
              {!asOf && !current
                ? "Unverified"
                : live?.session || d?.session || "—"}
            </small>
            <b className={status === "LIVE" ? "bull" : "amber"}>● {status}</b>
          </div>
          <div>
            <small>
              {asOf ? "Bar close" : "Tick"} · {tz}
            </small>
            {time(asOf ? d?.latest?.end : live?.tick, true)}
          </div>
        </div>
        {!asOf && <Clock age={live?.age} connected={live?.connected} />}
        <section
          data-historical={asOf ? "true" : undefined}
          className={
            "review18 " +
            (review ? "demo18 " : "") +
            (asOf || !current ? "warn18" : "")
          }
          role="status"
        >
          <b>
            {asOf
              ? review || "HISTORICAL REPLAY"
              : current
                ? "LIVE MARKET ANALYSIS"
                : status === "VERIFIED MARKET CLOSED"
                  ? status
                  : status === "DISCONNECTED"
                    ? "DISCONNECTED"
                    : status === "CONNECTING"
                      ? "CONNECTING"
                      : status === "LIVE"
                        ? "ANALYSIS UNAVAILABLE"
                        : status === "SYNTHETIC"
                          ? "SYNTHETIC"
                          : "STALE FEED"}
          </b>
          {!asOf && !current && status !== "VERIFIED MARKET CLOSED" && (
            <span>SESSION UNVERIFIED · Current setups disabled</span>
          )}
          {d?.latest?.end && (
            <span>
              Last {frame} close ·{" "}
              {new Date(d.latest.end * 1000)
                .toISOString()
                .replace("T", " ")
                .slice(0, 19)}{" "}
              UTC
            </span>
          )}
          {!asOf &&
            !!d?.spread_median &&
            live?.spread != null &&
            live.spread > 2 * d.spread_median && (
              <strong>
                Wide {status === "LIVE" ? "" : "historical "}spread ·{" "}
                {fmt(live.spread)} USD ·{" "}
                {(live.spread / d.spread_median).toFixed(1)}× 60-bar M1 median{" "}
                {fmt(d.spread_median)} · alert above 2×
              </strong>
            )}
          {!asOf && !current && (
            <button
              onClick={async () => {
                fallbackRequest.current?.abort();
                const c = new AbortController();
                fallbackRequest.current = c;
                try {
                  const r = await fetch(
                    "/api/workspace/verified-cutoff?frame=" + frame,
                    { signal: c.signal },
                  );
                  if (!r.ok) throw Error();
                  const { cutoff } = await r.json();
                  if (c.signal.aborted || !Number.isInteger(cutoff)) return;
                  setMode("strict");
                  expand(true);
                  seek(cutoff);
                  label("LAST VERIFIED HISTORICAL ANALYSIS");
                } catch {
                  if (!c.signal.aborted)
                    notice("Timely replay unavailable for this frame.");
                }
              }}
            >
              View Last Verified Analysis
            </button>
          )}
          {example && <b>{example}</b>}
          {fallback}
          <select
            aria-label="Historical demonstration"
            value=""
            onChange={(e) => {
              const [name, t] = demos[Number(e.target.value)];
              expand(true);
              setFrame("M15");
              setMode("strict");
              setWindow(240);
              seek(t);
              label("HISTORICAL DEMONSTRATION · " + name);
            }}
          >
            <option value="" disabled>
              Historical demonstration
            </option>
            {demos.map(([name], i) => (
              <option key={name} value={i}>
                {name}
              </option>
            ))}
          </select>
          {review && (
            <span>
              Strict replay · only records received by cutoff. Late imports
              excluded.
            </span>
          )}
        </section>
        <div className="ic-tools">
          {frames.map((f) => (
            <button
              key={f}
              className={frame === f ? "picked" : ""}
              onClick={() => {
                label("");
                setFrame(f);
              }}
            >
              {f}
            </button>
          ))}
          <div className="ic-push" />
          <label>
            As of UTC{" "}
            <input
              type="datetime-local"
              ref={clock}
              key={asOf}
              defaultValue={asOf ? stamp(asOf) : ""}
            />
          </label>
          <button
            onClick={() =>
              clock.current?.value &&
              seek(Date.parse(clock.current.value + "Z") / 1000)
            }
          >
            Apply
          </button>
          {!!asOf && (
            <>
              <button onClick={() => setPlay(!play)}>
                {play ? "Pause" : "Play"}
              </button>
              <button disabled={busy} onClick={() => seek(asOf + step)}>
                Next bar
              </button>
              <button onClick={() => seek(0)}>Latest</button>
            </>
          )}
        </div>
        {error && (
          <div role="alert">
            {error} · Check the local backend or choose another cutoff.
          </div>
        )}
        {!d && !error && (
          <div className="ic-loading" role="status">
            Synchronizing closed candles…
          </div>
        )}
        {d && m && (
          <>
            {prompt && (
              <Ask
                key={prompt.prompt + prompt.rule + prompt.level?.id}
                d={d}
                selection={prompt}
                close={() => question(undefined)}
              />
            )}
            <div className="read13" aria-label="Market at a glance">
              <div title="Technical direction from closed-bar votes">
                <small>{frame} trend</small>
                <strong className={tone(d.families.groups.Trend)}>
                  {m.late ? "Overdue" : m.technical.trend || "Unavailable"}
                </strong>
              </div>
              <div title="Sign of the MACD histogram">
                <small>Momentum</small>
                <strong className={tone(d.families.groups.Momentum)}>
                  {m.late ? "Overdue" : m.technical.momentum || "Unavailable"}
                </strong>
              </div>
              <div>
                <small>Market regime</small>
                <strong>
                  {m.late ? "Overdue" : m.technical.regime || "Unavailable"}
                </strong>
              </div>
              <div title="Directional families and source quality">
                <small>Evidence</small>
                <strong className="amber">
                  {!current
                    ? "NO TRADE"
                    : d.families.up.length && d.families.down.length
                      ? "Mixed"
                      : d.brief.conflicts?.length
                        ? "Conflict"
                        : !d.families.up.length && !d.families.down.length
                          ? "Insufficient"
                          : "One-sided"}
                </strong>
              </div>
              {["support", "resistance"].map((role) => {
                const z = d.levels
                  .filter((z) => z.role === role)
                  .sort((a, b) => dist(a) - dist(b))[0];
                return (
                  <button
                    key={role}
                    disabled={!z}
                    onClick={() => {
                      highlight(undefined);
                      select(z);
                      inspect(z.invalidation);
                    }}
                  >
                    <small>
                      {role} · {z?.frame || "—"}
                    </small>
                    <strong className={role === "support" ? "bull" : "bear"}>
                      {z ? fmt(role === "support" ? z.upper : z.lower) : "—"}
                    </strong>
                  </button>
                );
              })}
            </div>
            <div className="ic-layout">
              <div className="ic-main">
                <IntelChart
                  key={frame + mode + Boolean(asOf)}
                  d={current ? d : { ...d, scenarios: [] }}
                  zone={active}
                  pin={pin}
                  tz={zone}
                  light={light}
                  inspect={inspect}
                />
                <div className="ic-caption">
                  <span>
                    {!current && "Historical · "}
                    {m.bars} eligible bars · Close {time(m.last, true)} {tz}
                  </span>
                  <span>
                    {busy ? "Updating…" : m.technical.regime} · ATR{" "}
                    {fmt(m.values.atr)}
                  </span>
                </div>
                {active && (
                  <button
                    onClick={() =>
                      question({
                        prompt: "Has price tested it before?",
                        level: active,
                      })
                    }
                  >
                    Ask about selected {active.role}
                  </button>
                )}
                {evidence && (
                  <button className="ic-detail" onClick={() => inspect("")}>
                    {evidence} ×
                  </button>
                )}
              </div>
              <aside>
                <div className="ic-lead">
                  <h2>
                    <Activity /> Trader briefing <em>{frame}</em>
                  </h2>
                  <Narrative d={d} {...props} />
                </div>
                <div className="ic-ladder">
                  <h2>
                    <Layers3 /> Key levels <em>USD</em>
                  </h2>
                  {levels("resistance")}
                  <div className="ic-price">
                    {current && live?.status === "LIVE" ? "Bid" : "Close"}{" "}
                    <b>{fmt(base)}</b>
                  </div>
                  {levels("support")}
                  <div className="strip13">
                    <button onClick={() => expand(!expanded)}>
                      {expanded ? "Nearest only" : "More levels"}
                    </button>
                    {active && (
                      <button
                        onClick={() =>
                          question({
                            prompt: "Has price tested it before?",
                            level: active,
                          })
                        }
                      >
                        Explain level
                      </button>
                    )}
                  </div>
                  {!d.levels.length && <p>No eligible bands</p>}
                </div>
                <details className="more18">
                  <summary>
                    Conditional scenarios · {current ? d.scenarios.length : 0}
                  </summary>
                  {current && d.scenarios.length
                    ? d.scenarios.map((s) => (
                        <p key={s.name}>
                          {s.name} · {s.condition}
                        </p>
                      ))
                    : "No eligible scenario"}
                </details>
                <details className="more18">
                  <summary>Data limitations</summary>
                  {d.warnings.join(" · ") || "Completed bars only"}
                </details>
              </aside>
            </div>
            {expanded && (
              <div className="ic-panel desk13">
                <h2>Structural levels · {frame}</h2>
                <div className="strip13">
                  {[
                    ...d.marks
                      .filter(
                        (x) =>
                          ["Low", "High", "BOS", "CHoCH"].includes(x.kind) &&
                          Number.isFinite(x.level),
                      )
                      .slice(-5)
                      .map((x) => ({ name: x.kind, n: x.level })),
                    ...d.areas
                      .filter((a) => a.kind === "Potential liquidity zone")
                      .slice(-3)
                      .map((a) => ({ name: "Liquidity", n: a.mid })),
                  ].map(({ name, n }, i) => (
                    <button key={i} onClick={() => focus(n, name)}>
                      {name} {fmt(n)} · {base ? fmt(n - base) : "—"} USD
                    </button>
                  ))}
                </div>
              </div>
            )}
            <Desk key={frame + mode + asOf + location.hash} d={d} {...props} />
            <div className="ic-risk">
              <TriangleAlert />
              {[
                ...d.warnings.filter(
                  (w) =>
                    !d.brief.conflicts?.includes(w) &&
                    !w.startsWith("Quote") &&
                    !w.startsWith("Spread"),
                ),
                ...(!asOf && status !== "LIVE" ? ["Quote " + status] : []),
                ...(live?.spread &&
                d.spread_median &&
                live.spread > 2 * d.spread_median
                  ? ["Elevated spread"]
                  : []),
                "News unavailable",
              ].join("　·　")}
            </div>
            <div className="ic-panel">
              <h2>
                Timeframe alignment <em>— unavailable or outside ladder</em>
              </h2>
              <div className="ic-scroll">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Frame",
                        "Structure",
                        "Trend",
                        "Momentum",
                        "Volatility",
                        "Pattern",
                        "Support",
                        "Resistance",
                        ...(advanced
                          ? [
                              "RSI",
                              "ADX",
                              "ATR rank",
                              "Swing sequence",
                              "Last break",
                            ]
                          : []),
                        "History",
                      ].map((k) => (
                        <th key={k}>{k}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {d.matrix.map((x) => (
                      <tr
                        key={x.frame}
                        className={x.frame === frame ? "current" : ""}
                      >
                        <td>
                          <button
                            onClick={() => {
                              label("");
                              setFrame(x.frame);
                            }}
                          >
                            {x.frame}
                          </button>
                        </td>
                        <td className={tone(x.direction)}>
                          {x.direction == null
                            ? "Insufficient"
                            : x.direction > 0
                              ? "↗ Bullish"
                              : x.direction < 0
                                ? "↘ Bearish"
                                : "Mixed"}
                        </td>
                        <td>{x.technical.trend || "—"}</td>
                        <td>{x.technical.momentum || "—"}</td>
                        <td>{x.volatility || "—"}</td>
                        <td>{x.pattern?.name || (x.bars ? "None" : "—")}</td>
                        {["support", "resistance"].map((role) => {
                          const z = d.levels
                            .filter(
                              (l) => l.frame === x.frame && l.role === role,
                            )
                            .sort((a, b) => dist(a) - dist(b))[0];
                          return (
                            <td key={role}>
                              {z ? (
                                <button
                                  onClick={() => {
                                    select(z);
                                    highlight(undefined);
                                    inspect(z.invalidation);
                                  }}
                                >
                                  {fmt(role === "support" ? z.upper : z.lower)}
                                </button>
                              ) : (
                                "—"
                              )}
                            </td>
                          );
                        })}
                        {advanced && (
                          <>
                            <td>{fmt(x.values.rsi)}</td>
                            <td>{fmt(x.values.adx)}</td>
                            <td>{fmt(x.values.atr_pct)}</td>
                            <td>{x.sequence.join(" › ") || "—"}</td>
                            <td>{x.latest?.kind || "—"}</td>
                          </>
                        )}
                        <td>
                          {x.bars} {x.late ? "· overdue" : "bars"}
                        </td>
                      </tr>
                    ))}
                    <tr>
                      <td>D1</td>
                      <td colSpan={advanced ? 13 : 8}>
                        Restricted · session validation pending
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
            <details>
              <summary>Priority events and original scenario evidence</summary>
              <div className="ic-bottom">
                <div className="ic-panel">
                  <h2>
                    Priority observations <em>Relevance</em>
                  </h2>
                  {d.priority.map((x) => (
                    <details key={x.id}>
                      <summary>
                        {time(x.at)}　{x.frame} · {x.kind}　{fmt(x.level)}{" "}
                        <b>{x.points} pts</b>
                      </summary>
                      <p>
                        {Object.entries(x.why)
                          .map(([k, v]) => k + " " + v)
                          .join(" · ")}{" "}
                        · descriptive ranking only
                      </p>
                    </details>
                  ))}
                  {!d.priority.length && <p>No recent observations</p>}
                </div>
                <div className="ic-panel">
                  <h2>Conditional scenarios</h2>
                  {current &&
                    d.scenarios.map((x) => (
                      <details key={x.name}>
                        <summary>
                          {x.name}　{x.condition || x.missing}
                        </summary>
                        {x.condition && (
                          <p>
                            {x.context} · {x.support} ·{" "}
                            {x.contradiction?.join(" ")} · Invalid if{" "}
                            {x.invalidation} · Awaiting {x.missing} ·{" "}
                            {d.brief.near}
                          </p>
                        )}
                      </details>
                    ))}
                  {(!current || !d.scenarios.length) && (
                    <p>Insufficient evidence</p>
                  )}
                </div>
              </div>
            </details>
            <details className="ic-panel" open={advanced}>
              <summary>Recent changes · {d.total} records</summary>
              <div className="ic-row">
                {[5, 15, 60, 240].map((n) => (
                  <button
                    className={n === windowSize ? "picked" : ""}
                    key={n}
                    onClick={() => {
                      setOffset(0);
                      setWindow(n);
                    }}
                  >
                    {n} min
                  </button>
                ))}
                <button
                  disabled={!offset}
                  onClick={() => setOffset(offset - 20)}
                >
                  Previous
                </button>
                <button
                  disabled={offset + 20 >= d.total}
                  onClick={() => setOffset(offset + 20)}
                >
                  Next
                </button>
              </div>
              {d.timeline.map((x) => (
                <p key={x.id}>
                  {time(x.at)}　{x.frame}　{x.kind}　{fmt(x.level)}
                </p>
              ))}
            </details>
            {advanced && (
              <Suspense fallback={<p>Opening evidence…</p>}>
                <AdvancedEvidence d={d} live={live} />
              </Suspense>
            )}
          </>
        )}
        <footer>
          Read only　·　XAUUSD　·　Local analysis　·　
          <a href="https://www.tradingview.com/">
            TradingView Lightweight Charts™
          </a>
        </footer>
      </div>
    </div>
  );
}
