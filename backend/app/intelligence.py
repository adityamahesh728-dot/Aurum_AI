"""Local decision support. Only the quote envelope can contain live observations."""

from datetime import UTC, datetime
from statistics import median
from typing import Literal
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query
from .api import configured
from .history_policy import SERVER, ZONE, LEFT, RIGHT
from .ingest import broker
from .sessions import FRAMES, calendar
from .stream import snapshot as stream
from .analysis.rules import classify
from .structure.api import Frame, Mode, load_states, Rules
from .structure.engine import SWINGS, BREAKS
from .zones.lifecycle import DEAD
from .zones.evidence import score, proximity, nearest
from .zones.detection import DEFAULT


class Forecast(BaseModel):
    version: Literal["forecast-1"]
    model_version: str
    prediction_timestamp: int
    horizon_bars: int = Field(gt=0)
    directional_probability: float | None = Field(None, ge=0, le=1)
    strategy_ranking: list[str] | None = None
    expected_historical_outcome: float | None = None
    calibration: dict | None = None
    feature_availability: dict[str, int]
    model_uncertainty: float | None = None


router = APIRouter(prefix="/api/intelligence", dependencies=[Depends(configured)])


def pick(d: dict, fields: str) -> dict:
    return {k: d[k] for k in fields.split() if k in d}


def highlights(events: list, cutoff: int, frame: str, price: float, atr: float) -> list:
    """Rank within a cutoff. Suppress same-close and linked lifecycle duplicates."""
    ranked = []
    for e in events:
        if e["at"] > cutoff:
            continue
        kind = e["kind"]
        main = kind in BREAKS | {"Sweep", "MSS", "Block", "FVG"}
        gap = abs(price - e["level"]) / atr if atr else None
        parts = dict(
            recency=30 / (1 + (cutoff - e["at"]) / (600 * FRAMES[e["frame"]])),
            proximity=20 / (1 + gap) if gap is not None else 0,
            frame=12 if frame == e["frame"] else 0,
            significance=20 if main else 8 if kind in SWINGS else 0,
            confirmation=10 if e["confirmed"] else 0,
            quality=e.get("quality", 0) * 0.08,
        )
        ranked.append(
            dict(
                e,
                points=round(sum(parts.values()), 1),
                why={k: round(v, 1) for k, v in parts.items()},
            )
        )
    seen = set()
    out = []
    for e in sorted(ranked, key=lambda x: (-x["points"], -x["at"], x["id"])):
        keys = {e["root"], e["at"]}
        if keys & seen:
            continue
        seen.update(keys)
        out.append(e)
        if len(out) == 5:
            break
    return out


def changes(s, cutoff: int) -> list:
    out = []
    roots = {}

    def add(id, root, kind, at, level, side=0, confirmed=True, quality=0):
        if cutoff - 14400 < at <= cutoff:
            out.append(
                dict(
                    id=id,
                    root=root,
                    kind=kind,
                    frame=s.frame,
                    at=at,
                    level=level,
                    side=side,
                    confirmed=confirmed,
                    quality=quality,
                )
            )

    for e in s.events:
        parent = e.get("parent", e["id"])
        roots[e["id"]] = roots.get(parent, parent)
        k = e["kind"]
        add(
            e["id"],
            roots[e["id"]],
            k,
            e["at"],
            e.get("level") or e.get("price") or e.get("mid") or e["close"],
            e["side"],
            k
            in BREAKS
            | SWINGS
            | {"MSS", "Sweep", "Block", "FVG", "Displacement", "Retest"},
        )
    for p in s.patterns:
        for j, x in enumerate(p["events"]):
            add(
                p["id"] + str(j),
                p["id"],
                p["name"] + " · " + x["state"],
                x["at"],
                x["close"],
                confirmed=x["state"] in ("Confirmed", "Retest confirmed"),
                quality=x["quality"],
            )
    for z in s.bands:
        for j, x in enumerate(z["events"]):
            add(
                z["id"] + str(j),
                z["id"],
                x["role"].title() + " · " + x["state"],
                x["time"],
                (x["lower"] + x["upper"]) / 2,
                confirmed=x["state"] in ("Confirmed", "Broken", "Retested"),
                quality=min(100, x["touches"] * 25),
            )
    for a, b in zip(s.studies, s.studies[1:]):
        if (
            a["histogram"] is not None
            and b["histogram"] is not None
            and (a["histogram"] > 0) != (b["histogram"] > 0)
        ):
            key = f"momentum-{s.frame}-{b['end']}"
            add(
                key,
                key,
                "MACD crossed zero (histogram)",
                b["end"],
                b["close"],
                1 if b["histogram"] > 0 else -1,
            )
    return out


