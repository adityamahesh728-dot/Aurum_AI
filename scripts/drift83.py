"""Supplementary session-level screens. Does not read the prospective stream."""

from itertools import combinations
from pathlib import Path
import numpy as np
from scripts import compare82 as c
from scripts.explain83 import TARGET
from backend.app.ml.feature_store import BASE, save
from backend.app.ml.schema import digest


def holm(raw: dict) -> dict:
    order = sorted(raw, key=raw.get)
    largest = 0.0
    out = {}
    for i, k in enumerate(order):
        largest = max(largest, min(1.0, (len(order) - i) * raw[k]))
        out[k] = largest
    return out


def screen(a: list, b: list) -> float | None:
    # Observations within a contiguous sequence stay together.
    if min(len(a), len(b)) < 3 or not np.isfinite(a + b).all():
        return None
    x = np.array(a + b)
    observed = abs(np.mean(a) - np.mean(b))
    loc = np.asarray(list(combinations(range(len(x)), len(b))))
    sums = x[loc].sum(axis=1)
    delta = np.abs(sums / len(b) - (x.sum() - sums) / len(a))
    return float(np.mean(delta >= observed - 1e-12))


def session_means(rows: list, feature: str) -> list:
    result = []
    for i in sorted({v["segment"] for v in rows}):
        vals = [
            v["x"][feature]
            for v in rows
            if v["segment"] == i and v["x"].get(feature) is not None
        ]
        if len(vals) < 10:
            return []
        result.append(np.mean(vals))
    return result


def main():
    rows = c.inputs()[TARGET]
    scores = {}
    refs = []
    for i, (h, t, _) in enumerate(c.b.folds(rows, False, False)):
        refs.append(digest(h))
        for k in sorted(set().union(*(v["x"].keys() for v in h)) - {"regime"}):
            p = screen(session_means(h, k), session_means(t, k))
            if p is not None:
                scores[f"{i}-{k}"] = p
    adj = holm(scores)
    report = dict(
        references=refs,
        raw=scores,
        adjusted=adj,
        code=digest(Path(__file__).read_text()),
    )
    key = digest(report)
    save(BASE / "research83" / (key + ".drift.json"), report)
    print(key, len(adj), sorted(adj.items(), key=lambda v: v[1])[:4])


if __name__ == "__main__":
    main()
