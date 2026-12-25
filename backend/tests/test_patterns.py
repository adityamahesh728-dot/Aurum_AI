"""Synthetic geometry, never market examples."""

import pytest
from backend.app.patterns import geometry as g, candlesticks as cs
from backend.app.patterns.base import Settings
from backend.app.zones.detection import swings

C = Settings()


def bar(o=100, c=100, h=None, l=None):
    return dict(
        open=o,
        close=c,
        high=h if h is not None else max(o, c) + 0.2,
        low=l if l is not None else min(o, c) - 0.2,
        atr=1.0,
        relative_volume=1.0,
    )


def timeline(rows):
    return [dict(b, time=i * 60, end=i * 60 + 60) for i, b in enumerate(rows)]


def mirror(b):
    return bar(200 - b["open"], 200 - b["close"], 200 - b["low"], 200 - b["high"])


CANDLES = [
    ("Hammer", "Hanging man", [bar(100, 100.25, 100.3, 99)], False),
    ("Inverted hammer", "Shooting star", [bar(100, 100.25, 101.2, 99.96)], False),
    ("Bullish pin bar", "Bearish pin bar", [bar(100, 100.25, 100.3, 99)], True),
    ("Dragonfly doji", "Gravestone doji", [bar(100, 100, 100, 99)], True),
    ("Bullish engulfing", "Bearish engulfing", [bar(101, 100), bar(99, 102)], True),
    (
        "Morning star",
        "Evening star",
        [bar(101, 100), bar(100, 99.9), bar(100, 101)],
        True,
    ),
    (
        "Three white soldiers",
        "Three black crows",
        [bar(99, 100), bar(100, 101), bar(101, 102)],
        True,
    ),
    ("Bullish harami", "Bearish harami", [bar(101, 99), bar(99.5, 100.5)], True),
    ("Tweezer bottom", "Tweezer top", [bar(101, 99), bar(99, 100)], True),
    ("Marubozu", None, [bar(99, 100, 100, 99)], False),
    ("Inside bar", None, [bar(99, 101), bar()], False),
    ("Outside bar", None, [bar(), bar(99, 101)], False),
    ("Doji", None, [bar()], False),
    ("Spinning top", None, [bar(100, 100.2, 101, 99)], False),
]


def examples():
    for name, other, tail, flip in CANDLES:
        for k, label in enumerate((name, other)):
            if label:
                rows = [bar(100, 103 if not k else 97)] * 5 + [bar()] * 5
                yield label, cs.detect, rows + (
                    [mirror(b) for b in tail] if k and flip else tail
                ), []
    for k in (1, -1):
        for shape in ("Double", "Triple", "Head"):
            values = (
                [102, 99, 102]
                if shape == "Double"
                else [102, 99, 103 if shape == "Head" else 102, 99, 102]
            )
            p = [
                dict(
                    index=10 + i * 3,
                    price=100 + k * (x - 100),
                    kind="high" if k * (-1) ** i > 0 else "low",
                )
                for i, x in enumerate(values)
            ]
            name = (
                shape + (" Top" if k == 1 else " Bottom")
                if shape != "Head"
                else ("Inverse " if k < 0 else "") + "Head and Shoulders"
            )
            yield name, g.reversals, [bar(100, 100 - 2 * k)] * 5 + [bar()] * (
                p[-1]["index"] - 2
            ), p
        y = [100 + k * 3 * float(x) ** 2 for x in g.np.linspace(-1, 1, 24)]
        yield "Rounding " + ("Bottom" if k == 1 else "Top"), g.rounding, [
            bar(100, 100 + 5 * k)
        ] * 6 + [bar(x, x) for x in y], []
    for name, a, b, imp in [
        ("Ascending Channel", 0.1, 0.1, 0),
        ("Descending Channel", -0.1, -0.1, 0),
        ("Bull Flag", -0.08, -0.08, 6),
        ("Bear Flag", 0.08, 0.08, -6),
        ("Rectangle Consolidation", 0, 0, 0),
        ("Ascending Triangle", 0, 0.1, 0),
        ("Descending Triangle", -0.1, 0, 0),
        ("Symmetrical Triangle", -0.08, 0.08, 0),
        ("Bullish Pennant", -0.08, 0.08, 6),
        ("Bearish Pennant", -0.08, 0.08, -6),
        ("Rising Wedge", 0.06, 0.16, 2),
        ("Falling Wedge", -0.16, -0.06, -2),
    ]:
        rows = [bar() for _ in range(23)]
        rows[2] = bar(100, 100 - imp)
        p = [
            dict(
                index=j,
                kind="high" if i % 2 == 0 else "low",
                price=101 + a * (j - 22) if i % 2 == 0 else 99 + b * (j - 22),
            )
            for i, j in enumerate(range(10, 21, 2))
        ]
        yield name, g.formations, rows, p


