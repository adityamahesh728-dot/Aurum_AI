import { fmt, type Quote, type Snapshot } from "./intelligenceTypes";
export default function AdvancedEvidence({
  d,
  live,
}: {
  d: Snapshot;
  live?: Quote;
}) {
  const m = d.matrix.find((x) => x.frame === d.frame)!;
  return (
    <div className="ic-panel">
      <h2>
        Evidence · {m.technical.trend || "Technical direction unavailable"}
      </h2>
      <p>
        {m.technical.reason} {d.brief.near} · {m.pattern?.state} ·
        {live && <>Last quote age {fmt(live.age)} s · </>}Spread baseline{" "}
        {fmt(d.spread_median)}
      </p>
      {d.areas.map((a) => (
        <p key={a.id}>
          {a.kind} · {fmt(a.low)} – {fmt(a.high)}
        </p>
      ))}
    </div>
  );
}
