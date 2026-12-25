"""Read-only operational accounting. Never join forward outcomes to research."""

from datetime import UTC, datetime
import os, time, fcntl
from pathlib import Path
from functools import lru_cache
import sqlalchemy as sa
from ..storage import engine, candles
from ..ingest import scope
from .eligibility import RIGHT_TS
from .reliability82 import MONITOR, STREAM, read_lines, stats


def locked(path: Path) -> bool:
    if not path.exists():
        return False
    with path.open("r") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
    return False


def count(rows: list, ends: set) -> dict:
    captured = {r["end"] for r in rows if "end" in r}
    eligible = {r["end"] for r in rows if r.get("eligible")}
    outcomes = {o["origin"]: o["value"] for r in rows for o in r.get("outcomes", [])}
    latency = [r["available"] - r["end"] for r in rows if "end" in r]
    return dict(
        expected=len(ends),
        captured=len(captured),
        missed=len(ends - captured),
        unmatched=len(captured - ends),
        eligible=len(eligible),
        late=sum(r.get("quality") == "late" for r in rows),
        censored=sum(v == "CENSORED" for v in outcomes.values()),
        pending=len(eligible - outcomes.keys()),
        latency=stats(latency) if latency else {},
    )


@lru_cache(maxsize=1)
def snapshot(slot: int) -> dict:
    rows = read_lines(STREAM)
    if not rows or rows[0]["cutoff"] <= RIGHT_TS:
        return {}
    cutoff = rows[0]["cutoff"]
    c = candles.c
    q = sa.select(c.closed_at).where(
        scope("M15"),
        c.data_source == "mt5",
        c.timestamp_utc >= datetime.fromtimestamp(max(cutoff - 900, RIGHT_TS), UTC),
        c.closed_at > datetime.fromtimestamp(cutoff, UTC),
        c.closed_at <= datetime.now(UTC),
    )
    with engine().connect() as db:
        ends = {x.timestamp() for x in db.scalars(q)}
    result = count(rows, ends)
    pulses = [x["at"] for x in read_lines(MONITOR / "poll.jsonl")]
    span = time.time() - pulses[0] if pulses else 0
    active = sum(max(0, min(6, b - a)) for a, b in zip(pulses, pulses[1:]))
    return dict(
        result,
        started=cutoff,
        collector=locked(STREAM),
        worker=locked(
            Path(os.getenv("MT5_DIR", "")).expanduser() / ".aurum-worker.lock"
        ),
        observer_coverage=active / span if span > 0 else None,
    )
