"""Synthetic invariants for research only. No real artifacts or database required."""

import json
import numpy as np
import pytest
from backend.app.ml.observation83 import count
from backend.app.ml.eligibility import RIGHT_TS, LEFT_TS
from scripts.observe82 import updates
from backend.app.ml import api


@pytest.fixture
def metrics():
    pytest.importorskip("sklearn")
    from scripts import reliability83

    return reliability83


@pytest.fixture
def explanation():
    pytest.importorskip("shap")
    from scripts import explain83

    return explain83


def test_linear_additivity(explanation):
    x = np.arange(60, dtype=float).reshape(20, 3)
    w = np.eye(3)
    ex = explanation.shap.LinearExplainer((w, np.zeros(3)), x)
    phi = ex.shap_values(x)
    assert explanation.check_additivity(ex.expected_value, phi, x) < 1e-9
    with pytest.raises(ValueError):
        explanation.check_additivity(ex.expected_value, phi, x + 1)


def test_background_clocks(explanation):
    t = RIGHT_TS + 900
    test = [dict(prediction=t + 2000)]
    for start, end in [(LEFT_TS, t), (t, t + 1100)]:
        with pytest.raises(ValueError):
            explanation.background([dict(prediction=start, outcome=end)], test, {})


def test_reason_exclusion(explanation):
    x = dict(
        ema_distance_20=1,
        ema_spread=1,
        slope20=1,
        di_delta=-1,
        histogram=1,
        adx=20,
        atr_pct=54,
    )
    assert explanation.diagnosis(x) == ("INSUFFICIENT_DATA", ["squeeze"])
    x["squeeze"] = 0
    assert explanation.diagnosis(x)[0] == "CONFLICTING_EVIDENCE"
    x["di_delta"] = 1
    assert explanation.diagnosis(x)[0] == "TRANSITIONAL_MARKET"
    x["regime"] = "Range-bound"
    assert explanation.diagnosis(x)[0] == "CLASSIFIED_REGIME"


def test_chronological_calibration(metrics):
    rows = [
        dict(
            segment=i // 20,
            prediction=i * 900,
            outcome=(i + 4) * 900,
            quality="observed",
        )
        for i in range(180)
    ]
    history, cal, n = metrics.split(rows)
    assert n == 5 and history[-1]["outcome"] + 900 < cal[0]["prediction"]
    rows[0]["outcome"] = LEFT_TS + 2
    with pytest.raises(ValueError):
        metrics.split(rows)


def test_calibration_normalized(metrics):
    y = np.arange(210) % 3
    p = np.random.default_rng(4).dirichlet([2, 2, 1], size=210)
    seq = np.arange(210) // 70
    fit = metrics.fit_cal(p, y, seq)
    forecasts = metrics.apply_cal(p, fit)
    assert not metrics.support(y, seq)["isotonic"]
    for pred in forecasts.values():
        assert np.allclose(pred.sum(1), 1) and (pred >= 0).all()
    with pytest.raises(ValueError):
        metrics.fit_cal(p[:40], y[:40], seq[:40])


def test_sparse_bins_and_blocks(metrics):
    p = np.array([0.1] * 60 + [1.0] * 6)
    curve = metrics.curve(p, np.ones(66, bool), np.arange(66) // 10)
    assert curve["bins"][1]["ci"] == [1, 1]
    assert curve["bins"][9]["n"] == 6 and curve["bins"][9]["y"] is None
    assert metrics.interval(p, np.zeros(66)) is None


def test_ranks(explanation):
    from scripts.report83 import rank_corr

    x = {k: dict(magnitude=k) for k in range(5)}
    assert rank_corr(x, x) == pytest.approx(1)
    assert rank_corr(x, {}) is None


def test_disagreement(metrics):
    assert metrics.disagreement([])["state"] == "INSUFFICIENT_EVIDENCE"
    same = metrics.disagreement([[0.8, 0.1, 0.1]] * 7)
    assert same["js"] == pytest.approx(0)
    assert same["state"] == "STRONG_AGREEMENT"
    assert metrics.disagreement(np.eye(3))["state"] == "HIGH_UNCERTAINTY"
    assert "calibration" in metrics.withhold(same)
    assert "freshness" in metrics.withhold(same)


def test_conditional_coverage(metrics):
    p = np.eye(3) * 0.7 + 0.1
    result = metrics.selective(p, np.arange(3), np.arange(3), [0, 0.5, 0.9, 1])
    assert result[0]["accuracy"] == 1 and result[-1]["loss"] is None


def test_drift(metrics):
    x = np.arange(100)
    assert metrics.drift(x, x)["psi"] == 0
    assert metrics.drift(x, x + 100)["outside"] == 100
    assert metrics.drift(x[:10], x)["status"] == "INSUFFICIENT_EVIDENCE"
    assert metrics.category(["a"], ["b"]) == dict(a=-1, b=1)


def test_recovery(tmp_path):
    path = tmp_path / "stream"
    path.write_bytes(b'{"end":1}\n{"end"')
    rows, j = updates(path, 0)
    assert rows == [{"end": 1}]
    with path.open("ab") as f:
        f.write(b":2}\n")
    rows, k = updates(path, j)
    assert rows == [{"end": 2}] and updates(path, k) == ([], k)


def test_opportunities():
    records = [
        dict(end=1, eligible=True, available=3),
        dict(
            end=4,
            eligible=True,
            available=5,
            outcomes=[dict(origin=1, value="CENSORED")],
        ),
    ]
    result = count(records, {1, 2, 3, 4})
    assert result["missed"] == 2 and result["pending"] == 1 and result["censored"] == 1


def test_historical_only(monkeypatch):
    monkeypatch.setattr(
        api, "research_report", lambda: dict(models={"LR": {}}, clocks=[RIGHT_TS + 1])
    )
    with pytest.raises(api.HTTPException):
        api.attribution("LR", 0, LEFT_TS)
    with pytest.raises(api.HTTPException):
        api.attribution("LR", 1, RIGHT_TS + 1)


def test_session_correction(explanation):
    from scripts.drift83 import holm, screen

    assert holm({"x": 0.02, "y": 0.01, "z": 0.9}) == {"y": 0.03, "x": 0.04, "z": 0.9}
    assert screen([1, 2], [1, 2]) is None
    assert screen([1, 1, 1], [1, 1, 1]) == 1


def test_incremental_projection(explanation):
    from scripts.project83 import project

    result = project(
        dict(columns=["close", "close_missing"]),
        dict(contributions=[[0.1, 0.2, 0.3], [0.3, 0.2, 0.1]]),
    )
    assert result["close"] == pytest.approx([0.4, 0.4, 0.4])


def test_batch_limit(tmp_path, monkeypatch):
    from backend.app import worker

    monkeypatch.setattr(worker, "ingest", lambda *a, **kw: 1)
    monkeypatch.setattr(worker, "calendar", lambda: None)
    for j in range(7):
        (tmp_path / f"bars_{j}.csv").write_text("synthetic")
    assert worker.poll(tmp_path, synthetic=True)
    assert len(list(tmp_path.glob("bars*"))) == 2
    assert not worker.poll(tmp_path, synthetic=True)
