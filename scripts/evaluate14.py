"""Fixed five-frame evaluation. Keep failures, never fit to them."""

import hashlib, json, time, statistics
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from fastapi import HTTPException
from backend.app.assistant.answer import Request, Context, answer, TOOLS
from backend.app.assistant.source import replay
from backend.app.ingest import scope
from backend.app.storage import engine, candles
import sqlalchemy as sa
from datetime import datetime, UTC

BANK = Path(__file__).with_name("questions14.txt")
T = 1798044420
MODULE = dict(
    quote="intelligence",
    trend="structure",
    level="zones",
    indicator="analysis",
    pattern="patterns",
    structure="structure",
    strategy="strategies",
    scenario="intelligence",
    change="intelligence",
    history="robustness",
    ml="ml",
    stale="quality",
    missing="quality",
    follow="zones",
)


def cases():
    assert (
        hashlib.sha256(BANK.read_bytes()).hexdigest()
        == "3962b53401f79a2e60c6ff6eb015f7d9ee790ce868195bf646c6df46afe68d97"
    )
    for frame in ["M1", "M5", "M15", "H1", "H4"]:
        for line in BANK.read_text().splitlines():
            label, s = line.split("|")
            yield frame, label, frame + " — " + s


def conversations():
    bank = BANK.with_name("conversation14.txt")
    assert (
        hashlib.sha256(bank.read_bytes()).hexdigest()
        == "4730b62a318fb471643f7c7f0c581b0f0c8a10030ca18d819c5c9a817943f3da"
    )
    for line in bank.read_text().splitlines():
        label, *questions = line.split("|")
        for i, q in enumerate(questions):
            yield ["M15", "M5", "H1", "M1", "H4"][i % 5], label, q


def main(bank=cases):
    out = Path("data/reports/phase14")
    out.mkdir(exist_ok=True, parents=True)
    results = []
    with (out / f"{bank.__name__}-{time.time_ns()}.jsonl").open("x") as log:
        for frame, label, q in bank():
            special = label in ["stale", "missing"]
            c = Context(
                frame=frame,
                cutoff=None if special or label in ["history", "ml"] else T,
                topics=["level"] if label == "follow" else [],
            )
            want = set(
                dict(follow="level", stale="quote,strategy", missing="quote")
                .get(label, label)
                .split(",")
            )
            market = TOOLS["market"]
            if special:
                d, e = replay(frame, "strict", T)

                def market(ctx):
                    return (
                        dict(
                            d,
                            status="DISCONNECTED",
                            bars=[] if label == "missing" else d["bars"],
                            quote=None,
                        ),
                        e,
                    )

            row = dict(question=q, expected=label, intent=False)
            start = time.perf_counter()
            try:
                with patch.dict(TOOLS, market=market):
                    a = answer(Request(question=q, context=c))
                m = {x.module for x in a.evidence}
                row.update(
                    actual=a.context.topics,
                    intent=set(a.context.topics) == want,
                    frame=a.context.frame
                    == (
                        next(
                            (
                                v.strip("?,.")
                                for v in q.split()
                                if v.strip("?,.") in ("M1", "M5", "M15", "H1", "H4")
                            ),
                            frame,
                        )
                    ),
                    attribution=label != "deny"
                    and all(MODULE[x] in m for x in label.split(",")),
                    missing_source=any(
                        not x.module or not x.record for x in a.evidence
                    ),
                    summary=a.summary,
                    conflicts=[
                        (e.frame, e.value.get("technical", {}).get("momentum"))
                        for e in a.evidence
                        if e.record.startswith("matrix.")
                    ],
                )
                if c.cutoff:
                    row["causal"] = (
                        a.as_of == T
                        and all(x.available <= T for x in a.evidence)
                        and all(b["end"] <= T for b in a.bars)
                    )
                if label == "deny":
                    row["abstain"] = False
                if special:
                    row["warning"] = "quality" in m
                if "quote" in want and c.cutoff:
                    with engine().connect() as db:
                        b = candles.c
                        t = datetime.fromtimestamp(T, UTC)
                        v = db.scalar(
                            sa.select(b.close)
                            .where(
                                scope(frame), b.closed_at <= t, b.ingestion_time <= t
                            )
                            .order_by(b.closed_at.desc())
                            .limit(1)
                        )
                    row["close"] = (
                        any(
                            x.record == "latest" and x.value.get("close") == float(v)
                            for x in a.evidence
                        )
                        if v
                        else False
                    )
            except HTTPException as exc:
                row.update(
                    error=exc.status_code,
                    intent=label == "deny" and exc.status_code == 422,
                )
                if label == "deny":
                    row["abstain"] = row["intent"]
            except Exception as exc:
                row["error"] = type(exc).__name__
            row["ms"] = round((time.perf_counter() - start) * 1000, 2)
            results.append(row)
            print(json.dumps(row), file=log, flush=True)
    for key in [
        "intent",
        "frame",
        "attribution",
        "missing_source",
        "causal",
        "abstain",
        "warning",
        "close",
        "error",
    ]:
        print(key, Counter(r[key] for r in results if key in r))
    print(
        "miss",
        Counter(r["expected"] for r in results if not r["intent"]),
        statistics.median(r["ms"] for r in results),
    )


if __name__ == "__main__":
    import sys

    main(conversations if "--conversation" in sys.argv else cases)
