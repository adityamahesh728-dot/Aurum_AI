"""Compare explicit native MT5 files to eligible PostgreSQL rows, without writing."""

import csv, json, sys
from decimal import Decimal
from pathlib import Path
import sqlalchemy as sa
from backend.app.ingest import broker, scope, VALUES
from backend.app.sessions import calendar, server_time, utc
from backend.app.storage import engine, candles
from .audit_stream import require


def compare(path: Path) -> dict:
    prefix, frame, suffix = path.stem.split("_")
    require(
        prefix == "reference"
        and suffix.isdigit()
        and frame in ("M5", "M15", "H1", "H4"),
        "Select a native intraday reference",
    )
    native = {}
    with path.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            require(
                row["symbol"] == "XAUUSD"
                and row["broker"] == broker()
                and row["is_closed"] == "1",
                "Unexpected reference identity or closure",
            )
            t = server_time(row["server_time"], calendar().zone)
            require(t not in native, "Duplicate reference")
            native[t] = [Decimal(row[k]) for k in VALUES]
    require(bool(native), "Empty file")
    c = candles.c
    with engine().connect() as db:
        bars = (
            db.execute(
                sa.select(candles).where(
                    scope(frame), c.timestamp_utc.between(min(native), max(native))
                )
            )
            .mappings()
            .all()
        )
        require(bool(bars), "No eligible stored overlap")
        minutes = {
            utc(t): s
            for t, s in db.execute(
                sa.select(c.timestamp_utc, c.spread).where(
                    scope("M1"),
                    c.timestamp_utc >= min(native),
                    c.timestamp_utc < max(b.closed_at for b in bars),
                )
            )
        }
    from backend.app.sessions import MIN

    result = dict(
        frame=frame,
        native=len(native),
        eligible=len(bars),
        matched_ohlcv=0,
        stored_spread=0,
        minimum=0,
        last=0,
    )
    for bar in bars:
        start = utc(bar.timestamp_utc)
        values = native.get(start)
        require(values is not None, "Missing native match")
        result["matched_ohlcv"] += values[:-1] == [bar[k] for k in VALUES[:-1]]
        spreads = [
            minutes[start + i * MIN] for i in range((utc(bar.closed_at) - start) // MIN)
        ]
        result["minimum"] += min(spreads) == values[-1]
        result["last"] += spreads[-1] == values[-1]
        result["stored_spread"] += bar.spread == values[-1]
    return result


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(json.dumps(compare(Path(arg))))
