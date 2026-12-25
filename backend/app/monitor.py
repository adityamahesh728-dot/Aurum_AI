"""Minute evidence for later closure review. Schedule and observed activity are independent."""

import json
from datetime import UTC, datetime
from pathlib import Path
import sqlalchemy as sa
from .storage import ROOT, engine, candles, quotes
from .sessions import calendar, utc
from .ingest import broker, scope
from .quality import health


def record(now: datetime, folder: Path = ROOT / "data" / "monitor") -> None:
    cal = calendar()
    with engine().connect() as db:
        q = (
            db.execute(sa.select(quotes).where(quotes.c.broker == broker()))
            .mappings()
            .first()
        )
        last = db.scalar(sa.select(sa.func.max(candles.c.closed_at)).where(scope("M1")))
    state = health(q, now, cal)
    sample = dict(
        observed=now,
        broker=broker(),
        scheduled_open=cal.active(now),
        terminal_connected=bool(q and q.connected),
        heartbeat=state["heartbeat"],
        tick=state["tick_time"],
        last_close=utc(last) if last else None,
        tick_fresh=state["connected"] and not state["stale"],
    )
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / f"sessions_{now:%Y%m}.jsonl").open("a") as f:
        print(json.dumps(sample, default=str), file=f)
