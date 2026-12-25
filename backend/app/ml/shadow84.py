"""Pure frozen definitions for matched, uncalibrated and calibrated M15 forecasts."""

import math
from collections import Counter
from .eligibility import eligible, RIGHT_TS
from .feature_store import BASE
from .schema import digest

ROOT = BASE / "shadow84"
MODELS = ("frequency", "LR", "Extra-E", "Extra-G", "RF-G", "RF-T")
LABELS = ("UP", "DOWN", "NEUTRAL")
VERSION = "S8.4.1"
DEADLINE = 120


def regime(x: dict) -> str:
    """R84.1 is diagnostic only. Require the core and all direction inputs."""
    keys = ("range_atr", "slope9", "di_delta", "ema_distance_9")
    if not eligible(x) or any(x.get(k) is None for k in keys):
        return "INSUFFICIENT_DATA"
    if x["range_atr"] >= 2:
        return "EXPANSION"
    if x.get("adx") is not None and x["adx"] < 20 and x["range_atr"] <= 1:
        return "RANGE"
    signs = [x[k] for k in keys[1:]]
    if min(signs) > 0:
        return "UPWARD"
    if max(signs) < 0:
        return "DOWNWARD"
    return "UNCERTAIN"


def projected(row: dict) -> dict:
    x = dict(row["features"])
    events = row["events"]
    if (
        x.get("bos_age", 1e9) <= 3600
        and "BOS" in events
        and events["BOS"] == events.get("break")
    ):
        x["recent_bos"] = x.get("last_break")
    return x


def reason(row: dict, end: int, now: float, activation: float) -> str | None:
    if end <= RIGHT_TS or end <= activation or end % 900:
        return "OUTSIDE_PROTOCOL"
    if row["end"] != end or row["schema"] != "X7.1" or row["horizon"] != 4:
        return "IDENTITY"
    if not end <= row["ingested"] <= row["arrival"] <= row["available"] <= now:
        return "CLOCK"
    if any(t > end for t in row["events"].values()):
        return "FUTURE_EVENT"
    if row["quality"] == "late" or now - end > DEADLINE:
        return "LATE"
    if not row["eligible"] or row["quality"] != "Q7.1" or not eligible(row["features"]):
        return "WARMUP"
    return None


def probabilities(p) -> list:
    v = list(map(float, p))
    if (
        len(v) != 3
        or any(not math.isfinite(a) or a < 0 or a > 1 for a in v)
        or abs(sum(v) - 1) > 1e-8
    ):
        raise ValueError("Probability simplex")
    return v


def outcome(end: int, price: float, bars: list, now: float) -> dict | None:
    due = end + 3600
    if now < due:
        return None
    if (
        not math.isfinite(price)
        or price <= 0
        or any(not math.isfinite(c) or c <= 0 for t, c in bars)
    ):
        return dict(status="INVALID")
    if [t for t, c in bars] != list(range(end + 900, due + 1, 900)):
        if now < due + 120:
            return None
        return dict(status="CENSORED" if bars and bars[-1][0] == due else "MISSING")
    change = (bars[-1][1] - price) / price
    return dict(
        status="RESOLVED",
        realized=change,
        label="UP" if change > 0.0005 else "DOWN" if change < -0.0005 else "NEUTRAL",
    )


def score(p, label: str) -> dict:
    p = probabilities(p)
    i = LABELS.index(label)
    return dict(
        correct=p.index(max(p)) == i,
        loss=-math.log(max(p[i], 1e-15)),
        brier=sum((v - (j == i)) ** 2 for j, v in enumerate(p)),
        assigned=p[i],
    )
