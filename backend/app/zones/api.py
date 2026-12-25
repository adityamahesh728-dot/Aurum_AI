"""Read-only closed-market zone projections and explicit immutable research snapshots."""

import gzip, hashlib, json, os
from datetime import datetime, UTC, timedelta
from functools import lru_cache
from typing import Literal
import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException, Query
from ..analysis.api import Frame, technical, segment
from ..analysis.continuity import Mode
from ..analysis.indicators import calculate
from ..api import configured
from ..ingest import broker, scope
from ..sessions import calendar, Calendar, utc, MIN
from ..storage import engine, candles, zone_snapshots
from .detection import DEFAULT, Method, Policy
from .lifecycle import run, DEAD
from .evidence import evaluate, nearest, proximity, score, references

router = APIRouter(prefix="/api/zones", dependencies=[Depends(configured)])


@lru_cache(maxsize=10)
def inputs(
    store: sa.Engine,
    profile: str,
    cal: Calendar,
    frame: str,
    mode: Mode,
    end: int,
    count: int,
) -> list[dict]:
    with store.connect() as db:
        rows, _ = segment(db, frame, datetime.fromtimestamp(end, UTC), cal, mode)
    values = calculate(rows)
    return json.loads(
        values[
            [
                "time",
                "end",
                "open",
                "high",
                "low",
                "close",
                "atr",
                "relative_volume",
                "ema20",
                "ema50",
                "upper",
                "lower",
            ]
        ].to_json(orient="records", double_precision=15)
    )


@lru_cache(maxsize=24)
def study(key: tuple, cfg: Policy, method: Method) -> dict:
    rows = inputs(*key)
    result = run(rows, key[3], cfg, method)
    active = [z for z in result["zones"] if z["state"] not in DEAD]
    return dict(
        active=active,
        swings=result["swings"][-100:],
        evaluation=evaluate(rows, result["interactions"], cfg),
        history={z["id"]: z for z in result["zones"]},
        events=sorted(
            [e for z in result["zones"] for e in z["events"]], key=lambda e: e["time"]
        )[-100:],
    )


def calendar_levels(cutoff: int) -> dict:
    """Require broker-scoped dated operator evidence and every expected closed minute."""
    cal = calendar()
    today, _ = cal.position(datetime.fromtimestamp(cutoff, UTC))
    approved = json.loads(os.getenv("ZONE_VERIFIED_DAYS", "{}")).get(broker(), [])
    out = dict(previous_session=None, weekly=None)
    if not approved:
        return out

    def period(days: list) -> list:
        if any(d.isoformat() not in approved for d in days):
            return []
        grid = [t for d in days for t in cal.minutes(d)]
        if not grid or (grid[-1] + MIN).timestamp() > cutoff:
            return []
        with engine().connect() as db:
            rows = (
                db.execute(
                    sa.select(candles)
                    .where(
                        scope("M1"),
                        candles.c.timestamp_utc.between(grid[0], grid[-1]),
                        candles.c.closed_at <= datetime.fromtimestamp(cutoff, UTC),
                    )
                    .order_by(candles.c.timestamp_utc)
                )
                .mappings()
                .all()
            )
        return rows if [utc(r.timestamp_utc) for r in rows] == grid else []

    for i in range(1, 9):
        day = today - timedelta(days=i)
        if cal.minutes(day):
            bars = period([day])
            if bars:
                out["previous_session"] = dict(
                    day=str(day),
                    high=float(max(b.high for b in bars)),
                    low=float(min(b.low for b in bars)),
                    close=float(bars[-1].close),
                )
            break
    monday = today - timedelta(days=today.weekday() + 7)
    bars = period([monday + timedelta(days=i) for i in range(7)])
    if bars:
        out["weekly"] = dict(
            start=str(monday),
            high=float(max(b.high for b in bars)),
            low=float(min(b.low for b in bars)),
        )
    return out


def describe(zones: list, rank: dict, technical_data: dict) -> list[str]:
    lines = []
    for role in ("support", "resistance"):
        if not rank[role]:
            lines.append(f"No eligible {role} on this side of the close.")
            continue
        z = next(v for v in zones if v["id"] == rank[role][0])
        lines.append(
            f"Nearest {role} {z['lower']:.2f}–{z['upper']:.2f} · {z['frame']} · {z['touches']} independent touches. {z['grade']} evidence ({z['score']:.1f}/100). Same-role frames {', '.join(z['frames'])}. {z['state']}. {z['invalidation']}"
        )
    for z in zones:
        if z["state"] in (
            "Retest pending",
            "Breakout pending",
            "Breakdown pending",
            "Testing",
            "Role reversed",
        ):
            lines.append(
                f"{z['frame']} {z['center']:.2f} · {z['state']}. {z['events'][-1]['reason']}. {z['invalidation']}"
            )
            if len(lines) >= 5:
                break
    lines.extend((technical_data["interpretation"] or [])[:3])
    return lines


