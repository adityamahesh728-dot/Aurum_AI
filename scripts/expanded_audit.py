"""Offline broker-wall research. Seal the holdout before loading evaluation bars."""
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

import sqlalchemy as sa

from backend.app.storage import backfill, engine
from backend.app.history_policy import research
from scripts.zone_audit import compare, segments

START = datetime(2025, 12, 22, 7, 13)
SPLIT = datetime(2026, 7, 1)
END = datetime(2026, 9, 10)


def window(start: datetime, end: datetime) -> sa.Select:
    c = backfill.c
    return sa.select(c.broker_time, c.payload).where(
        c.symbol == "XAUUSD", c.broker == "MetaQuotes-Demo",
        c.broker_time >= start, c.broker_time < end,
    ).order_by(c.broker_time)


def seal(path: Path, rows) -> tuple[int, str]:
    """Write once, refusing any subsequent change to the sealed sample."""
    digest = hashlib.sha256()
    count = 0
    temp = path.with_suffix(f".{os.getpid()}.tmp")
    with temp.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o400)
        for stamp, payload in rows:
            if not SPLIT <= stamp < END:
                raise ValueError("Outside holdout")
            line = (json.dumps([stamp.isoformat(), payload], sort_keys=True) + "\n").encode()
            stream.write(line)
            digest.update(line)
            count += 1
    try:
        if not count:
            raise ValueError("Empty holdout")
        if path.exists():
            if hashlib.sha256(path.read_bytes()).digest() != digest.digest():
                raise ValueError("Holdout changed")
        else:
            os.link(temp, path)
    finally:
        temp.unlink()
    return count, digest.hexdigest()


def main() -> None:
    path = Path("data/holdout/july-september-2026.broker.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    with engine().connect().execution_options(isolation_level="REPEATABLE READ") as db:
        db.execute(sa.text("SET TRANSACTION READ ONLY"))
        count, digest = seal(path, db.execute(window(SPLIT, END)))
        groups = segments(db.execute(window(START, SPLIT).where(research(backfill.c))).all())
    print(json.dumps(dict(source="STAGED M5 broker wall", holdout=count, sha256=digest,
                          runs=len(groups), bars=sum(map(len, groups)), results=compare(groups))))


if __name__ == "__main__":
    main()
