"""Optional integration check against local eligible PostgreSQL candles only."""

import time, resource
from datetime import datetime, UTC
import sqlalchemy as sa
from backend.app.storage import engine, candles
from backend.app.ingest import scope
from backend.app.assistant.answer import answer, Request, Context
from backend.app.assistant.source import replay


def check() -> None:
    c = candles.c
    for minute in (0, 15, 30):
        t = datetime(2026, 12, 23, 8, minute, tzinfo=UTC)
        with engine().connect() as db:
            expected = db.execute(
                sa.select(c.timestamp_utc, c.close)
                .where(scope("M15"), c.ingestion_time <= t, c.closed_at <= t)
                .order_by(c.timestamp_utc.desc())
                .limit(120)
            ).all()
        q = Request(
            question="M15 structure and RSI", context=Context(cutoff=int(t.timestamp()))
        )
        start = time.perf_counter()
        a = answer(q)
        assert a.bars and a.status == "HISTORICAL"
        assert [(x["time"], x["close"]) for x in reversed(a.bars)] == [
            (int(x.timestamp()), float(y)) for x, y in expected[: len(a.bars)]
        ]
        assert all(
            x.module not in {"stream", "robustness", "forward", "ml"}
            and x.available <= a.as_of
            for x in a.evidence
        )
        assert a == answer(q)
        print(t, len(a.bars), round(time.perf_counter() - start, 3))
    replay.cache_clear()
    cpu = time.process_time()
    for q in [
        "M5 trailing stop",
        "M15 structure",
        "briefing",
        "M1 spread",
        "ML reliability",
    ]:
        start = time.perf_counter()
        a = answer(Request(question=q))
        print(q, round(time.perf_counter() - start, 3), len(a.evidence))
    print(
        "CPU seconds",
        time.process_time() - cpu,
        "peak RSS",
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )


if __name__ == "__main__":
    check()
