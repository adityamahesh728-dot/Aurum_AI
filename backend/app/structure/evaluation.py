"""Separate descriptive studies. Time blocks are defined in eligible bar order."""

from statistics import mean
from collections import defaultdict
from math import sqrt

STUDY = {
    "BOS",
    "CHoCH",
    "Sweep",
    "Displacement",
    "Retest",
    "FVG",
    "FVG revisit",
    "Block revisit",
}


def evaluate(events: list, rows: list, horizon: int) -> dict:
    at = {b["end"]: i for i, b in enumerate(rows)}
    groups = defaultdict(list)
    for e in events:
        if e["kind"] in STUDY:
            groups[e["kind"] + (" up" if e["side"] > 0 else " down")].append(e)
    out = {}
    for name, items in sorted(groups.items()):
        samples = []
        occupied = set()
        skipped = missing = 0
        for e in items:
            i = at[e["at"]]
            if i in occupied:
                skipped += 1
                continue
            if i + horizon >= len(rows):
                missing += 1
                continue
            occupied.update(range(i, i + horizon + 1))
            s = e["side"]
            w = rows[i + 1 : i + 1 + horizon]

            def change(x):
                return s * (x - e["close"]) / e["atr"]

            path = [change(b[k]) for b in w for k in ("high", "low")]
            reaction = next(
                (j for j, b in enumerate(w, 1) if abs(change(b["close"])) >= 1), None
            )
            stats = dict(
                move=change(w[-1]["close"]),
                mfe=max(0, max(path)),
                mae=max(0, -min(path)),
                reaction=reaction,
                body=abs(rows[i]["open"] - e["close"]) / e["atr"],
            )
            if e["kind"] == "FVG":
                stats.update(
                    revisited=int(
                        any(b["low"] <= e["high"] and b["high"] >= e["low"] for b in w)
                    ),
                    filled=int(
                        any(
                            (
                                (b["low"] <= e["low"] and b["high"] >= e["low"])
                                if s > 0
                                else (b["high"] >= e["high"] and b["low"] <= e["high"])
                            )
                            for b in w
                        )
                    ),
                )
            if e["kind"] in ("BOS", "CHoCH"):
                stats["failed"] = int(
                    any(s * (b["close"] - e["level"]) < -e["buffer"] for b in w)
                )
            samples.append((i, stats))
        for i, stats in samples:
            for j in range(i - horizon - 1, 14, -1):
                if not occupied.isdisjoint(range(j, j + horizon + 1)):
                    continue
                b = rows[j]
                if (
                    rows[i - 1]["atr"]
                    and rows[j - 1]["atr"]
                    and abs(rows[j - 1]["atr"] / rows[i - 1]["atr"] - 1) <= 0.2
                    and b["time"] // 21600 % 4 == rows[i]["time"] // 21600 % 4
                ):
                    stats["baseline"] = (
                        items[0]["side"]
                        * (rows[j + horizon]["close"] - b["close"])
                        / rows[j - 1]["atr"]
                    )
                    stats["matched_move"] = stats["move"]
                    stats["difference"] = stats["move"] - stats["baseline"]
                    occupied.update(range(j, j + horizon + 1))
                    break
        metrics = {}
        for k in sorted({k for _, stats in samples for k in stats}):
            values = [(i, d[k]) for i, d in samples if d.get(k) is not None]
            if not values:
                continue
            mu = mean(x for _, x in values)
            blocks = defaultdict(float)
            for i, x in values:
                blocks[i // (3 * horizon)] += x - mu
            n = len(blocks)
            error = (
                1.96
                * sqrt(n / (n - 1) * sum(x * x for x in blocks.values()))
                / len(values)
                if n >= 5
                else None
            )
            interval = [mu - error, mu + error] if error is not None else None
            if interval and k in ("filled", "revisited", "failed"):
                interval = (
                    [max(0, interval[0]), min(1, interval[1])] if 0 < mu < 1 else None
                )
            metrics[k] = dict(mean=mu, count=len(values), blocks=n, interval=interval)
        out[name] = dict(
            events=len(items),
            frequency=len(items) / len(rows),
            independent=len(samples),
            skipped=skipped,
            unresolved=missing,
            metrics=metrics,
        )
    return out
