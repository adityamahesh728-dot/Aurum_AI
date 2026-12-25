"""Read-only trader projections. No model inputs, predictions or ledger writes."""

from datetime import datetime, UTC
from typing import Literal
import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException, Query
from .api import configured
from .pattern15 import classify
from .provenance15 import identity
from .assistant import source
from .assistant.query import Context
from .history_policy import RIGHT, SERVER
from .ingest import broker
from .intelligence import assemble, Frame, Mode, pick
from .strategies.api import REGISTRY, evaluate, observe, OK, VERSION
from .storage import engine

router = APIRouter(prefix="/api/workspace", dependencies=[Depends(configured)])


def guard(t: int | None) -> None:
    if t is not None and (
        t > datetime.now(UTC).timestamp()
        or (broker() == SERVER and t < RIGHT.timestamp())
    ):
        raise HTTPException(422, "Choose an eligible post-holdout cutoff in UTC")


def selected(d: dict) -> dict:
    return next(m for m in d["matrix"] if m["frame"] == d["frame"])


def rules(d: dict, e: dict) -> list:
    return [
        pick(
            evaluate(rule, x),
            "id name side status score passed missing invalidation boundary explanation trigger risks contradictions",
        )
        for x in (observe(d, e, s) for s in (1, -1))
        for rule in REGISTRY
    ]


def family(d: dict, rows: list) -> dict:
    m = selected(d)
    t = m["technical"]
    pattern = m.get("pattern") or {}
    sweep = next((x for x in reversed(d["marks"]) if x["kind"] == "Sweep"), {})

    def sign(n):
        return None if n is None else int(n > 0) - int(n < 0)

    groups = {
        "Structure": m["direction"],
        "Trend": {
            "Strong bullish": 1,
            "Bullish": 1,
            "Strong bearish": -1,
            "Bearish": -1,
        }.get(t.get("trend")),
        "Momentum": sign(m["values"].get("histogram")),
        "Pattern": pattern.get("direction") if pattern.get("confirmation") else None,
        "Last sweep": sweep.get("side"),
    }
    if m["late"] or d["status"] not in ("LIVE", "HISTORICAL"):
        groups = dict.fromkeys(groups)
    up = [k for k, v in groups.items() if v == 1]
    down = [k for k, v in groups.items() if v == -1]
    return dict(
        groups=groups,
        up=up,
        down=down,
        eligible=[
            r["name"]
            for r in rows
            if r["status"] == OK
            and not m["late"]
            and d["status"] in ("LIVE", "HISTORICAL")
        ],
        frames=d["alignment"],
        strength=t.get("strength"),
        volatility=m["volatility"],
        constraints=[
            z["id"]
            for z in d["levels"]
            if z.get("atr_distance") is not None and z["atr_distance"] <= 0.25
        ],
        sweep=sweep,
    )


def history(frame: str, mode: str, cutoff: int | None) -> dict:
    if cutoff is not None or mode != "strict" or broker() != SERVER:
        return {}
    try:
        report = source.study()
        return {
            k: pick(v, "category closed expectancy ci meanCostR total grossR")
            for k, v in report["reports"].get(frame, {}).get("rules", {}).items()
        }
    except (HTTPException, KeyError, ValueError, OSError):
        return {}


def snapshot(
    frame: str,
    mode: str,
    t: int | None,
    minutes: int = 60,
    offset: int = 0,
    limit: int = 20,
) -> tuple:
    guard(t)
    with source.lock:
        if t is not None:
            db = engine()
            if not sa.event.contains(db, "before_execute", source.prefix):
                sa.event.listen(db, "before_execute", source.prefix, retval=True)
        token = source.clock.set(
            datetime.fromtimestamp(t, UTC) if t is not None else None
        )
        try:
            e = {}
            d = assemble(frame, mode, t, minutes, offset, limit, evidence=e)
            if t is None and ((d.get("quote") or {}).get("tick") or 0) > d["as_of"]:
                # A tick arrived during calculation. Re-read once with warm analytics.
                e = {}
                d = assemble(frame, mode, t, minutes, offset, limit, evidence=e)
                if ((d.get("quote") or {}).get("tick") or 0) > d["as_of"]:
                    raise HTTPException(
                        503, "Snapshot changed during calculation. Refresh."
                    )
            if t is not None and (d["quote"] or any(b["end"] > t for b in d["bars"])):
                raise ValueError("Clock violation")
            return d, e
        finally:
            source.clock.reset(token)


@router.get("")
def workspace(
    frame: Frame = "M15",
    mode: Mode = "strict",
    as_of: int | None = Query(None, ge=1, le=4102444800),
    minutes: int = 60,
    offset: int = Query(0, ge=0, le=100000),
) -> dict:
    d, e = snapshot(frame, mode, as_of, minutes, offset)
    rows = rules(d, e)
    candle = None
    if broker() == SERVER and e.get("rows"):
        try:
            candle = classify(e["rows"][-1])
        except (ValueError, KeyError):
            candle = None
    return dict(
        d,
        snapshot_id=identity(d),
        candle_audit=candle,
        comparison=rows,
        families=family(d, rows),
        study=history(frame, mode, as_of),
        rule_version=VERSION,
        study_version="R10.1.0",
    )


