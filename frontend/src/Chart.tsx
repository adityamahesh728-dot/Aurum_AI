import { useLayoutEffect, useRef, useState } from "react";
import {
  CandlestickSeries,
  ColorType,
  createChart,
  type UTCTimestamp,
} from "lightweight-charts";
import { Maximize, Minus, Plus, type LucideIcon } from "lucide-react";

export type Bar = {
  time: UTCTimestamp;
  brokerTime?: string;
  is_closed?: boolean;
  open: number;
  high: number;
  low: number;
  close: number;
};
export const price = (n: number) =>
  n.toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 6,
  });
export const displayTime = (b: Bar) =>
  b.brokerTime ??
  new Date(b.time * 1000).toISOString().slice(0, 19).replace("T", " ");

export function Chart({
  bars,
  streaming = false,
  lines,
}: {
  bars: Bar[];
  streaming?: boolean;
  lines?: { price: number; title: string; color: string }[];
}) {
  const host = useRef<HTMLDivElement>(null);
  const adjust = useRef<(factor: number) => void>(() => {});
  const draw = useRef<(data: Bar[]) => void>(() => {});
  const [hover, setHover] = useState<Bar>();
  const controls: [LucideIcon, number, string][] = [
    [Minus, 1.4, "Zoom out"],
    [Plus, 0.7, "Zoom in"],
    [Maximize, 0, "Fit all"],
  ];
  const bar = hover ?? bars[bars.length - 1];
  useLayoutEffect(() => {
    setHover(undefined);
    const local = Boolean(bars[0]?.brokerTime);
    const label = (key: unknown) => bars[Number(key) - 1]?.brokerTime ?? "";
    const chart = createChart(host.current!, {
      autoSize: true,
      ...(local ? { localization: { timeFormatter: label } } : {}),
      layout: {
        background: { type: ColorType.Solid, color: "#111316" },
        textColor: "#9299a5",
      },
      grid: {
        vertLines: { color: "#1d2025" },
        horzLines: { color: "#22252a" },
      },
      timeScale: {
        timeVisible: true,
        ...(local
          ? {
              tickMarkFormatter: (key: unknown) => label(key).slice(5, 16),
              tickMarkMaxCharacterLength: 12,
            }
          : {}),
        secondsVisible: true,
        borderColor: "#292c30",
      },
      rightPriceScale: { borderVisible: false },
    });
    const digits = (bars: Bar[]) =>
      bars.reduce(
        (digits, b) =>
          Math.max(
            digits,
            ...[b.open, b.high, b.low, b.close].map(
              (v) => String(v).split(".")[1]?.length ?? 0,
            ),
          ),
        2,
      );
    let precision = 2;
    const upColor = "#44c8ab",
      downColor = "#f17879";
    const series = chart.addSeries(CandlestickSeries, {
      upColor,
      downColor,
      wickUpColor: upColor,
      wickDownColor: downColor,
      borderVisible: false,
      priceFormat: { type: "price", precision, minMove: 10 ** -precision },
    });

    lines?.forEach((line) =>
      series.createPriceLine({ ...line, lineWidth: 1, lineStyle: 2 }),
    );
    chart.subscribeCrosshairMove((e) =>
      setHover(e.seriesData.get(series) as Bar | undefined),
    );
    const scale = chart.timeScale();
    adjust.current = (factor) => {
      const range = scale.getVisibleLogicalRange();
      if (!factor || !range) scale.fitContent();
      else
        scale.setVisibleLogicalRange({
          from: range.to - Math.max(4, (range.to - range.from) * factor),
          to: range.to,
        });
    };
    let previous: Bar[] = [];
    draw.current = (data) => {
      const last = data[data.length - 1];
      const append =
        previous.length > 0 &&
        data.length === previous.length + 1 &&
        data[0] === previous[0] &&
        data.at(-2) === previous.at(-1);
      precision = append ? Math.max(precision, digits([last])) : digits(data);
      series.applyOptions({
        priceFormat: { type: "price", precision, minMove: 10 ** -precision },
      });
      const provisional =
        last.is_closed === false
          ? { ...last, color: "#eac67a", wickColor: "#eac67a" }
          : last;
      const replace =
        streaming &&
        previous.length === data.length &&
        last.time === previous.at(-1)?.time &&
        previous[0] === data[0];
      if (append || replace) series.update(provisional);
      else {
        setHover(undefined);
        series.setData(
          last.is_closed === false ? [...data.slice(0, -1), provisional] : data,
        );
        if (!streaming || !previous.length)
          scale.setVisibleLogicalRange({
            from: Math.max(0, data.length - 118),
            to: data.length + 3,
          });
      }
      previous = data;
    };
    return () => chart.remove();
  }, [lines]);
  useLayoutEffect(() => draw.current(bars), [bars, lines]);
  return (
    <section className="min-w-0 overflow-hidden">
      <div className="flex items-center justify-between p-5">
        <h2>Price action</h2>
        <div className="flex gap-1">
          {controls.map(([Icon, factor, label]) => (
            <button
              key={label}
              title={label}
              onClick={() => adjust.current(factor)}
            >
              <Icon size={15} />
            </button>
          ))}
        </div>
      </div>
      <div className="px-5 pb-4 flex flex-wrap gap-3 font-mono text-xs text-zinc-400">
        {displayTime(bar)} {bar.brokerTime ? "broker" : "UTC"}{" "}
        {(["open", "high", "low", "close"] as const).map((k) => (
          <span key={k}>
            {k[0].toUpperCase()}{" "}
            <b className={bar.close >= bar.open ? "up" : "down"}>
              {price(bar[k])}
            </b>
          </span>
        ))}
      </div>
      <div ref={host} className="h-[clamp(340px,46vh,600px)]" />
    </section>
  );
}