CASES = list(examples())


@pytest.mark.parametrize("name,fn,rows,p", CASES, ids=[v[0] for v in CASES])
def test_family(name, fn, rows, p):
    for scale in (1, 4):
        scaled = [{k: v * scale for k, v in r.items()} for r in rows]
        assert name in [
            x["name"]
            for x in fn(scaled, [dict(x, price=x["price"] * scale) for x in p], C)
        ]
    assert not fn([], [], C)
    assert not fn(rows[:-1] + [dict(rows[-1], atr=None)], p, C)
    assert name not in [
        x["name"] for x in fn([bar(100, 100, 100, 100)] * len(rows), [], C)
    ]


def test_geometry():
    assert len({x[0] for x in CASES}) == 43
    assert g.fit([dict(index=i, price=i * 2) for i in range(3)], 2, 2)[
        0
    ] == pytest.approx(2)
    assert g.sequence([dict(index=1, kind=k) for k in ("high", "low")]) == []
    r = timeline([bar()] * 12 + [bar(h=104)] + [bar()] * 2)
    assert not swings(r[:-1], "M1")
    assert swings(r, "M1")[0]["confirmed"] == r[-1]["end"]


from backend.app.patterns.lifecycle import track
from backend.app.patterns.evaluation import evaluate


@pytest.mark.parametrize("name,fn,rows,p", CASES, ids=[v[0] for v in CASES])
def test_confirmation_and_failure(name, fn, rows, p):
    bars = timeline(rows)
    piv = [dict(v, time=v["index"] * 60, confirmed=bars[-1]["end"]) for v in p]
    raw = next(x for x in fn(bars, piv, C) if x["name"] == name)
    i = len(bars) - 1

    def replay(extra):
        return track(raw, timeline(rows + extra), i, C, "M1", "strict", [])

    s = raw["bias"] or 1
    price = raw["upper"] + 4 if s > 0 else raw["lower"] - 4
    opposite = raw["lower"] - 4 if s > 0 else raw["upper"] + 4
    first = replay([])
    assert first["confirmation"] is None
    assert first["drawing"]["last"] == bars[-1]["time"]
    confirmed = replay([bar(price, price)])
    assert confirmed["confirmation"] == bars[-1]["end"] + 60
    later = replay([bar(price, price), bar(opposite, opposite)])
    assert later["events"][:4] == confirmed["events"]
    assert later["state"] == "Failed breakout"
    assert 0 <= later["score"]["value"] <= 100
    if raw["one_way"]:
        assert replay([bar(opposite, opposite)])["state"] == "Invalidated"
    assert later["features"]["available"] == first["detected"]
    assert not later["features"]["confirmed"]
    edge = raw["upper"] + raw["slopes"][0]
    assert replay([bar(edge, edge)])["confirmation"] is None


def test_censor_and_overlap():
    rows = timeline([bar()] * 20)
    raw = cs.detect(rows, [], C)[0]
    waiting = track(
        raw,
        rows + [dict(x, time=x["time"] + 1200, end=x["end"] + 1200) for x in rows],
        19,
        C,
        "M1",
        "strict",
        [],
    )
    assert waiting["state"] == "Expired"
    bars = timeline(rows + [bar(102, 102)] * 6)
    p = track(raw, bars, 19, C, "M1", "strict", [])
    assert evaluate([p, p], bars, 5)["types"]["Doji"]["skipped"] == 1
    assert evaluate([p], bars, 10)["types"]["Doji"]["resolved"] == 0


