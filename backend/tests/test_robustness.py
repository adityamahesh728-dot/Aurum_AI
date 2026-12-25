"""Synthetic execution and frozen-design invariants. No broker connections."""

import hashlib, json
from pathlib import Path
import pytest
from backend.app.robustness import source, stats, variants, api
from backend.app.backtesting.execution import Config, simulate
from backend.app.backtesting.replay import guard
from backend.app.history_policy import LEFT
from backend.app.storage import ROOT


def bars(n=32):
    return [
        dict(
            time=i * 60,
            end=i * 60 + 60,
            seq=0,
            open=100.0,
            high=100.2,
            low=99.9,
            close=100.0,
            atr=1.0,
            atr_pct=45.0,
        )
        for i in range(n)
    ]


def signal(i=0, side=1, score=60):
    return dict(
        i=i,
        at=(i + 1) * 60,
        available=(i + 1) * 60,
        segment=0,
        regime="Bullish trend",
        values=dict(
            median=0.15, atr=3.0, room=2, higher=[1], adx=27, slope20=0.1, structure=1
        ),
        row=dict(
            id="pull",
            reference=100.0,
            side=side,
            invalidation=100.0 - side,
            score=score,
            linked="test",
            group="test",
            scenario=dict(structuralTarget=100.0 + side * 3),
        ),
    )


def test_entry_and_same_path():
    b = bars()
    b[1].update(high=102.2, close=100.1)
    zero = simulate(signal(), b, {}, "A", "gross", Config(hold=1))
    actual = simulate(signal(), b, {}, "A", "reference", Config(hold=1))
    assert zero["target"] == 102 and zero["grossR"] == 2
    assert actual["target"] == 102.51 and actual["reason"] == "timeout"
    assert actual["grossR"] == pytest.approx(0.10 / 1.17)
    assert actual["net"] == pytest.approx(-0.17)
    a = stats.attribution([actual], b)
    assert a["spreadR"] == pytest.approx(0.15 / 1.17)
    assert a["commissionR"] == pytest.approx(0.08 / 1.17)
    assert a["slipR"] == pytest.approx(0.04 / 1.17)
    assert a["convertedFraction"] == 1


@pytest.mark.parametrize("frame,step", [("M1", 1), ("M5", 5), ("M15", 15)])
def test_elapsed(frame, step):
    for t in (30, 60, 120, 240, 480, 720, 1440):
        assert variants.horizon(frame, t).hold * step == t
    with pytest.raises(ValueError):
        variants.horizon(frame, 45)
    b = bars()
    v = simulate(signal(), b, {}, "A", "reference", variants.horizon("M1", 30))
    assert v["exitTime"] - v["entryTime"] == 1800
    b[10]["seq"] = 1
    assert (
        simulate(signal(), b, {}, "A", "reference", variants.horizon("M1", 30))["state"]
        == "censored"
    )


@pytest.mark.parametrize("side", [1, -1])
@pytest.mark.parametrize("pct", [0.1, 0.25, 0.5, 0.75, 1])
def test_percent(side, pct):
    b = bars()
    s = variants.percent_signals([signal(side=side)], b, pct, "reference")[0]
    r = simulate(s, b, {}, "D", "reference", Config())
    assert 0 <= side * (r["target"] - r["entry"] * (1 + side * pct / 100)) < 0.010001
    if pct == 1:
        legacy = simulate(signal(side=side), b, {}, "C", "reference", Config())
        assert legacy["R"] == r["R"] and legacy["target"] == r["target"]


def test_gap_ambiguity_and_trailing():
    b = bars()
    b[1].update(high=104, low=98)
    r = simulate(signal(), b, {}, "A", "gross", Config())
    assert (r["R"], r["upperR"]) == (-1, 2)
    b[1].update(high=101, low=99.1, close=101)
    b[2].update(open=98, low=97)
    v = simulate(signal(), b, {}, "E", "gross", Config())
    assert v["trail"] == [(120, 100.0)] and v["reason"] == "gap stop" and v["R"] == -2


def test_commitment_conflict_exposure_and_equity():
    q = [signal(), signal(side=-1, score=80), signal(1), signal(8), signal(9)]
    b = bars()
    r, s = variants.portfolio(q, b, {}, 0)
    assert s["simultaneous"] == 1 and s["occupied or cooling"] == 2
    assert [(v["index"], v["side"]) for v in r] == [(0, -1), (8, 1)]
    assert stats.metrics(r, len(b))["exposure"] == 0.5
    curve = variants.equity(r, b)
    assert (
        curve[7][1] == 0
        and curve[8][1] == r[0]["R"]
        and curve[-1][1] == sum(x["R"] for x in r)
    )
    assert variants.portfolio(q, b, {}, 1)[0][-1]["index"] == 9
    b[1].update(open=103, high=104)
    assert variants.portfolio(q, b, {}, 0)[0][0]["side"] == -1


