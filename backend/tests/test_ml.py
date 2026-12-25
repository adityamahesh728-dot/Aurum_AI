"""Fictional unit inputs only. The tests never open the canonical database."""

import math
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.market import synthetic
from backend.app.ml.context import extract
from backend.app.ml.eligibility import guard, LEFT_TS, sequences
from backend.app.ml.feature_registry import registry
from backend.app.ml.feature_store import load, part
from backend.app.ml.multitimeframe_features import join
from backend.app.ml.labels import generate, barrier
from backend.app.ml.schema import Targets, VERSION
from backend.app.ml.splits import walk
from backend.app.ml.validation import check, analyze


def bar(i, o=100, h=101, l=99, c=100):
    return dict(
        time=i * 60,
        end=i * 60 + 60,
        open=o,
        high=h,
        low=l,
        close=c,
        tick_volume=3,
        spread=8,
    )


def feature(rows, frame="M1"):
    return extract(rows, frame, "strict", "TEST", 0.01).outputs


def test_price_and_wicks():
    x = feature([bar(0), bar(1, 100, 104, 98, 103)])[-1]
    assert x["return_1"] == pytest.approx(0.03) and x["log_return_1"] == pytest.approx(
        math.log(1.03)
    )
    assert (
        x["body_ratio"] == 0.5 and x["upper_wick"] == 1 / 6 and x["lower_wick"] == 1 / 3
    )
    assert x["close_location"] == 5 / 6 and x["spread_usd"] == 0.08
    assert "ema_distance_9" not in x and "spread_usd" not in feature([bar(0)], "M5")[0]


def test_flat_extreme_and_warmup():
    rows = [bar(i, 100, 100, 100, 100) for i in range(200)] + [
        bar(200, 100, 20000, 1, 1000)
    ]
    xs = feature(rows)
    assert "ema_distance_200" not in xs[198] and xs[199]["ema_distance_200"] == 0
    assert (
        "position_20" not in xs[199]
        and "body_ratio" not in xs[199]
        and "rsi" not in xs[199]
    )
    assert xs[200]["span"] == 19999 and math.isfinite(xs[200]["body_atr"])


def test_registry_prefix_and_batch():
    rows = [dict(r, end=r["time"] + 60, tick_volume=12, spread=5) for r in synthetic()]
    original = feature(rows[:140])
    full = feature(rows)
    assert original == full[:140] and full == feature(rows)
    assert any("pattern_type" in x for x in original) and any(
        "swing" in x for x in original
    )
    rows[150]["high"] += 200
    assert feature(rows)[:140] == original
    assert registry() == registry() and all(x.keys() <= registry().keys() for x in full)
    assert all(
        v["formula"] and v["quality"] and v["version"] == VERSION
        for v in registry().values()
    )


@pytest.mark.parametrize(
    "side,h,l,expected",
    [
        (1, 103, 100, "TARGET_FIRST"),
        (-1, 103, 100, "STOP_FIRST"),
        (1, 100, 97, "STOP_FIRST"),
        (-1, 100, 97, "TARGET_FIRST"),
        (1, 103, 97, "AMBIGUOUS"),
        (1, 100.5, 99.5, "TIMEOUT"),
    ],
)
def test_barriers(side, h, l, expected):
    assert barrier([bar(1, 100, h, l)], side, 1, Targets(horizon=1), {})[0] == expected


def test_lower_bar_ordering_and_ambiguity():
    b = dict(bar(0, 100, 103, 98), end=120)
    minutes = {0: bar(0, 100, 100, 98), 60: bar(1, 100, 103, 100)}
    assert barrier([b], 1, 1, Targets(), minutes) == ("STOP_FIRST", 60)
    assert barrier([b], 1, 1, Targets(), {0: minutes[0]}) == ("AMBIGUOUS", 120)
    assert barrier(
        [dict(b, open=100)], 1, 1, Targets(), {0: bar(0, 100, 103, 98), 60: bar(1)}
    ) == ("AMBIGUOUS", 60)


def test_gaps_censor_and_labels():
    rows = [bar(0), bar(1, 100, 102, 99, 101), bar(3, 100, 120, 80)]
    assert len(sequences(rows)) == 2
    y = {(v["target"], v["horizon"]): v for v in generate(rows, 0, 1, {}, {})}
    assert (
        y["direction", 1]["value"] == "UP" and y["direction", 4]["value"] == "CENSORED"
    )
    assert y["plus_one", 1]["value"] == y["minus_one", 1]["value"] == "HIT"
    assert y["volatility", 1]["value"] == pytest.approx(math.log(1.01))
    assert y["long", 16]["value"] == "AMBIGUOUS"
    assert all(a["outcome"] <= 120 for a in y.values())
    assert generate([bar(0), bar(1)], 0, None, {}, {})[0]["value"] == "NEUTRAL"


def test_reaction_and_retest():
    refs = {"support": (99, 101), "break": (100, 1)}
    path = [bar(0), bar(1, 100, 101, 98, 98), bar(2, 98, 105, 97, 104)]
    y = {v["target"]: v for v in generate(path, 0, 1, refs, {})}
    assert (
        y["support"]["value"] == "FAILED_BREAKTHROUGH"
        and y["breakout"]["value"] == "FAILED_BREAKOUT"
    )
    path[1] = bar(1)
    assert (
        next(v for v in generate(path, 0, 1, refs, {}) if v["target"] == "breakout")[
            "value"
        ]
        == "RETEST_CONTINUATION"
    )