@router.get("")
@router.get("/{section}")
def zones(
    section: Literal[
        "overview",
        "active",
        "nearest",
        "details",
        "history",
        "strength",
        "confluence",
        "events",
        "breakouts",
        "interpretation",
        "evaluation",
        "references",
        "swings",
    ] = "overview",
    frame: Frame = "M15",
    mode: Mode = "strict",
    method: Method = "dbscan",
    left: int = Query(DEFAULT.left, ge=1, le=12),
    right: int = Query(DEFAULT.right, ge=1, le=12),
    epsilon: float = Query(DEFAULT.epsilon, gt=0, le=2),
    touches: int = Query(DEFAULT.touches, ge=2, le=8),
    prominence: float = Query(DEFAULT.prominence, ge=0, le=10),
    as_of: int | None = Query(None, ge=0, le=4102444800),
    zone_id: str | None = None,
) -> dict:
    cfg = DEFAULT.model_copy(
        update=dict(
            left=left,
            right=right,
            epsilon=epsilon,
            touches=touches,
            prominence=prominence,
        )
    )
    t = technical(frame=frame, mode=mode, as_of=as_of)
    store = engine()
    results = {}
    keys = {}
    all_zones = []
    warnings = []
    for r in t["matrix"]:
        f = r["frame"]
        if not r["values"]:
            warnings.append(f"{f} · no eligible history")
            continue
        key = (store, broker(), calendar(), f, mode, r["values"]["end"], r["samples"])
        keys[f] = key
        results[f] = study(key, cfg, method)
        if r["late"]:
            warnings.append(f"{f} · overdue, excluded from confluence")
        elif r["values"]["atr"] and r["values"]["atr"] > 0:
            all_zones.extend(results[f]["active"])
        else:
            warnings.append(f"{f} · ATR unavailable")
        if r["bridged"]:
            warnings.append(f"{f} · research crossed {r['bridged']} midnight intervals")
        elif r["reset"]:
            warnings.append(f"{f} · reset after gap")
    b = t["values"]
    price = b["close"] if b else None
    atr = b["atr"] if b else None
    active = []
    if b and not t["late"]:
        for z in all_zones:
            f = z["frame"]
            source = inputs(*keys[f])
            rated = score(z, all_zones, len(source) - 1, source[-1]["atr"], cfg)
            relation = proximity(rated, price, atr, cfg)
            bars = t["series"]
            prior = (
                proximity(rated, bars[-2]["close"], atr, cfg)["distance"]
                if len(bars) > 1
                else 0
            )
            relation["approaching"] = (
                relation["approaching"] and relation["distance"] < prior
            )
            active.append(relation)
    active.sort(key=lambda z: (z["distance"], -z["score"], z["id"]))
    rank = (
        nearest(active, price, atr, cfg)
        if active
        else dict(
            support=[], resistance=[], strongest_support=None, strongest_resistance=None
        )
    )
    selected = results.get(frame, {})
    rows = inputs(*keys[frame]) if frame in keys else []
    levels = references(rows, t["fibonacci"], cfg)
    levels.update(calendar_levels(t["as_of"]))
    events = sorted(
        (e for item in results.values() for e in item["events"]),
        key=lambda e: e["time"],
    )[-150:]
    summary = (
        describe(active, rank, t)
        if t["interpretation"] and b and not t["late"]
        else None
    )
    meta = dict(
        frame=frame,
        mode=mode,
        method=method,
        status=t["status"],
        as_of=t["as_of"],
        broker=broker(),
        close=price,
        atr=atr,
        end=b["end"] if b else None,
        warnings=warnings,
    )
    if section in ("details", "history", "strength"):
        detail = next((z for z in active if z["id"] == zone_id), None)
        if detail is None and section != "strength":
            detail = next(
                (
                    s["history"][zone_id]
                    for s in results.values()
                    if zone_id in s["history"]
                ),
                None,
            )
        if detail is None:
            raise HTTPException(404, "Zone unavailable at this cutoff")
        return {
            **meta,
            section: (
                detail["events"]
                if section == "history"
                else detail["contributions"] if section == "strength" else detail
            ),
        }
    evaluation = (
        {m: study(keys[frame], cfg, m)["evaluation"] for m in ("dbscan", "distance")}
        if frame in keys
        else {}
    )
    content = dict(
        active=active,
        nearest=rank,
        references=levels,
        events=events,
        breakouts=[
            e
            for e in events
            if "break" in (e["state"] + e["reason"]).lower()
            or e["state"] in ("Broken", "Retested", "Role reversed")
        ],
        confluence=[
            dict(id=z["id"], frames=z["frames"], overlaps=z["overlaps"]) for z in active
        ],
        evaluation=evaluation,
        interpretation=summary,
        swings=selected.get("swings", []),
    )
    if section != "overview":
        return {**meta, section: content[section]}
    return dict(
        **meta, **content, policy=cfg.model_dump(), bars=rows[-300:], samples=len(rows)
    )


@router.post("/archive")
def archive(report: dict = Depends(zones)) -> dict:
    """Explicitly persist a server-calculated snapshot. Client cannot supply bar values."""
    encoded = json.dumps(
        report, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()
    digest = hashlib.sha256(encoded).hexdigest()
    with engine().begin() as db:
        if not db.scalar(
            sa.select(zone_snapshots.c.digest).where(zone_snapshots.c.digest == digest)
        ):
            db.execute(
                zone_snapshots.insert().values(
                    digest=digest, broker=broker(), payload=gzip.compress(encoded)
                )
            )
    return dict(version=digest, as_of=report["as_of"])


@router.get("/archive/{version}")
def archived(version: str) -> dict:
    with engine().connect() as db:
        raw = db.scalar(
            sa.select(zone_snapshots.c.payload).where(
                zone_snapshots.c.digest == version, zone_snapshots.c.broker == broker()
            )
        )
    if raw is None:
        raise HTTPException(404, "Unknown snapshot")
    return dict(
        version=version, archived=True, snapshot=json.loads(gzip.decompress(raw))
    )
