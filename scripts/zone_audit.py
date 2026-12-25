"""Offline staged research only. No UTC assignment, persistence or API access."""
from collections import defaultdict
from datetime import datetime, timedelta
from statistics import mean
import json

import sqlalchemy as sa

from backend.app.history_policy import research
from backend.app.storage import backfill, engine
from backend.app.analysis.indicators import calculate
from backend.app.zones.detection import Policy
from backend.app.zones.evidence import evaluate, interval
from backend.app.zones.lifecycle import run

CFG = Policy()
METHODS = ("dbscan", "distance")


def segments(records: list) -> list[list[dict]]:
    """Complete broker M5 buckets only. Use ordinal seconds within each run."""
    groups = []
    batch = []
    prev = None
    for t, p in records:
        if t.tzinfo or t.second or t.microsecond or (prev and t <= prev):
            raise ValueError("Expected unique ordered broker minutes")
        if not prev or t - prev != timedelta(minutes=1):
            groups.append([])
            batch = []
        prev = t
        if t.minute % 5 == 0:
            batch = []
        elif not batch:
            continue
        batch.append(p)
        if len(batch) == 5:
            i = len(groups[-1]) * 300
            groups[-1].append(dict(
                time=i, end=i+300, open=float(batch[0]["open"]),
                close=float(p["close"]), high=max(float(x["high"]) for x in batch),
                low=min(float(x["low"]) for x in batch),
                tick_volume=sum(int(x["tick_volume"]) for x in batch)))
    return groups


def select(touches: list[dict]) -> dict:
    selected = {}
    blocked = -1
    for t in sorted(touches, key=lambda x: (x["index"], x["zone"])):
        if t["index"] > blocked:
            selected[t["index"], t["role"]] = t
            blocked = t["index"] + 10
    return selected


def paired(a: dict, b: dict) -> set:
    return {k for k in a.keys() & b.keys()
            if max(a[k]["lower"], b[k]["lower"]) <= min(a[k]["upper"], b[k]["upper"])}


def compare(groups: list[list[dict]]) -> dict:
    samples = defaultdict(list)
    for group in groups:
        if len(group) < 14:
            continue
        rows = json.loads(calculate(group).to_json(orient="records", double_precision=15))
        results = [run(rows, "M5", CFG, m) for m in METHODS]
        chosen = [select(r["interactions"]) for r in results]
        common = paired(*chosen)
        for method, result, touches in zip(METHODS, results, chosen):
            events = {z["id"]: z["events"] for z in result["zones"]}
            for k, t in touches.items():
                i = t["index"]
                adx = rows[i]["adx"]
                regime = ("warmup" if adx is None else "weak" if adx < 20
                          else "strong" if adx >= 25 else "middle")
                obs = evaluate(rows, [t], CFG)
                if obs["complete"]:
                    obs["stable"] = not any(
                        t["time"] <= e["time"] <= rows[i+10]["end"]
                        and e["state"] in {"Broken", "Expired", "Invalidated", "Role reversed"}
                        for e in events[t["zone"]])
                for name in ["all", regime] + (["paired"] if k in common else []):
                    samples[name, method].append(obs)
    report = {}
    for (name, method), obs in sorted(samples.items()):
        full = [x for x in obs if x["complete"]]
        n = sum(x["resolved"] for x in obs)
        report[name+" "+method] = dict(
            eligible=len(obs), complete=len(full), resolved=n,
            outcomes={k: interval(sum(x["outcomes"][k]["count"] for x in obs), n)
                      for k in ("rejection", "breakout", "failed")},
            **{k: mean(x[k] for x in full) if full else None
               for k in ("stable", "favorable", "adverse")})
    return report


if __name__ == "__main__":
    c = backfill.c
    with engine().connect() as db:
        records = db.execute(sa.select(c.broker_time, c.payload).where(
            research(c), c.symbol == "XAUUSD", c.broker == "MetaQuotes-Demo",
            c.broker_time >= datetime(2026, 9, 10, 1),
            c.broker_time < datetime(2026, 12, 22, 6, 40)
        ).order_by(c.broker_time)).all()
    groups = segments(records)
    print(json.dumps(dict(source="STAGED broker time", minutes=len(records),
                          runs=len(groups), bars=sum(map(len, groups)), results=compare(groups))))
