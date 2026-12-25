"""Purged tail calibration, CPU only. No persistence of executable estimators."""

from pathlib import Path
import time
import numpy as np
from scripts import compare82 as c, reliability83 as r
from scripts.trees82 import pilot, create, proba, GROUP
from scripts.explain83 import TARGET, NAMES
from backend.app.ml.schema import digest
from backend.app.ml.feature_store import save, BASE
from threadpoolctl import threadpool_limits

OUT = BASE / "calibration83"
PANEL = NAMES[:6] + ["frequency"]


def frequencies(rows, n):
    y = c.encode(rows, TARGET)
    return np.tile(np.bincount(y, minlength=3) / len(y), (n, 1))


def refit(name, train, cal, test):
    y = c.encode(train, TARGET)
    if len(train) < 300 or min(np.bincount(y, minlength=3)) < 10:
        raise ValueError("History")
    if name == "LR":
        model = c.b.fit(train, y, "D")

        def predict(rows):
            return c.b.predict(c.b.transform(rows, model["preprocessing"]), model)

        stop = {}
    else:
        algo, group = name.split("-")
        stop = pilot(train, TARGET, algo, group)
        prep = c.b.prepare(train, GROUP[group])
        model = create(algo, stop["rounds"]).fit(c.b.transform(train, prep), y)

        def predict(rows):
            return proba(model, c.b.transform(rows, prep))

    return predict(cal), predict(test), stop


def run(rows):
    folds = []
    for i, (history, test, purged) in enumerate(c.b.folds(rows, False, False)):
        train, cal, n = r.split(history)
        if max(x["outcome"] for x in cal) + 900 >= test[0]["prediction"]:
            raise ValueError("Calibration leak")
        cv = c.encode(cal, TARGET)
        seq = [x["segment"] for x in cal]
        models = {}
        calib = [frequencies(train, len(cal))]
        held = [frequencies(train, len(test))]
        for name in NAMES:
            print(i, name, flush=True)
            raw, z, stop = refit(name, train, cal, test)
            fit = r.fit_cal(raw, cv, seq)
            predictions = r.apply_cal(z, fit)
            models[name] = dict(
                fit=fit,
                stop=stop,
                probs={k: v.tolist() for k, v in predictions.items()},
            )
            if name in PANEL:
                calib.append(raw)
                held.append(z)
        thresholds = np.quantile(np.mean(calib, axis=0).max(1), [0, 0.25, 0.5, 0.75])
        thresholds[0] = 0
        folds.append(
            dict(
                train=c.b.period(train),
                calibration=c.b.period(cal),
                validation=c.b.period(test),
                inner_purged=n,
                outer_purged=purged,
                models=models,
                thresholds=thresholds.tolist(),
                ensemble=np.mean(held, axis=0).tolist(),
                history_freq=held[0].tolist(),
                support=r.support(cv, seq),
                fingerprint=digest(train),
                validation_times=[x["prediction"] for x in test],
            )
        )
    return folds


def main():
    start = time.time()
    result = dict(
        folds=run(c.inputs()[TARGET]),
        start=start,
        seconds=time.time() - start,
        rss=c.rss(),
        code=digest(
            [Path(p).read_text() for p in (__file__, "scripts/reliability83.py")]
        ),
    )
    key = digest(result)
    save(OUT / (key + ".json"), result)
    save(OUT / "index.json", dict(id=key))


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
