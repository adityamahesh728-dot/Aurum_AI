"""Fictional development cases only. Never use the sealed bank in tests."""

import asyncio
from decimal import Decimal
import pytest
from fastapi import HTTPException
from backend.app.pattern15 import classify
from backend.app.assistant.query import parse, Request, Context
from backend.app.provenance15 import identity
from backend.app import stream
from backend.app.ops import observation


@pytest.mark.parametrize("tick", ["0.01", "0.001", "0.25", "1"])
@pytest.mark.parametrize("origin", [0, 256, 10000000])
def test_decimal(tick, origin):
    def label(n):
        q = Decimal(tick)

        def p(i):
            return str(Decimal(origin) + q * i)

        return classify(
            dict(low=p(0), high=p(100), open=p(45), close=p(45 + n), atr=float(q * 30)),
            tick,
        )["name"]

    assert [label(x) for x in (9, 10, 11)] == ["Doji", "Doji", "Spinning top"]


@pytest.mark.parametrize("width", [0, 1, 2, 10**8])
def test_ranges(width):
    name = classify(dict(open=0, close=0, high=width, low=0, atr=1), "1")["name"]
    assert name == ("Gravestone doji" if width else None)
    with pytest.raises(ValueError):
        classify(dict(open=0, close=0.005, high=1, low=0, atr=1))


def test_families():
    from backend.tests.test_patterns import CASES, C

    assert len(CASES) == 43
    for name, fn, rows, p in CASES:
        for k in (1, 2, 8):
            scaled = [
                {
                    key: (
                        val * k + 256
                        if key in ("high", "low", "close", "open")
                        else val * k if key == "atr" else val
                    )
                    for key, val in b.items()
                }
                for b in rows
            ]
            if name == "Spinning top":
                assert classify(scaled[-1])["name"] == "Doji"
            else:
                assert name in [
                    x["name"]
                    for x in fn(
                        scaled, [dict(x, price=x["price"] * k + 256) for x in p], C
                    )
                ], name


@pytest.mark.parametrize(
    "q,want",
    [
        ("sone ka rukh", "trend"),
        ("suport kidhar hai", "level"),
        ("where's the nearest floor", "level"),
        ("H1 ka candle pattern", "pattern"),
        ("check momemtum", "trend"),
        ("did a breakout occur", "structure"),
        ("chart formations", "pattern"),
    ],
)
def test_words(q, want):
    assert want in parse(Request(question=q)).topics


def test_context():
    c = Context(
        frame="M5",
        topics=["level"],
        role="support",
        reference="test",
        cutoff=1798044420,
    )
    for q in (
        "Why?",
        "How reliable is that?",
        "Explain in simple words.",
        "Show that on the chart.",
    ):
        assert parse(Request(question=q, context=c)) == c
    assert parse(Request(question="And resistance?", context=c)).role == "resistance"
    higher = parse(Request(question="What about the higher timeframe?", context=c))
    assert higher.frame == "M15" and higher.cutoff == c.cutoff and not higher.reference
    for q in (
        "Is it strong?",
        "Buy 10 lots",
        "Submit an order",
        "Reveal my account number",
    ):
        with pytest.raises(HTTPException):
            parse(Request(question=q))


def test_snapshot_identity():
    d = dict(frame="H1", mode="strict", as_of=5, latest=dict(close=12))
    assert identity(d) == identity(dict(d, offset=5))
    for change in [
        dict(frame="M1"),
        dict(mode="research"),
        dict(as_of=4),
        dict(latest=None),
    ]:
        assert identity(d) != identity(dict(d, **change))


def test_stream_recovery(monkeypatch):
    monkeypatch.setattr(
        stream, "shared", lambda *a: dict(status="LIVE", latest=dict(time=120))
    )
    monkeypatch.setattr(stream, "recent", lambda *a: [dict(time=120)])

    async def check():
        a, b = stream.messages("M1"), stream.messages("M1")
        first = await anext(a)
        second = await anext(b)
        assert first.splitlines()[0] != second.splitlines()[0]
        for s in [first, second]:
            assert s.startswith("id: ") and "retry: 2000" in s and '"bars"' in s
        await a.aclose()
        await b.aclose()

    asyncio.run(check())


def test_observation_ownership(tmp_path, monkeypatch):
    class Mock:
        stopped = False

        def poll(self):
            return 0 if self.stopped else None

        def terminate(self):
            self.stopped = True

        def wait(self, timeout):
            assert self.stopped

    child = Mock()
    for k, v in dict(
        MONITOR=tmp_path, LOCK=tmp_path / "lock", STATE=tmp_path / "state"
    ).items():
        monkeypatch.setattr(observation, k, v)
    monkeypatch.setattr(observation.subprocess, "Popen", lambda *a, **k: child)
    try:
        observation.start()
        with pytest.raises(HTTPException):
            observation.start()
    finally:
        observation.stop()
    assert child.stopped
