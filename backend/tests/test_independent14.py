"""Synthetic scalar oracles independent of pandas and detector scoring."""

from statistics import mean, stdev, pstdev
from math import sin, log, isfinite
import pytest
from backend.app.analysis.indicators import calculate
from backend.app.backtesting.execution import hit, grid
from backend.app.zones.detection import swings, DEFAULT
from backend.app.zones.evidence import proximity
from backend.app.structure.core import classify
from backend.app.ml.splits import walk
from backend.app.ml.eligibility import RIGHT_TS
from scripts.evaluate14 import cases
from scripts.reconcile14 import classify as attribution


def reference(rows, signal):
    values = {}

    def put(k, x):
        values.setdefault(k, []).append(x)
        return x

    def rolling(k, n, fn=mean):
        w = values[k][-n:]
        return fn(w) if len(w) == n and all(map(isfinite, w)) else float("nan")

    def avg(k, n, name, wilder=False):
        prev = values.get(name, [float("nan")])[-1]
        x = values[k][-1]
        return put(
            name,
            (
                prev + (x - prev) * (1 / n if wilder else 2 / (n + 1))
                if isfinite(prev)
                else rolling(k, n)
            ),
        )

    direction = -1
    for i, b in enumerate(rows):
        p = rows[i - 1]
        c, h, l, v = [
            put("_" + k, b[k]) for k in ("close", "high", "low", "tick_volume")
        ]
        for n in (9, 20, 50, 100, 200):
            key = f"ema{n}"
            a = avg("_close", n, key)
            put(f"slope{n}", a - values[key][-2] if i else float("nan"))
            if n in (20, 50, 200):
                put(f"sma{n}", rolling("_close", n))
        put("macd", avg("_close", 12, "_fast") - avg("_close", 26, "_slow"))
        if signal == "ema":
            avg("macd", 9, "signal")
        else:
            put("signal", rolling("macd", 9))
        put("histogram", values["macd"][-1] - values["signal"][-1])
        tr = put("_tr", max(h, p["close"]) - min(l, p["close"]) if i else h - l)
        put("natr", 100 * avg("_tr", 14, "atr", True) / c)
        width = 3 * avg("_tr", 10, "_range", True)
        mid = (h + l) / 2
        if i >= 9:
            top = mid + width if i == 9 or p["close"] > top else min(top, mid + width)
            bottom = (
                mid - width
                if i == 9 or p["close"] < bottom
                else max(bottom, mid - width)
            )
            if i > 9 and (direction < 0 and c > top or direction > 0 and c < bottom):
                direction *= -1
        put("supertrend", float("nan") if i < 9 else bottom if direction > 0 else top)
        delta = c - p["close"] if i else float("nan")
        put("_up", max(delta, 0))
        put("_down", max(-delta, 0))
        u = avg("_up", 14, "_gain", True)
        d = avg("_down", 14, "_loss", True)
        r = put("rsi", 100 - 100 / (1 + u / d) if d else 100)
        low = rolling("rsi", 14, min)
        high = rolling("rsi", 14, max)
        put("_raw", 100 * (r - low) / (high - low) if high != low else float("nan"))
        put("stoch_k", rolling("_raw", 3))
        put("stoch_d", rolling("stoch_k", 3))
        put("roc", 100 * (c / rows[i - 12]["close"] - 1) if i >= 12 else float("nan"))
        put("_true", tr if i else float("nan"))
        den = avg("_true", 14, "_den", True)
        for k, x, y in [
            ("plus", h - p["high"], p["low"] - l),
            ("minus", p["low"] - l, h - p["high"]),
        ]:
            put("_" + k, (x if x > max(0, y) else 0) if i else float("nan"))
            put(k + "_di", 100 * avg("_" + k, 14, "_dm" + k, True) / den)
        a, b = values["plus_di"][-1], values["minus_di"][-1]
        put("_dx", 100 * abs(a - b) / (a + b))
        avg("_dx", 14, "adx", True)
        center = rolling("_close", 20)
        dev = rolling("_close", 20, pstdev)
        put("upper", center + 2 * dev)
        put("lower", center - 2 * dev)
        put("percent_b", 0.5 + (c - center) / (4 * dev))
        put("bandwidth", 400 * dev / center)
        put("_returns", log(c / p["close"]) if i else float("nan"))
        put("realized", 100 * rolling("_returns", 20, stdev))
        for k in ("realized", "atr", "bandwidth"):
            put(
                k + "_pct",
                rolling(
                    k,
                    50,
                    lambda w: 100
                    * (sum(x < w[-1] for x in w) + (w.count(w[-1]) - 1) / 2)
                    / 49,
                ),
            )
        for n in (20, 50):
            put(f"volume_ma{n}", rolling("_tick_volume", n))
        rel = put(
            "relative_volume", v / values["volume_ma20"][-2] if i else float("nan")
        )
        put("volume_spike", float(rel >= 2) if isfinite(rel) else rel)
    return {k: v for k, v in values.items() if not k.startswith("_")}


