"""Isolated engineering checks. Never write to the live ledger or use market observations."""

from types import SimpleNamespace
import numpy as np
import pytest
from backend.app.ml import shadow84 as s
from scripts import session83

END = 1800000000


def feature():
    return dict(
        end=END,
        ingested=END + 1,
        arrival=END + 2,
        available=END + 3,
        events={"BOS": END, "break": END},
        eligible=True,
        quality="Q7.1",
        horizon=4,
        schema="X7.1",
        features=dict(return_1=0, rsi=50, atr=1, bos_age=0, last_break=1),
    )


def test_activation_and_issue_boundary():
    row = feature()
    assert s.reason(row, END, END + 120, END - 1) is None
    assert s.reason(row, END, END + 120.1, END - 1) == "LATE"
    assert s.reason(row, END, END + 5, END) == "OUTSIDE_PROTOCOL"
    assert s.reason(row, END, END + 2, END - 1) == "CLOCK"
    assert s.reason(dict(row, quality="late"), END, END + 5, END - 1) == "LATE"
    assert s.reason(dict(row, eligible=False), END, END + 5, END - 1) == "WARMUP"


@pytest.mark.parametrize(
    "k,v", [("available", END + 50), ("arrival", END - 1), ("ingested", END + 4)]
)
def test_input_clock(k, v):
    row = feature()
    row[k] = v
    assert s.reason(row, END, END + 8, END - 10) == "CLOCK"


def test_event_boundary():
    row = feature()
    assert s.projected(row)["recent_bos"] == 1
    row["events"]["BOS"] += 1
    assert s.reason(row, END, END + 3, END - 20) == "FUTURE_EVENT"
    assert "recent_bos" not in s.projected(row)
    assert s.reason(row, s.RIGHT_TS - 900, END, 0) == "OUTSIDE_PROTOCOL"


@pytest.mark.parametrize(
    "p",
    [[1, 2], [-1, 1, 1], [0.1, 0.2, 0.3], [0, 1, float("nan")], [1, float("inf"), 0]],
)
def test_simplex(p):
    with pytest.raises(ValueError):
        s.probabilities(p)


def test_direction_alignment():
    path = [(END + 900 * i, 100.0) for i in range(1, 5)]
    assert s.outcome(END, 100, path, END + 3599) is None
    assert s.outcome(END, 100, path, END + 3600)["label"] == "NEUTRAL"
    assert s.outcome(END, 98, path, END + 3600)["label"] == "UP"
    assert s.outcome(END, 101, path, END + 3600)["label"] == "DOWN"
    assert s.outcome(END, 100, path[1:], END + 3650) is None
    assert s.outcome(END, 100, path[1:], END + 3720)["status"] == "CENSORED"
    assert s.outcome(END, 100, path[:-1], END + 3720)["status"] == "MISSING"
    assert s.outcome(END, 0, path, END + 3600)["status"] == "INVALID"


def test_scoring():
    result = s.score([0.5, 0.3, 0.2], "UP")
    assert result["correct"] and result["loss"] == pytest.approx(np.log(2))
    assert result["brier"] == pytest.approx(0.38)


def test_regime_does_not_change_features():
    x = feature()["features"]
    assert s.regime(x) == "INSUFFICIENT_DATA"
    x.update(slope9=1, di_delta=1, range_atr=1, ema_distance_9=0.1)
    original = x.copy()
    assert s.regime(x) == "UPWARD" and x == original
    assert s.regime(dict(x, di_delta=-1)) == "UNCERTAIN"
    assert s.regime(dict(x, adx=18)) == "RANGE"
    assert s.regime(dict(x, range_atr=2)) == "EXPANSION"


def test_supervisor_recovery(monkeypatch, tmp_path):
    jobs = {"worker": (tmp_path / "lock", ["python"])}
    children = {}
    after = {}
    created = []

    def spawn(*args, **kwargs):
        job = SimpleNamespace(poll=lambda: 1)
        created.append(job)
        return job

    monkeypatch.setattr(session83.subprocess, "Popen", spawn)
    for t in [1, 2, 30, 31]:
        session83.maintain(jobs, children, after, t)
    assert len(created) == 2
    monkeypatch.setattr(session83, "locked", lambda _: True)
    session83.maintain(jobs, children, after, 90)
    assert len(created) == 2


