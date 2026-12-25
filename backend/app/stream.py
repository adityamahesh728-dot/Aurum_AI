"""SSE quote snapshots and closed history updates, shared across local subscribers."""

import asyncio
import uuid
from datetime import datetime, UTC
from functools import lru_cache
import json
import logging
from time import monotonic

import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, Request
from .stream16 import traced
from fastapi.responses import StreamingResponse
from .events import event
from .ingest import broker, scope
from .quality import health
from .sessions import calendar, FRAMES, utc, groups
from .storage import candles, engine, quotes

router = APIRouter()
STREAM_FRAMES = tuple(k for k in FRAMES if k != "D1")


def chart_bar(row: sa.RowMapping) -> dict:
    return dict(
        time=int(utc(row["timestamp_utc"]).timestamp()),
        **{k: float(row[k]) for k in ("open", "high", "low", "close")},
    )


def current_bucket(
    db: sa.Connection, frame: str, minute: dict, now: datetime
) -> dict | None:
    """Supplement a partial quote snapshot only with complete, consecutive M1 inputs."""
    if not minute or minute["time"] != int(now.timestamp()) // 60 * 60:
        return None
    if frame == "M1":
        return minute
    cal = calendar()
    local_day, _ = cal.position(now)
    start = now.replace(second=0, microsecond=0)
    bucket = next(
        (g for g in groups(cal, local_day, frame) if g[0] <= start <= g[-1]), []
    )
    times = [t for t in bucket if t <= start]
    if not times:
        return None
    c = candles.c
    rows = (
        db.execute(
            sa.select(candles)
            .where(
                scope("M1"),
                c.timestamp_utc >= times[0],
                c.timestamp_utc < times[-1],
                c.closed_at <= now,
            )
            .order_by(c.timestamp_utc)
        )
        .mappings()
        .all()
    )
    if [utc(r.timestamp_utc) for r in rows] != times[:-1]:
        return None
    bars = [chart_bar(r) for r in rows] + [minute]
    return dict(
        minute,
        time=bars[0]["time"],
        open=bars[0]["open"],
        high=max(b["high"] for b in bars),
        low=min(b["low"] for b in bars),
    )


def snapshot(frame: str, now: datetime) -> dict:
    cal = calendar()
    c = candles.c
    with engine().connect() as db:
        q = (
            db.execute(sa.select(quotes).where(quotes.c.broker == broker()))
            .mappings()
            .first()
        )
        state = health(q, now, cal)
        last = (
            db.execute(
                sa.select(candles)
                .where(scope(frame), c.closed_at <= now)
                .order_by(c.timestamp_utc.desc())
                .limit(1)
            )
            .mappings()
            .first()
        )
        forming = None
        if q and state["connected"] and not state["stale"] and cal.active(now):
            forming = current_bucket(db, frame, q.forming, now)
        if last and forming and forming["time"] <= utc(last.timestamp_utc).timestamp():
            forming = None
        if state["status"] == "LIVE":
            latest_m1 = (
                last.closed_at
                if frame == "M1" and last is not None
                else db.scalar(
                    sa.select(c.closed_at)
                    .where(scope("M1"))
                    .order_by(c.timestamp_utc.desc())
                    .limit(1)
                )
            )
            if not latest_m1 or (now - utc(latest_m1)).total_seconds() > 75:
                state["status"] = "DELAYED"
        lag = (now - utc(q.received)).total_seconds() if q and q.received else None
        return dict(
            frame=frame,
            database="Connected",
            status=state["status"],
            connected=state["connected"],
            session="Open" if cal.active(now) else "Closed",
            broker=broker(),
            server_time=int(now.timestamp()),
            tick=int(state["tick_time"].timestamp()) if state["tick_time"] else None,
            heartbeat=(
                int(state["heartbeat"].timestamp()) if state["heartbeat"] else None
            ),
            age=(
                round(state["age_seconds"], 1)
                if state["age_seconds"] is not None
                else None
            ),
            received_age=round(lag, 1) if lag is not None else None,
            **{
                k: float(q[k]) if q and q[k] is not None else None
                for k in ("bid", "ask", "spread")
            },
            forming=forming,
            latest=chart_bar(last) if last else None,
        )


@lru_cache(maxsize=16)
def shared(frame: str, second: int) -> dict:
    return snapshot(frame, datetime.now(UTC))


def recent(frame: str) -> list[dict]:
    c = candles.c
    with engine().connect() as db:
        rows = db.execute(
            sa.select(candles)
            .where(scope(frame), c.closed_at <= datetime.now(UTC))
            .order_by(c.timestamp_utc.desc())
            .limit(180)
        ).mappings()
        return [chart_bar(r) for r in rows][::-1]


def window(frame, second, previous):
    state = shared(frame, second)
    key = (state["latest"] or {}).get("time", 0)
    if previous != key:
        state = dict(state, bars=recent(frame))
    return state, key


async def messages(frame: str, connection=None):
    """Fresh connection always replays the canonical closed window."""
    connection = connection or uuid.uuid4().hex
    sequence = 0
    previous = None
    while True:
        started = monotonic()
        try:
            pending = asyncio.create_task(
                asyncio.to_thread(window, frame, int(started), previous)
            )
            try:
                while not (await asyncio.wait([pending], timeout=3))[0]:
                    previous = None
                    sequence += 1
                    event("stream_delayed", logging.WARNING, reason="snapshot pending")
                    yield f"id: {connection}:{sequence}\nretry: 2000\ndata: " + json.dumps(
                        dict(frame=frame, status="DISCONNECTED", database="Unknown")
                    ) + "\n\n"
                state, key = pending.result()
            finally:
                if not pending.done():
                    pending.cancel()
            if monotonic() - started >= 3:
                previous = None
                continue
            previous = key
        except (sa.exc.SQLAlchemyError, ValueError, KeyError, OSError) as error:
            if previous is not None:
                event(
                    "stream_unavailable", logging.WARNING, reason=type(error).__name__
                )
            previous = None
            state = {
                "status": "DISCONNECTED",
                "database": "Unavailable",
                "frame": frame,
            }
        sequence += 1
        yield f"id: {connection}:{sequence}\nretry: 2000\ndata: " + json.dumps(
            state, separators=(",", ":")
        ) + "\n\n"
        await asyncio.sleep(max(0.05, 1 - (monotonic() - started)))


@router.get("/api/stream")
async def stream(request: Request, frame: str = "M1") -> StreamingResponse:
    if frame not in STREAM_FRAMES:
        raise HTTPException(422, "Unsupported stream timeframe. D1 remains gated.")
    connection = uuid.uuid4().hex
    return StreamingResponse(
        traced(
            messages(frame, connection),
            connection,
            frame,
            bool(request.headers.get("last-event-id")),
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
