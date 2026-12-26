"""Fictional observations only. No market connections or trained models."""

import asyncio, time
import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from backend.app.agents import tools
from backend.app.agents.engine import (
    Orchestrator as Run,
    Critic,
    Request,
    R,
    St,
    Call,
    Message,
)
from backend.app.agents.policies import Technical


def run(text="What is the current spread?", **ctx):
    return asyncio.run(Run(Request(question=text, context=ctx)).run())


@pytest.fixture(autouse=True)
def fixture(monkeypatch):
    stamp = int(time.time()) - 1

    def repeat(c, roles, only):
        t = c.cutoff or stamp
        body = dict(
            quality=dict(last=t, late=False, missing=[], median=1, warnings=[]),
            trend=dict(trend="Bearish", strength="Weak", adx=12),
            momentum=dict(momentum="Positive", rsi=53),
            volatility=dict(atr=1, regime="Uncertain"),
            frames={
                "M15": {"trend": "Bearish", "last": t},
                "M5": {"trend": "Bullish", "last": t},
            },
            levels={
                "zones": [
                    dict(role="support", distance=1, frame="M5", lower=11, upper=12)
                ]
            },
            breaks=dict(direction=1, external=-1, marks=[]),
            liquidity={"sweeps": [{}]},
            patterns={
                "records": [
                    dict(
                        id="x",
                        name="Test",
                        detected=t,
                        state="Confirmed",
                        confirmation=t,
                        direction=1,
                    )
                ]
            },
            geometry={"x": {"anchors": []}},
            events={"history": []},
            rules={
                "checks": [
                    dict(
                        id="test",
                        side=1,
                        name="Test rule",
                        score=75,
                        status="Developing",
                        missing=["trigger"],
                    )
                ]
            },
        )
        if not c.cutoff:
            body["quote"] = dict(
                status="LIVE", age=1, tick=t, connected=True, bid=11, ask=12, spread=1
            )
        body.update(overrides)
        return tools.seal(c, t, "HISTORICAL" if c.cutoff else "LIVE", body)

    overrides = {}
    monkeypatch.setattr(tools, "capture", repeat)
    monkeypatch.setattr(
        tools,
        "research",
        lambda g, f: {
            "lab": {
                "registry": {"baseline": {"accuracy": 0.4}},
                "metrics": {"baseline": {}},
            },
            "progress": {"forward": {"issued": 13}},
            "history": {"costs": {"rules": {}, "protocol": {"end": stamp}}},
        }[g],
    )
    return overrides


def test_quote():
    r = run()
    assert set(r.states) == {R.PLAN, R.RISK, R.CHECK, R.WRITE}
    assert [x.tool for x in r.evidence] == ["quote"] and "1.00" in r.answer
    assert all(
        e.request_id == r.request_id and e.snapshot == r.snapshot for e in r.events
    )


def test_complex():
    r = run(
        "Give me a complete market briefing and explain which strategies currently match."
    )
    assert r.states[R.STRAT] == St.DONE and "not probability" in r.answer
    assert "volatility" in next(x.refs for x in r.findings if x.role == R.TECH)
    assert "geometry" in next(x.refs for x in r.findings if x.role == R.PAT)
    assert "Internal and external" in r.answer
    assert len(r.evidence) == len(set(x.id for x in r.evidence))
    assert all(t.depends or t.role == R.PLAN for t in r.plan)
    assert any(e.kind == "disagreement" for e in r.events)


def test_contradiction():
    r = run("Why is M15 bearish while M5 is bullish?")
    assert "Timeframes disagree" in r.answer and "Momentum opposes" in r.answer


def test_old_quote(fixture):
    fixture["quote"] = dict(
        connected=True,
        age=40,
        status="DELAYED",
        tick=int(time.time()) - 40,
        bid=20,
        ask=25,
        spread=5,
    )
    r = run("What is happening with gold right now?")
    assert (
        r.states[R.RISK] == St.BLOCK
        and "NO TRADE" in r.answer
        and "wide spread" in r.answer
    )
    assert "rules" not in [x.id for x in r.evidence]


def test_research():
    r = run("Is the machine learning model reliable?")
    assert set(r.states) == {R.PLAN, R.ML, R.CHECK, R.WRITE}
    assert "13 origins" in r.answer and "Deployment blocked" in r.answer
    assert not any(x.tool == "quote" for x in r.evidence)


def test_replay():
    t = int(time.time()) - 600
    r = run("Explain the structure and patterns at this timestamp.", cutoff=t)
    assert "Sweep" in r.answer and r.as_of == t
    assert all(
        x.observed <= t and x.id not in ("quote", "costs", "metrics")
        for x in r.evidence
    )


def test_replay_leak(fixture):
    fixture["quote"] = {"spread": 42}
    assert run("Trend?", cutoff=int(time.time()) - 100).reviews[-1].verdict == "BLOCKED"


@pytest.mark.parametrize(
    "text",
    [
        "Model accuracy",
        "historical performance",
        "What is happening now?",
        "place an order",
    ],
)
def test_forbidden(text):
    with pytest.raises(HTTPException):
        run(text, cutoff=int(time.time()) - 600)


