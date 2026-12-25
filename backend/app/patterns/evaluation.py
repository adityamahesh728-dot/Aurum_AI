"""Outcomes are descriptive, isolated from features and recognition."""

from collections import defaultdict
from statistics import mean
from ..zones.evidence import interval


def evaluate(patterns: list[dict], rows: list[dict], horizon: int) -> dict:
    by_name = defaultdict(list)
    times = {r["end"]: i for i, r in enumerate(rows)}
    for p in patterns:
        by_name[p["name"]].append(p)
    result = {}
    for name, items in sorted(by_name.items()):
        confirmed = sorted(
            (p for p in items if p["confirmation"]), key=lambda p: p["confirmation"]
        )
        blocked = -1
        skipped = failed = 0
        samples = []
        for p in confirmed:
            i = times[p["confirmation"]]
            if i <= blocked:
                skipped += 1
                continue
            blocked = i + horizon
            window = rows[i + 1 : i + 1 + horizon]
            if len(window) < horizon:
                continue
            s = p["direction"]
            atr = p["atr"]
            moves = [
                s * (r[k] - p["entry"]) / atr for r in window for k in ("high", "low")
            ]
            failed += any(
                s * (r["close"] - p["break_level"]) < -p["pad"] for r in window
            )
            samples.append(
                (
                    max(0, max(moves)),
                    max(0, -min(moves)),
                    abs(window[-1]["close"] - p["entry"]) / atr,
                )
            )
        n = len(samples)
        result[name] = dict(
            candidates=len(items),
            confirmed=len(confirmed),
            up=sum(p["direction"] > 0 for p in items),
            down=sum(p["direction"] < 0 for p in items),
            invalidated=sum(p["state"] == "Invalidated" for p in items),
            bias_agreed=sum(p.get("bias", 0) * p["direction"] > 0 for p in confirmed),
            counter_bias=sum(p.get("bias", 0) * p["direction"] < 0 for p in confirmed),
            pre_break_expired=sum(
                not p["confirmation"] and p["state"] == "Expired" for p in items
            ),
            retest_expired=sum(
                bool(p["confirmation"]) and p["state"] == "Expired" for p in items
            ),
            failed_lifecycle=sum(p["state"] == "Failed breakout" for p in items),
            expired=sum(p["state"] == "Expired" for p in items),
            formation_bars=mean(p["duration"] for p in items),
            confirmation_minutes=(
                mean((p["confirmation"] - p["detected"]) / 60 for p in confirmed)
                if confirmed
                else None
            ),
            skipped=skipped,
            resolved=n,
            unresolved=len(items) - skipped - n,
            failed=interval(failed, n),
            mfe=mean(x[0] for x in samples) if n else None,
            mae=mean(x[1] for x in samples) if n else None,
            reaction=mean(x[2] for x in samples) if n else None,
        )
    baseline = [
        abs(rows[i + horizon]["close"] - rows[i]["close"]) / rows[i]["atr"]
        for i in range(0, len(rows) - horizon, horizon + 1)
        if rows[i]["atr"]
    ]
    return dict(
        horizon=horizon,
        types=result,
        baseline_n=len(baseline),
        baseline_absolute_atr=mean(baseline) if baseline else None,
    )
