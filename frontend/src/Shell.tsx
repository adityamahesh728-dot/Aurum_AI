import { useEffect, useRef, useState } from "react";
import {
  PanelLeft,
  LayoutDashboard,
  ChartCandlestick,
  MessagesSquare,
  ChartSpline,
  Layers3,
  Shapes,
  Network,
  ListChecks,
  FlaskConical,
  History,
  ShieldCheck,
  Radio,
  ClipboardCheck,
  NotebookPen,
  Database,
  Activity,
  Settings,
  Upload,
  Archive,
  Moon,
  Sun,
} from "lucide-react";
import "./shell.css";
const groups = [
  [
    "Main",
    ["intelligence", "Overview", LayoutDashboard],
    ["stream", "Live Chart", ChartCandlestick],
    ["assistant", "AI Assistant", MessagesSquare],
  ],
  [
    "Analysis",
    ["technical", "Technical Indicators", ChartSpline],
    ["zones", "Support and Resistance", Layers3],
    ["patterns", "Chart Patterns", Shapes],
    ["structure", "Market Structure", Network],
    ["strategies", "Strategy Intelligence", ListChecks],
  ],
  [
    "Research",
    ["lab", "Machine Learning Lab", FlaskConical],
    ["backtests", "Backtesting", History],
    ["robustness", "Strategy Robustness", ShieldCheck],
    ["forward", "Forward Testing", Radio],
    ["validation", "Validation Centre", ClipboardCheck],
  ],
  ["Personal", ["journal", "Trader Journal", NotebookPen]],
  [
    "System",
    ["readiness", "Data Readiness", Database],
    ["health", "System Health", Activity],
    ["settings", "Settings", Settings],
    ["native", "MT5 staging", Archive],
    ["preview", "CSV & replay", Upload],
  ],
] as const;
export function Shell() {
  const mobile = () => matchMedia("(max-width: 860px)").matches;
  const [wide, expand] = useState(!mobile() && localStorage.rail18 === "wide");
  const [day, theme] = useState(localStorage.intelTheme === "light");
  const rail = useRef<HTMLDivElement>(null);
  function toggle() {
    expand(!wide);
    if (!mobile()) localStorage.rail18 = wide ? "narrow" : "wide";
  }
  useEffect(() => {
    const refresh = () => theme(localStorage.intelTheme === "light");
    const esc = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        expand(false);
        rail.current?.querySelector("summary")?.focus();
      }
    };
    window.addEventListener("theme18", refresh);
    window.addEventListener("keydown", esc);
    return () => {
      window.removeEventListener("theme18", refresh);
      window.removeEventListener("keydown", esc);
    };
  }, []);
  useEffect(() => {
    document.body.classList.toggle("day18", day);
  }, [day]);
  const current = location.hash.slice(1) || "intelligence";
  return (
    <div className={"rail18 " + (wide ? "wide" : "")} ref={rail}>
      {wide && (
        <button
          className="veil18"
          aria-label="Close navigation"
          onClick={toggle}
        />
      )}
      <nav aria-label="Application" className="opsmenu">
        <details>
          <summary
            aria-expanded={wide}
            aria-label="Toggle navigation"
            title="Toggle navigation"
            onClick={(e) => {
              e.preventDefault();
              toggle();
            }}
          >
            <PanelLeft size={19} />
            <span>AURUM AI</span>
          </summary>
        </details>
        <div className="routes18">
          {groups.map(([label, ...items]) => (
            <div key={label}>
              <small>{label}</small>
              {items.map(([id, name, Icon]) => (
                <a
                  key={id}
                  href={"#" + id}
                  aria-label={name}
                  title={name}
                  aria-current={id === current ? "page" : undefined}
                  onClick={() => {
                    if (mobile()) expand(false);
                    window.scrollTo(0, 0);
                  }}
                >
                  <Icon size={17} />
                  <span data-name={name} />
                </a>
              ))}
            </div>
          ))}
          <button
            title="Change appearance"
            aria-label="Change appearance"
            onClick={() => {
              localStorage.intelTheme = day ? "dark" : "light";
              window.dispatchEvent(new Event("theme18"));
            }}
          >
            {day ? <Moon size={17} /> : <Sun size={17} />}
            <span>{day ? "Dark" : "Light"} theme</span>
          </button>
        </div>
      </nav>
    </div>
  );
}