@pytest.mark.parametrize("name,fn,rows,p", CASES, ids=[v[0] for v in CASES])
def test_near_misses_and_gap_reset(name, fn, rows, p):
    # Session policy passes only the unbroken suffix after a missing minute.
    assert fn(rows[-2:], [], C) == []
    if fn == g.reversals:
        p = [*p[:-1], dict(p[-1], price=p[-1]["price"] + 0.46)]
    elif fn == g.formations:
        p = [*p[:-1], dict(p[-1], price=p[-1]["price"] + 3)]
    elif fn == g.rounding:
        rows = rows[:-1] + [bar(100, rows[-1]["close"] + 1)]
    else:
        # One tick below the ATR range floor keeps the candle's shape.
        c = rows[-1]
        rows = rows[:-1] + [dict(c, atr=(c["high"] - c["low"]) / 0.149)]
    assert name not in [r["name"] for r in fn(rows, p, C)]


def test_overlap_context_and_cache():
    import json
    from backend.app.patterns.api import compute, relation
    from backend.app.patterns.scoring import context

    e = dict(
        zone="z",
        role="support",
        lower=99,
        upper=100,
        touches=2,
        state="Confirmed",
        time=100,
    )
    assert not context([e], 99, 100, 1, (101, 99))["support"]
    assert context([e], 100, 100, 1, (101, 99))["support"]["lower_overlap"]
    outer = dict(id=1, formation=1, detected=10, lower=90, upper=110)
    assert relation(outer, outer) is None
    assert relation(dict(outer, id=2, formation=3), outer) == "inside"
    raw = timeline(
        [dict(bar(100, 100 if i % 2 else 102), tick_volume=1) for i in range(310)]
    )

    def project(n, mode="strict", cfg=C):
        return compute("TEST", mode, "M1", cfg, json.dumps(raw[:n]))[0]

    original = project(250)
    more = project(310)
    assert len(more) == len({p["id"] for p in more})
    before = {p["id"]: p["events"] for p in original if p["confirmation"]}
    assert before
    for p in more:
        if p["id"] in before:
            assert before[p["id"]] == [e for e in p["events"] if e["at"] <= 15000]
    assert before.keys() <= {p["id"] for p in more}
    assert not before.keys() & {p["id"] for p in project(250, "research")}
    assert not before.keys() & {p["id"] for p in project(250, cfg=Settings(buffer=0.4))}
    raw[-1]["close"] = 99
    compute.cache_clear()
    assert project(250) == original


SWING_CASES = [x for x in CASES if x[-1]]


@pytest.mark.parametrize("name,fn,rows,p", SWING_CASES, ids=[x[0] for x in SWING_CASES])
def test_ohlc_to_delayed_contacts(name, fn, rows, p):
    # Embed each synthetic target in extrema surrounded by interpolated midpoints.
    bars = list(rows)
    steps = [
        (
            8,
            (
                100
                if fn == g.reversals
                else p[0]["price"] + (-1 if p[0]["kind"] == "high" else 1)
            ),
        ),
        *[(v["index"], v["price"]) for v in p],
        (len(rows) - 1, 100),
    ]
    for j in range(8, len(rows)):
        center = float(g.np.interp(j, *zip(*steps)))
        bars[j] = bar(center, center, center, center)
    # Preserve the trend reference at the first contact and create a realistic wick.
    first = p[0]
    level = first["price"]
    if fn == g.formations:
        move = rows[10]["close"] - rows[2]["close"]
        bars[2] = bar(level - move, level - move)
    elif first["kind"] == "high":
        bars[10] = bar(min(level, 100), min(level, 100), level, min(100, level))
    else:
        bars[10] = bar(max(level, 100), max(level, 100), max(level, 100), level)
    bars = timeline(bars)
    contacts = g.sequence([x for x in swings(bars, "M1") if x["index"] >= 10])
    assert [v["index"] for v in contacts] == [v["index"] for v in p]
    assert name in [x["name"] for x in fn(bars, contacts, C)]