@pytest.mark.parametrize("signal", ["ema", "sma"])
def test_scalar(signal):
    rows = []
    for i in range(275):
        c = 200 + 5 * sin(i * 0.53) + sin(i * 0.09) + (70 if i == 151 else 0)
        rows.append(
            dict(
                close=c,
                high=c + 1 + 0.1 * sin(i),
                low=c - 0.75,
                tick_volume=10 + i % 24,
            )
        )
    actual = calculate(rows, signal=signal)
    expected = reference(rows, signal)
    assert set(actual) - set(rows[0]) == set(expected) | {"vwap"}
    for k, x in expected.items():
        assert actual[k].to_numpy(
            dtype=float, na_value=float("nan")
        ).tolist() == pytest.approx(x, nan_ok=True, abs=1e-7, rel=0), k
    for n in (14, 33, 150, 199, 201):
        assert actual.head(n).equals(calculate(rows[:n], signal=signal))


def test_causality():
    rows = [
        dict(high=h, low=0, atr=1, relative_volume=1, time=i, end=i + 1)
        for i, h in enumerate([1, 2, 7, 7, 2, 3, 9])
    ]
    assert swings(rows[:4], "M1") == []
    assert [(x["time"], x["confirmed"]) for x in swings(rows, "M1")] == [(2, 5)]
    assert proximity(dict(lower=10, upper=11), 14, 2, DEFAULT)["atr_distance"] == 1.5
    for high, names in [(True, ["LH", "EQH", "HH"]), (False, ["LL", "EQL", "HL"])]:
        assert [classify(high, x, 0.25) for x in [-0.5, 0, 0.5]] == names
    rows = [
        dict(prediction=RIGHT_TS + i, outcome=RIGHT_TS + i + 3, quality="observed")
        for i in range(30)
    ]
    for train, test, _ in walk(rows, 10, 5, 2):
        assert train[-1]["prediction"] == test[0]["prediction"] - 6


@pytest.mark.parametrize("s", [1, -1])
def test_fills(s):
    for o in range(95, 106):
        for span in range(6):
            price = o + (0 if s == 1 else 0.5)
            v = s * (price - 100)
            loss = v - span <= -2
            win = v + span >= 3
            expected = (
                ("gap stop", price)
                if v <= -2
                else (
                    ("gap target", price)
                    if v >= 3
                    else (
                        ("ambiguous" if win else "stop", 100 - s * 2)
                        if loss
                        else ("target", 100 + s * 3) if win else (None, None)
                    )
                )
            )
            assert (
                hit(
                    dict(open=o, low=o - span, high=o + span),
                    s,
                    price - o,
                    100 - s * 2,
                    100 + s * 3,
                )
                == expected
            )
    assert grid(22.235, s, 0.01) == (22.24 if s > 0 else 22.23)


def test_bank():
    assert len({q for _, _, q in cases()}) == 205
    assert attribution("LATE", 100, dict(ingested=120), None, None) == "Unknown"


def test_monitor():
    from scripts.soak12 import issues

    changes = issues(
        dict(
            state="UNKNOWN",
            postgres="OFFLINE",
            processes=[dict(component="backend.app.worker", pid=2)],
        ),
        {"backend.app.worker": 1},
        0,
        12,
    )
    assert {
        "restart backend.app.worker",
        "database",
        "stream",
        "feed",
        "UNKNOWN",
    } <= set(changes)


