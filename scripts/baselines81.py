"""Offline CPU-only walk-forward evaluation. Never imported by the trading UI."""

from collections import Counter, defaultdict
from datetime import datetime, UTC
from pathlib import Path
import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    confusion_matrix,
    precision_recall_fscore_support,
    roc_auc_score,
)
from scipy.special import softmax
from threadpoolctl import threadpool_limits
from backend.app.ml.feature_store import save
from backend.app.ml.research81 import (
    DATA,
    PIN,
    TARGETS,
    GROUPS,
    STORE,
    classes,
    read_data,
    digest,
    read_checked,
)
from backend.app.ml.splits import walk

SEED = 81
PARAM = dict(C=0.1, max_iter=1000, solver="lbfgs", random_state=SEED)


def matrix(rows: list, names: list) -> np.ndarray:
    return np.array([[r["x"].get(k, np.nan) for k in names] for r in rows], float)


def raw(rows: list, p: dict) -> np.ndarray:
    a = matrix(rows, p["names"])
    return np.column_stack(
        [np.where(np.isnan(a), p["median"], a), np.isnan(a)[:, p["flags"]]]
    )


def prepare(rows: list, names: list) -> dict:
    a = matrix(rows, names)
    count = np.isfinite(a).sum(0)
    keep = [i for i, n in enumerate(count) if n >= 20 and np.nanstd(a[:, i]) > 1e-12]
    if not keep:
        raise ValueError("No eligible columns")
    cols = [names[i] for i in keep]
    flags = np.flatnonzero(count[keep] < len(rows)).tolist()
    p = dict(
        names=cols,
        observed=dict(zip(names, count.tolist())),
        flags=flags,
        columns=cols + [cols[i] + "_missing" for i in flags],
        median=np.nanmedian(a[:, keep], axis=0).tolist(),
    )
    z = raw(rows, p)
    return dict(p, mean=z.mean(0).tolist(), scale=z.std(0).tolist())


def transform(rows: list, p: dict) -> np.ndarray:
    return (raw(rows, p) - p["mean"]) / p["scale"]


def fit(rows: list, y: np.ndarray, group: str) -> dict:
    p = prepare(rows, GROUPS[group])
    z = transform(rows, p)
    model = LogisticRegression(**PARAM).fit(z, y)
    if model.n_iter_.max() >= PARAM["max_iter"]:
        raise ValueError("Convergence")
    corr = np.corrcoef(z.T)
    warnings = [
        [p["columns"][i], p["columns"][j], corr[i, j]]
        for i, j in zip(*np.where(np.triu(abs(corr), 1) >= 0.85))
    ]
    return dict(
        preprocessing=p,
        weights=model.coef_.tolist(),
        intercept=model.intercept_.tolist(),
        correlations=warnings,
    )


def predict(z: np.ndarray, model: dict) -> np.ndarray:
    return softmax(z @ np.asarray(model["weights"]).T + model["intercept"], axis=1)


def controls(train: np.ndarray, test: list, key: str) -> dict:
    freq = np.bincount(train, minlength=3) / len(train)

    def hard(i):
        return 0.05 + 0.85 * np.eye(3)[i]

    change = matrix(test, ["return_3"])[:, 0]
    if not np.isfinite(change).all():
        raise ValueError("Missing baseline")
    if key.startswith("short"):
        change = -change

    def rule(x):
        return hard(np.where(x > 0.0005, 0, np.where(x < -0.0005, 1, 2)))

    return dict(
        majority=np.tile(hard(freq.argmax()), (len(test), 1)),
        frequency=np.tile(freq, (len(test), 1)),
        momentum=rule(change),
        reversal=rule(-change),
    )


def loss(y, p):
    return -np.log(p[np.arange(len(y)), y].clip(1e-15, 1))


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    guess = p.argmax(1)
    pr, re, f, n = precision_recall_fscore_support(
        y, guess, labels=range(3), zero_division=0
    )
    conf = p.max(1)
    bins = []
    for b in range(10):
        mask = np.minimum((10 * conf).astype(int), 9) == b
        if mask.any():
            bins.append(
                [int(mask.sum()), conf[mask].mean(), (guess[mask] == y[mask]).mean()]
            )
    return dict(
        accuracy=(guess == y).mean(),
        balanced=re[n > 0].mean(),
        precision=pr.tolist(),
        recall=re.tolist(),
        macro=f.mean(),
        weighted=np.average(f, weights=n),
        matrix=confusion_matrix(y, guess, labels=range(3)).tolist(),
        loss=loss(y, p).mean(),
        brier=np.square(p - np.eye(3)[y]).sum(1).mean(),
        bins=bins,
        ece=sum(k * abs(c - a) for k, c, a in bins) / len(y),
        auc=roc_auc_score(y, p, multi_class="ovr") if min(n) >= 5 else None,
    )


def period(rows: list) -> dict:
    def stamp(i):
        return datetime.fromtimestamp(rows[i]["prediction"], UTC).isoformat()

    return dict(
        start=stamp(0),
        end=stamp(-1),
        n=len(rows),
        classes=Counter(r["value"] for r in rows),
        segments=len(set(r["segment"] for r in rows)),
    )


