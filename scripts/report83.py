"""Matched development evidence. Never use the collector or protected data as input."""

import json, time
from collections import Counter
from itertools import combinations
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
from scripts import (
    reliability83 as r,
    compare82 as c,
    calibrate83 as cal,
    attribute83 as attr,
)
from scripts.explain83 import REF, TARGET, NAMES, audit, read_checked
from backend.app.ml.feature_store import BASE, save
from backend.app.ml.schema import digest
from backend.app.ml.research81 import DATA, PIN

OUT = BASE / "research83"


def rank_corr(first, second):
    common = sorted(first.keys() & second.keys())
    if len(common) < 3:
        return None
    a, b = [[v[k]["magnitude"] for k in common] for v in (first, second)]
    if not np.ptp(a) or not np.ptp(b):
        return None
    return float(spearmanr(a, b).statistic)


def stability(p, y, seq, info):
    def per(mask):
        a, b = p[mask], y[mask]
        return dict(
            n=len(a),
            accuracy=(a.argmax(1) == b).mean(),
            loss=c.b.loss(b, a).mean(),
            brier=np.square(a - np.eye(3)[b]).sum(1).mean(),
            overconfident_error=((a.max(1) >= 0.6) & (a.argmax(1) != b)).mean(),
            distribution=a.mean(0).tolist(),
        )

    def by(keys):
        values = np.array(keys)
        return {str(k): per(values == k) for k in sorted(set(keys))}

    folds = [per(mask) for mask in np.array_split(np.arange(len(y)), 3)]
    return dict(
        folds=folds,
        sd={k: np.std([a[k] for a in folds]) for k in ("loss", "accuracy", "brier")},
        sequence=by(seq),
        regime=by([a["regime"] for a in info]),
        volatility=by(
            [
                (
                    "missing"
                    if a["atr"] is None
                    else (
                        "high"
                        if a["atr"] >= 80
                        else "low" if a["atr"] <= 20 else "middle"
                    )
                )
                for a in info
            ]
        ),
        pattern=by(
            [
                (
                    "absent"
                    if not a["pattern"]
                    else "confirmed" if a["confirmed"] else "other active"
                )
                for a in info
            ]
        ),
        prediction_shift=[r.drift(p[:210, i], p[-210:, i]) for i in range(3)],
    )


def main():
    start = time.time()
    rows = c.inputs()[TARGET]
    folds = list(c.b.folds(rows, False, False))
    test = sum([v for _, v, _ in folds], [])
    clocks = [t["prediction"] for t in test]
    y = c.encode(test, TARGET)
    seq = np.array([t["segment"] for t in test])
    coverage, context = audit()
    info = [context[t] for t in clocks]
    reasons = Counter(x["reason"] for x in info)
    if reasons["CLASSIFIED_REGIME"] != 94:
        raise ValueError("Regime drift")
    patterns = [(v["pattern"], v["detected"]) for v in info if v["pattern"]]
    review = dict(
        coverage=coverage,
        reasons=reasons,
        missing=Counter(k for x in info for k in x["missing"]),
        noH1=sum(not x["higher"] for x in info),
        active=len(patterns),
        identities=len(set(patterns)),
        confirmed=sum(bool(v["confirmed"]) for v in info),
        duplicates=len(clocks) - len(set(clocks)),
    )
    idx = json.loads((attr.OUT / "index.json").read_bytes())
    key = json.loads((cal.OUT / "index.json").read_bytes())["id"]
    run = read_checked(cal.OUT / (key + ".json"), key)
    if sum([f["validation_times"] for f in run["folds"]], []) != clocks:
        raise ValueError("Clock drift")

    def concat(k):
        return np.concatenate([f[k] for f in run["folds"]])

    matched = concat("history_freq")
    freq = np.vstack([cal.frequencies(h, len(t)) for h, t, _ in folds])
    forecasts = {"frequency": freq}
    results = {}
    for name in NAMES:
        summaries = []
        data = []
        for i in range(3):
            h = idx["index"][f"{name}-{i}"]
            blob = read_checked(attr.OUT / (h + ".json"), h)
            summaries.append(blob["summary"])
            data += blob["records"]
        if [x["time"] for x in data] != clocks:
            raise ValueError("Explanation clocks")
        orig = forecasts[name] = np.array([v["probabilities"] for v in data])
        versions = {
            k: np.concatenate([a["models"][name]["probs"][k] for a in run["folds"]])
            for k in ["raw", "temperature", "sigmoid"]
        }
        evidence = {}
        for k, p in dict(original=orig, **versions).items():
            base = orig if k == "original" else versions["raw"]
            evidence[k] = dict(
                r.report(p, y, seq),
                folds=[
                    float(c.b.loss(y[q], p[q]).mean())
                    for q in np.array_split(np.arange(len(y)), 3)
                ],
                delta95=r.interval(c.b.loss(y, p) - c.b.loss(y, base), seq),
                freq95=r.interval(
                    c.b.loss(y, p) - c.b.loss(y, freq if k == "original" else matched),
                    seq,
                ),
            )
        results[name] = dict(
            scores=evidence,
            stability=stability(orig, y, seq, info),
            shap=summaries,
            ranks={
                k: [rank_corr(a[k], b[k]) for a, b in combinations(summaries, 2)]
                for k in ["features", "groups"]
            },
        )
    votes = [
        r.disagreement([forecasts[k][i] for k in cal.PANEL]) for i in range(len(y))
    ]
    risk = r.selective(
        concat("ensemble"),
        y,
        seq,
        np.repeat([f["thresholds"] for f in run["folds"]], 210, axis=0).T,
    )
    drift = []
    for h, t, _ in folds:

        def col(rows, k):
            return [a["x"].get(k, np.nan) for a in rows]

        def cats(rows):
            return [context[a["prediction"]]["regime"] for a in rows]

        drift.append(
            dict(
                reference=digest(h),
                fields={
                    k: r.drift(col(h, k), col(t, k))
                    for k in sorted(
                        set().union(*(v["x"].keys() for v in h)) - {"regime"}
                    )
                },
                regimes=r.category(cats(h), cats(t)),
            )
        )
    meta = dict(
        base="7251dc7",
        model=REF,
        calibrator="8.3",
        schema="X7.1",
        target=TARGET,
        frame="M15",
        dataset=DATA,
        manifest=PIN,
        labels="Y7.2",
        status="EXPERIMENTAL RESEARCH ONLY",
        deployment=False,
        limitations="Nine validation sequences, overlapping outcomes, no prospective forecasts",
        calibration=key,
        attributions=idx,
        code=digest(Path(__file__).read_text()),
        seconds=time.time() - start,
        rss=c.rss(),
        calibration_seconds=run["seconds"],
        calibration_rss=run["rss"],
    )
    record = dict(
        meta=meta,
        models=results,
        review=review,
        risk=risk,
        drift=drift,
        clocks=clocks,
        votes=votes,
        states=Counter(v["state"] for v in votes),
        frequency=r.report(freq, y, seq),
        matched=r.report(matched, y, seq),
        control=stability(freq, y, seq, info),
        folds=[
            {
                k: f[k]
                for k in (
                    "train",
                    "calibration",
                    "validation",
                    "inner_purged",
                    "outer_purged",
                    "support",
                    "fingerprint",
                    "thresholds",
                )
            }
            for f in run["folds"]
        ],
    )
    h = digest(record)
    save(OUT / (h + ".json"), record)
    read_checked(OUT / (h + ".json"), h)
    save(OUT / "current.json", dict(id=h))
    print(h)


if __name__ == "__main__":
    main()
