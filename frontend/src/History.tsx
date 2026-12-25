import { useEffect, useState, useRef } from "react";
import { type Bar, price } from "./Chart";
import { Dashboard, type Snapshot } from "./Dashboard";

type Feed = {
  pending?: number;
  status: string;
  bid: number | null;
  ask: number | null;
  spread: number | null;
  tick_time: string | null;
};
type Stats = {
  stored: number;
  first: string | null;
  last: string | null;
  broker: string;
};
type Event = {
  filename: string;
  status: string;
  inserted: number;
  duplicates: number;
  reason: string | null;
};
type Quality = {
  expected: number;
  observed: number;
  missing: number;
  unexpected_gaps: number;
  session_closed: number;
  weekend_closed: number;
  spikes: number;
  coverage_pct: number | null;
  incomplete: number;
  duplicates: number;
  rejections: Record<string, number>;
  explanation: string;
  gaps: { start: string; minutes: number }[];
  spike_times: string[];
};
type Range = { start: number; end: number; frame: string; synthetic: boolean };
const day = (ms: number) => new Date(ms).toISOString().slice(0, 10);
const stamp = (iso?: string | null) =>
  iso ? iso.slice(0, 19).replace("T", " ") : "—";

async function read<T>(url: string): Promise<T> {
  const res = await fetch("/api/" + url, {
    cache: "no-store",
    signal: AbortSignal.timeout(8000),
  });
  if (!res.ok) throw Error((await res.json()).detail || "Storage unavailable");
  return res.json();
}

