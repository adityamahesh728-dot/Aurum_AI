"""Synthetic fixtures only, independent of the prospective protocol."""

from dataclasses import FrozenInstanceError
from datetime import datetime, UTC
from zoneinfo import ZoneInfo
import sqlite3
import pytest
from fastapi import HTTPException
from backend.app.strategies.registry import REGISTRY, P
from backend.app.strategies.scoring import evaluate, OK, BLOCK
from backend.app.strategies.context import observe
from backend.app.strategies.lifecycle import advance, ledger
from backend.app.strategies import api, session
from backend.app.sessions import Calendar
from backend.app.history_policy import LEFT, SERVER


def ready(rule, s):
    return dict(
        side=s,
        risks=[],
        checks={
            t: True
            for t in (
                *rule.geometry,
                *rule.confirmation,
                rule.optional,
                "Positive impulse",
            )
        },
        structure=s,
        higher=True,
        regime=(
            "Range-bound"
            if rule.family == "Mean reversion"
            else ("Bullish trend" if s > 0 else "Bearish trend")
        ),
        links={},
        edges={},
        stops={},
        stop=100 - s,
        price=100,
        atr=1,
        spread=0.1,
        room=2,
        values=dict(atr_pct=50),
    )


@pytest.mark.parametrize("rule", REGISTRY, ids=lambda r: r.id)
@pytest.mark.parametrize("s", [1, -1])
def test_signed_gates_and_lifecycle(rule, s):
    x = ready(rule, s)
    row = evaluate(rule, x)
    assert row["status"] == OK and row["score"] == 100
    assert (
        row["scenario"]["grossR"] == 2
        and row["scenario"]["spreadAdjustedDistance"] == 1.9
    )
    assert row["scenario"]["underlyingOnePercent"] == 100 + s
    first = advance(None, row, 60, 60)
    assert advance(first, row, 120, 60)["setup"] == first["setup"]
    assert advance(first, row, 540, 60)["status"] == "Expired"
    assert (
        advance(first, dict(row, reference=100 - 2 * s), 120, 60)["invalidated"] == 120
    )
    for name in (*rule.geometry, *rule.confirmation):
        for v in (False, None):
            y = dict(x, checks={**x["checks"], name: v})
            assert evaluate(rule, y)["status"] != OK
    for change in (
        dict(higher=False),
        dict(structure=-s),
        dict(room=0.1),
        dict(regime="Conflicting evidence"),
        dict(risks=["Stale"]),
    ):
        assert evaluate(rule, {**x, **change})["scenario"] is None
    with pytest.raises(FrozenInstanceError):
        rule.version = "changed"


def sample():
    rows = [
        dict(
            time=i * 60,
            end=i * 60 + 60,
            open=100,
            close=100,
            high=101 if i in (20, 30) else 100.5,
            low=99,
            atr=1,
            adx=25,
            rsi=52,
            histogram=0.2,
            ema20=100,
            ema50=99,
            slope20=0.1,
            relative_volume=1,
            upper=102,
            lower=98,
            sma20=100,
            atr_pct=50,
        )
        for i in range(40)
    ]
    d = dict(
        frame="M1",
        matrix=[
            dict(frame="M1", direction=1, transition=False, sequence=["HH"], late=False)
        ],
        as_of=2400,
        status="HISTORICAL",
        levels=[],
        broker_zone="Europe/Helsinki",
        spread_median=0.1,
    )
    return d, dict(rows=rows, spreads=[10], events=[], areas=[], patterns=[], total=40)


def test_raw_wick_retest_failure_and_risk():
    d, e = sample()
    b, p = e["rows"][-1], e["rows"][-2]
    b.update(high=102, close=101)
    assert observe(d, e, 1)["values"]["wickOnly"]
    b.update(close=101.5)
    assert observe(d, e, 1)["checks"]["Range close"]
    p.update(high=102, close=101.5)
    b.update(low=100.95, open=101.2)
    x = observe(d, e, 1)
    assert evaluate(REGISTRY[3], x)["status"] == OK
    assert evaluate(REGISTRY[-1], x)["status"] == BLOCK
    b.update(close=100, low=99)
    assert evaluate(REGISTRY[3], observe(d, e, 1))["status"] == "Invalidated"
    b.update(atr_pct=99, relative_volume=0.01)
    d.update(status="DELAYED", quote=dict(spread=1))
    assert len(observe(d, e, 1)["risks"]) == 4
    d.update(as_of=2300)
    with pytest.raises(ValueError):
        observe(d, e, 1)


@pytest.mark.parametrize(
    "city,date,hour",
    [
        ("London", "2026-04-02", 7),
        ("London", "2026-12-02", 8),
        ("New York", "2026-04-02", 13.5),
        ("New York", "2026-12-02", 14.5),
    ],
)
def test_opening_dst_and_interruption(monkeypatch, city, date, hour):
    start = int(
        datetime.fromisoformat(date).replace(tzinfo=UTC).timestamp() + hour * 3600
    )
    bars = [
        dict(time=t, end=t + 300, high=101, low=99)
        for t in range(start, start + 2100, 300)
    ]
    cal = Calendar(ZoneInfo("Europe/Helsinki"), {}, {date: [[0, 1440]]})
    monkeypatch.setattr(session, "calendar", lambda: cal)
    monkeypatch.setenv("AURUM_VERIFIED_SESSION_DAYS",date)
    assert session.opening(bars, "M5", "Europe/Helsinki", city, 1) == 101
    assert session.opening(bars[1:], "M5", "Europe/Helsinki", city, 1) is None
    monkeypatch.delenv("AURUM_VERIFIED_SESSION_DAYS")
    assert session.opening(bars, "M5", "Europe/Helsinki", city, 1) is None


