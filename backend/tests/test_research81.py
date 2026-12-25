"""Isolated synthetic tests. No market store or model is required."""

import json
import numpy as np
import pytest
from scripts.forward81 import settle, append
from backend.app.ml.research81 import GROUPS, read_checked, digest
from backend.app.ml.eligibility import LEFT_TS, eligible
from backend.app.ml.splits import walk
from backend.app.ml import api, research81


def test_core_eligibility():
    assert eligible(dict(return_1=0, rsi=50, atr=1))
    assert not eligible(dict(return_1=0, rsi=50, atr=0))
    assert set(GROUPS["D"]) == set(sum([GROUPS[k] for k in "ABC"], []))
    assert "ema_distance_200" not in GROUPS["D"]


def test_purge_and_protection():
    rows = [
        dict(prediction=i * 900, outcome=(i + 4) * 900, quality="observed")
        for i in range(18)
    ]
    train, test, n = next(walk(rows, 12, 6, 900))
    assert n == 5 and train[-1]["outcome"] + 900 < test[0]["prediction"]
    rows[-1]["outcome"] = LEFT_TS + 1
    with pytest.raises(ValueError):
        next(walk(rows, 12, 6))
    with pytest.raises(ValueError):
        next(walk(rows[::-1], 12, 6))


def test_prospective_clock_and_censoring(tmp_path):
    rows = [dict(end=i * 900, eligible=True, close=100) for i in range(1, 6)]
    assert not settle(rows[:3], rows[3])
    assert settle(rows[:4], rows[-1]) == [dict(origin=900, value="NEUTRAL")]
    assert settle(rows[:1], rows[-1])[0]["value"] == "CENSORED"
    path = tmp_path / "log"
    with path.open("a") as file:
        append(file, rows[0])
        before = path.read_bytes()
        append(file, dict(outcomes=settle(rows[:4], rows[-1])))
    assert path.read_bytes().startswith(before) and b"prediction" not in before


def test_registry_integrity_and_isolation(tmp_path, monkeypatch):
    monkeypatch.setattr(research81, "STORE", tmp_path)
    monkeypatch.setattr(api, "broker", lambda: api.SERVER)
    data = dict(
        meta=dict(dataset=research81.DATA),
        runs=[dict(folds=[dict(models=dict(A=dict(weights=[1], importance={})))])],
    )
    key = digest(data)
    p = tmp_path / (key + ".json")
    p.write_text(json.dumps(data))
    (tmp_path / "current.json").write_text(json.dumps(dict(id=key)))
    assert "weights" not in json.dumps(api.experiments())
    p.write_text("{}")
    with pytest.raises(ValueError):
        read_checked(p, key)
    monkeypatch.setattr(api, "broker", lambda: "other")
    assert api.experiments() == {}


@pytest.fixture
def ml():
    pytest.importorskip("sklearn")
    from scripts import baselines81

    return baselines81


def test_fold_only_missing(ml):
    rows = [dict(x=dict(a=i, b=i)) for i in range(30)]
    del rows[0]["x"]["a"]
    p = ml.prepare(rows, ["a", "b", "absent"])
    assert p["columns"] == ["a", "b", "a_missing"]
    assert ml.raw(rows, p)[0].tolist() == [15, 0, 1]
    frozen = digest(p)
    ml.transform([dict(x=dict(a=1e8))], p)
    assert digest(p) == frozen


def test_rules(ml):
    probs = ml.controls(
        np.array([0, 1, 1, 2]), [dict(x=dict(return_3=0.001))], "short_16"
    )
    assert probs["frequency"].tolist() == [[0.25, 0.5, 0.25]]
    assert [p.argmax() for p in probs.values()] == [1, 1, 1, 0]


def test_serialized_reproducible(ml, tmp_path):
    rows = [dict(x=dict(return_1=i % 7, return_3=i % 5)) for i in range(90)]
    y = np.arange(90) % 3
    model = ml.fit(rows, y, "A")
    assert model == ml.fit(rows, y, "A")
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(model))
    restored = read_checked(path, digest(model))
    z = ml.transform(rows, model["preprocessing"])
    assert np.array_equal(ml.predict(z, model), ml.predict(z, restored))


def test_small_fold_blocked(ml):
    rows = [
        dict(
            segment=i,
            prediction=i * 900,
            outcome=i * 900 + 1,
            quality="observed",
            value="UP",
        )
        for i in range(1, 23)
    ]
    with pytest.raises(ValueError, match="Insufficient"):
        ml.evaluate(rows, "direction_4", "expanding")


@pytest.mark.parametrize(
    "lag,event,expected",
    [(1, 0, "Q7.1"), (121, 0, "late"), (1, 1, "reject"), (-1, 0, "reject")],
)
def test_capture_availability(monkeypatch, tmp_path, lag, event, expected):
    from datetime import UTC, datetime
    from types import SimpleNamespace
    from contextlib import nullcontext
    from scripts import forward81 as worker
    from backend.app.ml.eligibility import RIGHT_TS

    end = RIGHT_TS + 900
    dt = lambda t: datetime.fromtimestamp(t, UTC)

    class Row(dict):
        __getattr__ = dict.__getitem__

    row = Row(
        timestamp_utc=dt(end - 900),
        closed_at=dt(end),
        ingestion_time=dt(end),
        symbol="XAUUSD",
        broker=worker.SERVER,
        is_closed=True,
        data_source="mt5",
        is_synthetic=False,
        open=100,
        high=101,
        low=99,
        close=100,
        tick_volume=1,
        spread=1,
    )
    result = SimpleNamespace(first=lambda: row, all=lambda: [row])
    conn = SimpleNamespace(
        dialect=SimpleNamespace(name="postgresql"),
        execute=lambda q: SimpleNamespace(mappings=lambda: result),
    )
    db = SimpleNamespace(connect=lambda: nullcontext(conn))
    monkeypatch.setattr(worker, "broker", lambda: worker.SERVER)
    monkeypatch.setattr(worker, "time", SimpleNamespace(time=lambda: end + lag))
    monkeypatch.setattr(
        worker,
        "extract",
        lambda *args: SimpleNamespace(
            outputs=[dict(return_1=0, rsi=50, atr=1)], times=[dict(BOS=end + event)]
        ),
    )
    history = []
    with (tmp_path / "capture").open("a+") as f:
        if expected == "reject":
            with pytest.raises(ValueError, match="Clock"):
                worker.capture(db, f, history, end - 1)
            assert not history and f.tell() == 0
            return
        for _ in range(2):
            worker.capture(db, f, history, end - 1)
        assert len(history) == 1 and history[0]["quality"] == expected
        assert history[0]["eligible"] == (lag <= 120)
        assert history[0]["available"] == end + lag
