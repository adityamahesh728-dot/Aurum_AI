"""Deterministic artificial bars and independent closed-form or scalar oracles."""

import math, json, statistics as stats
import pandas as pd
import pytest
from backend.app.analysis.indicators import calculate
from backend.app.analysis.rules import detect, classify, Settings


def bars(prices: list[float]) -> list[dict]:
    return [
        dict(
            time=60 * i,
            end=60 * (i + 1),
            open=p,
            high=p + 1,
            low=p - 1,
            close=p,
            tick_volume=10,
        )
        for i, p in enumerate(prices)
    ]


def points(rows: list[dict]) -> list[dict]:
    return json.loads(calculate(rows).to_json(orient="records", double_precision=15))


@pytest.mark.parametrize("n", [9, 20, 50, 100, 200])
def test_linear_ma(n):
    d = calculate(bars(list(range(100, 330))))
    for k in [f"ema{n}"] + ([f"sma{n}"] if n in (20, 50, 200) else []):
        assert d[k].first_valid_index() == n - 1
        assert d[k].iat[-1] == pytest.approx(329 - (n - 1) / 2)
    assert d[f"slope{n}"].iat[-1] == pytest.approx(1)
    assert d[f"slope{n}"].first_valid_index() == n


@pytest.mark.parametrize("sign", [1, -1])
def test_trend_and_momentum(sign):
    p = [300 + sign * i for i in range(120)]
    d = calculate(bars(p))
    assert [
        d[k].first_valid_index()
        for k in ("supertrend", "atr", "rsi", "plus_di", "adx", "macd", "signal")
    ] == [9, 13, 14, 14, 27, 25, 33]
    b = d.iloc[-1]
    assert b.rsi == 100 * (sign > 0)
    assert b.atr == 2 and b.adx == 100
    assert b.plus_di == 50 * (sign > 0) and b.minus_di == 50 * (sign < 0)
    assert b.natr == pytest.approx(200 / p[-1])
    assert b.supertrend == p[-1] - sign * 6
    assert b.macd == pytest.approx(7 * sign)
    assert b.signal == pytest.approx(b.macd)
    assert abs(b.histogram) < 1e-10
    assert b.roc == pytest.approx(100 * (p[-1] / p[-13] - 1))
    assert b.atr_pct == 50


def test_volatility_activity():
    prices = [200 + i % 13 for i in range(100)] + [900]
    rows = bars(prices)
    rows[-1]["tick_volume"] = 40
    d = calculate(rows)
    b = d.iloc[-1]
    mean = stats.mean(prices[-20:])
    std = stats.pstdev(prices[-20:])
    assert b.upper == pytest.approx(mean + 2 * std)
    assert b.lower == pytest.approx(mean - 2 * std)
    assert b.bandwidth == pytest.approx(400 * std / mean)
    assert b.percent_b == pytest.approx((900 - mean + 2 * std) / (4 * std))
    assert b.realized == pytest.approx(
        100 * stats.stdev([math.log(y / x) for x, y in zip(prices[-21:], prices[-20:])])
    )
    assert b.realized_pct == b.atr_pct == b.bandwidth_pct == 100
    assert (
        b.volume_ma20 == 11.5
        and b.volume_ma50 == 10.6
        and b.relative_volume == 4
        and b.volume_spike
    )
    assert b.atr == pytest.approx((13 * d.atr.iat[-2] + 901 - prices[-2]) / 14)


def test_stoch_rsi_scalar():
    prices = [200 + math.sin(i / 4) * 7 for i in range(100)]
    changes = [b - a for a, b in zip(prices, prices[1:])]
    gains = [max(x, 0) for x in changes]
    losses = [max(-x, 0) for x in changes]
    g, l = stats.mean(gains[:14]), stats.mean(losses[:14])
    rs = [100 * g / (g + l)]
    for x, y in zip(gains[14:], losses[14:]):
        g, l = (13 * g + x) / 14, (13 * l + y) / 14
        rs.append(100 * g / (g + l))
    raw = []
    for i in range(14, len(rs) + 1):
        w = rs[i - 14 : i]
        raw.append(100 * (w[-1] - min(w)) / (max(w) - min(w)))
    k = [stats.mean(raw[i - 3 : i]) for i in range(3, len(raw) + 1)]
    d = calculate(bars(prices))
    assert d.stoch_k.first_valid_index() == 29 and d.stoch_d.first_valid_index() == 31
    assert d.stoch_k.iat[-1] == pytest.approx(k[-1])
    assert d.stoch_d.iat[-1] == pytest.approx(stats.mean(k[-3:]))


