"""Bounded, closed-time projections. Cache immutable market inputs, never freshness."""

from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Literal
import json
import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException, Query
from ..analysis.api import segment, gap, Frame, Mode
from ..analysis.indicators import calculate
from ..api import configured
from ..ingest import broker, scope
from ..storage import candles, engine, quotes
from ..sessions import FRAMES as MINUTES, calendar, utc
from ..quality import health
from ..zones.lifecycle import run
from ..zones.detection import DEFAULT as ZONES
from .base import DEFAULT, FRAMES, VERSION, Settings
from .lifecycle import scan
from .evaluation import evaluate

router = APIRouter(prefix="/api/patterns", dependencies=[Depends(configured)])
EMPTY = "No eligible pattern detected."
BLOCK = 256


@lru_cache(maxsize=30)
def compute(
    server: str, mode: Mode, frame: Frame, cfg: Settings, payload: str
) -> tuple:
    raw = json.loads(payload)
    if not raw:
        return [], [], []
    size = BLOCK * MINUTES[frame] * 60
    edge = ((raw[-1]["end"] - 1) // size) * size
    found = []
    rejects = []
    for start in (edge - size, edge):
        chunk = [b for b in raw if b["end"] > start - size]
        if not chunk or not any(start < b["end"] <= start + size for b in chunk):
            continue
        bars = json.loads(
            calculate(chunk).to_json(orient="records", double_precision=15)
        )
        z = run(bars, frame, ZONES, "dbscan")
        events = sorted(
            [e for zone in z["zones"] for e in zone["events"]], key=lambda e: e["time"]
        )
        items, misses = scan(
            bars, z["swings"], events, frame, mode, cfg, start, start + size, server
        )
        rejects.extend(misses)
        found.extend(items)
        # Join ordinal geometry to opening timestamps before combining blocks.
        for p in items:
            if p["evidence"].get("curve"):
                p["drawing"]["curve"] = [
                    [r["time"], v]
                    for r, v in zip(bars[p["start"] :], p["evidence"]["curve"])
                ]
            p.pop("start")
            p["evidence"].pop("impulse_start", None)
    series = json.loads(calculate(raw).to_json(orient="records", double_precision=15))
    return found, series, rejects


def relation(p: dict, other: dict) -> str | None:
    if p["id"] == other["id"] or max(p["formation"], other["formation"]) > min(
        p["detected"], other["detected"]
    ):
        return None
    if max(p["lower"], other["lower"]) > min(p["upper"], other["upper"]):
        return None
    if (
        other["formation"] <= p["formation"]
        and other["detected"] >= p["detected"]
        and other["lower"] <= p["lower"]
        and other["upper"] >= p["upper"]
    ):
        return "inside"
    return "overlap"


def explain(p: dict) -> str:
    e = p["evidence"]
    if "body_ratio" in e:
        clue = f"Body {e['body_ratio']:.0%} of range"
    elif "fit" in e:
        clue = f"Quadratic fit R² {e['fit']:.2f}"
    else:
        clue = f"{len(p['anchors'])} pivots, error {e['residual']:.2f} ATR"
    bias = {-1: "bearish", 1: "bullish", 0: "neutral"}[p["bias"]]
    direction = {1: "up", -1: "down", 0: "unconfirmed"}[p["direction"]]
    parts = p["score"]["parts"]
    mom = (
        "unavailable"
        if parts["Momentum"] is None
        else "aligned" if parts["Momentum"] else "opposed or flat"
    )
    close = [
        k for k in ("support", "resistance") if p["zones"][k] and p["zones"][k]["near"]
    ]
    location = "Near " + " and ".join(close) if close else "No nearby level recorded"
    return f"{p['name']} · {p['frame']}. {clue}. Traditional bias {bias}. Break {direction}. {p['state']}. {location}. MACD {mom}."


def rank(p: dict) -> tuple:
    return (
        p["active"],
        p["family"] != "Candlestick",
        p["confirmation"] is not None,
        p["score"]["value"],
        p["detected"],
    )


@router.get("")
@router.get("/{section}")
def patterns(
    section: Literal[
        "all",
        "active",
        "forming",
        "confirmed",
        "candlesticks",
        "details",
        "drawing",
        "diagnostics",
        "quality",
        "scanner",
        "events",
        "interpretation",
        "evaluation",
    ] = "all",
    frame: Frame = "M15",
    mode: Mode = "strict",
    as_of: int | None = Query(None, ge=0, le=4102444800),
    tolerance: float = Query(DEFAULT.tolerance, gt=0, le=1),
    buffer: float = Query(DEFAULT.buffer, ge=0, le=1),
    horizon: int = Query(10),
    pattern_id: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(32, ge=1, le=100),
    families: str = Query("Candlestick,Continuation,Reversal", max_length=80),
    phase: Literal["All", "Active", "Confirmed", "Developing"] = "All",
    minimum: int = Query(0, ge=0, le=100),
) -> dict:
    now = datetime.now(UTC)
    cutoff = datetime.fromtimestamp(as_of, UTC) if as_of is not None else now
    if cutoff > now or horizon not in (5, 10, 20):
        raise HTTPException(422, "Use a past cutoff and horizon 5, 10 or 20")
    cfg = DEFAULT.model_copy(update=dict(tolerance=tolerance, buffer=buffer))
    cal = calendar()
    c = candles.c
    scanner = []
    data = {}
    with engine().connect() as db:
        historical = as_of is not None
        status = (
            "HISTORICAL"
            if historical
            else health(
                db.execute(sa.select(quotes).where(quotes.c.broker == broker()))
                .mappings()
                .first(),
                now,
                cal,
            )["status"]
        )
        for f in FRAMES:
            latest = db.scalar(
                sa.select(c.closed_at)
                .where(scope(f), c.closed_at <= cutoff)
                .order_by(c.timestamp_utc.desc())
                .limit(1)
            )
            rows = []
            breaks = []
            late = True
            if latest:
                latest = utc(latest)
                if (
                    f == "M1"
                    and status == "LIVE"
                    and (now - latest).total_seconds() > 75
                ):
                    status = "DELAYED"
                width = BLOCK * MINUTES[f] * 60
                since = ((int(latest.timestamp()) - 1) // width - 2) * width
                rows, breaks = segment(
                    db, f, latest, cal, mode, since=datetime.fromtimestamp(since, UTC)
                )
                late = latest + timedelta(
                    minutes=MINUTES[f], seconds=0 if historical else 15
                ) <= cutoff and gap(latest, cutoff, cal)
            elif f == "M1" and status == "LIVE":
                status = "DELAYED"
            items, bars, rejects = compute(broker(), mode, f, cfg, json.dumps(rows))
            active = sorted([p for p in items if p["active"]], key=rank, reverse=True)
            data[f] = (items, bars, breaks, rejects, late)
            scanner.append(
                dict(
                    frame=f,
                    count=len(rows),
                    last=latest.isoformat() if latest else None,
                    late=late,
                    confirmed=sum(bool(p["confirmation"]) for p in active),
                    forming=sum(not p["confirmation"] for p in active),
                    active=[
                        {k: p[k] for k in ("name", "state", "bias", "direction", "id")}
                        for p in active
                    ],
                )
            )
    items, bars, breaks, rejects, late = data[frame]
    valid = status in ("LIVE", "HISTORICAL") and not late
    ordered = sorted(items, key=rank, reverse=True)
    lead = next((p for p in ordered if p["active"]), None)

    def decorate(p):
        aligned = set()
        conflict = set()
        links = []
        side = p["direction"] or p["bias"]
        for f, (lst, _, _, _, overdue) in data.items():
            if overdue:
                continue
            for q in lst:
                if not q["active"] or q["id"] == p["id"]:
                    continue
                sign = q["direction"] or q["bias"]
                if side and sign and f != frame:
                    (aligned if sign == side else conflict).add(f)
                rel = relation(p, q)
                if rel:
                    links.append(f"{rel} · {f} {q['name']}")
        text = explain(p)
        if conflict:
            text += " Counterevidence on " + ", ".join(sorted(conflict)) + "."
        elif aligned:
            text += " Agreement on " + ", ".join(sorted(aligned)) + "."
        return dict(
            p,
            explanation=text if valid else None,
            agrees=sorted(aligned),
            conflicts=sorted(conflict),
            links=links,
        )

    summary = (
        decorate(lead)["explanation"]
        if valid and lead
        else EMPTY if not lead else "Interpretation withheld · feed or frame overdue."
    )
    meta = dict(
        version=VERSION,
        broker=broker(),
        mode=mode,
        frame=frame,
        as_of=int(cutoff.timestamp()),
        status=status,
        late=late,
        observations=len(bars),
    )

    def page(key, records):
        return {
            **meta,
            key: records[offset : offset + limit],
            "total": len(records),
            "offset": offset,
        }

    selected = [
        p
        for p in ordered
        if p["family"] in families.split(",")
        and p["score"]["value"] >= minimum
        and (
            phase == "All"
            or phase == "Active"
            and p["active"]
            or phase == "Confirmed"
            and p["confirmation"]
            or phase == "Developing"
            and p["active"]
            and not p["confirmation"]
        )
    ]
    if section == "diagnostics":
        return dict(**page("checks", rejects), settings=cfg.model_dump())
    if section == "scanner":
        return dict(**meta, scanner=scanner)
    if section == "interpretation":
        return dict(**meta, summary=summary)
    if section == "evaluation":
        return dict(**meta, evaluation=evaluate(items, bars, horizon))
    if section in ("details", "drawing", "quality"):
        item = next((p for p in items if p["id"] == pattern_id), None)
        if item is None:
            raise HTTPException(404, "Pattern absent from this prefix")
        return dict(
            **meta,
            result=(
                decorate(item)
                if section == "details"
                else item["score" if section == "quality" else "drawing"]
            ),
        )
    if section == "events":
        events = [
            dict(e, id=p["id"])
            for p in items
            if not pattern_id or p["id"] == pattern_id
            for e in p["events"]
        ]
        return page("events", sorted(events, key=lambda e: e["at"]))
    filters = {
        "active": lambda p: p["active"],
        "forming": lambda p: p["active"] and not p["confirmation"],
        "confirmed": lambda p: p["confirmation"],
        "candlesticks": lambda p: p["family"] == "Candlestick",
    }
    if section in filters:
        return page("patterns", list(filter(filters[section], selected)))
    return dict(
        **meta,
        scanner=scanner,
        summary=summary,
        settings=cfg.model_dump(),
        gaps=breaks,
        rejected=rejects[-8:],
        patterns=[decorate(p) for p in selected[offset : offset + limit]],
        total=len(selected),
        offset=offset,
        bars=[
            {k: b[k] for k in ("open", "high", "low", "close", "time", "end")}
            for b in bars
        ],
        evaluation=evaluate(items, bars, horizon),
    )


@router.post("/archive")
def archive(report: dict = Depends(patterns)) -> dict:
    """Seal a historical server projection. No user-supplied bars or filenames."""
    import gzip
    import hashlib
    import os
    from tempfile import NamedTemporaryFile
    from ..storage import ROOT

    if report["status"] != "HISTORICAL" or "bars" not in report:
        raise HTTPException(422, "Archive a complete historical cutoff only")
    raw = json.dumps(
        report, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()
    digest = hashlib.sha256(raw).hexdigest()
    directory = ROOT / "data" / "patterns"
    directory.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=directory) as temp:
        temp.write(gzip.compress(raw))
        temp.flush()
        os.fchmod(temp.fileno(), 0o400)
        try:
            os.link(temp.name, directory / (digest + ".json.gz"))
        except FileExistsError:
            archived(digest)
    return dict(version=digest, as_of=report["as_of"])


@router.get("/archive/{version}")
def archived(version: str) -> dict:
    import gzip
    import hashlib
    import re
    from ..storage import ROOT

    if re.fullmatch("[a-f0-9]{64}", version):
        path = ROOT / "data" / "patterns" / (version + ".json.gz")
        if path.is_file():
            raw = gzip.decompress(path.read_bytes())
            if hashlib.sha256(raw).hexdigest() != version:
                raise HTTPException(409, "Archive integrity mismatch")
            result = json.loads(raw)
            if result["broker"] == broker():
                return dict(version=version, archived=True, snapshot=result)
    raise HTTPException(404, "Unknown pattern version")
