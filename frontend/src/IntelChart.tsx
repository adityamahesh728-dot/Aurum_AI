import { useEffect, useLayoutEffect, useRef, useState } from "react";
import {
  createChart,
  ColorType,
  CandlestickSeries,
  LineSeries,
  createSeriesMarkers,
  type UTCTimestamp,
} from "lightweight-charts";
import { Expand, RotateCcw, Layers } from "lucide-react";
import { fmt, type Snapshot, type Level } from "./intelligenceTypes";

const options = [
  "Zones",
  "Trendlines",
  "Pattern",
  "BOS",
  "CHoCH",
  "Swings",
  "Liquidity",
  "Sweep",
  "FVG",
  "Block",
  "Fibonacci",
  "EMA",
  "Bollinger",
  "RSI",
  "MACD",
  "Scenarios",
  "History",
];
const presets: Record<string, string[]> = {
  "Smart Overview": ["Zones", "EMA", "BOS", "CHoCH", "Sweep"],
  Clean: [],
  Structure: ["Swings", "BOS", "CHoCH", "Block"],
  Liquidity: ["Liquidity", "Sweep", "FVG"],
  "Clean Chart": [],
  "Liquidity Analysis": ["Liquidity", "Sweep", "FVG"],
  "Strategy Research": ["Zones", "EMA", "Scenarios", "History"],
  "Technical Analysis": ["EMA", "Bollinger", "RSI", "MACD"],
  "Price Action": [
    "Zones",
    "Trendlines",
    "Pattern",
    "BOS",
    "CHoCH",
    "Swings",
    "Fibonacci",
  ],
  "Market Structure and Liquidity": options.slice(3, 10),
};
const gold = "#e3bc72",
  red = "#f17b7b",
  green = "#41c6a1";
