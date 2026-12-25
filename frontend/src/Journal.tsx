import { useState } from "react";
import type { Snapshot } from "./intelligenceTypes";
type Entry = {
  snapshot_id?: string;
  id: string;
  saved: string;
  observed: number;
  mode: string;
  frame: string;
  summary: string;
  conflicts: string[];
  support: string;
  notes: string;
  scenario: string;
  tags: string;
  strategy: string;
  interpretation: string;
  chart: number[][];
  status: string;
  levels: string[];
};
type Outcome = { at: string; outcome: string; lessons: string };
const key = "aurum.journal.13";
function read<T>(k: string, fallback: T): T {
  try {
    return JSON.parse(localStorage.getItem(k) || "null") ?? fallback;
  } catch {
    return fallback;
  }
}
const iso = (t: number) => new Date(t * 1000).toISOString();
function Mini({ bars }: { bars: number[][] }) {
  const lo = Math.min(...bars.map((b) => b[3])),
    hi = Math.max(...bars.map((b) => b[2]));
  const y = (n: number) => 98 - (96 * (n - lo)) / (hi - lo || 1);
  return (
    <svg
      viewBox={"0 0 " + bars.length * 7 + " 100"}
      role="img"
      aria-label="Saved closed candles"
    >
      {bars.map(([t, o, h, l, c], i) => (
        <g key={t} stroke={o <= c ? "var(--green)" : "var(--red)"}>
          <line x1={i * 7 + 3} x2={i * 7 + 3} y1={y(h)} y2={y(l)} />
          <line
            x1={i * 7 + 3}
            x2={i * 7 + 3}
            y1={y(o)}
            y2={y(c)}
            strokeWidth="4"
          />
        </g>
      ))}
    </svg>
  );
}
export default function Journal({
  d: incoming,
  status: incomingStatus,
}: {
  d: Snapshot;
  status: string;
}) {
  const [{ d, status }] = useState(() => ({
    d: incoming,
    status: incomingStatus,
  }));
  const [entries, set] = useState(() => read<Entry[]>(key, [])),
    [query, search] = useState(""),
    [date, day] = useState(""),
    [filter, choose] = useState(""),
    [message, note] = useState("");
  const past = d.status === "HISTORICAL";
  const visible = entries.filter(
    (x) =>
      x.mode === d.mode &&
      (!past || Date.parse(x.saved) <= d.as_of * 1000) &&
      x.observed <= d.as_of &&
      (!date || iso(x.observed).startsWith(date)) &&
      (!filter || x.strategy === filter) &&
      [x.notes, x.tags, x.strategy, x.interpretation, x.scenario]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  function store(next: Entry[]) {
    localStorage.setItem(key, JSON.stringify(next));
    set(next);
  }
  function outcome(id: string) {
    const v = read<Outcome | null>(key + id, null);
    return v && (!past || Date.parse(v.at) <= d.as_of * 1000) ? v : null;
  }
  const strategies = [...new Set(d.comparison.map((x) => x.name))];
  return (
    <div className="journal13">
      <h3>Research journal · {d.mode}</h3>
      <p>
        Frozen {iso(d.as_of)} · {d.frame}. Reopen Journal for a new snapshot.
        Private to this browser. Original observations are locked on save. Open
        Current to review notes written after a replay cutoff.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          const get = (k: string) => String(data.get(k) || "");
          try {
            store([
              {
                id: crypto.randomUUID(),
                snapshot_id: d.snapshot_id,
                saved: new Date().toISOString(),
                observed: d.as_of,
                frame: d.frame,
                mode: d.mode,
                status,
                summary: d.brief.summary,
                conflicts: d.brief.conflicts || [],
                levels: d.levels.map((z) => z.id),
                chart: d.bars
                  .slice(-64)
                  .map((b) => [b.time, b.open, b.high, b.low, b.close]),
                strategy: get("strategy"),
                notes: get("Notes"),
                tags: get("Tags"),
                support: get("Supporting evidence"),
                interpretation: get("Interpretation"),
                scenario: get("Expected scenario"),
              },
              ...entries,
            ]);
            note("Observation saved locally");
            e.currentTarget.reset();
          } catch {
            note("Could not save. Check browser storage.");
          }
        }}
      >
        <label>
          Strategy hypothesis
          <select name="strategy">
            <option value="">No selection</option>
            {strategies.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        {[
          "Interpretation",
          "Supporting evidence",
          "Expected scenario",
          "Notes",
          "Tags",
        ].map((k) => (
          <label key={k}>
            {k}
            <input name={k} maxLength={600} required={k === "Interpretation"} />
          </label>
        ))}
        <button disabled={!d.bars.length}>Save observation</button>
      </form>
      <p role="status">{message}</p>
      <div className="strip13">
        <input
          aria-label="Search journal"
          placeholder="Search notes or tags"
          value={query}
          onChange={(e) => search(e.target.value)}
        />
        <input
          aria-label="Observation date"
          type="date"
          onChange={(e) => day(e.target.value)}
        />
        <select
          aria-label="Filter strategy"
          onChange={(e) => choose(e.target.value)}
        >
          <option value="">All strategies</option>
          {strategies.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
        <button
          onClick={() => {
            const a = document.createElement("a");
            a.download = "aurum-journal.json";
            a.href = URL.createObjectURL(
              new Blob([
                JSON.stringify(
                  visible.map((x) => ({
                    original: x,
                    followup: outcome(x.id),
                  })),
                ),
              ]),
            );
            a.click();
            setTimeout(() => URL.revokeObjectURL(a.href), 1000);
          }}
        >
          Export filtered
        </button>
      </div>
      {visible.map((x) => {
        const follow = outcome(x.id);
        return (
          <details key={x.id}>
            <summary>
              {iso(x.observed)} · {x.frame} · {x.interpretation}
            </summary>
            <Mini bars={x.chart} />
            <p>
              Saved {x.saved} · {x.status} at capture · {x.strategy} · {x.tags}
            </p>
            <p>
              {x.summary} {x.support}
            </p>
            <p>Conflicts · {x.conflicts.join(" / ") || "None recorded"}</p>
            <p>
              {x.scenario} · {x.notes}
            </p>
            {follow ? (
              <p>
                {follow.at} · {follow.outcome} · {follow.lessons}
              </p>
            ) : (
              !past && (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const v = new FormData(e.currentTarget);
                    if (!localStorage.getItem(key + x.id))
                      localStorage.setItem(
                        key + x.id,
                        JSON.stringify({
                          at: new Date().toISOString(),
                          outcome: v.get("outcome"),
                          lessons: v.get("lessons"),
                        }),
                      );
                    set([...entries]);
                  }}
                >
                  <input
                    required
                    name="outcome"
                    aria-label="Outcome"
                    placeholder="Subsequent outcome"
                  />
                  <input
                    name="lessons"
                    aria-label="Lessons"
                    placeholder="Lessons learned"
                  />
                  <button>Attach outcome</button>
                </form>
              )
            )}
            {!past && (
              <button
                onClick={() => {
                  if (
                    confirm("Delete this personal observation and its outcome?")
                  ) {
                    store(entries.filter((y) => y.id !== x.id));
                    localStorage.removeItem(key + x.id);
                  }
                }}
              >
                Delete observation
              </button>
            )}
          </details>
        );
      })}
    </div>
  );
}
