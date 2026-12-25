import { useState, useEffect } from "react";
export function StrategyContext({
  frame,
  mode,
  at,
  stamp,
  current,
}: {
  frame: string;
  mode: string;
  at: number;
  stamp?: number;
  current: boolean;
}) {
  const [text, set] = useState("");
  useEffect(() => {
    const c = new AbortController();
    set("");
    if (current && stamp)
      fetch(
        `/api/strategies?frame=${frame}&mode=${mode}${at ? "&as_of=" + at : ""}`,
        { signal: c.signal },
      )
        .then((r) => (r.ok ? r.json() : null))
        .then((d) => {
          if (!c.signal.aborted && d?.stamp === stamp) set(d.brief);
        })
        .catch(() => {});
    return () => c.abort();
  }, [frame, mode, at, stamp, current]);
  return (
    <a
      style={{ display: "block", color: "#c59846", paddingBottom: 10 }}
      href="#strategies"
      onClick={() => (sessionStorage.s9 = JSON.stringify({ frame, mode, at }))}
    >
      Strategy Context ↗<br />
      {current ? text || "Inspect rules" : "Fresh observations required"}
    </a>
  );
}
