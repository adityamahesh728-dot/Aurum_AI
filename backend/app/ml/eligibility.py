"""Q7.1 conservative subset of existing eligibility, independent of future targets."""

from datetime import datetime, UTC
import sqlalchemy as sa
from ..ingest import broker, scope
from ..storage import candles, engine
from ..sessions import FRAMES, utc, calendar, groups, MIN
from ..history_policy import SERVER, LEFT, RIGHT
from .schema import FRAMES as ACTIVE

LEFT_TS, RIGHT_TS = int(LEFT.timestamp()), int(RIGHT.timestamp())


def guard(row: dict) -> None:
    if row["time"] < RIGHT_TS and row["end"] > LEFT_TS:
        raise ValueError("Protected interval")
    if (
        row.get("is_synthetic")
        or row.get("data_source") != "mt5"
        or row.get("broker") != SERVER
        or row.get("symbol") != "XAUUSD"
        or not row.get("is_closed")
    ):
        raise ValueError("Unverified provenance")


def eligible(x: dict) -> bool:
    return (
        all(x.get(k) is not None for k in ("return_1", "rsi", "atr")) and x["atr"] > 0
    )


def sequences(rows: list) -> list:
    groups = []
    for r in rows:
        if groups and r["time"] < groups[-1][-1]["end"]:
            raise ValueError("Nonmonotonic history")
        if not groups or r["time"] != groups[-1][-1]["end"]:
            groups.append([])
        groups[-1].append(r)
    return groups


def read(cutoff: int) -> dict:
    if (
        broker() != SERVER
        or cutoff > datetime.now(UTC).timestamp()
        or LEFT_TS <= cutoff < RIGHT_TS
    ):
        raise ValueError("Unsupported profile or cutoff")
    c = candles.c
    result = {}
    with engine().connect() as db:
        if db.dialect.name != "postgresql":
            raise ValueError("Real generation requires PostgreSQL")
        db.execution_options(isolation_level="REPEATABLE READ")
        db.execute(sa.text("SET TRANSACTION READ ONLY"))
        for frame in ACTIVE:
            data = []
            for row in db.execute(
                sa.select(candles)
                .where(scope(frame), c.closed_at <= datetime.fromtimestamp(cutoff, UTC))
                .order_by(c.timestamp_utc)
            ).mappings():
                r = dict(
                    time=int(utc(row.timestamp_utc).timestamp()),
                    end=int(utc(row.closed_at).timestamp()),
                    spread=row.spread,
                    tick_volume=row.tick_volume,
                    **{k: float(row[k]) for k in ("open", "high", "low", "close")}
                )
                guard({**row, **r})
                if r["end"] - r["time"] != 60 * FRAMES[frame]:
                    # Only allow a shorter bucket matching the existing broker grid.
                    cal = calendar()
                    day, _ = cal.position(utc(row.timestamp_utc))
                    if frame != "H4" or not any(
                        g[0] == utc(row.timestamp_utc)
                        and g[-1] + MIN == utc(row.closed_at)
                        and len(g) * 60 == r["end"] - r["time"]
                        for g in groups(cal, day, frame)
                    ):
                        raise ValueError("Unexpected interval")
                    r["session_short"] = True
                data.append(r)
            result[frame] = data
    return result
