"""Read-only tools. Scope replay SQL to records already ingested."""

from contextvars import ContextVar
from datetime import UTC, datetime
from functools import lru_cache
from threading import Lock
import sqlalchemy as sa
from fastapi import HTTPException
from ..storage import candles, engine
from ..intelligence import assemble
from ..robustness.api import report
from ..ml.api import reliability, forward
from .query import Context

clock: ContextVar[datetime | None] = ContextVar("assistant_cutoff", default=None)
lock = Lock()


def prefix(conn, clause, multi, params, options):
    t = clock.get()
    if t and isinstance(clause, sa.sql.Select) and candles in clause.get_final_froms():
        clause = clause.where(candles.c.ingestion_time <= t, candles.c.closed_at <= t)
    return clause, multi, params


@lru_cache(4)
def replay(frame: str, mode: str, t: int) -> tuple:
    e = {}
    token = clock.set(datetime.fromtimestamp(t, UTC))
    try:
        return assemble(frame, mode, t, evidence=e, limit=60), e
    finally:
        clock.reset(token)


def market(c: Context) -> tuple:
    with lock:
        if c.cutoff:
            db = engine()
            if not sa.event.contains(db, "before_execute", prefix):
                sa.event.listen(db, "before_execute", prefix, retval=True)
            d, e = replay(c.frame, c.mode, c.cutoff)
            if (
                d["quote"]
                or any(b["end"] > c.cutoff for b in d["bars"])
                or any((m["last"] or 0) > c.cutoff for m in d["matrix"])
            ):
                raise ValueError("Clock violation")
            return d, e
        e = {}
        # A new tick can arrive during a cold indicator computation.
        # Retry the whole snapshot once against warm analytical caches.
        d = assemble(c.frame, c.mode, None, evidence=e, limit=60)
        if ((d.get("quote") or {}).get("tick") or 0) > d["as_of"]:
            e = {}
            d = assemble(c.frame, c.mode, None, evidence=e, limit=60)
        if ((d.get("quote") or {}).get("tick") or 0) > d["as_of"]:
            raise HTTPException(
                503, "Fresh quote arrived. Retry for consistent evidence."
            )
        return d, e


@lru_cache(1)
def study() -> dict:
    return report()


@lru_cache(1)
def lab() -> dict:
    return reliability()


def progress() -> dict:
    d = forward()
    return {
        k: d.get(k)
        for k in "version issuer review opportunities issued forecasts outcomes coverage reasons".split()
    }


TOOLS = {"market": market, "history": study, "ml": lab, "progress": progress}


def episodes(c: Context, t: int) -> list:
    import sqlite3, json
    from contextlib import closing
    from ..storage import ROOT
    from ..strategies.api import VERSION, broker
    from ..history_policy import RIGHT

    path = ROOT / "data" / "strategies.sqlite"
    if not path.is_file():
        return []
    stream = "/".join((VERSION, broker(), c.frame, c.mode, "current"))
    with closing(
        sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)
    ) as db:
        result = []
        for (raw,) in db.execute(
            "SELECT payload FROM scans WHERE stream=? AND stamp>? AND stamp<=? ORDER BY stamp DESC LIMIT 4",
            (stream, int(RIGHT.timestamp()), t),
        ):
            x = json.loads(raw)
            if max(x["analysis"], x["available"]) <= t:
                result.append(
                    dict(
                        at=x["stamp"],
                        available=x["available"],
                        states=[
                            {
                                k: r[k]
                                for k in [
                                    "id",
                                    "status",
                                    "side",
                                    "first",
                                    "confirmed",
                                    "expired",
                                    "invalidated",
                                ]
                            }
                            for r in x["rows"]
                            if not c.strategy or r["id"] == c.strategy
                        ],
                    )
                )
        return result


TOOLS["episodes"] = episodes
