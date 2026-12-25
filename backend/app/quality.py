"""Session-aware measurement without gap filling or automatic outlier deletion."""

import os
from decimal import Decimal
from datetime import datetime
from .sessions import MIN, Calendar, utc


def health(row: dict | None, now: datetime, cal: Calendar) -> dict:
    status = "DISCONNECTED"
    tick = utc(row["tick_time"]) if row and row["tick_time"] else None
    beat = utc(row["heartbeat"]) if row else None
    age = (now - tick).total_seconds() if tick else None
    if not cal.active(now):
        status = "MARKET CLOSED"
    elif (
        row
        and row["connected"]
        and beat
        and 0 <= (now - beat).total_seconds() <= 15
        and age is not None
        and age >= 0
    ):
        if age > 10:
            status = "DELAYED"
        elif os.getenv("FEED_VERIFIED") == "1":
            status = "LIVE"
        else:
            status = "UNVERIFIED"
    return dict(
        status=status,
        tick_time=tick,
        heartbeat=beat,
        age_seconds=age,
        stale=age is None or age > 10,
        connected=bool(
            row
            and row["connected"]
            and beat
            and 0 <= (now - beat).total_seconds() <= 15
        ),
    )


def report(
    rows: list[dict], start: datetime, end: datetime, cal: Calendar, now: datetime
) -> dict:
    times = {utc(r["timestamp_utc"]) for r in rows}
    gaps = []
    missing = weekend = closed = incomplete = expected = 0
    previous = None
    t = start
    while t < end and t <= now:
        if not cal.active(t):
            if t.astimezone(cal.zone).weekday() >= 5:
                weekend += 1
            else:
                closed += 1
        elif t + MIN > now:
            incomplete += 1
        else:
            expected += 1
            if t not in times:
                missing += 1
                if previous != t - MIN:
                    gaps.append({"start": t, "minutes": 0})
                gaps[-1]["minutes"] += 1
                previous = t
        t += MIN
    spikes = []
    for i, b in enumerate(rows):
        base = rows[i - 1]["close"] if i else b["open"]
        if max(abs(b[k] - base) for k in ("high", "low")) / base >= Decimal("0.02"):
            spikes.append(utc(b["timestamp_utc"]))
    return dict(
        expected=expected,
        observed=len(times),
        missing=missing,
        unexpected_gaps=len(gaps),
        gaps=gaps[:20],
        weekend_closed=weekend,
        session_closed=closed,
        incomplete=incomplete,
        spikes=len(spikes),
        spike_times=spikes[:20],
        coverage_pct=(
            round(100 * (expected - missing) / expected, 2) if expected else None
        ),
        explanation="M1 UTC minutes. Closed sessions excluded. Spikes flag high or low ≥2% from prior close (first open for first row). First 20 examples shown.",
    )
