"""Atomic validation, immutability and materialization for terminal exports."""

import csv
import os
from datetime import datetime, UTC
from decimal import Decimal
from io import StringIO
import re
import sqlalchemy as sa
from sqlalchemy.engine import Connection
from .sessions import Calendar, MIN, FRAMES, groups, aggregate, utc, server_time
from .history_policy import allowed, LEFT, RIGHT, SERVER
from .storage import candles as table, imports, engine

HEADER = "broker,symbol,server_time,open,high,low,close,tick_volume,real_volume,spread,is_closed"
VALUES = "open high low close tick_volume real_volume spread".split()


def broker() -> str:
    name = os.getenv("BROKER", "")
    if not name.strip() or len(name) > 128 or any(x in name for x in ",\r\n"):
        raise ValueError("Configure BROKER")
    return name


def identity(row: dict) -> None:
    if row["broker"] != broker() or row["symbol"] != "XAUUSD" + os.getenv(
        "SYMBOL_SUFFIX", ""
    ):
        raise ValueError("Unexpected broker or symbol")


def money(s: str) -> Decimal:
    if not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,6})?", s) or Decimal(s) <= 0:
        raise ValueError("Invalid OHLC or quote price")
    return Decimal(s)


def parse(text: str, cal: Calendar, now: datetime, synthetic: bool) -> list[dict]:
    reader = csv.DictReader(StringIO(text), strict=True)
    header = HEADER + (",source" if synthetic else "")
    if reader.fieldnames != header.split(","):
        raise ValueError("Incorrect terminal header")
    result = []
    for r in reader:
        if None in r or None in r.values():
            raise ValueError("Incorrect field count")
        if synthetic and r.get("source") != "synthetic":
            raise ValueError("Missing fixture provenance")
        identity(r)
        t = server_time(r["server_time"], cal.zone)
        if t.second or t > now or not cal.active(t):
            raise ValueError("Incorrect timestamp or outside configured session")
        if t + MIN > now or r["is_closed"] != "1":
            raise ValueError("Incomplete candle")
        if result and t <= result[-1]["timestamp_utc"]:
            raise ValueError("Duplicate or unordered timestamp")
        o, h, l, c = [money(r[k]) for k in VALUES[:4]]
        if not l <= min(o, c) <= max(o, c) <= h:
            raise ValueError("Invalid OHLC bounds")
        if not all(re.fullmatch("[0-9]{1,15}", r[k]) for k in VALUES[4:]):
            raise ValueError("Invalid volume or spread")
        result.append(
            dict(
                symbol="XAUUSD",
                broker=broker(),
                timeframe="M1",
                timestamp_utc=t,
                open=o,
                high=h,
                low=l,
                close=c,
                tick_volume=int(r["tick_volume"]),
                real_volume=int(r["real_volume"]),
                spread=int(r["spread"]),
                data_source="fixture" if synthetic else "mt5",
                ingestion_time=now,
                is_synthetic=synthetic,
                is_closed=True,
                closed_at=t + MIN,
            )
        )
        if len(result) > 50000:
            raise ValueError("Split export into smaller files")
    if not result:
        raise ValueError("Empty export")
    return result


def scope(frame: str, synthetic: bool = False) -> sa.ColumnElement:
    c = table.c
    return sa.and_(
        allowed(c),
        c.broker == broker(),
        c.is_synthetic == synthetic,
        c.timeframe == frame,
        c.is_closed.is_(True),
    )


def persist(
    db: Connection, rows: list[dict], cal: Calendar, now: datetime, synthetic: bool
) -> int:
    """Single writer per broker. Recompute only affected session days."""
    if db.dialect.name == "postgresql":
        db.execute(
            sa.text("select pg_advisory_xact_lock(hashtext(:name))"), {"name": broker()}
        )
    by_day = {}
    for row in rows:
        if not synthetic and broker() == SERVER and LEFT <= row["timestamp_utc"] < RIGHT:
            raise ValueError("Protected holdout")
        by_day.setdefault(cal.position(row["timestamp_utc"])[0], []).append(row)
    count = 0
    for day, incoming in by_day.items():
        times = cal.minutes(day)
        q = sa.select(table).where(
            scope("M1", synthetic), table.c.timestamp_utc.between(times[0], times[-1])
        )
        known = {utc(r.timestamp_utc): dict(r) for r in db.execute(q).mappings()}
        fresh = {}
        for row in incoming:
            t = row["timestamp_utc"]
            if t not in known:
                fresh[t] = row
            elif any(row[k] != known[t][k] for k in VALUES):
                raise ValueError("Conflicting duplicate candle")
        if not fresh:
            continue
        count += len(fresh)
        known.update(fresh)
        additions = list(fresh.values())
        for frame in list(FRAMES)[1:]:
            if frame == "D1" and not synthetic:
                continue  # Native daily boundaries have not been validated.
            for bucket in groups(cal, day, frame):
                if fresh.keys().isdisjoint(bucket):
                    continue
                combined = aggregate(known, bucket, frame, now)
                if combined:
                    additions.append(combined)
        db.execute(table.insert(), additions)
    return count


def ingest(text: str, filename: str, cal: Calendar, *, synthetic: bool) -> int:
    now = datetime.now(UTC)
    event = dict(
        broker=broker(), is_synthetic=synthetic, event_time=now, filename=filename
    )
    try:
        rows = parse(text, cal, now, synthetic)
        with engine().begin() as db:
            n = persist(db, rows, cal, now, synthetic)
            db.execute(
                imports.insert().values(
                    **event, status="complete", inserted=n, duplicates=len(rows) - n
                )
            )
            return n
    except (ValueError, csv.Error) as exc:
        with engine().begin() as db:
            db.execute(
                imports.insert().values(
                    **event,
                    status="rejected",
                    reason=str(exc),
                    inserted=0,
                    duplicates=0
                )
            )
        raise