def folds(rows: list, rolling: bool, recent: bool):
    for end in [22] if recent else [12, 15, 18]:
        subset = [r for r in rows if r["segment"] <= end]
        i = sum(r["segment"] <= (18 if recent else end - 3) for r in subset)
        yield next(walk(subset, i, len(subset) - i, 900, 500 if rolling else None))


def evaluate(rows: list, key: str, scheme: str) -> dict:
    labels = classes(key)

    def codes(data):
        return np.array([labels.index(r["value"]) for r in data])

    panels = []
    blocks = defaultdict(list)
    coeff = defaultdict(list)
    for train, test, purged in folds(rows, scheme == "rolling", scheme == "recent"):
        y, v = codes(train), codes(test)
        if len(train) < 300 or min(np.bincount(y, minlength=3)) < 10 or len(test) < 90:
            raise ValueError("Insufficient training or validation")
        probs = controls(y, test, key)
        panel = dict(
            train=period(train),
            validation=period(test),
            purged=purged,
            absent=sorted(set(labels) - set(period(test)["classes"])),
            models={},
        )
        for group in "D" if scheme == "recent" else "ABCD":
            model = fit(train, y, group)
            p = model["preprocessing"]
            z = transform(test, p)
            probs[group] = predict(z, model)
            imp = {}
            for i, name in enumerate(p["columns"]):
                coeff[group, name].append(np.array(model["weights"])[:, i])
                if i >= len(p["names"]):
                    continue
                cols = [i] + (
                    [len(p["names"]) + p["flags"].index(i)] if i in p["flags"] else []
                )
                losses = []
                for shift in (1, 2, 3):
                    pert = z.copy()
                    pert[:, cols] = np.roll(z[:, cols], len(v) * shift // 4, axis=0)
                    losses.append(loss(v, predict(pert, model)).mean())
                imp[name] = np.mean(losses) - loss(v, probs[group]).mean()
            model["importance"] = imp
            panel["models"][group] = model
        panel["scores"] = {k: metrics(v, p) for k, p in probs.items()}
        segments = np.array([r["segment"] for r in test])
        for k, p in probs.items():
            for s in np.unique(segments):
                d = loss(v, p)[segments == s]
                blocks[k].append([d.sum(), len(d)])
        panels.append(panel)
    summary = {}
    for name, values in blocks.items():
        scores = [a["scores"][name] for a in panels]
        summary[name] = {
            k: [np.mean(x), np.std(x)]
            for k in (
                "accuracy",
                "balanced",
                "macro",
                "weighted",
                "loss",
                "brier",
                "ece",
                "auc",
            )
            for x in [[a[k] for a in scores]]
            if None not in x
        }
        if len(values) >= 6:
            idx = np.random.default_rng(SEED).integers(
                len(values), size=(2000, len(values))
            )

            def bootstrap(data):
                sums = np.asarray(data)[idx].sum(1)
                return sums[:, 0] / sums[:, 1]

            summary[name]["delta95"] = np.percentile(
                bootstrap(values) - bootstrap(blocks["frequency"]), [2.5, 97.5]
            ).tolist()
    stability = defaultdict(dict)
    for (group, name), values in coeff.items():
        stability[group][name] = [
            len(values),
            np.mean(values, 0).tolist(),
            np.std(values, 0).tolist(),
        ]
    return dict(
        target=key,
        scheme=scheme,
        classes=labels,
        folds=panels,
        summary=summary,
        stability=stability,
    )


def main() -> None:
    datasets, waterfall = read_data()
    code = digest(
        [
            Path(p).read_text()
            for p in (
                __file__,
                "backend/app/ml/research81.py",
                "backend/app/ml/splits.py",
                "backend/app/ml/validation.py",
            )
        ]
    )
    meta = dict(
        dataset=DATA,
        fingerprint=PIN,
        checkpoint="e6ccae2",
        code=code,
        model="multinomial logistic + four fixed controls",
        version="8.1",
        schema="X7.1",
        labels="Y7.2",
        params=PARAM,
        sklearn=sklearn.__version__,
        numpy=np.__version__,
        status="EXPERIMENTAL RESEARCH",
        limits="22 sequences, overlapping gross paths, no independent forward validation",
        audit="Strict publication and clocks passed",
    )
    runs = []
    for key in TARGETS:
        for scheme in ("expanding", "rolling"):
            runs.append(evaluate(datasets[key], key, scheme))
    runs.append(evaluate(datasets[TARGETS[0]], TARGETS[0], "recent"))
    for run in runs:
        run["id"] = digest([meta, run])
    record = dict(
        meta=meta,
        runs=runs,
        waterfall=waterfall,
        coverage={k: period(datasets[k]) for k in TARGETS},
    )
    key = digest(record)
    path = STORE / (key + ".json")
    save(path, record)
    read_checked(path, key)
    save(STORE / "current.json", dict(id=key))
    print(key, flush=True)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