def compare(a: dict, b: dict, old: list, new: list) -> list:
    if a["frame"] != b["frame"] or a["mode"] != b["mode"] or a["as_of"] >= b["as_of"]:
        raise ValueError("Mixed comparison")
    out = {}
    m, n = selected(a), selected(b)

    def add(key, before, after, reason, level=None, at=None):
        if before == after:
            return
        stamp = at or b["as_of"]
        if not a["as_of"] < stamp <= b["as_of"]:
            return
        out[key] = dict(
            id=key,
            at=stamp,
            before=before,
            after=after,
            why=reason,
            level=level or n["values"].get("close"),
        )

    for key in ("direction", "volatility", "late", "transition"):
        add("matrix." + key, m[key], n[key], "Change in selected-frame " + key)
    add(
        "technical.momentum",
        m["technical"].get("momentum"),
        n["technical"].get("momentum"),
        "Technical momentum classification",
    )
    add("quality", a["warnings"], b["warnings"], "Snapshot warnings changed")
    if a["spread_median"] and b["spread_median"]:
        add(
            "spread_median",
            a["spread_median"],
            b["spread_median"],
            "Recorded M1 spread median · higher means wider, not tick history",
        )
    for x in b["timeline"]:
        if x["frame"] == b["frame"] and a["as_of"] < x["at"] <= b["as_of"]:
            add(
                x["id"],
                "Not yet recorded in this interval",
                x["kind"],
                x["kind"] + " · recorded event",
                x["level"],
                x["at"],
            )
    prior = {z["id"]: z for z in a["levels"]}
    for z in b["levels"]:
        add(
            z["id"],
            prior.get(z["id"], {}).get("state", "Outside ladder"),
            z["state"],
            z["frame"] + " " + z["role"] + " ladder state",
            z["lower"],
        )
    for key, z in prior.items():
        if not any(x["id"] == key for x in b["levels"]):
            add(
                key,
                z["state"],
                "Outside ladder",
                "No longer retained. A break requires a recorded event.",
                z["lower"],
            )
    prior = {(r["id"], r["side"]): r["status"] for r in old}
    for r in new:
        add(
            r["id"] + "/" + str(r["side"]),
            prior.get((r["id"], r["side"])),
            r["status"],
            r["name"] + " rule state · " + r["explanation"],
            r["boundary"],
        )
    return sorted(out.values(), key=lambda r: -r["at"])


@router.get("/changes")
def changes(
    frame: Frame,
    mode: Mode,
    until: int = Query(ge=1, le=4102444800),
    window: Literal["bar", "15", "60", "240"] = "bar",
) -> dict:
    guard(until)
    c = Context(frame=frame, mode=mode, cutoff=until)
    b, eb = snapshot(frame, mode, until, 240, 0, 500)
    if not b["bars"] or (len(b["bars"]) < 2 and window == "bar"):
        raise HTTPException(422, "Insufficient available history")
    if window != "bar":
        start = until - int(window) * 60
    if window == "bar":
        # The previous close may have reached PostgreSQL seconds after its market time.
        start = b["bars"][-1]["end"] - 1
    guard(start)
    a, ea = source.market(c.model_copy(update={"cutoff": start}))
    if not a["bars"] or (
        window == "bar" and a["bars"][-1]["end"] != b["bars"][-2]["end"]
    ):
        raise HTTPException(422, "Earlier close was unavailable at comparison time")
    rows = compare(a, b, rules(a, ea), rules(b, eb))
    if broker() == SERVER:
        logs = source.episodes(c, until)
        for prev, cur in zip(logs[1:], logs):
            if not start < cur["available"] <= until:
                continue
            states = {(r["id"], r["side"]): r["status"] for r in prev["states"]}
            for r in cur["states"]:
                old = states.get((r["id"], r["side"]))
                if old and old != r["status"]:
                    rows.append(
                        dict(
                            id=f"ledger/{cur['at']}/{r['id']}/{r['side']}",
                            at=cur["available"],
                            before=old,
                            after=r["status"],
                            why=r["id"] + " · recorded lifecycle",
                            level=next(
                                (
                                    x["close"]
                                    for x in b["bars"]
                                    if x["end"] == cur["at"]
                                ),
                                None,
                            ),
                        )
                    )
    rows.sort(key=lambda x: -x["at"])
    return dict(
        start=start,
        end=until,
        rows=rows,
        partial=b["total"] > len(b["timeline"]),
        previous=a["latest"],
        latest=b["latest"],
    )


@router.get("/verified-cutoff")
def verified_cutoff(frame: Frame):
    """Latest replayable close available before the next nominal boundary."""
    from math import ceil
    from datetime import timedelta
    from .ingest import scope
    from .sessions import FRAMES
    from .storage import candles

    now = datetime.now(UTC)
    c = candles.c
    query = sa.select(c.closed_at, c.ingestion_time).where(
        scope(frame), c.closed_at <= now, c.ingestion_time <= now
    )
    if broker() == SERVER:
        query = query.where(c.timestamp_utc >= RIGHT)
    with engine().connect() as conn:
        for close, received in conn.execute(query.order_by(c.closed_at.desc()).limit(5000)):
            stamp = ceil(max(close, received).timestamp())
            if stamp <= now.timestamp() and stamp < (close + timedelta(minutes=FRAMES[frame])).timestamp():
                return {"cutoff": stamp}
    raise HTTPException(404, "No timely close in the latest 5000 eligible bars")


@router.get("/study")
def by_strategy(frame: Frame):
    return history(frame, "strict", None)


@router.get("/lens")
def lens_available():
    import http.client, json, os

    if os.getenv("AURUM_LOCAL_LENS") != "1":
        return {"available": False}
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=1)
    try:
        conn.request("GET", "/api/tags")
        response = conn.getresponse()
        models = json.loads(response.read(65536)).get("models", [])
        return {"available": response.status == 200 and any(
            m.get("name") == "qwen2.5:1.5b" for m in models
        )}
    except (OSError, ValueError, AttributeError, TypeError, http.client.HTTPException):
        return {"available": False}
    finally:
        conn.close()
