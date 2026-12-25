"""Fictional OHLC, never a source of trading observations."""

import pytest
from backend.app.structure.core import Rules, Structure, classify, dealing
from backend.app.structure.areas import (
    fvg,
    displacement,
    area,
    update,
    block,
    sweep,
    pool,
)

C = Rules()


def bar(i=0, o=100, c=100, h=None, l=None):
    return dict(
        time=60 * i,
        end=60 * i + 60,
        open=o,
        close=c,
        high=max(o, c) + 0.5 if h is None else h,
        low=min(o, c) - 0.5 if l is None else l,
        atr=1.0,
        tick_volume=30,
        relative_volume=1.2,
    )


def emit(kind, *args, **kwargs):
    return kind


def point(t, price):
    return dict(time=t, price=price, confirmed=t + 120)


@pytest.mark.parametrize(
    "high,diff,name",
    [
        (1, 0.15, "EQH"),
        (0, -0.15, "EQL"),
        (1, 0.151, "HH"),
        (0, 0.151, "HL"),
        (1, -0.151, "LH"),
        (0, -0.151, "LL"),
    ],
)
def test_swing(high, diff, name):
    assert classify(high, diff, 0.15) == name


def test_range():
    assert dealing(point(1, 100), point(2, 100), 101) is None
    assert dealing(point(1, 110), point(2, 100), 112)["position"] == 1.2


@pytest.mark.parametrize("s", [1, -1])
def test_breaks(s):
    st = Structure(
        "internal",
        trend=s,
        last={s: point(0, 100), -s: point(1, 100 - 5 * s)},
        protected=point(1, 100 - 5 * s),
    )

    def step(i, d, cfg=C):
        return st.advance(i, bar(i, 100 + d * s, 100 + d * s), 1, s, cfg, emit)

    assert not step(1, 0)
    assert not step(2, 0.14)
    assert step(3, 0.16) == ("BOS", s)
    assert not step(4, 1)
    assert not step(5, -5.2, Rules(closes=2))
    assert not step(6, -4.5, Rules(closes=2))
    assert step(7, -5.3) == ("CHoCH", -s)
    assert st.trend == 0
    st.last[-s] = point(500, 100 - 6 * s)
    assert step(9, -7) == ("Trend confirmed", -s)
    assert st.trend == -s


def test_gap_boundaries():
    a, b, c = bar(), bar(1), bar(2, 102, 102)
    assert fvg(a, b, c) == (1, 100.5, 101.5)
    assert fvg(bar(0, 102, 102), b, bar(2)) == (-1, 100.5, 101.5)
    assert fvg(a, b, bar(2, 101, 101)) is None
    assert fvg(a, b, bar(3, 102, 102)) is None


@pytest.mark.parametrize("kind", ["Block", "FVG"])
def test_revisit(kind):
    z = area(kind, 1, 98, 100, 1, 1, emit)
    assert update(z, bar(2, 101, 101, l=99), 2, C, emit)
    assert z["fill"] == 0.5 and z["visits"] == 1
    assert not update(z, bar(3, 101, 97), 3, C, emit)
    assert z["state"] == "Invalidated"
    z = area(kind, -1, 100, 102, 1, 1, emit)
    assert not update(z, bar(4, h=102), 4, C, emit) and z["fill"] == 1


def test_baseline():
    rows = [bar(i) for i in range(20)]
    extreme = bar(20, 100, 105, h=105)
    extreme["atr"] = 100
    assert displacement(rows + [extreme], 20, C)[0] == 1
    assert displacement(rows + [bar(20, 100, 101.09)], 20, C)[0] == 0
    assert displacement(rows, 19, C)[0] == 0
    assert block(rows, 19, 1, "body") is None
    rows[-1] = bar(19, 101, 99)
    assert block(rows + [extreme], 20, 1, "wick") == (1140, 98.5, 101)
    assert block(rows + [bar(22)], 20, 1, "range") is None


@pytest.mark.parametrize("s", [1, -1])
def test_sweep(s):
    z = pool(99, 101, s, 0, "Swing", 1, 1, emit, 0)
    assert sweep(z, bar(1, h=101.09, l=98.91), 1, 1, C, emit) == "active"
    assert "attempt" not in z
    assert sweep(z, bar(2, h=102, l=98), 2, 1, C, emit) == "active"
    assert sweep(z, bar(3), 3, 1, C, emit) == "swept"
    assert sweep(z, bar(4, 100, 100 + 2 * s), 4, 1, C, emit) == "broken"


