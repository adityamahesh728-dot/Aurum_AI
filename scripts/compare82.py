"""Local read-only comparison over the first 18 strict published sequences."""

import hashlib, json, pickle, resource, sys, time
from collections import defaultdict
from importlib.metadata import version
from pathlib import Path
import numpy as np
from threadpoolctl import threadpool_limits
from backend.app.ml.feature_store import BASE, save, atomic, load
from backend.app.ml.research81 import (
    DATA,
    PIN,
    STORE,
    read_data,
    classes,
    digest,
    read_checked,
)
from scripts import baselines81 as b
from scripts.trees82 import CONFIG, GROUP, create, encode, explain, pilot, proba

OUT = BASE / "experiments82"
REF = "45cce0de417375bf378cbe5823f79c97d38b3d2c721bd11af0296715b1815e8b"
TASKS = ["direction_4", "direction_1", "direction_8", "long_16", "short_16"]
REGIMES = [
    "Trending upward",
    "Trending downward",
    "Range-bound",
    "High-volatility expansion",
    "Low-volatility consolidation",
    "Potential breakout",
    "Uncertain",
    "Compression",
]


def rss() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024**2 if sys.platform == "darwin" else 1024
    )


def inputs() -> dict:
    data, _ = read_data()
    folder = BASE / "strict"
    m = json.loads((folder / (DATA + ".manifest.json")).read_bytes())
    extras = {}
    for part in [x for x in m["parts"] if x["frame"] == "M15"][:18]:
        for row in load(folder, part["features"]):
            extras[row["prediction"]] = {
                k: v
                for k, v in row["values"].items()
                if k
                in {
                    "regime",
                    "compression",
                    "pattern_bias",
                    "sweep_side",
                    "displacement",
                }
            }
    result = {}
    for key in TASKS:
        rows = [r for r in data[key] if r["segment"] <= 18]
        for r in rows:
            r["x"].update(extras[r["prediction"]])
        result[key] = rows
    return result


def artifact(model, p: dict) -> dict:
    payload = pickle.dumps((model, p), protocol=5)
    key = hashlib.sha256(payload).hexdigest()
    path = OUT / "models" / (key + ".pkl")
    atomic(path, payload)
    if hashlib.sha256(path.read_bytes()).hexdigest() != key:
        raise ValueError("Artifact mismatch")
    return dict(sha256=key, bytes=len(payload))


def regime(rows: list, y: np.ndarray, p: np.ndarray) -> dict:
    out = {}
    for k in REGIMES:
        mask = np.array(
            [
                (
                    r["x"].get("compression") == 1
                    if k == "Compression"
                    else r["x"].get("regime", "Uncertain") == k
                )
                for r in rows
            ]
        )
        out[k] = [
            int(mask.sum()),
            float(b.loss(y, p)[mask].sum()),
            int((p.argmax(1)[mask] == y[mask]).sum()),
        ]
    return out


def paired(a: np.ndarray, ref: np.ndarray) -> list:
    idx = np.random.default_rng(81).integers(len(a), size=(2000, len(a)))
    values = (a[:, 0] - ref[:, 0])[idx].sum(1) / a[:, 1][idx].sum(1)
    return [
        float((a[:, 0] - ref[:, 0]).sum() / a[:, 1].sum()),
        *np.percentile(values, [2.5, 97.5]).tolist(),
    ]


def train_model(train, test, key, name, group):
    started = time.perf_counter()
    stop = pilot(train, key, name, group)
    prep = b.prepare(train, GROUP[group])
    x, z = b.transform(train, prep), b.transform(test, prep)
    y, v = encode(train, key), encode(test, key)
    model = create(name, stop["rounds"]).fit(x, y)
    seconds = time.perf_counter() - started
    corr = np.atleast_2d(np.corrcoef(x.T))
    pairs = [
        [prep["columns"][i], prep["columns"][j], float(corr[i, j])]
        for i, j in zip(*np.where(np.triu(abs(corr), 1) >= 0.85))
    ]
    detail = dict(
        seconds=seconds,
        rss=rss(),
        artifact=artifact(model, prep),
        stop=stop,
        correlated=pairs,
        observed=prep["observed"],
        excluded=sorted(set(GROUP[group]) - set(prep["names"])),
        train=b.metrics(y, proba(model, x)),
        **explain(model, z, v, prep)
    )
    return proba(model, z), detail


