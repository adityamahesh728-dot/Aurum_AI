"""Lines use ordinal closed bars, not elapsed weekend seconds."""

import numpy as np
from .diagnostics import record
from .base import Settings, shape


def fit(points: list[dict], at: int, atr: float) -> tuple:
    x = np.array([p["index"] - at for p in points], float)
    y = np.array([p["price"] for p in points])
    m, b = np.polyfit(x, y, 1)
    return float(m), float(b), float(max(abs(y - m * x - b)) / atr)


def sequence(pivots: list[dict]) -> list[dict]:
    seq = []
    for p in pivots:
        if seq and p["index"] == seq[-1]["index"]:
            seq = []  # intra-bar ordering is unknown
        elif seq and p["kind"] == seq[-1]["kind"]:
            if (p["price"] - seq[-1]["price"]) * (1 if p["kind"] == "high" else -1) > 0:
                seq[-1] = p
        else:
            seq.append(p)
    return seq


def reversals(bars: list[dict], pivots: list[dict], cfg: Settings) -> list[dict]:
    i = len(bars) - 1
    out = []
    if i < 0 or not bars[i]["atr"]:
        return out
    atr = bars[i]["atr"]
    tol = max(2 * cfg.point, cfg.tolerance * atr)
    for n in (5, 3):
        if len(pivots) < n:
            continue
        p = pivots[-n:]
        j = p[0]["index"]
        if j < 6 or not 4 <= i - j <= cfg.duration:
            continue
        s = 1 if p[0]["kind"] == "high" else -1
        move = (bars[j]["close"] - bars[j - 6]["close"]) / atr
        peaks = [v["price"] for v in p[::2]]
        valleys = p[1::2]
        legs = np.diff([v["index"] for v in p])
        symmetry = float(min(legs) / max(legs))
        error = abs(peaks[0] - peaks[-1])
        height = min(s * (x - y["price"]) for x in peaks for y in valleys)
        record(
            **{
                f"pivots_{n}": dict(
                    duration=i - j,
                    trend=s * move,
                    symmetry=symmetry,
                    deviation=error,
                    tolerance=tol,
                    height_atr=height / atr,
                    prices=peaks,
                )
            }
        )
        if s * move < 1 or symmetry < cfg.symmetry or error > tol or height < atr:
            continue
        m, neck, _ = fit(valleys, i, atr) if n == 5 else (0.0, valleys[0]["price"], 0.0)
        edge = max(peaks) if s > 0 else min(peaks)
        if s * (edge - neck) < 0.5 * atr or abs(m) > 0.25 * atr:
            continue
        name = ("Double " if n == 3 else "Triple ") + ("Top" if s > 0 else "Bottom")
        prominence = 0.0
        if n == 5:
            prominence = min(s * (peaks[1] - x) for x in (peaks[0], peaks[-1])) / atr
            if prominence >= 0.75:
                name = "Head and Shoulders" if s > 0 else "Inverse Head and Shoulders"
            elif max(peaks) - min(peaks) > tol:
                continue
        out.append(
            shape(
                name,
                "Reversal",
                -s,
                j,
                max(edge, neck),
                min(edge, neck),
                dict(
                    trend_atr=move,
                    symmetry=symmetry,
                    residual=error / atr,
                    height_atr=height / atr,
                    head_atr=prominence,
                    tolerance=tol,
                    neckline=neck,
                ),
                p,
                (0.0, m) if s > 0 else (m, 0.0),
                True,
            )
        )
        break
    return out


def rounding(bars: list[dict], pivots: list[dict], cfg: Settings) -> list[dict]:
    n = cfg.curve_bars
    if len(bars) < n + 6 or not bars[-1]["atr"]:
        return []
    atr = bars[-1]["atr"]
    y = np.array([b["close"] for b in bars[-n:]])
    record(span_atr=float(np.ptp(y) / atr))
    if np.ptp(y) < 2 * atr:
        return []
    x = np.linspace(-1, 1, n)
    a, b, c = np.polyfit(x, y, 2)
    record(curvature=float(2 * a / atr))
    if abs(a) < 1.5 * atr:
        return []
    vertex = -b / (2 * a)
    r2 = 1 - float(sum((y - (a * x * x + b * x + c)) ** 2) / sum((y - y.mean()) ** 2))
    s = 1 if a > 0 else -1
    move = (y[0] - bars[-n - 6]["close"]) / atr
    record(
        vertex=float(vertex),
        fit=r2,
        move=float(move),
        rim_error=float(abs(y[0] - y[-1]) / atr),
    )
    if (
        abs(vertex) > 0.22
        or r2 < cfg.curve_fit
        or s * move > -1
        or abs(y[0] - y[-1]) > max(2 * cfg.point, 2 * cfg.tolerance * atr)
    ):
        return []
    return [
        shape(
            "Rounding Bottom" if s > 0 else "Rounding Top",
            "Reversal",
            s,
            len(bars) - n,
            float(max(y)),
            float(min(y)),
            dict(
                curvature=float(2 * a / atr),
                vertex=float(vertex),
                fit=r2,
                residual=1 - r2,
                trend_atr=float(move),
                curve=(a * x * x + b * x + c).tolist(),
            ),
            one_way=True,
        )
    ]


