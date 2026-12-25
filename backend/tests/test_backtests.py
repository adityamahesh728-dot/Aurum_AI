"""Hand calculated synthetic bars only. No market connection."""

from copy import deepcopy
import pytest
from backend.app.backtesting.execution import Config, simulate, run, grid
from backend.app.backtesting.engine import evaluate, children
from backend.app.backtesting.statistics import path, metrics, uncertainty, walk
from backend.app.backtesting.jobs import Request
from backend.app.backtesting.replay import guard, materialize
from backend.app.history_policy import LEFT


def bar(n, price=100):
    return dict(
        seq=0,
        time=60 * n,
        end=60 * n + 60,
        open=price,
        close=price,
        high=price + 0.2,
        low=price - 0.2,
        atr=1.0,
        atr_pct=50,
    )


def signal(s=1, i=0):
    return dict(
        at=(i + 1) * 60,
        available=(i + 1) * 60,
        i=i,
        regime="fixture",
        values=dict(median=0.15),
        row=dict(
            id="pull",
            side=s,
            reference=100,
            invalidation=100 - s,
            score=80,
            scenario=dict(structuralTarget=100 + s * 3),
        ),
    )


def result(b, side=1, m="A", c="gross", hold=1, lower=None):
    return simulate(signal(side), [bar(0), *b], lower or {}, m, c, Config(hold=hold))


@pytest.mark.parametrize("s", [1, -1])
def test_book_and_charges(s):
    r = result([bar(1, 100.3)], s, c="reference")
    assert r["entryTime"] == 60
    assert r["entry"] == (100.47 if s > 0 else 100.28)
    assert r["exitPrice"] == (100.28 if s > 0 else 100.47)
    assert r["gross"] == 0 and r["net"] == pytest.approx(-0.27)
    assert r["charges"] == pytest.approx(0.15 + 2 * 0.02 + 0.08)
    assert result([bar(1)], s, c="adverse")["net"] == pytest.approx(-0.5)


@pytest.mark.parametrize("m", list("ABCDE"))
@pytest.mark.parametrize("s", [1, -1])
def test_exits(m, s):
    r = result([bar(1)], s, m)
    assert r["target"] == (
        {"A": 100 + 2 * s, "B": 100 + 2 * s, "C": 100 + s, "D": 100 + 3 * s, "E": None}[
            m
        ]
    )
    assert r["stop"] == 100 - s and r["reason"] == "timeout"


def test_delayed_entry_and_clock():
    x = signal()
    x["available"] = 61
    bars = [bar(0), bar(1), bar(2, 100.3)]
    assert simulate(x, bars, {}, "A", "gross", Config())["state"] == "excluded"
    assert (
        simulate(x, bars, {}, "A", "gross", Config(delay=1, hold=1))["entry"] == 100.3
    )
    bars[1]["close"] = 98
    assert simulate(x, bars, {}, "A", "gross", Config(delay=1))["state"] == "excluded"


@pytest.mark.parametrize("s", [1, -1])
def test_gap(s):
    r = result([bar(1), bar(2, 100 - s * 3)], s, hold=2)
    assert r["reason"] == "gap stop" and r["R"] == -3
    q = result([bar(1), bar(2, 100 + s * 4)], s, hold=2)
    assert q["reason"] == "gap target" and q["R"] == 4


def test_ordering():
    parent = dict(bar(1), high=103, low=98)
    r = result([parent])
    assert r["state"] == "ambiguous" and r["R"] == -1 and r["upperR"] == 2
    first = dict(bar(1), end=90, high=103)
    last = dict(bar(1), time=90, low=98)
    assert result([parent], lower={60: [first, last]})["R"] == 2
    assert result([parent], lower={60: [last]})["state"] == "ambiguous"


def test_trailing():
    x = dict(bar(1), close=101, high=101, low=99.5)
    r = result([x, bar(2, 99.8)], m="E", hold=2)
    assert r["trail"] == [(120, 100)] and r["reason"] == "gap stop"
    assert r["exitTime"] == 180


def test_censoring():
    assert result([])["state"] == "unresolved"
    assert result([bar(1)], hold=2)["state"] == "censored"
    assert result([dict(bar(1), seq=2)])["state"] == "censored"


def test_overlap():
    bars = [bar(i) for i in range(8)]
    q = Config(hold=3)
    r = run([signal(), signal(), signal(i=1), signal(i=3)], bars, {}, "A", "gross", q)
    assert [x["reason"] for x in r] == ["timeout", "overlap", "timeout"]
    assert (
        run([signal(), signal(-1)], bars, {}, "A", "gross", q, True)[1]["reason"]
        == "direction conflict"
    )


