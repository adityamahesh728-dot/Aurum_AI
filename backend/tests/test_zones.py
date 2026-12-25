"""Synthetic OHLC and fixed bounds for reproducible zone tests."""

from copy import deepcopy
import pytest
from backend.app.zones.detection import Policy, swings, cluster, seeds
from backend.app.zones.lifecycle import advance, run
from backend.app.zones.evidence import score, nearest, evaluate, references

cfg = Policy(left=1, right=2)


def bar(i: int, close: float, low=None, high=None) -> dict:
    return dict(
        time=i * 60,
        end=(i + 1) * 60,
        close=close,
        open=close,
        high=close + 0.1 if high is None else high,
        low=close - 0.1 if low is None else low,
        atr=1.0,
        relative_volume=1.0,
    )


def sample(n: int) -> list:
    return [bar(i, [100, 102, 101, 99, 100, 102.1, 101, 99.1][i % 8]) for i in range(n)]


def test_delay_equal_extrema_and_atr():
    rows = sample(10)
    assert not swings(rows[:3], "M1", cfg)
    p = swings(rows[:4], "M1", cfg)[0]
    assert p["time"] == 60 and p["confirmed"] == 240 and p["atr"] == 1
    rows[2]["high"] = rows[1]["high"]
    assert swings(rows, "M1", cfg)[0]["equal"]
    for b in rows:
        b["atr"] = 0
    assert not run(rows, "M1", cfg, "dbscan")["zones"]
    assert not run([], "M1", cfg, "dbscan")["zones"]


def test_dbscan_core_and_chain_split():
    points = [
        dict(price=p, index=i, atr=1) for i, p in enumerate([1, 1.4, 1.8, 2.2, 2.6, 10])
    ]
    options = Policy(epsilon=0.51, width=1.15, touches=3)
    groups = cluster(points, options, "dbscan")
    assert [len(g) for g in groups] == [3]
    assert not cluster(points, options, "distance")
    assert all(g[-1]["price"] - g[0]["price"] <= 0.85 for g in groups)
    assert cluster(points[:2], options, "dbscan") == []


def test_departure_and_width():
    rows = sample(10)
    p = [x for x in swings(rows, "M1", cfg) if x["role"] == "resistance"]
    z = seeds(p, rows, cfg)
    assert z["lower"] == pytest.approx(101.95) and z["upper"] == pytest.approx(102.35)
    assert z["width"] <= cfg.width
    assert seeds(p, [bar(i, 102) for i in range(10)], cfg) is None


def zone():
    z = run(sample(8), "M1", cfg, "dbscan")["zones"][0]
    assert z["role"] == "resistance"
    return z


def test_touch_wick_and_rearm():
    z = zone()
    assert advance(z, 8, bar(8, 102), cfg)
    for i in (9, 10):
        assert advance(z, i, bar(i, 101, 100, 103), cfg) is None
    assert len(z["reactions"]) == 3 and z["state"] == "Rejected"
    advance(z, 11, bar(11, 100), cfg)
    assert advance(z, 12, bar(12, 102), cfg)
    assert len(z["reactions"]) == 4


@pytest.mark.parametrize("direction", [1, -1])
def test_break_retest_role(direction):
    z = zone()
    if direction < 0:
        z["role"] = "support"
    for i in (8, 9, 10):
        advance(z, i, bar(i, 102 + direction * 2), cfg)
    assert z["state"] == "Retest pending"
    advance(z, 11, bar(11, 102.1), cfg)
    assert z["state"] == "Retested"
    advance(z, 12, bar(12, 102 + direction), cfg)
    assert z["state"] == "Role reversed" and z["role"] == (
        "support" if direction == 1 else "resistance"
    )
    assert all("candle" in e and e["invalidation"] for e in z["events"])


def test_failure_and_expiry():
    z = zone()
    advance(z, 8, bar(8, 104), cfg)
    advance(z, 9, bar(9, 101), cfg)
    assert z["events"][-1]["reason"] == "Failed breakout"
    advance(z, 150, bar(150, 100), cfg)
    assert z["state"] == "Expired"
    z = zone()
    for i in (8, 9):
        advance(z, i, bar(i, 104), cfg)
    advance(z, 10, bar(10, 100), cfg)
    assert z["state"] == "Invalidated"


def test_confluence_not_additive():
    z = zone()
    peer = dict(z, frame="H4", id="higher")
    s = score(z, [z, peer, peer], 7, 1, cfg)
    assert s["frames"] == ["M1", "H4"] and s["touches"] == 2
    assert s["components"]["timeframe"] == 1 and 0 <= s["score"] <= 100
    ranked = nearest([s, dict(s, id="higher")], 101, 1, cfg)
    assert len(ranked["resistance"]) == 1 and not ranked["support"]
    assert references(sample(10), None, cfg)["rolling"] is None


@pytest.mark.parametrize("method", ["distance", "dbscan"])
def test_immutable_confirmations(method):
    before = run(sample(32), "M1", cfg, method)
    original = deepcopy(before)
    after = run(sample(80), "M1", cfg, method)
    assert before == original and before["zones"]
    for z in before["zones"]:
        later = next(r for r in after["zones"] if r["id"] == z["id"])
        assert [e for e in later["events"] if e["time"] <= 32 * 60] == z["events"]
        assert (later["lower"], later["upper"]) == (z["lower"], z["upper"])


def test_outcome_isolation_and_censoring():
    t = dict(
        index=0,
        time=60,
        zone="a",
        role="support",
        lower=99,
        upper=101,
        close=100,
        atr=1,
    )
    r = evaluate([bar(0, 100), bar(1, 98), bar(2, 100)], [t, t], cfg, 2)
    assert (
        r["resolved"] == 1
        and r["skipped"] == 1
        and r["outcomes"]["failed"]["rate"] == 1
    )
    r = evaluate([bar(0, 100)], [t], cfg)
    assert r["unresolved"] == 1 and r["outcomes"]["breakout"]["rate"] is None
