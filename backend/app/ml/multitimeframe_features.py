"""Backward only. A fresh supporting close must belong to this uninterrupted M1 run."""

from bisect import bisect_right
from ..sessions import FRAMES

FIELDS = ("internal", "histogram", "rsi", "natr", "support_atr", "resistance_atr")


def join(x: dict, t: int, index: dict, start: int) -> dict:
    sources = {}
    signs = []
    for f, (times, values) in index.items():
        j = bisect_right(times, t) - 1
        if j < 0 or t - times[j] >= 60 * FRAMES[f] or times[j] - 60 * FRAMES[f] < start:
            continue
        source = values[j]
        sources[f] = times[j]
        x[f + "_age"] = t - times[j]
        for k in FIELDS:
            if k in source:
                x[f + "_" + k] = source[k]
        if source.get("internal"):
            signs.append(source["internal"])
    if signs and x.get("internal"):
        x["agreement"] = signs.count(x["internal"])
        x["disagreement"] = signs.count(-x["internal"])
    return sources


def session_features(t: int, intervals: tuple) -> dict:
    """Only dated, already attested UTC windows. Unknown overlaps remain absent."""
    active = [
        v for v in intervals if v["verified_at"] <= t and v["start"] < t <= v["end"]
    ]
    primary = [v for v in active if v["session"] == "broker"]
    if len(primary) != 1:
        return {}
    window = primary[0]
    out = {
        "since_open": (t - window["start"]) / 60,
        "until_close": (window["end"] - t) / 60,
    }
    if window.get("coverage_complete"):
        out["session_overlap"] = int(any(v["session"] != "broker" for v in active))
    return out