def test_equity():
    p = path([2, -1, -2, 1, 3])
    assert (p["drawdown"], p["duration"], p["total"], p["losingStreak"]) == (3, 3, 3, 2)
    r = result([dict(bar(1), high=102)])
    l = result([dict(bar(1), low=99)])
    assert metrics([r], 3)["profitFactor"] is None
    m = metrics([r, l], 3)
    assert m["profitFactor"] == 2 and m["expectancy"] == 0.5 and m["sharpe"] is None
    assert metrics([], 0)["expectancy"] is None


def test_mc():
    rows = [
        dict(result([dict(bar(1), low=99 if i % 2 else 100, high=101)]), seq=i // 3)
        for i in range(60)
    ]
    assert "intervals" not in uncertainty(rows[:20])
    assert uncertainty(rows, reps=50) == uncertainty(rows, reps=50)
    assert grid(1.011, 1, 0.01) == 1.02 and grid(1.011, -1, 0.01) == 1.01


def test_permissions():
    with pytest.raises(ValueError):
        guard(int(LEFT.timestamp()) - 60, int(LEFT.timestamp()) + 60)
    for bad in (
        dict(frame="D1"),
        dict(fee=0),
        dict(mode="mixed"),
        dict(end=2000000000),
    ):
        with pytest.raises(ValueError):
            Request(**bad)
    assert Request(mode="research").mode != "strict"


def test_prefix_and_mode_cache(tmp_path, monkeypatch):
    from backend.app.backtesting import replay

    monkeypatch.setattr(replay, "BASE", tmp_path)
    rows = [
        dict(
            time=i * 60,
            end=i * 60 + 60,
            open=100 + i % 6,
            high=102 + i % 6,
            low=99 + i % 6,
            close=101 + i % 6,
            tick_volume=15,
            spread=12,
        )
        for i in range(85)
    ]
    a = materialize(rows[:70], "M1", "strict", "fixture")
    rows[-1]["high"] = 10000
    b = materialize(rows, "M1", "strict", "fixture")
    import json

    assert json.dumps(a, sort_keys=True) == json.dumps(b[:70], sort_keys=True)
    materialize(rows[:70], "M1", "research", "fixture")
    assert len(list((tmp_path / "prefix").glob("*/*"))) == 3


def test_forward_boundary():
    from backend.app.backtesting import execution
    from pathlib import Path

    for file in Path(execution.__file__).parent.glob("*.py"):
        assert ".ml" not in file.read_text() and "shadow84" not in file.read_text()


def test_purge_and_reproducibility():
    bars = [dict(bar(i), seq=i // 10) for i in range(50)]
    rows = run(
        [signal(i=i) for i in (1, 17, 28, 31, 41)],
        bars,
        {},
        "A",
        "gross",
        Config(hold=2),
    )
    folds = walk(rows, bars, 2)
    assert len(folds) == 2 and folds[0]["purged"] == 1
    assert folds[0]["test"]["signals"] == 1
    assert folds[1]["test"]["signals"] == 1


def test_account_baseline_and_filter():
    x = dict(signals=[signal()], bars=[bar(0), bar(1)])
    d = evaluate(x, {}, Config(hold=1, account_units=50))
    assert d["summary"]["account"][0] == pytest.approx(50 + d["summary"]["total"])
    assert d["baseline"]["closed"] == 1 and len(d["scenarios"]) == 5
    assert evaluate(x, {}, Config(), side=-1)["ledger"] == []


def test_csv_and_trade_boundaries(tmp_path, monkeypatch):
    from backend.app.backtesting import api
    from fastapi import HTTPException
    from backend.app.backtesting.replay import save

    monkeypatch.setattr(api, "RUNS", tmp_path)
    token = "1" * 32
    save(
        tmp_path / token / "report",
        dict(ledger=[dict(index=0, last=1, strategy="pull", side=1, state="resolved")]),
    )
    save(
        tmp_path / token / "evidence",
        dict(signals=[signal()], bars=[bar(0), bar(1), bar(2)]),
    )
    assert len(api.inspect(token, 0)["bars"]) == 2
    assert b"resolved" in api.export(token).body
    with pytest.raises(HTTPException):
        api.directory("../")
    with pytest.raises(HTTPException):
        api.inspect(token, -1)
