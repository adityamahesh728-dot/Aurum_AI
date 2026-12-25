"""Resume validated batches. No conversion, promotion, overwrites or inferred coverage."""

from datetime import datetime, timedelta
from pathlib import Path
from decimal import Decimal
import os, re, time
import sqlalchemy as sa
from backend.app.storage import backfill as table, batches, engine
from backend.app.ingest import VALUES, broker
from backend.app.native import parse_native


def stage(path: Path) -> int:
    m = re.fullmatch(r"MetaQuotes-Demo_XAUUSD_M1_(\d+)_(\d+)\.tsv", path.name)
    if not m or broker() != "MetaQuotes-Demo":
        raise ValueError("Unexpected source")
    start, end = [datetime(1970, 1, 1) + timedelta(seconds=int(x)) for x in m.groups()]
    if (
        not timedelta(0) < end - start <= timedelta(days=7)
        or path.stat().st_size > 3_000_000
    ):
        raise ValueError("Invalid batch")
    rows = parse_native(path.read_bytes(), server=broker(), symbol="XAUUSD", frame="M1")
    digest = rows[0]["file_sha256"]
    if rows[0]["broker_time"] < start or rows[-1]["broker_time"] >= end:
        raise ValueError("Out of range")
    with engine().begin() as db:
        if db.dialect.name == "postgresql":
            db.execute(
                sa.text("select pg_advisory_xact_lock(hashtext('aurum-backfill'))")
            )
        if db.scalar(sa.select(batches.c.digest).where(batches.c.digest == digest)):
            return 0
        known = {
            r.broker_time: r.payload
            for r in db.execute(
                sa.select(table).where(
                    table.c.broker == broker(),
                    table.c.symbol == "XAUUSD",
                    table.c.broker_time >= start,
                    table.c.broker_time < end,
                )
            )
        }
        new = []
        for r in rows:
            t = r["broker_time"]
            if t in known:
                if any(Decimal(known[t][k]) != r[k] for k in VALUES):
                    raise ValueError(f"Conflicting staged row {t}")
            else:
                new.append(
                    dict(
                        broker=broker(),
                        symbol="XAUUSD",
                        broker_time=t,
                        source_hash=digest,
                        payload={k: str(r[k]) for k in VALUES},
                    )
                )
        if new:
            db.execute(table.insert(), new)
        db.execute(
            batches.insert().values(
                digest=digest, filename=path.name, records=len(rows), inserted=len(new)
            )
        )
    return len(new)


if __name__ == "__main__":
    folder = Path(os.environ["MT5_DIR"]) / "backfill"
    for path in sorted(folder.glob("MetaQuotes-Demo_XAUUSD_M1_*.tsv"), reverse=True):
        print(path.name, stage(path), flush=True)
        time.sleep(0.25)
    with engine().connect() as db:
        t = table.c.broker_time
        print(
            "Staged count, first and last broker time",
            db.execute(
                sa.select(sa.func.count(), sa.func.min(t), sa.func.max(t)).where(
                    table.c.broker == broker()
                )
            ).one(),
        )