def ladder(states, matrix, price, atr):
    if price is None:
        return []
    pool = [
        z
        for m in matrix
        if not m["late"]
        for z in states[m["frame"]][0].bands
        if z["state"] not in DEAD and states[m["frame"]][0].studies[-1]["atr"]
    ]
    items = {}
    for z in pool:
        rows = states[z["frame"]][0].studies
        rated = score(z, pool, len(rows) - 1, rows[-1]["atr"], DEFAULT)
        items[z["id"]] = pick(
            proximity(rated, price, atr, DEFAULT),
            "id role lower upper state frame grade touches last distance atr_distance confirmed score invalidation",
        )
    rank = nearest(list(items.values()), price, atr, DEFAULT)
    return [items[k] for k in rank["resistance"][::-1] + rank["support"]]


def scenarios(s, price, atr, conflicts):
    layer = s.layers[0]
    h, l = [layer.last.get(i, {}).get("price") for i in (1, -1)]
    out = []
    for side, name in ((1, "Bullish"), (-1, "Bearish"), (0, "Range")):
        if not (h and l and h > l and atr and l <= price <= h):
            out.append(
                dict(
                    name=name,
                    missing="Insufficient evidence · need a close inside confirmed swing anchors and ATR",
                )
            )
            continue
        pad = max(0.01, 0.15 * atr)
        up, down = h + pad, l - pad
        boundary = up if side == 1 else down
        condition = (
            f"Next close {'above' if side==1 else 'below'} {boundary:.2f}"
            if side
            else f"Next close inside {l:.2f}–{h:.2f}"
        )
        invalid = (
            f"Close {'below' if side==1 else 'above'} {(down if side==1 else up):.2f}"
            if side
            else f"Close outside {down:.2f}–{up:.2f}"
        )
        out.append(
            dict(
                name=name,
                condition=condition,
                invalidation=invalid,
                level=h if side == 1 else l if side else [l, h],
                context=f"Close {price:.2f} · swing low {l:.2f} / high {h:.2f} · ATR {atr:.2f}",
                support=(
                    "Internal structure agrees"
                    if layer.trend == side and side
                    else "Inside anchors" if not side else "Directional support pending"
                ),
                contradiction=conflicts
                + (["Internal trend opposes"] if layer.trend * side < 0 else []),
                missing="Next completed close",
            )
        )
    return out


def summarize(m, s):
    b = s.studies[-1] if s.studies else {}
    active = [p for p in s.patterns if p["active"]]
    active.sort(
        key=lambda p: (bool(p["confirmation"]), p["score"]["value"], p["detected"]),
        reverse=True,
    )
    m.update(
        values=pick(b, "close rsi adx histogram atr atr_pct"),
        technical=classify(b, m["trend"] if m["sequence"] else None) if b else {},
        pattern=(
            pick(
                active[0],
                "name state levels formation detected confirmation direction id anchors",
            )
            if active
            else None
        ),
    )
    m["direction"] = None if m["late"] or len(s.layers[0].last) < 2 else m["trend"]
    rank = b.get("atr_pct")
    m["volatility"] = (
        None
        if rank is None
        else "High" if rank >= 90 else "Low" if rank <= 10 else "Typical"
    )
    m["transition"] = bool(s.layers[0].shift) and not m["late"]
    m["latest"] = max(
        filter(None, [m["bos"], m["choch"]]), key=lambda x: x["at"], default=None
    )
    if m["latest"]:
        m["latest"] = dict(
            m["latest"], kind="BOS" if m["latest"] == m["bos"] else "CHoCH"
        )