def test_immutable_streams(tmp_path):
    r = REGISTRY[0]
    row = evaluate(r, ready(r, 1))
    path = tmp_path / "test.sqlite"

    def record(t, mode="strict", finger="v", save=True):
        return ledger(mode, t, 60, [row], dict(fingerprint=finger), save, path)

    assert record(60)[0]["available"] > 60
    assert len(record(60)) == 1
    assert not record(60, "research", save=False)
    with pytest.raises(ValueError):
        record(60, finger="conflict")
    record(120)
    assert len(record(60, save=False)) == 1
    with pytest.raises(ValueError):
        record(60)
    with sqlite3.connect(path) as db:
        for sql in ("DELETE FROM scans", "UPDATE scans SET stamp=5"):
            with pytest.raises(sqlite3.IntegrityError):
                db.execute(sql)


def test_holdout_and_frozen_isolation(monkeypatch):
    from backend.app import intelligence

    monkeypatch.setattr(intelligence, "broker", lambda: SERVER)
    monkeypatch.setattr(
        intelligence, "load_states", lambda *a, **k: pytest.fail("Protected read")
    )
    with pytest.raises(HTTPException) as exc:
        api.scan("M15", "strict", int(LEFT.timestamp()) + 60)
    assert exc.value.status_code == 422
    from pathlib import Path

    for source in Path(api.__file__).parent.glob("*.py"):
        assert (
            "import shadow" not in source.read_text()
            and ".ml" not in source.read_text()
        )


def test_replay_prefix_mutation(monkeypatch, tmp_path):
    d, e = sample()
    future = dict(e["rows"][-1], time=2400, end=2460)
    rows = e["rows"] + [future]

    def assemble(frame, mode, t, evidence):
        prefix = [r for r in rows if r["end"] <= t]
        evidence.update(e, rows=prefix)
        return dict(
            d,
            latest=prefix[-1],
            bars=prefix,
            warnings=[],
            matrix=[dict(d["matrix"][0], last=t, technical={})],
        )

    monkeypatch.setattr(api, "assemble", assemble)
    monkeypatch.setattr(api, "broker", lambda: "fixture")
    monkeypatch.setattr(
        api, "ledger", lambda *a: ledger(*a, path=tmp_path / "fixture.sqlite")
    )
    a = api.scan("M1", "strict", 2400, True)
    future["close"] = 999
    assert a == api.scan("M1", "strict", 2400)
    assert not api.scan("M1", "research", 2400)["timeline"]
    assert len(a["rows"]) == 30


@pytest.mark.parametrize("rule", REGISTRY, ids=lambda r: r.id)
def test_context_to_decision(rule, monkeypatch):
    """Synthetic phase 3–6 outputs and signed OHLC checks through real adapters."""
    d, e = sample()
    rows = e["rows"]
    b, p = rows[-1], rows[-2]
    b.update(close=101.5, open=100.5, high=101.8, low=100)
    k = rule.id
    if k == "retest":
        p.update(high=102, close=101.4)
        b.update(low=100.95, open=101)
    if k in ("range", "triangle"):
        rows[18]["low"] = 96
    if k == "reject":
        d["levels"] = [
            dict(
                role="support",
                lower=99.8,
                upper=100.2,
                confirmed=1800,
                state="Active",
                touches=3,
                distance=1.3,
                id="band",
            )
        ]
    if k in ("double", "triangle"):
        e["patterns"] = [
            dict(
                name="Double Bottom" if k == "double" else "Ascending Triangle",
                detected=2220,
                confirmation=2400,
                direction=1,
                id="pattern",
                break_level=101,
            )
        ]
    if k == "shift":
        e["events"] = [
            dict(kind=label, side=1, id=label, level=101, at=t)
            for label, t in [("CHoCH", 2280), ("BOS", 2400)]
        ]
    if k == "bands":
        b.update(adx=15, close=99.8, open=99, low=98.9, high=100)
        p.update(close=98.9, lower=99, low=98.8)
    if k == "sweep":
        e["events"] = [
            dict(
                kind="Sweep",
                side=1,
                id="s",
                at=2280,
                original_penetration=0.2,
                close_side=-0.3,
                level=100,
            ),
            dict(kind="Sweep displacement", side=1, at=2340, parent="s"),
            dict(kind="BOS", side=1, at=2400),
        ]
    if k in ("gap", "block"):
        e["areas"] = [
            dict(
                kind="FVG" if k == "gap" else "Block",
                side=1,
                born=30,
                inside=True,
                visits=1,
                fill=0.2,
                mid=100.2,
                id="area",
                low=99.8,
                high=100.6,
            )
        ]
    if rule.family == "Session":
        monkeypatch.setattr("backend.app.strategies.context.opening", lambda *args: 101)
    result = evaluate(rule, observe(d, e, 1))
    assert result["status"] == OK, result
    d.update(status="DISCONNECTED", quote=None)
    assert evaluate(rule, observe(d, e, 1))["status"] == BLOCK
