"""Small, synthetic snapshots without database or model access."""

from copy import deepcopy
import pytest
from fastapi import HTTPException
from backend.app import workspace as w
from scripts import ops12


@pytest.fixture
def sample():
    return dict(
        frame="M15",
        as_of=100,
        mode="strict",
        status="HISTORICAL",
        matrix=[
            dict(
                frame="M15",
                late=False,
                technical=dict(
                    trend="Strong bullish",
                    momentum="Positive",
                    votes=dict(ema20=1, ema50=1),
                ),
                pattern=dict(direction=-1, confirmation=None),
                values=dict(histogram=-1, close=10),
                direction=1,
                transition=False,
                volatility="Typical",
            )
        ],
        marks=[],
        levels=[],
        alignment={},
        warnings=[],
        timeline=[],
        spread_median=0.1,
    )


def test_family(sample):
    x = w.family(sample, [])
    assert x["up"] == ["Structure", "Trend"] and x["down"] == ["Momentum"]
    assert x["groups"]["Pattern"] is None
    assert "confidence" not in x
    sample["matrix"][0]["pattern"]["confirmation"] = 98
    assert "Pattern" in w.family(sample, [])["down"]


@pytest.mark.parametrize("state", ["DELAYED", "DISCONNECTED", "MARKET CLOSED"])
def test_stale(sample, state):
    sample["status"] = state
    x = w.family(sample, [dict(status=w.OK, name="Example")])
    assert not x["up"] and not x["eligible"]


def test_duplicate_and_future(sample):
    b = deepcopy(sample)
    b["as_of"] = 200
    event = dict(id="A", kind="Sweep", frame="M15", at=190, level=10)
    b["timeline"] = [event, event, dict(event, at=201, id="future")]
    b["spread_median"] = 0.2
    result = w.compare(sample, b, [], [])
    assert {x["id"] for x in result} == {"spread_median", "A"} and len(result) == 2
    assert result[-1]["at"] == 190


@pytest.mark.parametrize(
    "change", [{"mode": "research"}, {"frame": "M1"}, {"as_of": 99}]
)
def test_isolation(sample, change):
    with pytest.raises(ValueError):
        w.compare(sample, dict(sample, **change), [], [])


def test_holdout(monkeypatch):
    monkeypatch.setattr(w, "broker", lambda: w.SERVER)
    with pytest.raises(HTTPException):
        w.guard(1785542400)
    assert (
        w.history("M15", "research", None)
        == w.history("M15", "strict", 1798102000)
        == {}
    )


def test_protect_running_soak(monkeypatch):
    monkeypatch.setattr(
        ops12, "command", lambda *a: ".venv/bin/python -m scripts.soak12 --seconds 3600"
    )
    monkeypatch.setattr(ops12, "write", lambda *a: pytest.fail("must not stop"))
    with pytest.raises(SystemExit, match="Observation test"):
        ops12.launch("stop")


def test_retry_later_tick(monkeypatch):
    times = iter([100, 102])

    def fake(*a, **kw):
        return dict(as_of=next(times), quote=dict(tick=101))

    monkeypatch.setattr(w, "assemble", fake)
    assert w.snapshot("M15", "strict", None)[0]["as_of"] == 102


def test_change_scenario_isolation(sample):
    b = deepcopy(sample)
    b.update(
        as_of=200,
        levels=[dict(id="s", state="Active", role="support", frame="M5", lower=9)],
        scenarios=[dict(name="Range")],
    )
    out = w.compare(sample, b, [], [])
    assert len(out) == 1 and out[0]["id"] == "s" and out[0]["level"] == 9
    assert sample["levels"] == []