def briefing(m, s, levels, conflicts, cases):
    if not s.previous:
        return dict(
            summary="No eligible completed candles.",
            observations=[],
            monitor=[],
            invalid=[],
        )
    b = s.studies[-1]
    d = {1: "bullish", -1: "bearish", 0: "undecided", None: "unavailable"}[
        m["direction"]
    ]
    p = m["pattern"]
    event = m["latest"]
    mom = b["histogram"]
    prev = s.studies[-2]["histogram"] if len(s.studies) > 1 else None
    momentum = "MACD needs more history."
    if prev is not None and mom is not None:
        momentum = f"MACD {prev:+.3f} → {mom:+.3f} · " + (
            "sign changed"
            if prev * mom < 0
            else (
                "strengthening"
                if abs(mom) > abs(prev)
                else "weakening" if abs(mom) < abs(prev) else "unchanged"
            )
        )
    obs = [
        (
            f"{'Bullish' if event['side']>0 else 'Bearish'} {event['kind']} at {event['level']:.2f}"
            if event
            else "No internal BOS or CHoCH"
        ),
        momentum,
        f"{p['name']} · {p['state']}" if p else "No active pattern",
    ]
    near = " · ".join(
        f"{role.title()} {z['lower']:.2f}–{z['upper']:.2f}"
        for role in ("support", "resistance")
        if (
            z := min(
                (x for x in levels if x["role"] == role),
                key=lambda x: x["distance"],
                default=None,
            )
        )
    )
    return dict(
        summary=f"Last completed {m['frame']} close was {b['close']:.2f}. " + (
            "Current structure cannot be confirmed." if m["direction"] is None
            else f"Structure was {d} at that close."
        ),
        observations=obs,
        near=near,
        conflicts=conflicts,
        monitor=[x["condition"] for x in cases[:2] if "condition" in x],
        invalid=[x["invalidation"] for x in cases[:2] if "invalidation" in x],
    )