def test_asof_and_expiry():
    idx = {"H1": ([3600, 7200], [dict(rsi=35), dict(rsi=99)])}
    x = {}
    assert join(x, 7199, idx, 0) == {"H1": 3600}
    assert x["H1_rsi"] == 35 and x["H1_age"] == 3599
    assert not join({}, 7199, idx, 100) and not join({}, 10800, idx, 0)
    assert not join({}, 3599, idx, 0)


@pytest.mark.parametrize("rolling", [None, 8])
def test_actual_end_purge(rolling):
    rows = [
        dict(prediction=i * 60, outcome=i * 60 + 120, quality="observed")
        for i in range(30)
    ]
    for tr, va, p in walk(rows, 10, 5, 60, rolling):
        assert p == 3 and tr[-1]["outcome"] + 60 < va[0]["prediction"]
    with pytest.raises(ValueError):
        list(walk(rows[::-1], 4, 1))


def test_provenance_guards():
    r = dict(
        bar(0),
        broker="MetaQuotes-Demo",
        symbol="XAUUSD",
        is_synthetic=False,
        is_closed=True,
        data_source="mt5",
    )
    guard(r)
    for change in [
        dict(is_synthetic=True),
        dict(time=LEFT_TS - 60, end=LEFT_TS + 60),
        dict(is_closed=False),
        dict(data_source="fixture"),
    ]:
        with pytest.raises(ValueError):
            guard(dict(r, **change))


def test_schema_separation_and_audit():
    r = dict(
        mode="strict",
        source="mt5",
        broker="MetaQuotes-Demo",
        schema=VERSION,
        symbol="XAUUSD",
        available=60,
        prediction=60,
        eligible=False,
        values={},
        first=0,
        open_time=0,
        events={},
        support={},
        config="v",
        frame="M15",
    )
    specs = registry()
    check(r, specs, "v", "strict")
    for bad in [
        dict(mode="research"),
        dict(values=dict(direction_1="UP")),
        dict(events={"swing": 61}),
        dict(values={"body": math.inf}),
        dict(support={"M1": 62}),
        dict(values={"rsi": 110}),
    ]:
        with pytest.raises(ValueError):
            check(dict(r, **bad), specs, "v", "strict")
    d = analyze([dict(a=1, b=1), dict(a=2, b=2)], dict(a=specs["rsi"], b=specs["rsi"]))
    assert d["duplicates"] == [["a", "b"]] and d["missing"] == 0


def test_checkpoint_idempotence_and_corruption(tmp_path):
    rows = [dict(prediction=60)]
    ref = part(tmp_path, "a", "features", rows)
    assert (
        ref == part(tmp_path, "a", "features", rows)
        and list(load(tmp_path, ref)) == rows
    )
    with pytest.raises(ValueError):
        part(tmp_path, "a", "features", [])
    (tmp_path / ref["file"]).write_bytes(b"corrupt")
    with pytest.raises(ValueError):
        list(load(tmp_path, ref))


def test_lab_never_reads_other_broker(monkeypatch):
    monkeypatch.setenv("BROKER", "TEST")
    client = TestClient(app)
    body = client.get("/api/ml/lab").json()
    assert body["report"] is None and body["frame"] == "M15" and body["registry"]
    assert client.get("/api/ml/lab?frame=D1").status_code == 422


def test_missing_denominator_non_square():
    specs = registry()
    assert (
        analyze(
            [dict(rsi=30), {}, dict(atr=3)], dict(rsi=specs["rsi"], atr=specs["atr"])
        )["missing"]
        == 66.667
    )


def test_dated_session_gate():
    from backend.app.ml.multitimeframe_features import session_features

    w = dict(start=0, end=3600, verified_at=120, session="broker")
    assert session_features(60, (w,)) == {}
    assert session_features(180, (w,)) == dict(since_open=3, until_close=57)


def test_split_refuses_protected_and_mixed_targets():
    a = dict(prediction=LEFT_TS - 60, outcome=LEFT_TS + 60, quality="observed")
    with pytest.raises(ValueError):
        list(walk([a], 1, 1))
    rows = [
        dict(prediction=i, outcome=i + 1, frame=f, quality="observed")
        for i, f in enumerate(("M1", "M5"))
    ]
    with pytest.raises(ValueError):
        list(walk(rows, 1, 1))


def test_isolation_and_data_dependent_prefix():
    rows = [dict(b, end=b["time"] + 60, tick_volume=7, spread=12) for b in synthetic()]
    strict = extract(rows[:110], "M1", "strict", "TEST")
    research = extract(rows[:110], "M1", "research", "TEST")
    assert strict.outputs == research.outputs
    assert strict.outputs is not research.outputs
    for t, e in zip(rows, strict.times):
        assert all(stamp <= t["end"] for stamp in e.values())
    for r in rows[110:]:
        r["tick_volume"] = 100000
        r["spread"] = 500
    assert extract(rows, "M1", "strict", "TEST").outputs[:110] == strict.outputs


def test_gap_censors_both_sides():
    r = [bar(0), bar(2, 100, 120, 80)]
    for y in generate(r, 0, 1, {}, {}):
        assert y["entry"] is None and y["quality"] == "censored"


def test_symmetric_direction_thresholds():
    for close, expected in [(99, "DOWN"), (101, "UP"), (100, "NEUTRAL")]:
        label = generate([bar(0), bar(1, c=close)], 0, 1, {}, {})[0]
        assert label["value"] == expected
