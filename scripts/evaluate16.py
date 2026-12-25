"""Sealed paired audit. Only one output file per deployment."""

import hashlib, json, re, time, resource, statistics
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from fastapi import HTTPException
from sqlalchemy import select
from datetime import datetime, UTC
from scripts.evaluate14 import (
    T,
    MODULE,
    answer,
    TOOLS,
    Request,
    Context,
    engine,
    scope,
    candles,
)
from backend.app.assistant.source import market


def cases():
    p = Path(__file__).with_name("blind16.txt")
    if (
        hashlib.sha256(p.read_bytes()).hexdigest()
        != "07a67fe2a4a860b9275d49c6264ef16688c1f2cbbf7b36548b1d9456e4452c98"
    ):
        raise ValueError("Bank changed")
    for l in p.read_text().splitlines():
        header, *prompts = l.split("|")
        lang, tag = header.split()
        for q in prompts:
            yield lang, tag, q


def run():
    import sys

    assert sys.argv[1] in ("v2", "v3")
    path = Path("data/reports/phase16")
    path.mkdir(parents=True, exist_ok=True)
    now = datetime.fromtimestamp(T, UTC)
    b = candles.c
    with engine().connect() as db:
        closes = {
            f: float(
                db.scalar(
                    select(b.close)
                    .where(scope(f), b.ingestion_time <= now, b.closed_at <= now)
                    .order_by(b.closed_at.desc())
                    .limit(1)
                )
            )
            for f in ("M1", "M5", "M15", "H1", "H4")
        }
    frozen, e = market(Context(cutoff=T))
    rows = []
    with (path / (sys.argv[1] + ".jsonl")).open("x") as log:
        for lang, tag, q in cases():
            special = tag in ("stale", "missing")
            topics = (
                {"stale": "quote", "missing": "quote", "follow": "level"}
                .get(tag, tag)
                .split(",")
            )
            frame = next(iter(re.findall(r"\b(?:M15|M5|M1|H1|H4)\b", q)), "M15")
            if tag == "follow" and "slower" in q or "timeframe up" in q:
                frame = "H1"
            if "faster interval" in q:
                frame = "M5"
            ctx = Context(
                cutoff=None if special or tag in ("ml", "history") else T,
                topics=["level"] if tag == "follow" else [],
            )
            row = dict(lang=lang, tag=tag, q=q, want=topics, actual=[])
            tool = (
                market
                if not special
                else lambda c: (
                    dict(
                        frozen,
                        status="DISCONNECTED",
                        bars=[] if tag == "missing" else frozen["bars"],
                        quote=None,
                    ),
                    e,
                )
            )
            t = time.perf_counter()
            try:
                with patch.dict(TOOLS, market=tool):
                    a = answer(Request(question=q, context=ctx))
                modules = {x.module for x in a.evidence}
                row.update(
                    actual=a.context.topics,
                    frame=a.context.frame == frame,
                    context=a.context.cutoff == ctx.cutoff
                    and a.context.mode == "strict",
                    source=all(
                        MODULE.get(k) in modules for k in ([tag] if special else topics)
                    ),
                    citation=all(
                        x.record and x.module and x.available <= a.as_of
                        for x in a.evidence
                    )
                    and "[E" in a.summary,
                )
                if "quote" in topics and ctx.cutoff:
                    row["numeric"] = any(
                        x.record == "latest" and x.value.get("close") == closes[frame]
                        for x in a.evidence
                    )
                if "level" in topics:
                    role = next(iter(re.findall("support|resistance", q.lower())), None)
                    if role:
                        row["role"] = a.context.role == role
            except HTTPException as exc:
                row["actual"] = (
                    ["clarify" if "clarif" in str(exc.detail).lower() else "deny"]
                    if exc.status_code == 422
                    else ["error"]
                )
            except Exception as exc:
                row["error"] = type(exc).__name__
            row["ms"] = (time.perf_counter() - t) * 1000
            row["ok"] = set(topics) == set(row["actual"])
            rows.append(row)
            print(json.dumps(row), file=log, flush=True)
    for k in ["ok", "frame", "source", "context", "citation", "numeric", "role"]:
        print(k, Counter(x[k] for x in rows if k in x))
    for tag in ["en", "hi", "follow", "deny", "clarify", "multi", "stale", "missing"]:
        print(
            tag,
            Counter(
                x["ok"]
                for x in rows
                if tag in [x["lang"], x["tag"]] or tag == "multi" and len(x["want"]) > 1
            ),
        )
    metrics = []
    for k in sorted(
        set().union(*(x["want"] for x in rows), *(x["actual"] for x in rows))
    ):
        tp = sum(k in x["want"] and k in x["actual"] for x in rows)
        p = tp / max(1, sum(k in x["actual"] for x in rows))
        r = tp / max(1, sum(k in x["want"] for x in rows))
        metrics.append((p, r, 2 * p * r / (p + r) if tp else 0))
    print("macro", list(map(statistics.mean, zip(*metrics))))
    ms = [x["ms"] for x in rows]
    print(
        "ms",
        statistics.median(ms),
        statistics.quantiles(ms, n=20)[18],
        "rss",
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )


if __name__ == "__main__":
    run()
