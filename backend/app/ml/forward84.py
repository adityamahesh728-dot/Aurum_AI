"""Lab-only immutable historical evidence. Never import model executables."""

import json, time, os
from pathlib import Path
from collections import Counter
import sqlalchemy as sa
from fastapi import HTTPException
from ..storage import engine, quotes
from ..ingest import broker
from ..history_policy import SERVER
from . import shadow84 as s
from .schema import digest
from .observation83 import locked, snapshot, MONITOR, STREAM
from .reliability82 import stats, read_lines


def pulse(path: Path, age: int) -> str:
    if not path.exists():
        return "inactive"
    row = json.loads(path.read_bytes())
    if not 0 <= time.time() - row["at"] <= age:
        return "stale"
    return row.get("status", "online")


def dashboard() -> dict:
    if broker() != SERVER:
        return {}
    with engine().connect() as db:
        if db.dialect.name != "postgresql" or not db.scalar(
            sa.text("select to_regclass('shadow_protocol') is not null")
        ):
            return {}
        p = (
            db.execute(
                sa.text("select * from shadow_protocol where experiment=:e"),
                dict(e=s.VERSION),
            )
            .mappings()
            .first()
        )
        if not p:
            return {}
        rows = (
            db.execute(
                sa.text(
                    """select p.reference,p.issued,p.latency,p.reason,p.due,r.status,x.recorded as explained
          from shadow_panel p left join shadow_result r using(experiment,reference)
          left join shadow_explanation x using(experiment,reference)
          where p.experiment=:e order by p.reference desc"""
                ),
                dict(e=s.VERSION),
            )
            .mappings()
            .all()
        )
        feed = (
            db.execute(
                sa.select(
                    quotes.c.connected, quotes.c.heartbeat, quotes.c.tick_time
                ).where(quotes.c.broker == SERVER)
            )
            .mappings()
            .first()
        )
    valid = [a for a in rows if not a.reason]
    reasons = Counter(a.reason for a in rows if a.reason)
    outcomes = Counter(a.status or "PENDING" for a in valid)
    checkpoints = []
    for n in [50, 100, 250, 500]:
        path = s.ROOT / f"{s.VERSION}-{n}.json"
        if path.exists():
            x = json.loads(path.read_bytes())
            if digest(x["value"]) != x["checksum"]:
                raise HTTPException(409, "Invalid review")
            checkpoints.append(x["value"])
    now = time.time()
    health = snapshot(int(now // 30))
    health["warmup"] = sum(a.get("quality") == "warmup" for a in read_lines(STREAM))
    session = MONITOR / "session.lock"
    active = bool(
        feed
        and feed.connected
        and feed.heartbeat
        and feed.tick_time
        and 0 <= now - feed.heartbeat.timestamp() <= 10
        and 0 <= now - feed.tick_time.timestamp() <= 15
    )
    return dict(
        version=s.VERSION,
        activated=p.activated,
        protocol=digest(p.protocol),
        models=s.MODELS,
        session=locked(session),
        issuer=pulse(s.ROOT / "pulse.json", 15),
        review=pulse(s.ROOT / "review.json", 100),
        collector=health,
        feed=active,
        coverage=len(valid) / len(rows) if rows else None,
        reasons=reasons,
        opportunities=len(rows),
        issued=len(valid),
        forecasts=6 * len(valid),
        outcomes=outcomes,
        latency=stats([a.latency for a in valid]) if valid else None,
        timeline=[dict(a) for a in rows[:500]],
        checkpoints=checkpoints,
    )


def historical(t: int) -> dict:
    if broker() != SERVER:
        raise HTTPException(404)
    with engine().connect() as db:
        row = (
            db.execute(
                sa.text(
                    """select p.*,x.detail as explanations,r.status,r.detail as result,r.recorded as resolved
        from shadow_panel p left join shadow_explanation x using(experiment,reference)
        left join shadow_result r using(experiment,reference)
        where p.experiment=:e and p.reference=:t and p.reason is null
        and p.due<=extract(epoch from clock_timestamp())"""
                ),
                dict(e=s.VERSION, t=t),
            )
            .mappings()
            .first()
        )
    if not row:
        raise HTTPException(404, "Historical forecasts only")
    return dict(
        row,
        features=s.projected(row.snapshot),
        regime=s.regime(row.snapshot["features"]),
    )
