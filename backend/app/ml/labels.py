"""Gross price paths only. Censor on interrupted observations."""

from math import log, sqrt
from .schema import Targets, LABEL


def crossing(b: dict, side: int, entry: float, take: float, risk: float) -> str | None:
    first = side * (b["open"] - entry)
    if first >= take:
        return "TARGET_FIRST"
    if first <= -risk:
        return "STOP_FIRST"
    lo, hi = sorted(side * (b[k] - entry) for k in ("low", "high"))
    if hi >= take and lo <= -risk:
        return "AMBIGUOUS"
    if hi >= take:
        return "TARGET_FIRST"
    if lo <= -risk:
        return "STOP_FIRST"
    return None


def barrier(path: list, side: int, atr: float, config: Targets, minutes: dict) -> tuple:
    entry = path[0]["open"]
    for b in path:
        args = side, entry, config.reward * atr, config.risk * atr
        hit = crossing(b, *args)
        if hit == "AMBIGUOUS" and b["end"] - b["time"] > 60:
            bars = [minutes.get(t) for t in range(b["time"], b["end"], 60)]
            if (
                all(bars)
                and all(r["end"] == r["time"] + 60 for r in bars)
                and (
                    bars[0]["open"],
                    max(r["high"] for r in bars),
                    min(r["low"] for r in bars),
                    bars[-1]["close"],
                )
                == tuple(b[k] for k in ("open", "high", "low", "close"))
            ):
                for r in bars:
                    event = crossing(r, *args)
                    if event:
                        return event, r["end"]
        if hit:
            return hit, b["end"]
    return ("TIMEOUT" if len(path) == config.horizon else "CENSORED"), path[-1]["end"]


def generate(
    rows: list,
    i: int,
    atr: float | None,
    refs: dict,
    minutes: dict,
    config: Targets = Targets(),
) -> list:
    b = rows[i]
    t = b["end"]
    span = 14400 if b.get("session_short") else t - b["time"]
    price = b["close"]
    path = []
    for r in rows[i + 1 : i + 1 + max(*config.horizons, config.horizon) + 1]:
        if r["time"] != (path[-1]["end"] if path else t) or (
            r["end"] - r["time"] != span and not r.get("session_short")
        ):
            break
        path.append(r)
    out = []

    def emit(target, h, value, at=None):
        end = path[h - 1]["end"] if len(path) >= h else t + h * span
        actual = at or (path[min(h, len(path)) - 1]["end"] if path else t)
        out.append(
            dict(
                target=target,
                horizon=h,
                prediction=t,
                entry=path[0]["time"] if path else None,
                window_start=t,
                horizon_end=end,
                outcome=actual,
                value=value,
                version=LABEL,
                ambiguous=value == "AMBIGUOUS",
                quality=(
                    "censored"
                    if value == "CENSORED"
                    else (
                        "ambiguous"
                        if value == "AMBIGUOUS"
                        else "unresolved" if value == "UNRESOLVED" else "observed"
                    )
                ),
                cost="gross OHLC, no execution",
            )
        )

    for h in config.horizons:
        w = path[:h]
        complete = len(w) == h
        change = (w[-1]["close"] - price) / price if complete else None
        emit(
            "direction",
            h,
            (
                "CENSORED"
                if not complete
                else (
                    "UP"
                    if change > config.neutral
                    else "DOWN" if change < -config.neutral else "NEUTRAL"
                )
            ),
        )
        emit(
            "volatility",
            h,
            (
                sqrt(
                    sum(
                        log(x["close"] / prev) ** 2
                        for x, prev in zip(w, [price] + [r["close"] for r in w])
                    )
                )
                if complete
                else "CENSORED"
            ),
        )
        for name, side in [("plus_one", 1), ("minus_one", -1)]:
            hit = next(
                (
                    r
                    for r in w
                    if side * (r["high" if side == 1 else "low"] - price)
                    >= price * 0.01
                ),
                None,
            )
            emit(
                name,
                h,
                "HIT" if hit else "MISS" if complete else "CENSORED",
                hit["end"] if hit else None,
            )
    h = config.horizon
    w = path[:h]
    for side, name in [(1, "long"), (-1, "short")]:
        result = (
            barrier(w, side, atr, config, minutes) if atr and w else ("CENSORED", None)
        )
        emit(name, h, *result)
    if atr:
        if "break" in refs:
            level, side = refs["break"]
            retest = False
            result = "UNRESOLVED" if len(w) == h else "CENSORED"
            at = None
            for r in w:
                if side * (r["close"] - level) < -0.15 * atr:
                    result = "FAILED_BREAKOUT"
                elif side * (r["close"] - price) >= atr:
                    result = "RETEST_CONTINUATION" if retest else "CONTINUATION"
                else:
                    retest |= r["low"] <= level <= r["high"]
                    continue
                at = r["end"]
                break
            emit("breakout", h, result, at)
        for role, side in [("support", 1), ("resistance", -1)]:
            if role not in refs:
                continue
            lo, hi = refs[role]
            if not lo <= price <= hi:
                continue
            broken = False
            result = "UNRESOLVED" if len(w) == h else "CENSORED"
            at = None
            for r in w:
                close = r["close"]
                if close < lo - 0.15 * atr if side == 1 else close > hi + 0.15 * atr:
                    broken = True
                if close > hi + atr if side == 1 else close < lo - atr:
                    result = "FAILED_BREAKTHROUGH" if broken else "REJECTION"
                    at = r["end"]
                    break
            if broken and not at and len(w) == h:
                result = "BREAKTHROUGH"
            emit(role, h, result, at)
    return out