def test_controlled_shutdown():
    calls = []
    child = SimpleNamespace(
        poll=lambda: None,
        terminate=lambda: calls.append("stop"),
        wait=lambda timeout: calls.append("wait"),
    )
    session83.shutdown({"owned": child})
    assert calls == ["stop", "wait"]


@pytest.fixture
def review():
    pytest.importorskip("sklearn")
    from scripts import review84

    return review84


def test_artifact_mismatch(tmp_path, monkeypatch, review):
    monkeypatch.setattr(s, "ROOT", tmp_path)
    key = review.sha(b"fixture")
    (tmp_path / (key + ".bin")).write_bytes(b"untrusted")
    with pytest.raises(ValueError):
        review.verified(key)
    with pytest.raises(ValueError):
        review.w.load_models({"artifacts": {}})


def test_matched_baseline_and_dependence(review):
    rows = [
        dict(
            reference=END + i * 900,
            label=s.LABELS[i % 3],
            forecasts={k: dict(p=[0.5, 0.3, 0.2]) for k in s.MODELS},
        )
        for i in range(50)
    ]
    a = review.describe(rows)
    assert a["nonoverlap"] == 13 and a["n"] == 50
    assert all(x["delta"] == 0 and x["interval"] is None for x in a["models"].values())
    del rows[-1]["forecasts"]["RF-G"]
    with pytest.raises(KeyError):
        review.describe(rows)


def test_checkpoint_waits_for_pending(review, tmp_path, monkeypatch):
    monkeypatch.setattr(s, "ROOT", tmp_path)
    review.checkpoints([dict(status=None)] + [dict(status="RESOLVED")] * 50, {})
    assert not list(tmp_path.iterdir())


def test_reproducible_synthetic_explanation(review):
    pytest.importorskip("shap")
    from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
    from scripts.baselines81 import fit, prepare, transform

    rows = [dict(x=dict(return_1=i % 5, return_3=i % 7)) for i in range(120)]
    y = np.arange(120) % 3
    lr = fit(rows, y, "A")
    p = prepare(rows, ["return_1", "return_3"])
    x = transform(rows, p)
    models = {"LR": (lr, lr["preprocessing"], x)}
    for name, cls in [
        ("Extra-G", ExtraTreesClassifier),
        ("Extra-E", ExtraTreesClassifier),
        ("RF-G", RandomForestClassifier),
    ]:
        models[name] = (
            cls(n_estimators=4, random_state=81, max_depth=3).fit(x, y),
            p,
            x,
        )
    meta = dict(
        artifacts={k: "fixture" for k in s.MODELS},
        temperature=1.4,
        freq=[0.3, 0.3, 0.4],
    )
    row = feature()
    row["features"]["return_3"] = 0.2
    panel = SimpleNamespace(
        snapshot=row, forecasts=review.w.forecasts(models, meta, row, s.VERSION)
    )
    result = review.explain(panel, meta, models)
    assert set(result) == set(s.MODELS)
    panel.forecasts["RF-G"]["p"] = [1, 0, 0]
    with pytest.raises(ValueError):
        review.explain(panel, meta, models)


def test_frozen_milestone_with_drift(review, monkeypatch, tmp_path):
    import json
    from backend.app.ml.schema import digest

    monkeypatch.setattr(s, "ROOT", tmp_path)
    ref = dict(
        fields={"atr": [1.0] * 120}, labels={"UP": 120}, regimes={"Uncertain": 120}
    )
    monkeypatch.setattr(review, "verified", lambda key: json.dumps(ref).encode())
    sample = [
        dict(
            reference=END + i * 900,
            status="RESOLVED",
            snapshot=feature(),
            label=s.LABELS[i % 3],
            forecasts={
                k: dict(p=[0.4, 0.35, 0.25], disagreement=dict(js=0.001))
                for k in s.MODELS
            },
        )
        for i in range(100)
    ]
    review.checkpoints(sample[:50], dict(reference="fixture"))
    old = (tmp_path / (s.VERSION + "-50.json")).read_bytes()
    review.checkpoints(sample, dict(reference="fixture"))
    assert (tmp_path / (s.VERSION + "-50.json")).read_bytes() == old
    obj = json.loads((tmp_path / (s.VERSION + "-100.json")).read_bytes())
    assert digest(obj["value"]) == obj["checksum"]
    assert obj["value"]["drift"]["changes"]["RF-T"]["loss_change"] == pytest.approx(
        0, abs=0.02
    )