def test_prefix_future_and_isolation():
    from backend.app.market import synthetic
    from backend.app.structure.engine import process
    from backend.app.structure.evaluation import evaluate

    rows = [dict(b, end=b["time"] + 60, tick_volume=10) for b in synthetic()]

    def run(part, mode="strict"):
        return process(part, "M1", mode, "TEST", C)

    before = run(rows[:130])
    assert before.events
    more = run(rows)
    assert more.events[: len(before.events)] == before.events
    rows[200] = dict(rows[200], high=rows[200]["high"] + 30)
    after = run(rows)
    assert after.events[: len(before.events)] == before.events
    assert not {x["id"] for x in before.events} & {
        x["id"] for x in run(rows[:130], "research").events
    }
    assert len(more.events) == len({x["id"] for x in more.events})
    assert all(e["origin"] < e["at"] for e in more.events if "origin" in e)
    assert evaluate(more.events, more.studies, 10)
    assert not run(rows[:10]).events


def test_block_displacement_and_bos():
    from backend.app.structure.engine import Replay

    st = Replay(("test",), "M1", C)
    st.layers[0].trend = 1
    st.layers[0].last[1] = point(600, 101)
    rows = [bar(i) for i in range(19)] + [
        bar(19, 100.4, 99.8),
        bar(20, 100, 104),
        bar(21, 104, 105),
    ]
    st.advance(rows, 20, {}, {}, {})
    assert any(z["kind"] == "Block" and z["origin"] == 1140 for z in st.zones)
    st.advance(rows, 21, {}, {}, {})
    assert any(e["kind"] == "Block FVG link" for e in st.events)
    other = Replay(("test",), "M1", C)
    other.advance(rows, 20, {}, {}, {})
    assert not any(z["kind"] == "Block" for z in other.zones)


def test_pending_choc_and_mss():
    st = Structure("external", trend=-1, protected=point(0, 101))
    names = []

    def record(k, *a, **kw):
        names.append(k)
        return k

    for i in range(2):
        st.advance(i, bar(i, 100, 102), 1, 1, Rules(closes=2), record)
    assert names == ["Potential CHoCH", "CHoCH", "MSS"]
    st.advance(2, bar(2, 102, 100), 1, 0, C, record)
    assert names[-1] == "Failed break"


def test_expiry_and_zero_denominator():
    z = area("FVG", 1, 98, 99, 1, 1, emit)
    assert not update(z, bar(70, 110, 110), 70, C, emit)
    assert z["state"] == "Expired"
    assert displacement([bar(i, h=100, l=100) for i in range(21)], 20, C)[0] == 0


def test_absent_gap_and_direction_filter():
    from backend.app.structure.engine import Replay

    rows = [bar(i) for i in range(19)] + [bar(19, 101, 101), bar(20, 103, 103)]
    for filtered, expected in [(True, 0), (False, 1)]:
        st = Replay(("test",), "M1", Rules(displacement_only=filtered))
        st.advance(rows, 20, {}, {}, {})
        assert len(st.zones) == expected
    rows[-1] = bar(21, 103, 103)
    st = Replay(("test",), "M1", C)
    st.advance(rows, 20, {}, {}, {})
    assert not st.zones


def test_independent_horizons():
    from backend.app.structure.evaluation import evaluate

    rows = [bar(i) for i in range(100)]
    events = [
        dict(
            at=rows[i]["end"],
            kind="BOS",
            side=1,
            atr=1,
            close=100,
            level=99,
            buffer=0.15,
        )
        for i in (20, 20, 22, 31, 95)
    ]
    sample = evaluate(events, rows, 10)["BOS up"]
    assert (sample["independent"], sample["skipped"], sample["unresolved"]) == (2, 2, 1)
    assert sample["metrics"]["move"]["interval"] is None


def test_unresolved_sweep_and_bounded_expiry():
    z = pool(99, 101, 1, 0, "Equal", 2, 1, emit, 0)
    assert sweep(z, bar(1, h=102), 1, 1, C, emit) == "active"
    assert sweep(z, bar(4, 101, 101), 4, 1, C, emit) == "expired"
    z = pool(99, 101, 1, 0, "Equal", 2, 1, emit, 0)
    assert sweep(z, bar(60, h=105), 60, 1, C, emit) == "expired"


def test_priority_suppresses_lifecycle_and_shared_close():
    from backend.app.intelligence import highlights

    events = [
        dict(
            id=str(i), root=root, at=t, frame="M1", kind=kind, level=100, confirmed=True
        )
        for i, (root, t, kind) in enumerate(
            [("a", 60, "BOS"), ("a", 120, "Retest"), ("b", 60, "HH"), ("c", 240, "BOS")]
        )
    ]
    top = highlights(events, 180, "M1", 100, 1)
    assert (
        len(top) == 1 and top[0]["kind"] == "BOS" and top[0]["why"]["proximity"] == 20
    )


def test_conditional_boundaries():
    from backend.app.intelligence import scenarios
    from types import SimpleNamespace

    obj = SimpleNamespace(
        layers=[SimpleNamespace(last={1: {"price": 102}, -1: {"price": 98}}, trend=1)]
    )
    up, down, flat = scenarios(obj, 100, 2, [])
    assert "102.30" in up["condition"] and "97.70" in up["invalidation"]
    assert "97.70" in down["condition"] and "inside" in flat["condition"]
    assert all("condition" not in x for x in scenarios(obj, 100, None, []))
