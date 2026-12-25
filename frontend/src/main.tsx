import { lazy, Suspense } from "react";
import { Shell } from "./Shell";
import Operations from "./Operations";
const Validation = lazy(() => import("./Validation"));
const Forward = lazy(() => import("./Forward"));
const Assistant = lazy(() => import("./Assistant"));
const Robustness = lazy(() => import("./Robustness"));
const Backtests = lazy(() => import("./Backtests"));
const Strategies = lazy(() => import("./Strategies"));
const Lab = lazy(() => import("./Lab"));
const Intelligence = lazy(() => import("./Intelligence"));
const Structure = lazy(() =>
  import("./Structure").then((x) => ({ default: x.Structure })),
);
const Patterns = lazy(() =>
  import("./Patterns").then((x) => ({ default: x.Patterns })),
);
const Readiness = lazy(() =>
  import("./Readiness").then((x) => ({ default: x.Readiness })),
);
const Zones = lazy(() => import("./Zones").then((x) => ({ default: x.Zones })));
const Technical = lazy(() =>
  import("./Technical").then((x) => ({ default: x.Technical })),
);
import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { Upload, ShieldCheck, RotateCcw, X } from "lucide-react";
import { Dashboard, type Snapshot } from "./Dashboard";
import { Library, Replay } from "./History";
const Stream = lazy(() =>
  import("./Stream").then((x) => ({ default: x.Stream })),
);
const Native = lazy(() =>
  import("./Native").then((x) => ({ default: x.Native })),
);
import "./style.css";

function App() {
  const [mode, setMode] = useState(
    location.hash === "#structure"
      ? "structure"
      : location.hash === "#patterns"
        ? "patterns"
        : location.hash === "#readiness"
          ? "readiness"
          : location.hash === "#zones"
            ? "zones"
            : location.hash === "#technical"
              ? "technical"
              : location.hash === "#native"
                ? "native"
                : location.hash === "#stream"
                  ? "stream"
                  : "preview",
  );
  function view(next: string) {
    setMode(next);
    history.replaceState(
      null,
      "",
      next === "structure"
        ? "#structure"
        : next === "patterns"
          ? "#patterns"
          : next === "readiness"
            ? "#readiness"
            : next === "zones"
              ? "#zones"
              : next === "technical"
                ? "#technical"
                : next === "native"
                  ? "#native"
                  : next === "stream"
                    ? "#stream"
                    : "#preview",
    );
  }
  const [data, setData] = useState<Snapshot>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const modal = useRef<HTMLDialogElement>(null);
  async function load(file?: File) {
    setBusy(true);
    setError("");
    try {
      const body = new FormData();
      if (file) body.append("file", file);
      if (file && file.size > 5 * 1024 * 1024)
        throw Error("Maximum file size is 5 MiB.");
      const response = await fetch(
        file ? "/api/import" : "/api/demo",
        file ? { method: "POST", body } : undefined,
      );
      const result = await response.json();
      if (!response.ok)
        throw Error(result.detail || "Could not load snapshot.");
      setData(result);
      if (file) view("preview");
    } catch (e) {
      setError(
        e instanceof TypeError || e instanceof SyntaxError
          ? "API unavailable. Check the local server."
          : String(e),
      );
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    void load();
  }, []);
  return (
    <>
      <header>
        <div className="wrap flex items-center gap-3 h-18">
          <svg width="36" height="34" viewBox="0 0 36 34" fill="#eac67a">
            <path d="M0 31 16 2h5L6 31zm12 0L23 11l12 20h-7l-5-9-5 9z" />
          </svg>
          <a
            href="/"
            className="tracking-[.18em] text-lg font-bold"
            title="Market Intelligence"
          >
            AURUM <em>AI</em>
          </a>
          <span className="ml-auto text-xs text-zinc-400 flex items-center gap-2">
            <ShieldCheck size={16} /> Read only
          </span>
        </div>
      </header>
      <main className="wrap py-8">
        <div className="flex justify-between items-center flex-wrap gap-4 mb-6">
          <div>
            <small>
              {mode === "zones"
                ? "XAUUSD / PRICE STRUCTURE"
                : mode === "technical"
                  ? "XAUUSD / ANALYSIS"
                  : mode === "stream"
                    ? "MARKET MONITOR"
                    : "HISTORICAL WORKSPACE"}
            </small>
            <h1 className="text-3xl font-semibold mt-1">
              {mode === "zones"
                ? "Support & Resistance"
                : mode === "readiness"
                  ? "Data readiness"
                  : mode === "patterns"
                    ? "Pattern Intelligence"
                    : mode === "structure"
                      ? "Market Structure"
                      : mode === "technical"
                        ? "Technical Intelligence"
                        : "Gold overview"}
            </h1>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              className={mode === "structure" ? "gold" : ""}
              onClick={() =>
                view(mode === "structure" ? "preview" : "structure")
              }
            >
              {mode === "structure" ? "Overview" : "Structure"}
            </button>
            <button
              className={mode === "patterns" ? "gold" : ""}
              onClick={() => view(mode === "patterns" ? "preview" : "patterns")}
            >
              {mode === "patterns" ? "Overview" : "Patterns"}
            </button>
            <button
              className={mode === "readiness" ? "gold" : ""}
              onClick={() =>
                view(mode === "readiness" ? "preview" : "readiness")
              }
            >
              {mode === "readiness" ? "Overview" : "Readiness"}
            </button>
            <button
              className={mode === "zones" ? "gold" : ""}
              onClick={() => view(mode === "zones" ? "preview" : "zones")}
            >
              {mode === "zones" ? "Preview" : "Support & Resistance"}
            </button>
            <button
              className={mode === "technical" ? "gold" : ""}
              onClick={() =>
                view(mode === "technical" ? "preview" : "technical")
              }
            >
              {mode === "technical" ? "Preview" : "Technical Intelligence"}
            </button>
            <button
              className={mode === "stream" ? "gold" : ""}
              onClick={() => view(mode === "stream" ? "preview" : "stream")}
            >
              {mode === "stream" ? "Preview" : "Stream"}
            </button>
            <button
              onClick={() => {
                const next = mode === "native" ? "preview" : "native";
                view(next);
              }}
            >
              {mode === "native" ? "Preview" : "MT5 archive"}
            </button>
            <button
              onClick={() => view(mode === "library" ? "preview" : "library")}
            >
              {mode === "library" ? "Preview" : "Market data"}
            </button>
            {mode === "preview" && data && (
              <button onClick={() => view("replay")}>Replay</button>
            )}
            {data?.source !== "synthetic" && (
              <button
                disabled={busy}
                onClick={() => {
                  view("preview");
                  void load();
                }}
              >
                <RotateCcw size={16} />
                Load demo
              </button>
            )}
            <button
              className="gold"
              disabled={busy}
              onClick={() => modal.current?.showModal()}
            >
              <Upload size={16} />
              Import CSV
            </button>
          </div>
        </div>
        <dialog
          ref={modal}
          className="m-auto p-6 max-w-md rounded-xl bg-zinc-900 text-white"
        >
          <button
            className="float-right"
            aria-label="Close"
            onClick={() => modal.current?.close()}
          >
            <X size={15} />
          </button>
          <h2>Import XAUUSD history</h2>
          <p className="my-5 text-sm text-zinc-300">
            Choose a UTF-8 CSV with timestamp, open, high, low, close. Use
            ascending UTC times like 2025-02-03T09:00:00Z. Use MT5 archive for
            the stored native export. Convert other broker times to UTC first.
            Maximum 5 MiB and 50,000 bars.
          </p>
          <input
            className="w-full text-sm file:text-amber-200 file:mr-3"
            type="file"
            accept=".csv,.tsv"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) {
                modal.current?.close();
                void load(file);
                e.target.value = "";
              }
            }}
          />
        </dialog>
        {busy && <p role="status">Loading history…</p>}
        {error && (
          <p role="alert" className="down mb-4">
            {error} {data && "Previous snapshot retained."}
          </p>
        )}
        {mode === "structure" ? (
          <Suspense fallback={<p>Loading structure…</p>}>
            <Structure />
          </Suspense>
        ) : mode === "patterns" ? (
          <Patterns />
        ) : mode === "readiness" ? (
          <Readiness />
        ) : mode === "zones" ? (
          <Zones />
        ) : mode === "technical" ? (
          <Technical />
        ) : mode === "stream" ? (
          <Stream />
        ) : mode === "native" ? (
          <Native />
        ) : mode === "library" ? (
          <Library />
        ) : mode === "replay" && data ? (
          <Replay preview={data} exit={() => view("preview")} />
        ) : (
          data && (
            <Dashboard key={data.bars[0].time + data.source} data={data} />
          )
        )}
        <footer className="py-5 text-xs text-zinc-400">
          Read-only workspace · TradingView Lightweight Charts™ · Copyright (c)
          2026{" "}
          <a className="underline" href="https://www.tradingview.com/">
            TradingView, Inc.
          </a>
        </footer>
      </main>
    </>
  );
}