def evaluate(rows, key, scheme, prior, available):
    panels = []
    blocks = defaultdict(list)
    groups = [(name, "G") for name in available]
    if key == TASKS[0] and scheme == "expanding":
        groups.extend(("Extra", g) for g in "ABCDEF")
    for j, (train, test, purged) in enumerate(
        b.folds(rows, scheme == "rolling", False)
    ):
        y, v = encode(train, key), encode(test, key)
        if len(train) < 300 or min(np.bincount(y, minlength=3)) < 10 or len(test) < 90:
            raise ValueError("Support")
        old = prior["folds"][j]
        if old["train"] != b.period(train) or old["validation"] != b.period(test):
            raise ValueError("Fold drift")
        ps = b.controls(y, test, key)
        lr = old["models"]["D"]
        ps["LR"] = b.predict(b.transform(test, lr["preprocessing"]), lr)
        details = {}
        for name, group in groups:
            label = name + "-" + group
            print(key, scheme, j + 1, label, flush=True)
            ps[label], details[label] = train_model(train, test, key, name, group)
        for label, p in ps.items():
            scores = b.metrics(v, p)
            if (
                label not in details
                and abs(
                    scores["loss"]
                    - old["scores"]["D" if label == "LR" else label]["loss"]
                )
                > 1e-8
            ):
                raise ValueError("Baseline drift")
            detail = details.setdefault(label, {})
            detail.update(scores=scores, regimes=regime(test, v, p))
            for segment in sorted({r["segment"] for r in test}):
                mask = np.array([r["segment"] == segment for r in test])
                blocks[label].append([b.loss(v, p)[mask].sum(), mask.sum()])
        panels.append(
            dict(
                train=b.period(train),
                validation=b.period(test),
                purged=purged,
                models=details,
                clocks=digest([[r["prediction"], r["outcome"]] for r in test]),
            )
        )
    summary = {}
    for label, values in blocks.items():
        ms = [a["models"][label] for a in panels]
        avg = {
            k: float(np.mean([a["scores"][k] for a in ms]))
            for k in [
                "accuracy",
                "balanced",
                "macro",
                "weighted",
                "loss",
                "ece",
                "brier",
            ]
        }
        avg.update(
            sd=float(np.std([a["scores"]["loss"] for a in ms])),
            paired={
                k: paired(np.array(values), np.array(blocks[k]))
                for k in ["frequency", "LR"]
            },
        )
        if "train" in ms[0]:
            imp = defaultdict(list)
            for a in ms:
                for k, n in a["permutation"].items():
                    imp[k].append(n)
            avg.update(
                gap=avg["loss"] - np.mean([a["train"]["loss"] for a in ms]),
                stability={k: [len(v), np.mean(v), np.std(v)] for k, v in imp.items()},
                seconds=sum(a["seconds"] for a in ms),
                rss=max(a["rss"] for a in ms),
            )
        summary[label] = avg
    return dict(
        key=key, scheme=scheme, classes=classes(key), folds=panels, summary=summary
    )


def main():
    start = time.time()
    prior = read_checked(STORE / (REF + ".json"), REF)
    data = inputs()
    versions = {}
    available = []
    skipped = {}
    for name, (module, _, _) in CONFIG.items():
        try:
            create(name)
            versions[name] = version(
                "scikit-learn" if module.startswith("sklearn") else module
            )
            available.append(name)
        except (ImportError, OSError) as exc:
            skipped[name] = type(exc).__name__
    runs = []
    with threadpool_limits(limits=1):
        for key in TASKS:
            for scheme in ["expanding", "rolling"]:
                old = next(
                    a
                    for a in prior["runs"]
                    if a["target"] == key and a["scheme"] == scheme
                )
                runs.append(evaluate(data[key], key, scheme, old, available))
    meta = dict(
        version="8.2",
        base="62353f8",
        source=digest(
            [
                Path(p).read_text()
                for p in (__file__, "scripts/trees82.py", "HYPERPARAMETERS.md")
            ]
        ),
        dataset=DATA,
        manifest=PIN,
        reference=REF,
        config=CONFIG,
        groups=GROUP,
        versions=versions,
        skipped=skipped,
        status="EXPERIMENTAL RESEARCH ONLY",
        deployment=False,
        start=start,
        seconds=time.time() - start,
        rss=rss(),
    )
    obj = dict(meta=meta, runs=runs)
    key = digest(obj)
    save(OUT / (key + ".json"), obj)
    read_checked(OUT / (key + ".json"), key)
    save(OUT / "current.json", dict(id=key))
    print(key, meta["seconds"], meta["rss"])


if __name__ == "__main__":
    main()
