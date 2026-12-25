import { receiver } from "./feed15";
import { Reliability } from "./Reliability";
import { useEffect, useState } from "react";
import { Chart, displayTime, price, type Bar } from "./Chart";

type Packet = {
  status: string;
  database: string;
  session?: string;
  frame: string;
  broker?: string;
  connected?: boolean;
  tick?: number;
  age?: number;
  heartbeat?: number;
  received_age?: number;
  bid?: number;
  ask?: number;
  spread?: number;
  latest?: Bar;
  forming?: Bar & { source: string };
  bars?: Bar[];
};
function clock(t?: number) {
  return t
    ? new Date(t * 1000).toISOString().slice(0, 19).replace("T", " ")
    : "—";
}
function Candle({
  title,
  bar,
  detail,
}: {
  title: string;
  bar?: Bar;
  detail: string;
}) {
  return (
    <section className="p-5 min-w-0">
      <small>{title}</small>
      <p className="mt-2">
        {bar ? displayTime(bar) + " UTC" : "—"} · {detail}
      </p>
      {bar && (
        <div className="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-3">
          {(["open", "high", "low", "close"] as const).map((k) => (
            <div key={k}>
              <p className="capitalize">{k}</p>
              <strong>{price(bar[k])}</strong>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
export function Stream() {
  const [frame, change] = useState("M1");
  const [state, set] = useState<Packet>();
  const [retry, reconnect] = useState(0);
  const [bars, setBars] = useState<Bar[]>([]);
  useEffect(() => {
    let timer: number;
    let mounted = true;
    setBars([]);
    set(undefined);
    const track = receiver();
    const source = new EventSource("/api/stream?frame=" + frame);
    const lost = () => {
      if (mounted) set({ frame, status: "DISCONNECTED", database: "Unknown" });
    };
    source.onerror = () => {
      track();
      lost();
    };
    source.onmessage = (event) => {
      if (!mounted) return;
      const step = track(event.lastEventId);
      if (step === "duplicate") return;
      const update = JSON.parse(event.data) as Packet;
      if (step === "gap" && !update.bars) {
        setBars([]);
        lost();
        reconnect((n) => n + 1);
        return;
      }
      if (update.bars) setBars(update.bars);
      set(update);
      clearTimeout(timer);
      timer = window.setTimeout(lost, 6000);
    };
    timer = window.setTimeout(lost, 6000);
    return () => {
      mounted = false;
      clearTimeout(timer);
      source.close();
    };
  }, [frame, retry]);
  const forming = state?.forming;
  const chart =
    forming && (!bars.length || bars[bars.length - 1].time < forming.time)
      ? [...bars, forming]
      : bars;
  return (
    <>
      <section className="p-5 mb-4">
        <div className="flex flex-wrap gap-4 justify-between items-center">
          <div>
            <small>{state?.broker ?? "MT5"} · XAUUSD</small>
            <h2
              className={state?.status === "LIVE" ? "up" : "text-amber-200"}
              data-testid="status"
            >
              {state?.status ?? "Connecting…"}
            </h2>
          </div>
          <div className="flex flex-wrap gap-2">
            {["M1", "M5", "M15", "H1", "H4", "D1"].map((f) => (
              <button
                disabled={f === "D1"}
                title={f === "D1" ? "Awaiting native validation" : f}
                key={f}
                className={frame === f ? "gold" : ""}
                onClick={() => {
                  if (f !== frame) {
                    set(undefined);
                    setBars([]);
                    change(f);
                  }
                }}
              >
                {f}
              </button>
            ))}
          </div>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 my-5">
          {Object.entries({
            Bid: state?.bid,
            Ask: state?.ask,
            "Spread · USD": state?.spread,
          }).map(([k, v]) => (
            <div key={k}>
              <p>{k}</p>
              <strong data-testid={k} className="text-xl">
                {v == null ? "—" : price(v)}
              </strong>
            </div>
          ))}
          <div>
            <p>Tick age</p>
            <strong className="text-xl">
              {state?.age == null ? "—" : state.age + " s"}
            </strong>
          </div>
        </div>
        <div className="flex gap-x-6 gap-y-2 flex-wrap">
          <p data-testid="tick">Last tick · {clock(state?.tick)} UTC</p>
          <p data-testid="heartbeat">
            Heartbeat · {clock(state?.heartbeat)} UTC
          </p>
          <p>Database · {state?.database ?? "Checking"}</p>
          <p>Broker session · {state?.session ?? "Unknown"}</p>
          <p>
            Feed · {state?.connected ? "Connected" : "No current heartbeat"}
          </p>
        </div>
      </section>
      <div className="grid lg:grid-cols-2 gap-4 mb-4">
        <Candle
          title={"FORMING · " + frame}
          bar={forming}
          detail={
            forming
              ? forming.source + " · provisional"
              : "Awaiting current inputs"
          }
        />
        <Candle
          title={"LAST CLOSED · " + frame}
          bar={state?.latest}
          detail="PostgreSQL"
        />
      </div>
      {chart.length > 0 && <Chart key={frame} bars={chart} streaming />}
      <p className="mt-3">
        Gold marks the forming candle. Sampled bids can miss ticks. Only
        completed MT5 bars enter history. Tick age includes the exporter
        interval and clock differences.
      </p>
      <Reliability
        feed={state?.status}
        age={state?.age}
        database={state?.database}
      />
    </>
  );
}
