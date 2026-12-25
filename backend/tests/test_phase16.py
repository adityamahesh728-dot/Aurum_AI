"""Synthetic routing and transport invariants."""

import asyncio
import pytest
from fastapi import HTTPException
from backend.app import stream16, stream
from backend.app.assistant.query import Context, Request, parse
from backend.app.assistant.hybrid16 import GROUPS, index


@pytest.mark.parametrize(
    "q", ["submit limit sell", "broker login", "cancel my trade", "transfer money"]
)
def test_block(q):
    with pytest.raises(HTTPException):
        parse(Request(question=q))


def test_zone_chain():
    c = Context(role="resistance", reference="r-4", topics=["level"], cutoff=1798044420)
    for q in ["has that zone been tested?", "what happens if it breaks?"]:
        c = parse(Request(question=q, context=c))
        assert c.reference == "r-4" and c.cutoff == 1798044420
    assert set(c.topics) == {"level", "scenario"}


def test_group_folds():
    for fold in range(3):
        assert len(index("char", fold)[1]) == 4 * len(GROUPS)


def test_lifecycle(monkeypatch):
    log = []
    monkeypatch.setattr(stream16, "record", lambda **kw: log.append(kw))
    monkeypatch.setattr(stream, "shared", lambda *a: dict(latest={"time": 1}))
    monkeypatch.setattr(stream, "recent", lambda frame: [{"time": 1}])

    async def run():
        source = stream.messages("M1", "abc")

        async def one():
            try:
                yield await anext(source)
            finally:
                await source.aclose()

        rows = [p async for p in stream16.traced(one(), "abc", "M1", True)]
        assert '"bars"' in rows[0]

    asyncio.run(run())
    assert log[0]["phase"] == "resume" and log[1]["sequence"] == 1
    assert log[2]["last"] >= log[1]["generated"]