def formations(bars: list[dict], pivots: list[dict], cfg: Settings) -> list[dict]:
    if len(pivots) < 6 or not bars or not bars[-1]["atr"]:
        return []
    p = pivots[-6:]
    i = len(bars) - 1
    j = p[0]["index"]
    n = i - j
    if j < 8 or not 8 <= n <= cfg.duration:
        return []
    atr = bars[i]["atr"]
    (u, top, e), (l, base, f) = [
        fit([v for v in p if v["kind"] == k], i, atr) for k in ("high", "low")
    ]
    tol = max(cfg.tolerance, 2 * cfg.point / atr)
    width = (top - base) / atr
    original = width + (l - u) * n / atr
    record(
        width=width,
        original=original,
        error=max(e, f),
        tolerance=tol,
        slopes=[u / atr, l / atr],
    )
    if min(width, original) < 0.35 or max(e, f) > tol or original < 1:
        return []
    a, b = u / atr, l / atr
    flat = max(cfg.flat, cfg.point / atr / n)
    parallel = abs(a - b) <= flat
    apex = width / (b - a) if b > a else None
    ratio = width / original
    impulse = (bars[j]["close"] - bars[j - 8]["close"]) / atr
    s = 1 if impulse > 0 else -1
    depth = max(0, max(s * (bars[j]["close"] - v["price"]) for v in p)) / max(
        abs(impulse) * atr, cfg.point
    )
    pole = abs(impulse) >= cfg.impulse and depth <= cfg.retrace and n <= 30
    record(impulse=impulse, retrace=depth, apex=apex, ratio=ratio)
    family = "Continuation"
    bias = 0
    name = ""
    if parallel:
        if max(abs(a), abs(b)) <= flat:
            name = "Rectangle Consolidation"
        elif min(abs(a), abs(b)) > flat and a * b > 0:
            if pole and s * a < 0:
                name = "Bull Flag" if s > 0 else "Bear Flag"
                bias = s
            else:
                name = "Ascending Channel" if a > 0 else "Descending Channel"
                bias = 1 if a > 0 else -1
    elif apex and ratio <= 0.8 and apex <= 3 * n:
        if abs(a) <= flat and b > flat:
            name, bias = "Ascending Triangle", 1
        elif abs(b) <= flat and a < -flat:
            name, bias = "Descending Triangle", -1
        elif a < -flat and b > flat:
            name = (
                ("Bullish Pennant" if s > 0 else "Bearish Pennant")
                if pole
                else "Symmetrical Triangle"
            )
            bias = s if pole else 0
        elif a * b > 0 and s * a > 0 and abs(impulse) >= 1:
            family = "Reversal"
            name, bias = ("Rising Wedge", -1) if a > 0 else ("Falling Wedge", 1)
    if not name:
        return []
    # Reject closes materially outside the fitted channel before detection.
    overshoot = (
        max(
            max(row["close"] - top - u * (k - i), base + l * (k - i) - row["close"])
            for k, row in enumerate(bars[j:], j)
        )
        / atr
    )
    record(overshoot=overshoot)
    if overshoot > tol:
        return []
    return [
        shape(
            name,
            family,
            bias,
            j,
            top,
            base,
            dict(
                residual=max(e, f),
                trend_atr=impulse,
                slope_high=a,
                slope_low=b,
                parallel=parallel,
                compression=1 - ratio,
                apex_bars=apex,
                maturity=n / (n + apex) if apex else None,
                relative_width=width,
                depth=depth,
                tolerance=tol * atr,
                contacts=6,
                impulse_start=j - 8 if "Flag" in name or "Pennant" in name else None,
            ),
            p,
            (u, l),
        )
    ]
