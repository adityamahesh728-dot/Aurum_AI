import { Database, Layers, ChartCandlestick } from "lucide-react";
import { Chart, price, displayTime, type Bar } from "./Chart";
export type Snapshot = {
  bars: Bar[];
  source:
    | "synthetic"
    | "synthetic_csv"
    | "unverified"
    | "synthetic_db"
    | "history"
    | "native";
  frame?: string;
};
export function Dashboard({ data }: { data: Snapshot }) {
  const { bars } = data;
  const local = data.source === "native";
  const clock = local ? "Broker" : "UTC";
  const first = bars[0],
    last = bars[bars.length - 1];
  const delta = last.close - first.open;
  const demo = data.source === "synthetic";
  const high = Math.max(...bars.map((b) => b.high)),
    low = Math.min(...bars.map((b) => b.low));
  return (
    <>
      <section className="flex items-center flex-wrap gap-6 p-6 mb-4">
        <div className="flex gap-3 items-center">
          <div className="icon">
            <Layers />
          </div>
          <div>
            <h2>XAUUSD</h2>
            <p>Gold / US Dollar</p>
          </div>
        </div>
        <div>
          <p>{local ? "Last price · USD" : "Last close · USD"}</p>
          <strong className="text-2xl">{price(last.close)}</strong>
        </div>
        <div>
          <p>Period change</p>
          <strong className={delta >= 0 ? "up" : "down"}>
            {delta >= 0 ? "+" : ""}
            {price(delta)} ({((100 * delta) / first.open).toFixed(2)}%)
          </strong>
        </div>
        <div className="ml-auto text-right">
          <em className="badge">
            {local
              ? "HISTORICAL · M1"
              : demo
                ? "Synthetic demo"
                : data.source === "synthetic_csv"
                  ? "Synthetic CSV"
                  : data.source === "synthetic_db"
                    ? "Synthetic fixture"
                    : data.source === "history"
                      ? "HISTORICAL"
                      : "Unverified CSV"}
          </em>
          <p className="mt-2">
            {local
              ? "Broker time · Native MT5"
              : data.source === "history"
                ? "Closed bars · UTC"
                : data.source.startsWith("synthetic")
                  ? "SYNTHETIC · Offline"
                  : "HISTORICAL · Offline"}
          </p>
        </div>
      </section>
      <div className="grid lg:grid-cols-[1fr_300px] gap-4">
        <Chart bars={bars} />
        <section className="p-5">
          <h2>
            <ChartCandlestick />
            Period range
          </h2>
          <div className="flex justify-between mt-6">
            <div>
              <p>Low</p>
              {price(low)}
            </div>
            <div className="text-right">
              <p>High</p>
              {price(high)}
            </div>
          </div>
          <div className="h-1 bg-gradient-to-r from-rose-400 to-teal-400 relative my-4 rounded">
            <div
              className="absolute size-3 rounded-full bg-white border-2 border-black -translate-x-1/2 -top-1"
              style={{
                left:
                  (high === low
                    ? 50
                    : (100 * (last.close - low)) / (high - low)) + "%",
              }}
            />
          </div>
          <p>Marker shows last close</p>
          <hr className="my-6 border-zinc-800" />
          <h2>
            <Database />
            Data snapshot
          </h2>
          {Object.entries({
            Candles: bars.length,
            Interval: data.frame ?? (demo ? "5 min" : "As supplied"),
            ["First · " + clock]: displayTime(first),
            ["Last · " + clock]: displayTime(last),
            Source: local
              ? "Native MT5"
              : data.source === "history"
                ? "MT5"
                : demo || data.source === "synthetic_db"
                  ? "Generated"
                  : "User upload",
          }).map(([k, v]) => (
            <div className="flex justify-between text-sm mt-5" key={k}>
              <p>{k}</p>
              {v}
            </div>
          ))}
        </section>
      </div>
      <section className="mt-4 p-5 overflow-x-auto">
        <h2>Latest candles</h2>
        <table className="w-full text-right text-sm whitespace-nowrap mt-3">
          <thead>
            <tr>
              {["Time (" + clock + ")", "Open", "High", "Low", "Close"].map(
                (k) => (
                  <th key={k}>{k}</th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {bars
              .slice(-5)
              .reverse()
              .map((b) => (
                <tr key={b.time}>
                  <td>{displayTime(b)}</td>
                  <td>{price(b.open)}</td>
                  <td>{price(b.high)}</td>
                  <td>{price(b.low)}</td>
                  <td className={b.close >= b.open ? "up" : "down"}>
                    {price(b.close)}
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
