"""MQ42.1 applies only to the frozen MetaQuotes-Demo XAUUSD archive."""
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo
import sqlalchemy as sa

VERSION = "MQ42.1"
SERVER = "MetaQuotes-Demo"
ZONE = ZoneInfo("Europe/Helsinki")
FIRST = datetime(2025, 12, 22, 7, 13)
STOP = datetime(2026, 12, 22, 7, 13)
SPLIT = datetime(2026, 7, 1)
END = datetime(2026, 9, 10)
LEFT, RIGHT = (d.replace(tzinfo=ZONE).astimezone(UTC) for d in (SPLIT, END))


def candidate(wall: datetime) -> datetime:
    """Check both folds and the versioned EU transition schedule independently."""
    if wall.tzinfo or wall.second or wall.microsecond or not FIRST <= wall < STOP:
        raise ValueError("Outside mapping")
    t = wall.replace(tzinfo=ZONE).astimezone(UTC)
    summer = datetime(2026, 3, 29, 1, tzinfo=UTC) <= t < datetime(2026, 10, 25, 1, tzinfo=UTC)
    if (wall.replace(tzinfo=ZONE, fold=1).astimezone(UTC) != t
            or t.replace(tzinfo=None) + timedelta(hours=2 + summer) != wall):
        raise ValueError("Invalid or ambiguous wall minute")
    return t


def allowed(c) -> sa.ColumnElement:
    return sa.or_(c.broker != SERVER, c.is_synthetic.is_(True),
                  c.closed_at <= LEFT, c.timestamp_utc >= RIGHT)


def research(c) -> sa.ColumnElement:
    return sa.or_(c.broker_time < SPLIT, c.broker_time >= END)


def gap(a: datetime, b: datetime) -> dict:
    """Adjacent observations only. Never infer a verified closure from absence."""
    n = int((b-a).total_seconds()/60)-1
    kind = "Unresolved interval"
    if a.date() == b.date() and 1 <= a.hour and b.hour < 23 and a.weekday() < 5:
        kind = "Unexpected missing data"
    elif (b.date()-a.date()).days == (3 if a.weekday() == 4 else 1) and (
        a.weekday() < 5 and b.weekday() < 5 and a.strftime("%H:%M") in ("22:59","23:59")
        and b.strftime("%H:%M") in ("00:00","01:00")
    ):
        kind = "Observed recurring session boundary"
    return dict(start=(a+timedelta(minutes=1)).isoformat(), stop=b.isoformat(),
                minutes=n, category=kind)
