"""Vectorized trailing transforms using Phase 3 outputs, without backfill."""

import numpy as np
import pandas as pd
from ..analysis.indicators import ratio
from .schema import WINDOWS


def numeric(
    rows: list, frame: str, windows=WINDOWS, point: float | None = None
) -> list:
    d = pd.DataFrame(rows).astype(float)
    o, h, l, c = d.open, d.high, d.low, d.close
    r = h - l
    a = d.atr

    def binary(x, ok):
        return x.astype(float).where(ok)

    def rank(x):
        return (x.rolling(50).rank() - 1) * 100 / 49

    def streak(x):
        return x.groupby((~x).cumsum()).cumsum()

    out = dict(
        span=r,
        body=(c - o).abs(),
        signed_body=c - o,
        upper_wick=ratio(h - np.maximum(o, c), r),
        lower_wick=ratio(np.minimum(o, c) - l, r),
        body_ratio=ratio((c - o).abs(), r),
        close_location=ratio(c - l, r),
        gap=o - c.shift(),
        range_atr=ratio(r, a),
        body_atr=ratio((c - o).abs(), a),
        bull_run=streak(c > o),
        bear_run=streak(c < o),
        acceleration=c.pct_change().diff(),
    )
    for n in windows:
        hi = h.rolling(n).max()
        lo = l.rolling(n).min()
        out.update(
            {
                f"return_{n}": c.pct_change(n),
                f"log_return_{n}": np.log(c / c.shift(n)),
                f"high_distance_{n}": (hi - c) / c,
                f"low_distance_{n}": (c - lo) / c,
                f"position_{n}": ratio(c - lo, hi - lo),
            }
        )
    for n in (9, 20, 50, 100, 200):
        diff = c - d[f"ema{n}"]
        out[f"ema_distance_{n}"] = diff / d[f"ema{n}"]
        out[f"ema_atr_{n}"] = ratio(diff, a)
        out[f"slope{n}"] = d[f"slope{n}"]
    for (
        k
    ) in "rsi macd signal histogram adx plus_di minus_di roc stoch_k stoch_d percent_b bandwidth atr natr atr_pct realized relative_volume tick_volume".split():
        out[k] = d[k]
    cross = np.sign(d.ema20 - d.ema50)
    i = pd.Series(d.index)
    last = i.where(cross.diff().abs() > 0).ffill()
    out.update(
        ema_spread=d.ema20 - d.ema50,
        cross=cross,
        cross_age=i - last,
        rsi_change=d.rsi.diff(),
        rsi_slope=d.rsi.diff(3) / 3,
        macd_change=d.histogram.diff(),
        di_delta=d.plus_di - d.minus_di,
        super_direction=np.sign(c - d.supertrend),
        squeeze=binary(d.bandwidth_pct <= 10, d.bandwidth_pct.notna()),
        return_sd=c.pct_change().rolling(20).std(),
        expansion=binary(a.diff() > 0, a.diff().notna()),
        compression=binary(a.diff() < 0, a.diff().notna()),
        tick_change=d.tick_volume.diff(),
        tick_pct=rank(d.tick_volume),
    )
    if frame == "M1" and "spread" in d:
        out.update(spread_points=d.spread, spread_pct=rank(d.spread))
        if point:
            out.update(
                spread_usd=d.spread * point, spread_atr=ratio(d.spread * point, a)
            )
    t = pd.to_datetime(d.end, unit="s", utc=True)
    for name, x, period in [("hour", t.dt.hour, 24), ("weekday", t.dt.weekday, 7)]:
        out[name] = x
        for fn in [np.sin, np.cos]:
            out[name + "_" + fn.__name__] = fn(x * (2 * np.pi / period))
    table = pd.DataFrame(out)
    if np.isinf(table.to_numpy(dtype=float)).any():
        raise ValueError("Nonfinite price transformation")
    return table.astype(object).where(table.notna(), None).to_dict("records")