@router.get("/snapshot")
def snapshot(
    frame: Frame = "M15",
    mode: Mode = "strict",
    as_of: int | None = Query(None, ge=0, le=4102444800),
    minutes: int = 60,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    return assemble(frame, mode, as_of, minutes, offset, limit)


def assemble(frame, mode, as_of, minutes=60, offset=0, limit=20, *, evidence=None):
    now = datetime.now(UTC)
    t = datetime.fromtimestamp(as_of, UTC) if as_of is not None else now
    if t > now or minutes not in (5, 15, 60, 240):
        raise HTTPException(422, "Invalid cutoff or interval")
    if broker() == SERVER and LEFT <= t < RIGHT:
        raise HTTPException(422, "Protected evaluation interval")
    cutoff = int(t.timestamp())
    spreads = []
    states, matrix, status = load_states(
        t, mode, Rules(), as_of, now, spread_samples=spreads
    )
    for x in matrix:
        summarize(x, states[x["frame"]][0])
    m = next(x for x in matrix if x["frame"] == frame)
    s, gaps = states[frame]
    if evidence is not None:
        evidence.update(
            rows=s.studies[-240:],
            events=s.events[-500:],
            patterns=[p for p in s.patterns if p["active"]],
            areas=s.zones,
            spreads=spreads,
            total=len(s.previous),
        )
    b = m["values"]
    price, atr = b.get("close"), b.get("atr")
    levels = ladder(states, matrix, price, atr) if not m["late"] else []
    dirs = {d: [x["frame"] for x in matrix if x["direction"] == d] for d in (1, -1)}
    conflicts = (
        [f"Opposing structure · ↑ {', '.join(dirs[1])} / ↓ {', '.join(dirs[-1])}"]
        if all(dirs.values())
        else []
    )
    if m["direction"] and b["histogram"] and b["histogram"] * m["direction"] < 0:
        conflicts.append("MACD opposes structure")
    if (
        m["direction"]
        and m["pattern"]
        and m["direction"] * m["pattern"]["direction"] < 0
    ):
        conflicts.append("Pattern break opposes structure")
    if m["transition"]:
        conflicts.append("Structural transition · new trend pending")
    if (
        matrix[0]["direction"]
        and matrix[0]["direction"] * (matrix[2]["direction"] or 0) < 0
    ):
        conflicts.append("Possible M1 pullback against M15")
    warnings = conflicts.copy()
    if mode == "research":
        warnings.append("Research continuity · midnight gaps may be bridged")
    if m["late"]:
        warnings.append("No current eligible close")
    if gaps:
        warnings.append(f"{len(gaps)} continuity exception(s) · {gaps[0]['kind']}")
    if not m["technical"].get("trend") or b.get("atr_pct") is None:
        warnings.append("Incomplete technical history")
    if (b.get("atr_pct") or 0) >= 90:
        warnings.append("Elevated volatility · ATR rank ≥ 90")
    if any(p["active"] and not p["confirmation"] for p in s.patterns):
        warnings.append("Unconfirmed patterns present")
    if any(z["atr_distance"] is not None and z["atr_distance"] <= 0.25 for z in levels):
        warnings.append("Within 0.25 ATR of a zone")
    quote = (
        None
        if as_of is not None
        else pick(stream("M1", now), "status bid ask spread tick age latest connected")
    )
    if quote and quote["status"] != "LIVE":
        warnings.append("Quote · " + quote["status"])
    cal = calendar()
    profile = broker() == SERVER and cal.zone == ZONE
    baseline = median(spreads) * 0.01 if profile and len(spreads) == 60 else None
    if quote and baseline and (quote.get("spread") or 0) > 2 * baseline:
        warnings.append("Spread above twice the 60-minute-bar median")
    if quote:
        status = quote["status"]
    cases = scenarios(s, price, atr, conflicts) if not m["late"] else []
    if quote and status != "LIVE":
        # Keep historical observations visible without implying a current setup.
        cases = []
    for case in cases:
        case["zones"] = [z["id"] for z in levels]
    events = [e for x in matrix for e in changes(states[x["frame"]][0], cutoff)]
    recent = sorted(
        [e for e in events if e["at"] > cutoff - minutes * 60], key=lambda e: -e["at"]
    )
    bars = [
        pick(
            r,
            "time end open high low close ema20 ema50 upper lower sma20 rsi macd signal histogram",
        )
        for r in s.studies[-240:]
    ]
    return dict(
        schema="intel-1",
        as_of=cutoff,
        frame=frame,
        mode=mode,
        status=status,
        quote=quote,
        spread_median=baseline,
        broker_zone=cal.zone.key if profile else None,
        session="Open" if cal.active(t) else "Closed",
        bars=bars,
        latest=s.previous[-1] if bars else None,
        change=100 * (price / bars[-2]["close"] - 1) if len(bars) > 1 else None,
        matrix=matrix,
        levels=levels,
        areas=[
            dict(z, origin=s.previous[z["born"]]["time"]) for z in s.zones + s.pools
        ],
        fibonacci=(s.range or {}).get("fib"),
        warnings=warnings,
        news=None,
        alignment=dirs,
        scenarios=cases,
        brief=briefing(m, s, levels, conflicts, cases),
        priority=(
            highlights(events, cutoff, frame, price, atr)
            if price and not m["late"]
            else []
        ),
        timeline=recent[offset : offset + limit],
        total=len(recent),
        marks=[
            pick(e, "id at time kind level price side layer origin")
            for e in s.events
            if e["kind"] in SWINGS | BREAKS | {"Sweep", "MSS"}
        ][-70:],
        prediction=None,
        forecast_schema=Forecast.model_json_schema(),
    )
