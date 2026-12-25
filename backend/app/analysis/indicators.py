"""Causal studies over a single uninterrupted run of completed bars."""

import numpy as np
import pandas as pd


def smooth(x: pd.Series, n: int, wilder: bool = False) -> pd.Series:
    """Seed with the first full arithmetic mean and never backfill."""
    values = x.astype(float).copy()
    start = values.first_valid_index()
    if start is None or len(x) - start < n:
        return pd.Series(np.nan, index=x.index)
    values.iloc[start + n - 1] = values.iloc[start : start + n].mean()
    values.iloc[: start + n - 1] = np.nan
    return values.ewm(alpha=1 / n if wilder else 2 / (n + 1), adjust=False).mean()


def ratio(a: pd.Series, b: pd.Series) -> pd.Series:
    return a / b.where(b != 0)


def supertrend(mid: pd.Series, c: pd.Series, atr: pd.Series) -> list[float]:
    result = [np.nan] * len(c)
    up = False
    for i in range(9, len(c)):
        hi, lo = mid[i] + 3 * atr[i], mid[i] - 3 * atr[i]
        if i == 9:
            upper, lower = hi, lo
        else:
            upper = hi if c[i - 1] > upper else min(hi, upper)
            lower = lo if c[i - 1] < lower else max(lo, lower)
            up = c[i] >= lower if up else c[i] > upper
        result[i] = lower if up else upper
    return result


def calculate(
    rows: list[dict], window: int = 50, volume_spike: float = 2, signal: str = "ema"
) -> pd.DataFrame:
    d = pd.DataFrame(rows)
    c, h, l, v = [d[k].astype(float) for k in ("close", "high", "low", "tick_volume")]
    for n in (9, 20, 50, 100, 200):
        ema = smooth(c, n)
        d[f"ema{n}"] = ema
        d[f"slope{n}"] = ema.diff()
        if n in (20, 50, 200):
            d[f"sma{n}"] = c.rolling(n).mean()
    delta = c.diff()
    gain = smooth(delta.clip(lower=0), 14, True)
    loss = smooth(-delta.clip(upper=0), 14, True)
    d["rsi"] = 100 * ratio(gain, gain + loss)
    r = d.rsi.rolling(14)
    d["stoch_k"] = (100 * ratio(d.rsi - r.min(), r.max() - r.min())).rolling(3).mean()
    d["stoch_d"] = d.stoch_k.rolling(3).mean()
    d["roc"] = 100 * (ratio(c, c.shift(12)) - 1)
    d["macd"] = smooth(c, 12) - smooth(c, 26)
    if signal not in ("sma", "ema"):
        raise ValueError("Bad MACD smoothing")
    d["signal"] = smooth(d.macd, 9) if signal == "ema" else d.macd.rolling(9).mean()
    d["histogram"] = d.macd - d.signal
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(
        axis=1
    )
    d["atr"] = smooth(tr, 14, True)
    d["natr"] = 100 * ratio(d.atr, c)
    d["supertrend"] = supertrend((h + l) / 2, c, smooth(tr, 10, True))
    pos, neg = h.diff(), -l.diff()
    denom = smooth(tr.where(pos.notna()), 14, True)
    for name, x, y in (("plus_di", pos, neg), ("minus_di", neg, pos)):
        dm = x.where((x > y) & (x > 0), 0).where(x.notna())
        d[name] = 100 * ratio(smooth(dm, 14, True), denom)
    dx = 100 * ratio((d.plus_di - d.minus_di).abs(), d.plus_di + d.minus_di)
    # A missing DX invalidates the recursive seed. Resume after a fresh run.
    d["adx"] = (
        dx.groupby(dx.isna().cumsum()).transform(
            lambda z: smooth(z.reset_index(drop=True), 14, True).to_numpy()
        )
        if dx.notna().any()
        else np.nan
    )
    dev = c.rolling(20).std(ddof=0)
    d["upper"] = d.sma20 + 2 * dev
    d["lower"] = d.sma20 - 2 * dev
    d["bandwidth"] = 100 * ratio(4 * dev, d.sma20)
    d["percent_b"] = ratio(c - d.lower, 4 * dev)
    d["realized"] = 100 * np.log(c).diff().rolling(20).std(ddof=1)
    for key in ("atr", "realized", "bandwidth"):
        d[key + "_pct"] = 100 * (d[key].rolling(window).rank() - 1) / (window - 1)
    for n in (20, 50):
        d[f"volume_ma{n}"] = v.rolling(n).mean()
    d["relative_volume"] = ratio(v, d.volume_ma20.shift())
    d["volume_spike"] = (
        (d.relative_volume >= volume_spike)
        .astype("boolean")
        .where(d.relative_volume.notna())
    )
    d["vwap"] = np.nan
    return d.replace([np.inf, -np.inf], np.nan)