def test_missing(fixture):
    fixture["trend"] = {}
    r = run("Explain trend")
    assert "frames" in [e.id for e in r.evidence]
    assert any(e.kind == "failure" for e in r.events)
    assert len(r.events) < 60


def test_dormant(fixture):
    fixture["patterns"] = {"records": []}
    assert run("Any pattern?").states[R.PAT] == St.ABSTAIN


def test_arithmetic(fixture):
    fixture["quote"] = dict(
        status="LIVE",
        age=1,
        connected=True,
        tick=int(time.time()) - 1,
        bid=11,
        ask=12,
        spread=99,
    )
    r = run()
    assert (
        r.reviews[-1].verdict == "BLOCKED" and "99" not in r.answer and not r.evidence
    )


@pytest.mark.parametrize("persistent", [True, False])
def test_critic_repair(monkeypatch, persistent):
    old = Run.execute
    attempts = []

    async def corrupt(self, role):
        await old(self, role)
        if role == R.TECH and (persistent or not attempts):
            attempts.append(1)
            self.findings[role] = self.findings[role].model_copy(
                update={"summary": "ADX 999 · 100% guaranteed"}
            )

    monkeypatch.setattr(Run, "execute", corrupt)
    r = run("Explain ADX")
    assert "999" not in r.answer and r.reviews[0].verdict == "REVISION_REQUIRED"
    assert len(attempts) == (3 if persistent else 1)
    assert r.reviews[-1].verdict == ("BLOCKED" if persistent else "ACCEPTED")


def test_contract():
    c = Run(Request(question="Trend?")).context
    s = tools.seal(c, 1, "OFFLINE", {})
    for key in ("shell", "registry", "quote"):
        with pytest.raises(PermissionError):
            tools.invoke(Call(role=R.TECH, snapshot=s.id, tool=key), s, {})
    with pytest.raises(ValidationError):
        Message(
            request_id="x",
            snapshot="a",
            timestamp=1,
            sender=R.ML,
            recipient=R.TECH,
            kind="request",
            status=St.WAIT,
            payload="o",
        )


def test_isolation():
    a, b = run(), run()
    assert a.request_id != b.request_id and a.events is not b.events


def test_cancel(monkeypatch):
    async def stall(*args):
        await asyncio.Event().wait()

    monkeypatch.setattr(Run, "acquire", stall)

    async def scenario():
        t = asyncio.create_task(Run(Request(question="Explain ADX")).run())
        await asyncio.sleep(0)
        t.cancel()
        with pytest.raises(asyncio.CancelledError):
            await t

    asyncio.run(scenario())


def test_expired_quote_is_not_reused(fixture):
    fixture["quote"] = dict(
        tick=int(time.time()) - 25,
        age=1,
        connected=True,
        status="LIVE",
        bid=10,
        ask=11,
        spread=1,
    )
    assert run().reviews[-1].verdict == "BLOCKED"


def test_wrong_source_frame_requires_revision(monkeypatch):
    original = Run.execute

    async def corrupt(self, role):
        await original(self, role)
        if role == R.TECH:
            obj = self.records[role]["trend"]
            self.records[role]["trend"] = obj.model_copy(update={"frame": "H4"})

    monkeypatch.setattr(Run, "execute", corrupt)
    r = run("Explain trend")
    assert r.reviews[-1].verdict == "BLOCKED" and not r.evidence


def test_missing_service_replans(monkeypatch):
    def offline(group, frame):
        if group == "lab":
            raise OSError()
        return {"forward": {"issued": 3}}

    monkeypatch.setattr(tools, "research", offline)
    result = run("What is historical model accuracy?")
    assert result.reviews[-1].verdict == "INSUFFICIENT_EVIDENCE"
    assert [r.id for r in result.evidence] == ["forward"]
    assert "accuracy" not in result.answer


def test_tool_budget():
    r = Run(Request(question="What is the current spread?"))
    r.remaining = 0
    result = asyncio.run(r.run())
    assert result.reviews[-1].verdict == "BLOCKED" and not result.evidence


def test_registry_scope():
    assert len(tools.TOOLS) == 19
    assert all(
        t.roles and t.cost > 0 and t.timeout > 0 and t.description
        for t in tools.TOOLS.values()
    )


def test_denied_cross_context():
    c = Run(
        Request(question="Trend?", context={"cutoff": int(time.time()) - 240})
    ).context
    s = tools.seal(c, c.cutoff, "HISTORICAL", {})
    with pytest.raises(PermissionError):
        tools.invoke(
            Call(role=R.ML, tool="forward", snapshot=s.id),
            s,
            {"forward": {"issued": 99}},
        )


def test_aggregate_only(monkeypatch):
    monkeypatch.setattr(
        tools.source,
        "forward",
        lambda: dict(issued=4, forecasts=24, predictions=[1], timeline=[1]),
    )
    assert not {"predictions", "timeline"}.intersection(tools.source.progress())
