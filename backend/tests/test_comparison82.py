"""Fictional rows, no market data or live processes."""

from hashlib import sha256
import json
import numpy as np
import pytest
from backend.app.ml.eligibility import LEFT_TS
from backend.app.ml import reliability82 as rel
from backend.app.ml import api
from backend.app.ml.schema import digest


@pytest.fixture
def exp():
    pytest.importorskip("sklearn")
    from scripts import compare82

    return compare82


def sample():
    return [
        dict(
            mode="strict",
            target="direction",
            frame="M15",
            horizon=4,
            quality="observed",
            segment=1,
            prediction=900 * i,
            outcome=900 * (i + 4),
            value=["UP", "DOWN", "NEUTRAL"][i % 3],
            x={"return_1": i % 11, "return_3": i % 17, "atr": 5},
        )
        for i in range(500)
    ]


@pytest.mark.parametrize("name", ["RF", "Extra", "Hist", "XGB", "LGB", "Cat"])
def test_cpu_determinism(exp, name):
    if name in ("XGB", "LGB", "Cat"):
        pytest.importorskip(exp.CONFIG[name][0])
    z = np.random.default_rng(81).normal(size=(360, 4))
    y = np.arange(360) % 3

    def run():
        return exp.proba(exp.create(name, 10).fit(z, y), z)

    p = run()
    assert np.array_equal(p, run())
    assert np.allclose(p.sum(1), 1)
    json.dumps(exp.b.metrics(y, p), allow_nan=False)


@pytest.mark.parametrize(
    "k,v",
    [
        ("mode", "research"),
        ("target", "long"),
        ("horizon", 1),
        ("quality", "ambiguous"),
        ("segment", 19),
        ("frame", "H4"),
    ],
)
def test_isolated(exp, k, v):
    r = sample()[0]
    r[k] = v
    with pytest.raises(ValueError):
        exp.encode([r], "direction_4")


def test_inner_purge_and_preparation(exp):
    from scripts.trees82 import inner

    rows = sample()
    train, val, purged = inner(rows)
    assert purged == 5 and train[-1]["outcome"] + 900 < val[0]["prediction"]
    before = exp.b.prepare(train, ["return_1", "atr"])
    for r in val:
        r["x"].update(atr=1e7, return_1=2e8)
    assert before == exp.b.prepare(train, ["return_1", "atr"])
    assert before["names"] == ["return_1"]
    rows[-1]["outcome"] = LEFT_TS + 3
    with pytest.raises(ValueError):
        inner(rows)


def test_inner_only(exp):
    rows = sample()
    a = exp.pilot(rows[:450], "direction_4", "Hist", "A")
    rows[-1]["x"]["return_1"] = 1e8
    assert a == exp.pilot(rows[:450], "direction_4", "Hist", "A")
    assert a["rounds"] in range(10, 61, 10)


def test_metric_and_pairing(exp):
    y = np.arange(3)
    p = np.eye(3)
    score = exp.b.metrics(y, p)
    assert score["loss"] == score["brier"] == score["ece"] == 0
    assert score["macro"] == score["accuracy"] == 1
    a = np.array([[9, 3], [5, 1]])
    assert exp.paired(a, a) == [0, 0, 0]


def test_registry(exp, tmp_path, monkeypatch):
    monkeypatch.setattr(exp, "OUT", tmp_path)
    item = exp.artifact({"fixture": 1}, {})
    assert item == exp.artifact({"fixture": 1}, {})
    p = tmp_path / "models" / (item["sha256"] + ".pkl")
    assert sha256(p.read_bytes()).hexdigest() == item["sha256"]
    assert p.stat().st_size == item["bytes"]
    assert digest(item) == digest(dict(reversed(list(item.items()))))


def test_latency_recovery(tmp_path, monkeypatch):
    monkeypatch.setattr(rel, "STREAM", tmp_path / "stream")
    monkeypatch.setattr(rel, "MONITOR", tmp_path)
    row = dict(
        end=900, available=905, arrival=904, ingested=903, gap=False, quality="Q7.1"
    )
    rel.STREAM.write_text(json.dumps(row) + '\n{"partial":')
    assert rel.health()["state"] == "Observer unavailable"
    monkeypatch.setattr(rel.time, "time", lambda: 910)
    pulse = tmp_path / "pulse.json"
    pulse.write_text(json.dumps(dict(at=909, db_end=900)))
    assert rel.health()["state"] == "Caught up"
    pulse.write_text(json.dumps(dict(at=909, db_end=1800)))
    assert rel.health()["state"] == "Capture behind"
    assert rel.stages(row, 902, 906)["worker_s"] == 1
    assert rel.stages(row, None, None)["deadline"] == 1020
    assert rel.stats(range(20))["p95"] == pytest.approx(18.05)


def test_no_experiments_on_other_profile(monkeypatch):
    monkeypatch.setattr(api, "broker", lambda: "other")
    assert api.collector() == api.comparison() == {}


def test_extension_cache_matches_changed_prefix(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from scripts import increment82

    calls = []

    def compute(group, *args):
        calls.append(len(group))
        return SimpleNamespace(outputs=[dict(value=r["time"]) for r in group])

    monkeypatch.setattr(increment82, "extract", compute)
    rows = [dict(time=t, end=t + 900) for t in [900, 1800, 4500, 5400]]
    increment82.extend(rows[:-1], tmp_path, "version")
    output, reused = increment82.extend(rows, tmp_path, "version")
    assert reused == 2 and calls == [2, 1, 2]
    assert output == [dict(value=r["time"]) for r in rows]
    assert increment82.extend(rows, tmp_path, "changed")[1] == 0


def test_readonly_model_projection(tmp_path, monkeypatch):
    from backend.app.ml.research81 import DATA, PIN
    from backend.app.ml.feature_store import save

    monkeypatch.setattr(api, "BASE", tmp_path)
    monkeypatch.setattr(api, "broker", lambda: api.SERVER)
    folder = tmp_path / "experiments82"
    fixture = dict(
        meta=dict(dataset=DATA, manifest=PIN, deployment=False),
        runs=[
            dict(
                folds=[
                    dict(
                        models=dict(
                            mock=dict(scores={}, regimes={}, artifact="private")
                        )
                    )
                ]
            )
        ],
    )
    key = digest(fixture)
    save(folder / "current.json", dict(id=key))
    path = folder / (key + ".json")
    save(path, fixture)
    assert "artifact" not in json.dumps(api.comparison())
    save(path, {})
    with pytest.raises(api.HTTPException):
        api.comparison()
