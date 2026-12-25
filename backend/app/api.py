"""Bounded history, point-in-time replay and feed diagnostics."""

from datetime import UTC, datetime
from typing import Annotated
from pathlib import Path
import os
import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException, Query

from .storage import engine, candles, quotes, imports
from .sessions import FRAMES, calendar, utc
from .ingest import broker, scope
from .quality import report, health


def configured() -> None:
    try:
        engine()
        broker()
    except (ValueError, KeyError, AttributeError, TypeError):
        raise HTTPException(
            503, "Configure database and broker. See DATABASE_SETUP.md."
        ) from None


router = APIRouter(prefix="/api", dependencies=[Depends(configured)])
Epoch = Annotated[int, Query(ge=0, le=4102444800)]
Limit = Annotated[int, Query(ge=1, le=5000)]
c = candles.c


def instant(value: int) -> datetime:
    return datetime.fromtimestamp(value, UTC)


def check(start: int, end: int, frame: str) -> None:
    if start >= end or frame not in FRAMES:
        raise HTTPException(422, "Invalid interval or timeframe")


def history(
    start: int, end: int, frame: str, limit: int, cutoff: datetime, synthetic: bool
) -> list[dict]:
    check(start, end, frame)
    q = (
        sa.select(candles)
        .where(
            scope(frame, synthetic),
            c.timestamp_utc >= instant(start),
            c.timestamp_utc < instant(end),
            c.closed_at <= cutoff,
        )
        .order_by(c.timestamp_utc)
        .limit(limit)
    )
    with engine().connect() as db:
        return [
            dict(
                row,
                **{k: float(row[k]) for k in ("open", "high", "low", "close")},
                time=int(utc(row.timestamp_utc).timestamp()),
                timestamp_utc=utc(row.timestamp_utc),
                closed_at=utc(row.closed_at),
                ingestion_time=utc(row.ingestion_time)
            )
            for row in db.execute(q).mappings()
        ]


@router.get("/candles")
def bars(
    start: Epoch,
    end: Epoch,
    frame: str = "M1",
    limit: Limit = 1000,
    synthetic: bool = False,
) -> dict:
    rows = history(
        start, end, frame, limit + 1, min(instant(end), datetime.now(UTC)), synthetic
    )
    return dict(
        bars=rows[:limit],
        next_start=rows[limit]["time"] if len(rows) > limit else None,
        status="SYNTHETIC" if synthetic else "HISTORICAL",
    )


@router.get("/replay")
def replay(
    start: Epoch,
    end: Epoch,
    frame: str = "M1",
    as_of: Epoch | None = None,
    synthetic: bool = False,
) -> dict:
    """One step per call. Never return the following bar, total or full-period statistics."""
    cutoff = min(
        instant(end), instant(as_of if as_of is not None else end), datetime.now(UTC)
    )
    rows = history(start, end, frame, 1, cutoff, synthetic)
    if not rows:
        return {"bar": None}
    row = rows[0]
    row.pop("ingestion_time")
    return dict(bar=row, as_of=row["closed_at"])


@router.get("/timeframes")
def frames() -> dict:
    return FRAMES


@router.get("/stats")
def stats(frame: str = "M1", synthetic: bool = False) -> dict:
    check(0, 1, frame)
    with engine().connect() as db:
        n, first, last = db.execute(
            sa.select(
                sa.func.count(),
                sa.func.min(c.timestamp_utc),
                sa.func.max(c.timestamp_utc),
            ).where(scope(frame, synthetic))
        ).one()
        return dict(
            broker=broker(),
            frame=frame,
            stored=n,
            first=utc(first) if first else None,
            last=utc(last) if last else None,
            synthetic=synthetic,
        )


@router.get("/imports")
def events(
    limit: Limit = 20, before: int | None = None, synthetic: bool = False
) -> list[dict]:
    i = imports.c
    q = sa.select(imports).where(i.broker == broker(), i.is_synthetic == synthetic)
    if before is not None:
        q = q.where(i.id < before)
    with engine().connect() as db:
        return [
            dict(r, event_time=utc(r.event_time))
            for r in db.execute(q.order_by(i.id.desc()).limit(limit)).mappings()
        ]


@router.get("/feed")
@router.get("/price")
def price() -> dict:
    with engine().connect() as db:
        row = (
            db.execute(sa.select(quotes).where(quotes.c.broker == broker()))
            .mappings()
            .first()
        )
        try:
            cal = calendar()
        except (ValueError, KeyError, AttributeError, TypeError):
            return dict(
                status="UNVERIFIED",
                connected=False,
                stale=True,
                tick_time=None,
                bid=None,
                ask=None,
                spread=None,
            )
        state = health(row, datetime.now(UTC), cal)
        folder = os.getenv("MT5_DIR")
        pending = (
            sum(1 for _ in Path(folder).expanduser().glob("bars_*.csv"))
            if folder
            else None
        )
        return dict(
            state,
            pending=pending,
            **{
                k: float(row[k]) if row and row[k] is not None else None
                for k in ("bid", "ask", "spread")
            }
        )