const root = createRoot(document.getElementById("root")!);
function route() {
  root.render(
    <>
      <Shell key={"menu-" + location.hash} />
      {location.hash === "#validation" ? (
        <Suspense fallback="Opening audit">
          <Validation />
        </Suspense>
      ) : location.hash === "#health" || location.hash === "#settings" ? (
        <Suspense fallback="Opening operations">
          <Operations settings={location.hash === "#settings"} />
        </Suspense>
      ) : location.hash === "#forward" ? (
        <Suspense fallback="Opening forward testing">
          <div className="intel lab">
            <Forward />
          </div>
        </Suspense>
      ) : location.hash === "#assistant" ? (
        <Suspense fallback="Opening assistant…">
          <Assistant />
        </Suspense>
      ) : location.hash === "#robustness" ? (
        <Suspense fallback="Reading robustness study…">
          <Robustness />
        </Suspense>
      ) : location.hash === "#backtests" ? (
        <Suspense fallback="Loading Backtesting Lab…">
          <Backtests />
        </Suspense>
      ) : location.hash === "#strategies" ? (
        <Suspense fallback="Loading rules…">
          <Strategies />
        </Suspense>
      ) : location.hash === "#lab" ? (
        <Suspense fallback={<p>Loading lab…</p>}>
          <Lab />
        </Suspense>
      ) : location.hash &&
        location.hash !== "#intelligence" &&
        location.hash !== "#journal" ? (
        <Suspense fallback="Loading workspace…">
          <App key={location.hash} />
        </Suspense>
      ) : (
        <Suspense
          fallback={
            <div style={{ padding: 32 }}>Loading market intelligence…</div>
          }
        >
          <Intelligence />
        </Suspense>
      )}
    </>,
  );
}
window.addEventListener("hashchange", route);
route();