function Monitor({ frame, synthetic }: { frame: string; synthetic: boolean }) {
  const [state, set] = useState<{
    feed: Feed;
    stats: Stats;
    events: Event[];
  }>();
  const [problem, failed] = useState("");
  useEffect(() => {
    let active = true;
    let timer: number;
    async function refresh() {
      try {
        const [feed, stats, events] = await Promise.all([
          synthetic
            ? {
                status: "SYNTHETIC",
                bid: null,
                ask: null,
                spread: null,
                tick_time: null,
              }
            : read<Feed>("feed"),
          read<Stats>("stats?frame=" + frame + "&synthetic=" + synthetic),
          read<Event[]>("imports?limit=4&synthetic=" + synthetic),
        ]);
        if (active) {
          set({ feed, stats, events });
          failed("");
        }
      } catch (e) {
        if (active) {
          set(undefined);
          failed(String(e));
        }
      }
      if (active) timer = window.setTimeout(refresh, 3000);
    }
    void refresh();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [frame, synthetic]);
  const f = state?.feed;
  const latest = state?.events[0];
  return (
    <section className="p-5 mb-4">
      <div className="flex flex-wrap gap-x-8 gap-y-4 items-center">
        <div>
          <small>{synthetic ? "FIXTURES" : "MT5"} · XAUUSD</small>
          <h2 className={f?.status === "LIVE" ? "up" : "text-amber-200"}>
            {f?.status ?? (problem ? "DISCONNECTED" : "Checking…")}
          </h2>
        </div>
        {!synthetic &&
          Object.entries({
            "Last bid": f?.bid,
            "Last ask": f?.ask,
            "Spread · USD": f?.spread,
          }).map(([k, v]) => (
            <div key={k}>
              <p>{k}</p>
              {v == null ? "—" : price(v)}
            </div>
          ))}
        {!synthetic && (
          <div>
            <p>Last tick · UTC</p>
            {stamp(f?.tick_time)}
          </div>
        )}
        <div>
          <p>Stored · {frame}</p>
          {state?.stats.stored.toLocaleString() ?? "—"}
        </div>
      </div>
      {problem && <p className="mt-3">{problem}</p>}
      {state && (
        <p className="mt-4">
          {state.stats.broker} · Coverage UTC {stamp(state.stats.first)} —{" "}
          {stamp(state.stats.last)}
        </p>
      )}
      <details className="mt-3 text-sm">
        <summary className="cursor-pointer">
          Import progress · {f?.pending != null ? f.pending + " queued · " : ""}
          {latest
            ? latest.status + " · " + latest.inserted + " new M1"
            : "No batches reported"}
        </summary>
        {state?.events.map((e, i) => (
          <p className="mt-2 break-all" key={i}>
            {e.filename} ·{" "}
            {e.reason ??
              e.inserted + " added · " + e.duplicates + " duplicates"}
          </p>
        ))}
      </details>
    </section>
  );
}

function Report({ q }: { q: Quality }) {
  return (
    <section className="p-5 mb-4">
      <h2>
        M1 data quality · {q.coverage_pct ?? "—"}% coverage (configured
        calendar)
      </h2>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 my-4">
        {Object.entries({
          Expected: q.expected,
          Observed: q.observed,
          Missing: q.missing,
          "Gaps to review": q.unexpected_gaps,
          "Weekend minutes": q.weekend_closed,
          "Session breaks": q.session_closed,
          "Open minutes": q.incomplete,
          "Price spikes": q.spikes,
        }).map(([k, v]) => (
          <div key={k}>
            <p>{k}</p>
            {v.toLocaleString()}
          </div>
        ))}
      </div>
      <p>{q.explanation}</p>
      <details className="text-sm mt-3">
        <summary className="cursor-pointer">
          Examples and all-time import checks
        </summary>
        {q.gaps.map((g) => (
          <p key={g.start}>
            {stamp(g.start)} UTC · {g.minutes} missing
          </p>
        ))}
        {q.spike_times.map((t) => (
          <p key={t}>{stamp(t)} UTC · spike</p>
        ))}
        <p>{q.duplicates} repeated M1 records</p>
        {Object.entries(q.rejections).map(([k, v]) => (
          <p key={k}>
            {k} · {v} rejected batches
          </p>
        ))}
      </details>
    </section>
  );
}

function query(range: Range) {
  return new URLSearchParams({
    start: String(range.start),
    end: String(range.end),
    frame: range.frame,
    synthetic: String(range.synthetic),
  }).toString();
}

export function Library() {
  const [synthetic, fixture] = useState(false);
  const [frame, change] = useState("M1");
  const [from, start] = useState(day(Date.now() - 86400000));
  const [until, end] = useState(day(Date.now()));
  const [range, select] = useState<Range>();
  const [replay, play] = useState(false);
  const [error, fail] = useState("");
  function open(mode: boolean) {
    const a = Date.parse(from) / 1000,
      b = Date.parse(until) / 1000 + 86400;
    if (!Number.isFinite(a + b) || a >= b || b - a > 31 * 86400 || a < 0) {
      fail("Select 1–31 UTC days from 1970 onward.");
      return;
    }
    fail("");
    select({ start: a, end: b, frame, synthetic });
    play(mode);
  }
  if (replay && range)
    return (
      <Replay
        range={range}
        exit={() => {
          play(false);
          select(undefined);
        }}
      />
    );
  return (
    <>
      <Monitor key={frame + synthetic} frame={frame} synthetic={synthetic} />
      <section className="controls mb-4">
        <label>
          Source
          <select
            value={String(synthetic)}
            onChange={(e) => {
              if (e.target.value === "false" && frame === "D1") change("M1");
              fixture(e.target.value === "true");
              select(undefined);
            }}
          >
            <option value="false">MT5</option>
            <option value="true">Synthetic fixtures</option>
          </select>
        </label>
        <label>
          Timeframe
          <select
            value={frame}
            onChange={(e) => {
              change(e.target.value);
              select(undefined);
            }}
          >
            {["M1", "M5", "M15", "H1", "H4", "D1"].map((f) => (
              <option disabled={!synthetic && f === "D1"} key={f}>
                {f}
              </option>
            ))}
          </select>
        </label>
        <label>
          From · UTC
          <input
            type="date"
            value={from}
            onChange={(e) => {
              start(e.target.value);
              select(undefined);
            }}
          />
        </label>
        <label>
          Through · UTC
          <input
            type="date"
            value={until}
            onChange={(e) => {
              end(e.target.value);
              select(undefined);
            }}
          />
        </label>
        <button className="gold" onClick={() => open(false)}>
          Load history
        </button>
        <button onClick={() => open(true)}>Replay</button>
      </section>
      {error && <p role="alert">{error}</p>}
      {range && <Period range={range} />}
    </>
  );
}

function Period({ range }: { range: Range }) {
  const [result, set] = useState<{ bars: Bar[]; q: Quality }>();
  const [message, show] = useState("");
  useEffect(() => {
    let active = true;
    set(undefined);
    async function run() {
      try {
        const bars: Bar[] = [];
        let cursor: number | null = range.start;
        while (active && cursor !== null) {
          show("Reading history · " + bars.length + " candles");
          const page: { bars: Bar[]; next_start: number | null } = await read(
            "candles?limit=5000&" + query({ ...range, start: cursor }),
          );
          bars.push(...page.bars);
          cursor = page.next_start;
        }
        if (!active) return;
        const q = await read<Quality>("quality?" + query(range));
        if (active) {
          set({ bars, q });
          show(bars.length ? "" : "No complete candles in this period.");
        }
      } catch (e) {
        if (active) show(String(e));
      }
    }
    void run();
    return () => {
      active = false;
    };
  }, [range]);
  return (
    <>
      {message && <p className="mb-4">{message}</p>}
      {result && <Report q={result.q} />}
      {!!result?.bars.length && (
        <Dashboard
          data={{
            bars: result.bars,
            source: range.synthetic ? "synthetic_db" : "history",
            frame: range.frame,
          }}
        />
      )}
    </>
  );
}

export function Replay({
  range,
  preview,
  exit,
}: {
  range?: Range;
  preview?: Snapshot;
  exit: () => void;
}) {
  const [bars, set] = useState<Bar[]>([]);
  const [playing, play] = useState(false);
  const [speed, rate] = useState(1);
  const [done, finish] = useState(false);
  const [error, fail] = useState("");
  const [pending, wait] = useState(false);
  const generation = useRef(0);
  async function step(reset = false) {
    const id = ++generation.current;
    const visible = reset ? [] : bars;
    if (reset) {
      play(false);
      set([]);
      finish(false);
    }
    wait(true);
    fail("");
    try {
      const cursor = visible.length
        ? visible[visible.length - 1].time + 1
        : range?.start;
      const bar = preview
        ? preview.bars[visible.length]
        : (
            await read<{ bar: Bar | null }>(
              "replay?" + query({ ...range!, start: cursor! }),
            )
          ).bar;
      if (id !== generation.current) return;
      if (bar) set([...visible, bar]);
      else {
        finish(true);
        play(false);
      }
    } catch (e) {
      if (id === generation.current) {
        fail(String(e));
        play(false);
      }
    } finally {
      if (id === generation.current) wait(false);
    }
  }
  useEffect(() => {
    void step(true);
    return () => {
      generation.current++;
    };
  }, []);
  useEffect(() => {
    if (!playing || pending || done) return;
    const timer = setTimeout(() => void step(), 1000 / speed);
    return () => clearTimeout(timer);
  }, [bars, playing, speed, pending, done]);
  return (
    <>
      <section className="controls mb-4">
        <small>
          REPLAY ·{" "}
          {range?.synthetic || preview?.source.startsWith("synthetic")
            ? "SYNTHETIC"
            : "HISTORICAL"}{" "}
          · {bars.length} visible
        </small>
        <button
          disabled={done || (!playing && pending)}
          onClick={() => {
            if (playing) {
              generation.current++;
              wait(false);
            }
            play(!playing);
          }}
        >
          {playing ? "Pause" : "Play"}
        </button>
        <button
          disabled={playing || pending || done}
          onClick={() => void step()}
        >
          Next candle
        </button>
        <label>
          Speed
          <select value={speed} onChange={(e) => rate(Number(e.target.value))}>
            {[0.5, 1, 2, 4, 8].map((n) => (
              <option key={n} value={n}>
                {n}×
              </option>
            ))}
          </select>
        </label>
        <button onClick={() => void step(true)}>Reset</button>
        <button onClick={exit}>Exit replay</button>
      </section>
      {done && <p>End of available history</p>}
      {error && <p role="alert">{error}</p>}
      {!!bars.length && (
        <Dashboard
          data={{
            source:
              preview?.source ??
              (range?.synthetic ? "synthetic_db" : "history"),
            bars,
            frame: range?.frame,
          }}
        />
      )}
    </>
  );
}
