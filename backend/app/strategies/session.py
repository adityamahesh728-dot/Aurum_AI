import os
from datetime import datetime
from zoneinfo import ZoneInfo
from ..sessions import FRAMES, calendar
from .registry import P


def opening(
    rows: list, frame: str, profile: str | None, city: str, side: int
) -> float | None:
    """Require approved broker day and an unbroken opening-to-decision grid."""
    if not profile or not rows or FRAMES[frame] > 15:
        return None
    zone, hour, minute = {name: (z, h, m) for name, z, h, m in P.session_starts}[city]
    t = datetime.fromtimestamp(rows[-1]["end"], ZoneInfo(zone))
    start = int(t.replace(hour=hour, minute=minute, second=0).timestamp())
    end = rows[-1]["end"]
    step = 60 * FRAMES[frame]
    if not P.opening_minutes * 60 < end - start <= P.session_minutes * 60:
        return None
    cal = calendar()
    day = datetime.fromtimestamp(start, cal.zone).date().isoformat()
    # A schedule template or exception alone cannot authenticate a trading day.
    if day not in os.getenv("AURUM_VERIFIED_SESSION_DAYS","").split(","):
        return None
    bars = [r for r in rows if r["time"] >= start]
    if [r["time"] for r in bars] != list(range(start, end, step)) or any(
        r["end"] != r["time"] + step for r in bars
    ):
        return None
    if not all(
        cal.active(datetime.fromtimestamp(i, cal.zone)) for i in range(start, end, 60)
    ):
        return None
    return side * max(
        side * r["high" if side > 0 else "low"]
        for r in bars[: P.opening_minutes * 60 // step]
    )