def test_structure_prefix():
    from backend.app.structure.engine import process, Rules

    rows = []
    for i in range(110):
        p = 300 + sin(i * 0.48) * 5 + 0.03 * i
        rows.append(
            dict(
                time=i * 60,
                end=i * 60 + 60,
                open=p,
                close=p + 0.15,
                high=p + 0.3,
                low=p - 0.4,
                tick_volume=30,
            )
        )

    def calc(n):
        return process(rows[:n], "M1", "strict", "synthetic14", Rules()).events

    early = list(calc(65))
    incremental = calc(110)
    assert early and early == [x for x in incremental if x["at"] <= 3900]
    calc(40)
    from backend.app.structure import engine

    with engine._lock:
        engine._cache.pop(
            (engine.VERSION, "M1", "strict", "synthetic14", Rules()), None
        )
    assert incremental == calc(110)


def test_pattern_near_miss():
    from backend.app.patterns.candlesticks import detect
    from backend.app.patterns.base import Settings

    def names(delta):
        rows = [dict(open=35, close=35, high=36, low=34, atr=1)] * 10
        rows[-1] = dict(rows[-1], close=35 + delta)
        return {r["name"] for r in detect(rows, [], Settings())}

    assert "Doji" in names(0.01) and "Doji" not in names(0.65)


@pytest.mark.parametrize(
    "boundary",
    [
        False,
        pytest.param(
            True,
            marks=pytest.mark.xfail(
                strict=True,
                reason="Frozen P5.1 body/range equality is origin dependent",
            ),
        ),
    ],
)
def test_translation(boundary):
    from backend.tests.test_patterns import CASES, C

    assert len(CASES) == 43
    for name, fn, rows, p in CASES:
        if (name == "Spinning top") != boundary:
            continue
        shifted = [
            {
                k: v + 256 if k in ("open", "high", "low", "close") else v
                for k, v in x.items()
            }
            for x in rows
        ]
        args = [dict(x, price=x["price"] + 256) for x in p]
        assert name in {x["name"] for x in fn(shifted, args, C)}, name


def test_transition_log(monkeypatch):
    from scripts.reconcile14 import sleep_windows

    monkeypatch.setattr(
        "subprocess.check_output",
        lambda *a, **k: "2026-12-22 00:00:00 +0000 Sleep Entering Sleep\n2026-12-22 00:00:01 +0000 Wake Requests\n2026-12-22 00:04:00 +0000 DarkWake DarkWake from Deep Idle",
    )
    assert [b - a for a, b in sleep_windows()] == [240]


@pytest.mark.parametrize("side", [1, -1])
def test_timeout_cashflow(side):
    """One unit, 1.00 favorable bid move, 0.15 spread, two 0.02 slips and 0.08 fee."""
    from backend.app.backtesting.execution import simulate, Config
    from backend.app.backtesting.statistics import path

    t = 1798041600
    bars = [
        dict(
            seq=1,
            time=t + i * 60,
            end=t + i * 60 + 60,
            open=100,
            high=101,
            low=99,
            close=100 + side,
            atr=2,
            atr_pct=53,
        )
        for i in range(2)
    ]
    signal = dict(
        row=dict(
            id="fiction",
            score=0,
            side=side,
            reference="fixture",
            invalidation=100 - side * 2,
            scenario=dict(structuralTarget=None),
        ),
        i=0,
        regime="synthetic",
        at=t + 60,
        available=t + 60,
        values=dict(median=0.1),
    )
    result = simulate(signal, bars, {}, "B", "reference", Config(hold=1))
    assert result["reason"] == "timeout"
    assert result["net"] == pytest.approx(0.73)
    assert result["R"] == pytest.approx(0.365)
    assert (
        simulate(
            dict(signal, available=t + 61), bars, {}, "B", "reference", Config(hold=1)
        )["state"]
        == "excluded"
    )
    assert path([2, -1, -3, 2, -1, 4])["drawdown"] == 4


def test_new_prompts():
    from scripts.evaluate14 import conversations
    from backend.tests.test_assistant11 import CASES

    prior = {q.casefold() for line in CASES.values() for q in line.split("|")}
    current = {q.casefold() for _, _, q in conversations()}
    assert len(current) == 200 and current.isdisjoint(prior)
