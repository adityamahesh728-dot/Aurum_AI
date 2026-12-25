"""Continuous-session candles. Body containment replaces mandatory price gaps."""

from .diagnostics import record
from .base import Settings, shape


def parts(b: dict) -> tuple:
    o, c, h, l = (b[k] for k in ("open", "close", "high", "low"))
    return abs(c - o), h - l, h - max(o, c), min(o, c) - l, min(o, c), max(o, c)


def detect(bars: list[dict], pivots: list[dict], cfg: Settings) -> list[dict]:
    if len(bars) < 9 or not bars[-1]["atr"]:
        return []
    a, b, c = bars[-3:]
    body, r, u, d, lo, hi = parts(c)
    old, span, _, _, low, high = parts(b)
    atr = c["atr"]
    record(
        range_atr=r / atr,
        body=body,
        upper=u,
        lower=d,
        prior_body=old,
        trend_atr=[
            (bars[-n - 1]["close"] - bars[-n - 6]["close"]) / atr for n in (1, 2, 3)
        ],
    )
    if r < max(cfg.point, 0.15 * atr):
        return []
    q = body / r
    out = []

    def add(name, n=1, bias=0, trend=0):
        move = (bars[-n - 1]["close"] - bars[-n - 6]["close"]) / atr
        if trend and trend * move < 0.6:
            return
        sample = bars[-n:]
        out.append(
            shape(
                name,
                "Candlestick",
                bias,
                len(bars) - n,
                max(x["high"] for x in sample),
                min(x["low"] for x in sample),
                dict(
                    body=body,
                    range=r,
                    upper_wick=u,
                    lower_wick=d,
                    body_ratio=q,
                    wick_body=max(u, d) / body if body else None,
                    range_atr=r / atr,
                    trend_atr=move,
                    bars=n,
                    previous_body=old,
                    first_body=parts(a)[0],
                    previous_low=b["low"],
                    previous_high=b["high"],
                    relative_ticks=c.get("relative_volume"),
                ),
            )
        )

    if q <= 0.1:
        add(
            "Dragonfly doji"
            if u <= 0.1 * r
            else "Gravestone doji" if d <= 0.1 * r else "Doji"
        )
    elif q <= 0.35:
        if d >= 2 * body and u <= 0.12 * r:
            add("Hammer", 1, 1, -1)
            add("Hanging man", 1, -1, 1)
        elif u >= 2 * body and d <= 0.12 * r:
            add("Inverted hammer", 1, 1, -1)
            add("Shooting star", 1, -1, 1)
        elif min(u, d) >= 0.22 * r:
            add("Spinning top")
        if d >= 0.6 * r and u <= 0.18 * r and c["close"] > c["open"]:
            add("Bullish pin bar", 1, 1)
        if u >= 0.6 * r and d <= 0.18 * r and c["close"] < c["open"]:
            add("Bearish pin bar", 1, -1)
    if q >= 0.9:
        add("Marubozu", 1, 1 if c["close"] > c["open"] else -1)
    if c["high"] < b["high"] and c["low"] > b["low"]:
        add("Inside bar", 2)
    if c["high"] > b["high"] and c["low"] < b["low"]:
        add("Outside bar", 2)
    for s, label, edge in ((1, "Bullish", "low"), (-1, "Bearish", "high")):
        if s * (c["close"] - c["open"]) <= 0:
            continue
        if s * (b["close"] - b["open"]) < 0 and old > 0:
            if lo <= low and hi >= high and body > old:
                add(label + " engulfing", 2, s, -s)
            if lo > low and hi < high and old >= 0.5 * span:
                add(label + " harami", 2, s, -s)
            if abs(c[edge] - b[edge]) <= max(cfg.point, 0.1 * atr):
                add("Tweezer bottom" if s > 0 else "Tweezer top", 2, s, -s)
        first = parts(a)[0]
        mid = (a["open"] + a["close"]) / 2
        if (
            s * (a["open"] - a["close"]) >= 0.5 * atr
            and old <= 0.35 * first
            and s * (b["close"] - mid) < 0
            and s * (c["close"] - mid) > 0
            and q >= 0.5
        ):
            add("Morning star" if s > 0 else "Evening star", 3, s, -s)
        if all(
            s * (x["close"] - x["open"]) >= max(0.3 * atr, 0.6 * (x["high"] - x["low"]))
            for x in (a, b, c)
        ) and all(
            s * (y["close"] - x["close"]) > 0
            and parts(x)[4] <= y["open"] <= parts(x)[5]
            for x, y in ((a, b), (b, c))
        ):
            add("Three white soldiers" if s > 0 else "Three black crows", 3, s, -s)
    return out