const ts = (n: number) => n as UTCTimestamp;
export function IntelChart({
  d,
  zone,
  pin,
  tz,
  light,
  inspect,
}: {
  d: Snapshot;
  zone?: Level;
  pin?: number;
  tz: string;
  light: boolean;
  inspect: (s: string) => void;
}) {
  const host = useRef<HTMLDivElement>(null),
    shell = useRef<HTMLDivElement>(null);
  const [preset, setPreset] = useState(
    localStorage.intelPreset || "Smart Overview",
  );
  const [flags, setFlags] = useState<string[]>(() => {
    try {
      return JSON.parse(localStorage.intelLayers);
    } catch {
      return presets[preset] || presets["Smart Overview"];
    }
  });
  const [hover, setHover] = useState<number>();
  const [menu, setMenu] = useState(false);
  const reset = useRef(() => {});
  const view = useRef<{ from: UTCTimestamp; to: UTCTimestamp } | null>(null);
  const on = (name: string) => flags.includes(name);
  const smart = preset === "Smart Overview";
  useEffect(() => {
    localStorage.intelLayers = JSON.stringify(flags);
    localStorage.intelPreset = preset;
  }, [flags, preset]);
  const [full, setFull] = useState(false);
  const pattern = d.matrix.find((x) => x.frame === d.frame)?.pattern;
  const pinned = useRef(pin);
  pinned.current = pin;
  const setup = useRef<(s: Snapshot, z?: Level) => void>(() => {});
  useLayoutEffect(() => {
    const el = host.current!;
    const bg = light ? "#ffffff" : "#101419",
      grid = light ? "#edf0f3" : "#1c222a";
    const clock = new Intl.DateTimeFormat("en-GB", {
      timeZone: tz,
      hour: "2-digit",
      minute: "2-digit",
    });
    const chart = createChart(el, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: bg },
        textColor: light ? "#424b59" : "#9da8b8",
        fontSize: 11,
      },
      grid: { vertLines: { color: grid }, horzLines: { color: grid } },
      timeScale: {
        timeVisible: true,
        borderColor: grid,
        tickMarkFormatter: (t: number) => clock.format(t * 1000),
        rightOffset: 4,
      },
      rightPriceScale: { borderColor: grid },
      localization: { timeFormatter: (t: number) => clock.format(t * 1000) },
    });
    const bars = chart.addSeries(CandlestickSeries, {
      upColor: green,
      downColor: red,
      wickUpColor: green,
      wickDownColor: red,
      borderVisible: false,
    });
    const lines: [string, ReturnType<typeof add>][] = [];
    function add(color: string, pane: number) {
      return chart.addSeries(
        LineSeries,
        {
          color,
          lineWidth: 1,
          priceLineVisible: false,
          lastValueVisible: false,
          crosshairMarkerRadius: 2,
        },
        pane,
      );
    }
    if (on("EMA"))
      lines.push(["ema20", add(gold, 0)], ["ema50", add("#819cf2", 0)]);
    if (on("Bollinger"))
      for (const k of ["upper", "sma20", "lower"])
        lines.push([k, add("#8bbce8", 0)]);
    let pane = 0;
    if (on("RSI")) lines.push(["rsi", add("#c094ed", ++pane)]);
    if (on("MACD"))
      lines.push(["macd", add("#77b9ee", ++pane)], ["signal", add(gold, pane)]);
    const markers = createSeriesMarkers(bars, []);
    const overlay = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "svg",
    );
    overlay.style.cssText =
      "position:absolute;inset:0;z-index:3;pointer-events:none;overflow:hidden";
    el.appendChild(overlay);
    let snap = d,
      selected = zone,
      previous = "",
      initialized = false;
    function paint() {
      const width = chart.timeScale().width(),
        height = chart.panes()[0].getHeight();
      overlay.setAttribute("width", String(width));
      overlay.setAttribute("height", String(height));
      if (overlay.contains(document.activeElement)) return;
      overlay.replaceChildren();
      if (!snap.bars.length) return;
      const x = (t: number) => chart.timeScale().timeToCoordinate(ts(t)) ?? 0;
      const y = (p: number) => bars.priceToCoordinate(p) ?? -100;
      const draw = (
        name: string,
        attrs: Record<string, string | number>,
        label: string,
        details: string,
      ) => {
        const node = document.createElementNS(overlay.namespaceURI, name);
        for (const [key, v] of Object.entries(attrs))
          node.setAttribute(key, String(v));
        node.textContent = label;
        node.setAttribute(
          "style",
          "pointer-events:visiblePainted;cursor:pointer",
        );
        node.addEventListener("click", () => inspect(details));
        node.setAttribute("aria-label", details);
        if (name === "text") {
          node.setAttribute("role", "button");
          node.setAttribute("tabindex", "0");
          node.addEventListener("keydown", (e) => {
            if (["Enter", " "].includes((e as KeyboardEvent).key)) {
              e.preventDefault();
              inspect(details);
            }
          });
        }
        overlay.appendChild(node);
      };
      const labels: number[] = [];
      const range = chart.timeScale().getVisibleLogicalRange();
      const dense = range && width / (range.to - range.from) < 6;
      for (const m of [...snap.marks].reverse()) {
        if (labels.length >= (dense ? 2 : smart ? 3 : 9)) break;
        if (
          !visible(m.kind) ||
          !Number.isFinite(m.level) ||
          (dense && !["BOS", "CHoCH", "Sweep"].includes(m.kind))
        )
          continue;
        const left = x(m.time),
          mid = y(m.level) + (m.side > 0 ? 20 : -12);
        if (
          left <= 0 ||
          left > width ||
          mid < 16 ||
          mid > height - 10 ||
          labels.some((v) => Math.abs(v - mid) < 18)
        )
          continue;
        labels.push(mid);
        const reason =
          m.kind === "Sweep"
            ? "Price pierced a prior liquidity level and returned"
            : m.kind === "BOS"
              ? "Continuation break of a structural level"
              : m.kind === "CHoCH"
                ? "Break against the preceding structure"
                : "Structural pivot or shift";
        draw(
          "text",
          {
            x: Math.min(left, width - 54),
            y: mid,
            fill: m.side > 0 ? green : red,
            "font-size": 12,
            "font-weight": 700,
            "data-event": m.kind,
          },
          m.kind,
          [
            m.kind,
            m.layer,
            fmt(m.level),
            new Date((m.at || m.time) * 1000).toISOString(),
            reason,
          ].join(" · "),
        );
      }
      function band(
        lo: number,
        hi: number,
        color: string,
        label: string,
        from = 0,
        focus = false,
      ) {
        const top = y(hi),
          bottom = y(lo),
          mid = (top + bottom) / 2;
        if (bottom < 0 || top > height) return;
        const desc =
          label + " · " + fmt(lo) + (lo !== hi ? " – " + fmt(hi) : "");
        draw(
          "rect",
          {
            x: from,
            y: top,
            width: Math.max(0, width - from),
            height: Math.max(2, bottom - top),
            fill: color,
            "fill-opacity": focus ? 0.3 : 0.095,
            stroke: color,
            "stroke-width": focus ? 2 : 1,
            "stroke-opacity": focus ? 1 : 0.48,
          },
          "",
          desc,
        );
        if (
          !labels.some((i) => Math.abs(i - (mid - 4)) < 18) &&
          mid > 15 &&
          mid < height - 5
        ) {
          labels.push(mid - 4);
          draw(
            "text",
            {
              x: Math.max(6, Math.min(width - 112, from + 6)),
              y: mid - 4,
              fill: color,
              "font-size": 11,
              "font-weight": 600,
            },
            label,
            desc,
          );
        }
      }
      if (pinned.current != null)
        band(pinned.current, pinned.current, gold, "Focus", 0, true);
      if (on("Scenarios"))
        for (const s of snap.scenarios.slice(0, 2))
          for (const p of s.condition?.match(/\d+\.\d+/g) || [])
            band(+p, +p, gold, s.name);
      if (on("History"))
        for (const evt of snap.timeline
          .filter((x) => x.frame === snap.frame && x.level != null)
          .slice(0, 3))
          band(
            evt.level,
            evt.level,
            "#83a9ee",
            evt.kind.slice(0, 12),
            x(evt.at),
          );
      if (selected)
        band(
          selected.lower,
          selected.upper,
          gold,
          "Selected " + selected.frame,
          0,
          true,
        );
      if (on("Zones"))
        for (const z of snap.levels.filter(
          (z) =>
            z.id !== selected?.id &&
            (!smart ||
              z ===
                snap.levels
                  .filter((t) => t.role === z.role)
                  .sort((a, b) => a.distance - b.distance)[0]),
        ))
          band(
            z.lower,
            z.upper,
            z.role === "support" ? green : red,
            z.frame + " " + z.role,
          );
      const close = snap.latest?.close || 0;
      for (const a of snap.areas
        .filter((a) =>
          on(a.kind === "Potential liquidity zone" ? "Liquidity" : a.kind),
        )
        .sort((a, b) => Math.abs(a.mid - close) - Math.abs(b.mid - close))
        .slice(0, 6))
        band(
          a.low,
          a.high,
          a.kind === "FVG" ? "#84aef4" : gold,
          a.kind === "Potential liquidity zone" ? "Liquidity" : a.kind,
          x(a.origin || 0),
        );
      if (on("Fibonacci"))
        for (const [key, v] of Object.entries(snap.fibonacci || {}))
          band(v, v, gold, "Fib " + key);
      const p = snap.matrix.find((r) => r.frame === snap.frame)?.pattern;
      if (
        on("Pattern") &&
        p?.confirmation &&
        p.anchors &&
        p.anchors.length >= 2 &&
        p.anchors.every((a) => x(a.time) > 0)
      ) {
        draw(
          "polyline",
          {
            points: p.anchors
              .map((a) => x(a.time) + "," + y(a.price))
              .join(" "),
            fill: "none",
            stroke: "#b580db",
            "stroke-width": 2,
          },
          "",
          p.name +
            " · " +
            p.state +
            " · confirmed " +
            new Date(p.confirmation * 1000).toISOString(),
        );
      }
      if (on("Pattern") && p)
        for (const v of p.levels) band(v, v, "#c493ed", p.name, x(p.formation));
      if (on("Trendlines"))
        for (const group of [
          ["HH", "LH", "EQH"],
          ["LL", "HL", "EQL"],
        ]) {
          const points = snap.marks
            .filter(
              (m) =>
                group.includes(m.kind) && m.layer === "internal" && m.level,
            )
            .slice(-4);
          if (points.length > 1)
            draw(
              "polyline",
              {
                points: points
                  .map((m) => x(m.origin || m.time) + "," + y(m.level))
                  .join(" "),
                fill: "none",
                stroke: gold,
                "stroke-width": 2,
              },
              "",
              "Confirmed pivots · " +
                points.map((m) => fmt(m.level)).join(" / "),
            );
        }
    }
    chart.timeScale().subscribeVisibleLogicalRangeChange(paint);
    let pending = 0;
    function redraw() {
      cancelAnimationFrame(pending);
      pending = requestAnimationFrame(paint);
    }
    el.addEventListener("pointermove", redraw);
    el.addEventListener("wheel", redraw);
    const observer = new ResizeObserver(() =>
      requestAnimationFrame(() => {
        if (el.isConnected && overlay.isConnected) paint();
      }),
    );
    observer.observe(el);
    chart.subscribeCrosshairMove((e) => setHover(e.time as number | undefined));
    chart.subscribeClick((e) => {
      const m = snap.marks.find((m) => m.time === e.time && visible(m.kind));
      if (m) inspect(m.kind + " · " + m.layer + " · " + fmt(m.level));
    });
    function visible(k: string) {
      return (
        on(k) ||
        (on("Swings") &&
          ["HH", "HL", "LH", "LL", "EQH", "EQL", "High", "Low"].includes(k))
      );
    }
    reset.current = () => chart.timeScale().fitContent();
    setup.current = (data, z) => {
      snap = data;
      selected = z;
      const key = JSON.stringify(data.bars);
      if (previous !== key) {
        const range = initialized
          ? chart.timeScale().getVisibleRange()
          : view.current;
        previous = key;
        bars.setData(data.bars.map((b) => ({ ...b, time: ts(b.time) })));
        for (const [k, line] of lines)
          line.setData(
            data.bars
              .filter((b) => b[k] != null)
              .map((b) => ({ time: ts(b.time), value: b[k] })),
          );
        const seen = new Set<number>();
        markers.setMarkers(
          data.marks
            .filter(
              (m) =>
                visible(m.kind) &&
                m.time >= data.bars[0]?.time &&
                !seen.has(m.time) &&
                seen.add(m.time),
            )
            .slice(smart ? -3 : -14)
            .map((m) => ({
              time: ts(m.time),
              position: m.side > 0 ? "belowBar" : "aboveBar",
              color: m.side > 0 ? green : red,
              shape: "circle",
              text: "",
              size: 0.45,
            })),
        );
        if (
          range &&
          data.bars.length &&
          Number(range.to) >= data.bars[0].time &&
          Number(range.from) <= data.bars[data.bars.length - 1].time
        )
          chart.timeScale().setVisibleRange(range);
        else if (data.bars.length)
          chart.timeScale().setVisibleLogicalRange({
            from: Math.max(
              0,
              data.bars.length - (el.clientWidth < 500 ? 42 : 90),
            ),
            to: data.bars.length + 4,
          });
        initialized = true;
      }
      paint();
    };
    return () => {
      view.current = chart.timeScale().getVisibleRange() as typeof view.current;
      observer.disconnect();
      el.removeEventListener("pointermove", redraw);
      el.removeEventListener("wheel", redraw);
      cancelAnimationFrame(pending);
      overlay.remove();
      chart.remove();
    };
  }, [tz, flags, light]);
  useLayoutEffect(
    () => setup.current(d, zone),
    [d, zone, pin, tz, flags, light],
  );
  const bar = d.bars.find((b) => b.time === hover) || d.bars.at(-1);
  return (
    <div
      ref={shell}
      className={"ic-chart " + (full ? "ic-full" : "")}
      onKeyDown={(e) => {
        if (e.key === "Escape") setFull(false);
      }}
    >
      <div className="ic-row">
        <strong>XAUUSD · {d.frame}</strong>
        <select
          aria-label="Chart preset"
          value={preset}
          onChange={(e) => {
            setPreset(e.target.value);
            setFlags(presets[e.target.value]);
          }}
        >
          {Object.keys(presets).map((x) => (
            <option key={x}>{x}</option>
          ))}
          {preset === "Custom" && <option>Custom</option>}
        </select>
        <button title="Overlays" onClick={() => setMenu(!menu)}>
          <Layers />
        </button>
        <button title="Reset view" onClick={() => reset.current()}>
          <RotateCcw />
        </button>
        <button title="Fullscreen chart" onClick={() => setFull(!full)}>
          <Expand />
        </button>
      </div>
      {menu && (
        <div className="ic-menu">
          {options.map((x) => (
            <label key={x}>
              <input
                type="checkbox"
                checked={on(x)}
                onChange={() => {
                  setPreset("Custom");
                  setFlags(
                    on(x) ? flags.filter((k) => k !== x) : [...flags, x],
                  );
                }}
              />{" "}
              {x}
            </label>
          ))}
        </div>
      )}
      <div className="ic-ohlc">
        {bar && (
          <>
            {hover === bar.time ? "Hover" : "Latest completed"} ·{" "}
            {"open " +
              new Date(bar.time * 1000)
                .toISOString()
                .slice(5, 16)
                .replace("T", " ")}{" "}
            UTC　O {fmt(bar.open)}　H {fmt(bar.high)}　L {fmt(bar.low)}　C{" "}
            {fmt(bar.close)}　{on("EMA") && "EMA 20 / 50"}{" "}
            {on("Pattern") && pattern?.name}{" "}
            {on("RSI") && "RSI " + fmt(bar.rsi)}{" "}
            {on("MACD") && "MACD " + fmt(bar.macd)}
          </>
        )}
      </div>
      <small>
        Green · support / bullish　 Red · resistance / bearish　 Violet ·
        pattern　 Select labels for evidence
      </small>
      <div ref={host} className="ic-plot" />
      {!bar && <div className="ic-empty">No eligible completed candles</div>}
    </div>
  );
}
