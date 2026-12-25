"""Poll the terminal sandbox. Only completed files enter a transaction."""

from decimal import Decimal, InvalidOperation
import csv
from datetime import UTC, datetime
import io
import logging
import fcntl
from .events import event
import os
from pathlib import Path
import time
import sqlalchemy as sa
from .storage import engine, quotes
from .ingest import broker, identity, ingest, money
from .sessions import calendar, server_time, utc


def provisional(
    stamp: datetime, bid: Decimal, previous: dict | None, path: Path | None
) -> dict:
    """Prefer shift-zero MT5 rates. Otherwise show the extrema of observed bids only."""
    minute = int(stamp.timestamp()) // 60 * 60
    if path and path.exists():
        try:
            if not 0 <= time.time() - path.stat().st_mtime <= 5:
                return provisional(stamp, bid, previous, None)
            (row,) = csv.reader(
                io.StringIO(path.read_text(encoding="utf-8-sig")), strict=True
            )
            server, symbol, wall, o, h, l, c, ticks, real, spread, flag = row
            identity({"broker": server, "symbol": symbol})
            start = server_time(wall, calendar().zone)
            a, b, d, e = map(money, (o, h, l, c))
            if (
                flag == "0"
                and int(start.timestamp()) == minute
                and d <= min(a, e) <= max(a, e) <= b
                and min(map(int, [ticks, real, spread])) >= 0
            ):
                return dict(
                    time=minute,
                    open=float(a),
                    high=float(b),
                    low=float(d),
                    close=float(e),
                    source="MT5 M1",
                    is_closed=False,
                )
        except (ValueError, csv.Error, OSError):
            event("forming_rejected", logging.WARNING)
    value = float(bid)
    old = previous if previous and previous["time"] == minute else {}
    return dict(
        time=minute,
        open=old.get("open", value),
        high=max(value, old.get("high", value)),
        low=min(value, old.get("low", value)),
        close=value,
        source="Sampled bids",
        is_closed=False,
    )


def quote(text: str, forming_path: Path | None = None) -> None:
    reader = csv.DictReader(io.StringIO(text), strict=True)
    if (
        reader.fieldnames
        != "broker symbol server_time bid ask spread heartbeat_utc connected".split()
    ):
        raise ValueError("Invalid quote header")
    (row,) = reader
    if None in row or None in row.values():
        raise ValueError("Invalid quote")
    identity(row)
    heartbeat = datetime.fromtimestamp(int(row["heartbeat_utc"]), UTC)
    if heartbeat > datetime.now(UTC):
        raise ValueError("Future heartbeat")
    values = dict(broker=broker(), heartbeat=heartbeat, connected=False)
    if row["connected"] == "1":
        stamp = server_time(row["server_time"], calendar().zone)
        bid, ask = money(row["bid"]), money(row["ask"])
        if stamp > heartbeat or ask < bid or Decimal(row["spread"]) != ask - bid:
            raise ValueError("Invalid quote timestamp or spread")
        values.update(
            connected=True, tick_time=stamp, bid=bid, ask=ask, spread=ask - bid
        )
    elif row["connected"] != "0":
        raise ValueError("Invalid connection flag")
    with engine().begin() as db:
        match = quotes.c.broker == broker()
        prior = db.execute(sa.select(quotes).where(match)).mappings().first()
        if prior and utc(prior.heartbeat) >= heartbeat:
            return
        now = datetime.now(UTC)
        values["received"] = now
        if values["connected"]:
            if prior and prior.tick_time and stamp < utc(prior.tick_time):
                raise ValueError("Regressing tick time")
            values["forming"] = provisional(
                stamp, bid, prior.forming if prior else None, forming_path
            )
        db.execute(quotes.delete().where(match))
        db.execute(quotes.insert().values(**values))
    event(
        "heartbeat",
        connected=values["connected"],
        heartbeat=int(heartbeat.timestamp()),
        lag_ms=round((now - heartbeat).total_seconds() * 1000),
    )


def poll(folder: Path, *, synthetic: bool = False) -> bool:
    path = folder / "quote.csv"
    if not synthetic and path.exists():
        try:
            quote(path.read_text(encoding="utf-8-sig"), folder / "forming.csv")
        except (ValueError, InvalidOperation, OverflowError, csv.Error, OSError):
            event("quote_rejected", logging.WARNING)
    batches = sorted(folder.glob("bars_*.csv"))
    for path in batches[:5]:
        target = "archive"
        try:
            started = time.monotonic()
            inserted = ingest(
                path.read_text(encoding="utf-8-sig"),
                path.name,
                calendar(),
                synthetic=synthetic,
            )
            event(
                "batch",
                file=path.name,
                inserted=inserted,
                elapsed_ms=round(1000 * (time.monotonic() - started)),
                file_age_ms=round(1000 * (time.time() - path.stat().st_mtime)),
            )
        except (ValueError, csv.Error):
            target = "rejected"
            event("batch_rejected", logging.WARNING, file=path.name)
        (folder / target).mkdir(exist_ok=True)
        path.rename(folder / target / f"{time.time_ns()}_{path.name}")
    return len(batches) > 5


def run() -> None:
    folder = Path(os.environ["MT5_DIR"]).expanduser()
    broker()
    calendar()
    if not folder.is_dir():
        raise ValueError("Set MT5_DIR to the terminal Aurum folder")
    lock = (folder / ".aurum-worker.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    event("worker_started", server=broker(), pid=os.getpid())
    from .monitor import record

    sampled = None
    while True:
        backlog = False
        try:
            backlog = poll(folder)
            now = datetime.now(UTC)
            minute = int(now.timestamp()) // 60
            if sampled != minute:
                record(now)
                sampled = minute
        except (sa.exc.SQLAlchemyError, OSError):
            event("ingestion_retry", logging.WARNING)
        time.sleep(0.1 if backlog else 0.5)


if __name__ == "__main__":
    run()
