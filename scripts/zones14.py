"""Fixed strict M15 study. Each zone contributes its first eligible proximity only."""

from datetime import datetime, UTC
from itertools import groupby
from collections import defaultdict
from statistics import mean, stdev
from math import sqrt
import sqlalchemy as sa
from backend.app.ingest import scope
from backend.app.storage import candles, engine
from backend.app.analysis.indicators import calculate
from backend.app.zones.detection import DEFAULT
from backend.app.zones.lifecycle import run
from backend.app.zones.evidence import score, proximity


def main(archive=False):
    c = candles.c
    with engine().connect() as db:
        raw = db.execute(
            sa.select(
                c.timestamp_utc,
                c.closed_at,
                c.open,
                c.high,
                c.low,
                c.close,
                c.tick_volume,
            )
            .where(
                scope("M15"),
                c.data_source == "mt5",
                c.timestamp_utc
                >= (
                    datetime(2026, 11, 23, tzinfo=UTC)
                    if archive
                    else datetime(2026, 12, 22, 12, tzinfo=UTC)
                ),
                c.closed_at <= datetime(2026, 12, 24, 8, tzinfo=UTC),
                archive
                or c.ingestion_time <= c.closed_at + sa.text("interval '120 seconds'"),
            )
            .order_by(c.timestamp_utc)
        ).all()
    assert len(set(x.timestamp_utc for x in raw)) == len(raw)
    buckets = defaultdict(lambda: [[], []])
    for _, group in groupby(
        enumerate(raw), lambda p: p[1].timestamp_utc.timestamp() - 900 * p[0]
    ):
        rows = [
            dict(
                time=int(x.timestamp_utc.timestamp()),
                end=int(x.closed_at.timestamp()),
                open=float(x.open),
                high=float(x.high),
                low=float(x.low),
                close=float(x.close),
                tick_volume=x.tick_volume,
            )
            for _, x in group
        ]
        if len(rows) < 30:
            continue
        bars = calculate(rows).iloc[20:].to_dict("records")
        seen = set()
        last = -5

        def observe(i, b, active):
            nonlocal last
            if i < 5 or i - last < 4 or i + 4 >= len(bars):
                return
            for z in active:
                a = b["atr"]
                p = b["close"]
                if z["id"] in seen or z["state"] != "Confirmed":
                    continue
                distance = proximity(z, p, a, DEFAULT)["atr_distance"]
                if distance > 1:
                    continue
                strength = score(z, active, i, a, DEFAULT)["score"]
                key = (
                    z["role"],
                    int(distance * 2),
                    i - z["last_index"] > 20,
                    a > 5,
                    abs(p - bars[i - 5]["close"]) > 2 * a,
                )
                move = (
                    (bars[i + 4]["close"] - p)
                    / a
                    * (1 if z["role"] == "support" else -1)
                )
                buckets[key][int(strength >= 60)].append(move)
                seen.add(z["id"])
                last = i
                break

        run(bars, "M15", DEFAULT, "distance", observer=observe)
    print("rows", len(raw))
    for label, x in [
        ("lower", [v for pair in buckets.values() for v in pair[0]]),
        ("higher", [v for pair in buckets.values() for v in pair[1]]),
        ("matched", [b - a for pair in buckets.values() for a, b in zip(*pair)]),
    ]:
        print(
            label,
            len(x),
            mean(x) if x else None,
            stdev(x) / sqrt(len(x)) if len(x) > 1 else None,
        )


if __name__ == "__main__":
    main()
    main(True)