def test_bootstrap_and_evidence():
    t = [dict(R=1 if i % 3 else -1, seq=i // 3) for i in range(60)]
    assert not stats.interval(t[:25])
    assert stats.interval(t, width=2) == stats.interval(t, width=2)
    assert "factor" in stats.interval(t)
    assert stats.category({"ci": {}}) == "INSUFFICIENT DATA"
    m = dict(
        ci={"expectancy": [0.01, 0.2]},
        grossR=5,
        total=1,
        closed=200,
        sequences=20,
        positiveSequences=15,
    )
    assert stats.category(m, -1) == "COST SENSITIVE"
    assert stats.category(m, 1) == "RESEARCH CANDIDATE"
    assert stats.category(m, 1, True) == "AWAITING FORWARD VALIDATION"


def test_causal_filter():
    a, b = signal(), signal(1)
    assert not variants.screen([a], [0], 0)  # 0.15 / 1 exceeds 10%
    for candidate in (a, b):
        candidate["row"]["invalidation"] = 98.0
    for k in range(9):
        assert variants.screen([a], [0], k) == [a]
        assert variants.screen([a, b], [0, 4], k)[0] == a
    assert len(variants.screen([a, b], [0, 0], 8)) == 1
    assert variants.screen([b], [4], 7) == []


def test_frozen_protocol():
    raw = (ROOT / "ROBUSTNESS_PROTOCOL.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == source.PIN
    p = json.loads(raw)
    assert p["mode"] == "strict" and p["code"] == source.build_id()
    assert 0.05 / (p["budget"] * 30) < 0.000012
    with pytest.raises(ValueError):
        guard(int(LEFT.timestamp()), p["end"])
    for path in Path(source.__file__).parent.glob("*.py"):
        assert ".ml" not in path.read_text() and "shadow84" not in path.read_text()


def test_mixed_inputs_rejected(monkeypatch):
    monkeypatch.setattr(source, "load", lambda p: dict(mode="research"))
    with pytest.raises(ValueError):
        source.archive({})
    assert dict(api.flat(dict(ci={"x": [1, 2]}, equity=[1]))) == {"ci.x": "[1, 2]"}


def test_budget_and_no_selection():
    p = json.loads((ROOT / "ROBUSTNESS_PROTOCOL.json").read_bytes())
    assert p["selection"].startswith("None.")
    assert len(p["filters"]) == 9 and len(p["minutes"]) == 7 and len(p["percent"]) == 5
    assert 3 * (5 + 2 + 1 + 7 + 2 * 5 + 9 + 2) + 5 <= p["budget"]


def test_largest_winner_sensitivity_keeps_losses():
    rows = [
        dict(state="resolved", R=v, seq=0, exitTime=i)
        for i, v in enumerate([-3.0, 1.0, 4.0, 2.0, -1.0])
    ]
    x = stats.concentration(rows)
    assert x["withoutOne"] == -1 and x["withoutFive"] == -4
    assert x["sequenceR"]["0"] == 3 and len(rows) == 5


def test_portfolio_censored_does_not_book_cash():
    b = bars(3)
    rows, _ = variants.portfolio([signal()], b, {}, 0)
    assert rows[0]["state"] == "censored"
    assert all(y == 0 for _, y in variants.equity(rows, b))


def test_bootstrap_pairing_and_missing_profit_factor():
    rows = [
        dict(
            state="resolved",
            R=1.0,
            seq=i // 4,
            exitTime=i,
            confirmation=i,
            side=1,
            strategy="test",
        )
        for i in range(40)
    ]
    assert "factor" not in stats.interval(rows)
    b = stats.paired(rows, rows)
    assert b["pairs"] == 40 and b["pairedCI"] == [0.0, 0.0]


def test_over_budget_stops_before_data(monkeypatch):
    from backend.app.robustness import study

    monkeypatch.setattr(
        study,
        "protocol",
        lambda: dict(evidence=["M1"], minutes=[60], percent=[1], filters=[], budget=1),
    )
    monkeypatch.setattr(
        study, "archive", lambda _: pytest.fail("Archive opened before budget approval")
    )
    with pytest.raises(ValueError, match="Experiment limit"):
        study.main()


def test_export_preserves_frames_and_unknowns(monkeypatch):
    import csv, io

    q = dict(version="synthetic")
    d = dict(
        rules={"gap": dict(total=-1, ci={"expectancy": [-2, 1]})},
        holds={},
        holdRules={},
        exits={},
        targets={},
        filters={},
        cuts={},
        portfolio={},
        stability={},
        baseline={},
        paired={},
        block2={},
    )
    monkeypatch.setattr(api, "report", lambda: dict(protocol=q, reports={"M5": d}))
    first = next(csv.DictReader(io.StringIO(api.export().body.decode())))
    assert first["total"] == "-1" and first["cell"] == "gap" and first["frame"] == "M5"