def test_zero_safe():
    rows = bars([20] * 101)
    for r in rows:
        r.update(low=20, high=20, tick_volume=0)
    b = points(rows)[-1]
    for k in (
        "rsi",
        "stoch_k",
        "stoch_d",
        "plus_di",
        "minus_di",
        "adx",
        "relative_volume",
        "volume_spike",
        "percent_b",
        "vwap",
        "ema200",
        "sma200",
    ):
        assert b[k] is None
    assert b["realized"] == b["atr"] == b["macd"] == 0


def test_prefix_invariance():
    rows = bars([200 + math.sin(i / 4) * 8 + i % 6 for i in range(320)])
    before = points(rows[:241])
    after = points(rows)
    assert after[:241] == before
    early = detect(before, "M1")[0]
    events = detect(after, "M1")[0]
    assert early and early == [e for e in events if e["time"] <= 241 * 60]
    assert len(set(e["id"] for e in events)) == len(events)


def test_divergence_confirmation_and_fib():
    rows = points(bars([30, 32, 35, 32, 29, 28, 29, 32, 37, 33, 32, 27, 29, 30]))
    for i, x in [(2, 80), (5, 20), (8, 70), (11, 30)]:
        rows[i]["rsi"] = x
    assert detect(rows[:7], "M1")[1] is None
    events, fib, _ = detect(rows, "M1")
    assert [(e["name"], e["time"]) for e in events] == [
        ("Bearish RSI divergence", 660),
        ("Bullish RSI divergence", 840),
    ]
    assert fib["levels"]["0"] == 26 and fib["levels"]["1"] == 38
    assert fib["levels"]["0.5"] == 32


@pytest.mark.parametrize(
    "atr,width,adx,structure,expected",
    [
        (90, 90, 25, 1, "High-volatility expansion"),
        (10, 10, 20, 0, "Low-volatility consolidation"),
        (50, 50, 30, 1, "Trending upward"),
        (50, 50, 15, 0, "Range-bound"),
        (50, 50, 21, 0, "Uncertain"),
    ],
)
def test_regimes(atr, width, adx, structure, expected):
    b = points(bars(list(range(100, 220))))[-1]
    b.update(atr_pct=atr, bandwidth_pct=width, adx=adx, histogram=1)
    a = classify(b, structure)
    assert a["regime"] == expected and a["trend"] == "Strong bullish"
    b.update(bandwidth_pct=10, upper=210)
    assert classify(b, structure)["regime"] == "Potential breakout"
    assert classify(b, structure, Settings(quiet=5))["regime"] != "Potential breakout"


def test_crossing_edges_are_not_repeated():
    rows = points(bars([50] * 4))
    for i, row in enumerate(rows):
        val = [-1, 1, 2, -1][i]
        row.update(
            ema9=val,
            ema20=0,
            sma50=val,
            sma200=0,
            macd=val,
            signal=0,
            histogram=val,
            rsi=50 + 25 * val,
            bandwidth_pct=50 + 35 * val,
            atr_pct=50 + 35 * val,
        )
    events = detect(rows, "M1")[0]
    assert not any(e["time"] == 180 for e in events)
    assert {e["name"] for e in events} >= {
        "Golden cross",
        "Death cross",
        "EMA bearish crossover",
        "EMA bullish crossover",
        "MACD bullish crossover",
        "MACD bearish crossover",
        "Momentum turned positive",
        "Momentum turned negative",
        "RSI above upper level",
        "RSI below lower level",
        "Bollinger expansion",
        "Bollinger squeeze",
        "Volatility spike",
    }


def test_bearish_regime_and_thresholds():
    b = points(bars(list(range(320, 200, -1))))[-1]
    b.update(atr_pct=50, bandwidth_pct=50, histogram=-1)
    result = classify(b, -1)
    assert result["regime"] == "Trending downward"
    assert result["trend"] == "Strong bearish" and result["strength"] == "Strong"
    with pytest.raises(ValueError):
        Settings(quiet=90, extreme=80)
