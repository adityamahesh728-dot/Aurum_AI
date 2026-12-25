"""Broker-local session templates and closed-minute aggregation."""

import json
import os
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

FRAMES = {"M1": 1, "M5": 5, "M15": 15, "H1": 60, "H4": 240, "D1": 1440}
MIN = timedelta(minutes=1)


def utc(t: datetime) -> datetime:
    return t.replace(tzinfo=UTC) if t.tzinfo is None else t.astimezone(UTC)


def server_time(value: str, zone: ZoneInfo) -> datetime:
    """Reject ambiguous local timestamps instead of silently picking a DST fold."""
    try:
        local = datetime.strptime(value, "%Y.%m.%d %H:%M:%S")
    except ValueError:
        raise ValueError("Incorrect timestamp format") from None
    if not 1970 <= local.year <= 2100:
        raise ValueError("Incorrect timestamp year")
    possibilities = {local.replace(tzinfo=zone, fold=f).astimezone(UTC) for f in (0, 1)}
    valid = [
        t for t in possibilities if t.astimezone(zone).replace(tzinfo=None) == local
    ]
    if len(valid) != 1 or local.year < 1970:
        raise ValueError("Incorrect timestamp or ambiguous/nonexistent DST minute")
    return valid[0]


@dataclass(eq=False, frozen=True)
class Calendar:
    zone: ZoneInfo
    week: dict
    exceptions: dict
    anchor: int = 0

    def position(self, t: datetime) -> tuple[date, int]:
        wall = t.astimezone(self.zone).replace(tzinfo=None) - self.anchor * MIN
        return wall.date(), wall.hour * 60 + wall.minute

    def active(self, t: datetime) -> bool:
        day, m = self.position(t)
        windows = self.exceptions.get(
            day.isoformat(), self.week.get(str(day.weekday()), [])
        )
        return any(start <= m < end for start, end in windows)

    @lru_cache(maxsize=32)
    def minutes(self, day: date) -> tuple[datetime, ...]:
        # Generate in UTC so a DST day can have fewer or more than 1440 minutes.
        start = datetime.combine(day, datetime.min.time(), UTC) + self.anchor * MIN
        return tuple(
            t
            for i in range(-900, 2340)
            if self.position(t := start + i * MIN)[0] == day and self.active(t)
        )


@lru_cache
def calendar() -> Calendar:
    cfg = json.loads(os.getenv("SESSION_JSON", "{}"))
    if not cfg.get("week") or not os.getenv("BROKER_TZ"):
        raise ValueError("Configure BROKER_TZ and SESSION_JSON")
    anchor = cfg.get("anchor", 0)
    if not isinstance(anchor, int) or not 0 <= anchor < 1440:
        raise ValueError("Invalid session anchor")
    for k, windows in cfg["week"].items():
        if k not in list("0123456"):
            raise ValueError("Incorrect weekday")
    for k in cfg.get("exceptions", {}):
        date.fromisoformat(k)
    for windows in [*cfg["week"].values(), *cfg.get("exceptions", {}).values()]:
        for a, b in windows:
            if (
                not isinstance(a, int)
                or not isinstance(b, int)
                or not 0 <= a < b <= 1440
            ):
                raise ValueError("Invalid session window")
    return Calendar(
        ZoneInfo(os.environ["BROKER_TZ"]),
        cfg["week"],
        cfg.get("exceptions", {}),
        anchor,
    )


@lru_cache(maxsize=160)
def groups(cal: Calendar, day: date, frame: str) -> list[list[datetime]]:
    buckets: dict[int, list[datetime]] = {}
    for t in cal.minutes(day):
        buckets.setdefault(cal.position(t)[1] // FRAMES[frame], []).append(t)
    return list(buckets.values())


def aggregate(
    rows: dict[datetime, dict], expected: list[datetime], frame: str, now: datetime
) -> dict | None:
    """Publish only fully observed session buckets after the last expected minute."""
    if not expected or expected[-1] + MIN > now or any(t not in rows for t in expected):
        return None
    bars = [rows[t] for t in expected]
    return dict(
        bars[0],
        timeframe=frame,
        timestamp_utc=expected[0],
        closed_at=expected[-1] + MIN,
        ingestion_time=now,
        high=max(b["high"] for b in bars),
        low=min(b["low"] for b in bars),
        close=bars[-1]["close"],
        spread=(
            min(b["spread"] for b in bars)
            if frame in ("M5", "M15", "H1", "H4")
            and bars[0].get("broker") == "MetaQuotes-Demo"
            and not bars[0].get("is_synthetic")
            else bars[-1]["spread"]
        ),
        tick_volume=sum(b["tick_volume"] for b in bars),
        real_volume=sum(b["real_volume"] for b in bars),
    )
