"""Only the observed MetaQuotes midnight pattern may be crossed in research."""

from datetime import datetime
from typing import Literal
import sqlalchemy as sa
from ..sessions import Calendar, MIN, utc
from ..storage import candles
from ..ingest import scope, broker

Mode = Literal["strict", "research"]


def explain_gap(
    db: sa.Connection, cal: Calendar, start: datetime, end: datetime, frame: str
) -> dict:
    """Inspect M1 evidence for a missing frame without consulting later bars."""
    details = dict(start=int(start.timestamp()), end=int(end.timestamp()))
    active = []
    excluded = set()
    t = start
    while t < end:
        day, _ = cal.position(t)
        if cal.active(t):
            active.append(t)
        elif day.isoformat() in cal.exceptions:
            excluded.add("verified calendar exception")
        elif day.weekday() >= 5:
            excluded.add("weekend")
        else:
            excluded.add("scheduled closure")
        t += MIN
    details["closures"] = sorted(excluded)
    if not active:
        return dict(details, kind="scheduled", missing=0)
    if frame == "M1":
        missing = active
    else:
        col = candles.c.timestamp_utc
        present = {
            utc(x)
            for x in db.scalars(
                sa.select(col).where(
                    scope("M1"), col >= start, col < end, candles.c.closed_at <= end
                )
            )
        }
        missing = [x for x in active if x not in present]
    details["missing"] = len(missing)
    details["incomplete_aggregate"] = frame != "M1"
    if missing:
        first = missing[0].astimezone(cal.zone)
        # Do not bridge arbitrary daily holes or partial losses within another bucket.
        expected = 240 if frame == "H4" else 60
        if (
            broker() == "MetaQuotes-Demo"
            and cal.anchor == 0
            and first.hour == first.minute == 0
            and first.weekday() < 5
            and first.date().isoformat() not in cal.exceptions
            and len(active) == expected
            and active == [missing[0] + i * MIN for i in range(expected)]
            and missing == active[:60]
            and end == active[-1] + MIN
        ):
            return dict(details, kind="unverified midnight")
    return dict(
        details, kind="unexpected missing M1" if missing else "incomplete aggregation"
    )


def availability(points: list[dict], rank: int, reset: bool) -> dict:
    """Report lower bounds. Flat inputs can prolong an undefined study indefinitely."""
    warm = {
        **{f"ema{n}": n for n in (9, 20, 50, 100, 200)},
        **{f"slope{n}": n + 1 for n in (9, 20, 50, 100, 200)},
        **{f"sma{n}": n for n in (20, 50, 200)},
        "rsi": 15,
        "macd": 26,
        "signal": 34,
        "histogram": 34,
        "stoch_k": 30,
        "stoch_d": 32,
        "roc": 13,
        "supertrend": 10,
        "atr": 14,
        "natr": 14,
        "adx": 28,
        "plus_di": 15,
        "minus_di": 15,
        "upper": 20,
        "lower": 20,
        "percent_b": 20,
        "bandwidth": 20,
        "realized": 21,
        "atr_pct": 13 + rank,
        "realized_pct": 20 + rank,
        "bandwidth_pct": 19 + rank,
        "relative_volume": 21,
        "volume_spike": 21,
        "volume_ma20": 20,
        "volume_ma50": 50,
        "vwap": None,
    }
    result = {}
    for key, need in warm.items():
        ready = bool(points and points[-1][key] is not None)
        n = len(points)
        if need is None:
            reason = "Unverified session and volume"
        elif ready:
            reason = None
        elif n == 0:
            reason = "No eligible history"
        elif n < need:
            reason = "Warm-up after gap" if reset else "Insufficient history"
        else:
            reason = "Undefined denominator or input"
        result[key] = dict(
            required=need,
            available=n,
            initialized=ready,
            additional=(0 if ready else need - n if need and n < need else None),
            reason=reason,
        )
    return result