@router.get("/quality")
def quality(start: Epoch, end: Epoch, synthetic: bool = False) -> dict:
    check(start, end, "M1")
    if start % 60 or end % 60 or end - start > 31 * 86400:
        raise HTTPException(422, "Use minute boundaries and at most 31 days")
    now = datetime.now(UTC)
    q = (
        sa.select(c.timestamp_utc, c.open, c.high, c.low, c.close)
        .where(
            scope("M1", synthetic),
            c.timestamp_utc >= instant(start),
            c.timestamp_utc < instant(end),
            c.closed_at <= min(now, instant(end)),
        )
        .order_by(c.timestamp_utc)
    )
    with engine().connect() as db:
        rows = list(db.execute(q).mappings())
    try:
        cal = calendar()
    except (ValueError, KeyError, AttributeError, TypeError):
        raise HTTPException(
            409,
            "Session coverage unavailable. Use MT5 archive for broker-time staging.",
        ) from None
    result = report(rows, instant(start), instant(end), cal, now)
    i = imports.c
    with engine().connect() as db:
        totals = db.execute(
            sa.select(i.reason, sa.func.count(), sa.func.sum(i.duplicates))
            .where(i.broker == broker(), i.is_synthetic == synthetic)
            .group_by(i.reason)
        ).all()
    return dict(
        result,
        duplicates=sum(r[2] or 0 for r in totals),
        rejections={r[0]: r[1] for r in totals if r[0]},
        feed=None if synthetic else price()["status"],
    )


@router.get("/reliability")
def reliability() -> dict:
    """Real broker coverage only. Leave one minute of publication grace."""
    from datetime import timedelta

    now = datetime.now(UTC)
    end = now.replace(second=0, microsecond=0) - timedelta(minutes=1)
    start = end - timedelta(days=1)
    cal = calendar()
    i = imports.c
    with engine().connect() as db:
        totals = db.execute(
            sa.select(
                c.timeframe,
                sa.func.count(),
                sa.func.count(sa.distinct(c.timestamp_utc)),
            )
            .where(
                c.broker == broker(),
                c.is_synthetic.is_(False),
                c.is_closed.is_(True),
                c.closed_at <= now,
            )
            .group_by(c.timeframe)
        ).all()
        counts = {frame: total for frame, total, _ in totals}
        stored_duplicates = sum(total - unique for _, total, unique in totals)
        last, skipped = db.execute(
            sa.select(
                sa.func.max(i.event_time).filter(i.inserted > 0),
                sa.func.sum(i.duplicates),
            ).where(
                i.broker == broker(),
                i.is_synthetic.is_(False),
                i.status.in_(["complete", "native verified"]),
            )
        ).one()
        times = {
            utc(t)
            for t in db.scalars(
                sa.select(c.timestamp_utc).where(
                    scope("M1"), c.timestamp_utc >= start, c.timestamp_utc < end
                )
            )
        }
        q = (
            db.execute(sa.select(quotes).where(quotes.c.broker == broker()))
            .mappings()
            .first()
        )
    missing = sum(
        cal.active(t) and t not in times
        for t in (start + timedelta(minutes=n) for n in range(1440))
    )
    fresh = bool(q and 0 <= (now - utc(q.heartbeat)).total_seconds() <= 15)
    return dict(
        last_import=utc(last) if last else None,
        duplicates=skipped or 0,
        stored_duplicates=stored_duplicates,
        missing=missing,
        through=end,
        exporter="Heartbeat fresh" if fresh else "No fresh heartbeat",
        native=bool(
            fresh
            and q.forming
            and q.forming.get("source") == "MT5 M1"
            and q.forming["time"] == int(now.timestamp()) // 60 * 60
        ),
        frames={f: counts.get(f, 0) for f in FRAMES if f != "D1"},
    )


@router.get("/readiness")
def readiness() -> dict:
    """Frozen acquisition totals and separately labelled current canonical counts."""
    import json
    from .history_policy import SERVER, VERSION
    from .storage import ROOT

    path = ROOT / "data/reports/readiness.json"
    if broker() != SERVER or not path.exists():
        raise HTTPException(404, "No local reconciliation report for this broker")
    snapshot = json.loads(path.read_text())
    if snapshot["policy"] != VERSION:
        raise HTTPException(409, "Refresh the reconciliation report")
    return {**{k: v for k, v in snapshot.items()
               if k not in ("sources", "quarantine", "reference_sha256")},
            "frames": {f: stats(f)["stored"] for f in FRAMES}}
