"""Independent recent-session OHLC reconstruction, excluding all protected times."""

from datetime import datetime, UTC, timedelta
from collections import Counter
import sqlalchemy as sa
from backend.app.storage import candles, engine
from backend.app.history_policy import SERVER, RIGHT, allowed


def main():
    start = datetime(2026, 12, 24, 6, tzinfo=UTC)
    stop = datetime(2026, 12, 24, 11, tzinfo=UTC)
    assert start >= RIGHT
    c = candles.c
    with engine().connect() as db:
        db.execute(sa.text("set transaction read only"))
        data = (
            db.execute(
                sa.select(candles)
                .where(
                    allowed(c),
                    c.broker == SERVER,
                    c.symbol == "XAUUSD",
                    c.data_source == "mt5",
                    c.is_synthetic.is_(False),
                    c.is_closed.is_(True),
                    c.timestamp_utc >= start,
                    c.closed_at <= stop,
                )
                .order_by(c.timestamp_utc)
            )
            .mappings()
            .all()
        )
    seen = set()
    m = {}
    counts = Counter()
    for x in data:
        f = x["timeframe"]
        t = x["timestamp_utc"]
        assert (f, t) not in seen
        seen.add((f, t))
        assert t < x["closed_at"] <= x["ingestion_time"]
        assert (
            x["low"]
            <= min(x["open"], x["close"])
            <= max(x["open"], x["close"])
            <= x["high"]
        )
        counts[f] += 1
        if f == "M1":
            m[t] = x
    print("counts", counts, "missing minutes", 300 - len(m))
    print(
        "adjacent ingestion inversions",
        sum(
            a["ingestion_time"] > b["ingestion_time"]
            for a, b in zip(list(m.values()), list(m.values())[1:])
        ),
    )
    for x in data:
        if x["timeframe"] == "M1":
            continue
        t = x["timestamp_utc"]
        bars = []
        while t < x["closed_at"]:
            bars.append(m[t])
            t += timedelta(minutes=1)
        for key, fn in [
            ("open", lambda a: a[0]),
            ("close", lambda a: a[-1]),
            ("high", max),
            ("low", min),
            ("tick_volume", sum),
            ("real_volume", sum),
            ("spread", min),
        ]:
            assert x[key] == fn([r[key] for r in bars]), (key, t)
    print("all stored aggregate fields matched")


if __name__ == "__main__":
    main()
