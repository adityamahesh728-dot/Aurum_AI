"""Offline probability diagnostics. All thresholds are fixed before evaluation."""

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import expit, logit, softmax
from scipy.stats import ks_2samp, wasserstein_distance
from sklearn.linear_model import LogisticRegression
from backend.app.ml.splits import walk
from scripts import baselines81 as b


def split(rows: list) -> tuple:
    i = sum(r["segment"] <= rows[-1]["segment"] - 3 for r in rows)
    return next(walk(rows, i, len(rows) - i, 900))


def support(y, seq) -> dict:
    n = min(np.bincount(y, minlength=3))
    return dict(
        simple=len(y) >= 150 and n >= 15 and len(set(seq)) >= 3,
        isotonic=len(y) >= 1000 and n >= 100,
    )


def fit_cal(p, y, seq) -> dict:
    if not support(y, seq)["simple"]:
        raise ValueError("Insufficient calibration history")
    logs = np.log(p.clip(1e-9, 1))
    temp = minimize_scalar(
        lambda t: b.loss(y, softmax(logs / t, axis=1)).mean(),
        bounds=(0.25, 10),
        method="bounded",
    ).x
    coefs = []
    for i in range(3):
        m = LogisticRegression(C=1, random_state=83).fit(
            logit(p[:, [i]].clip(1e-9, 1 - 1e-9)), y == i
        )
        coefs.append([float(m.coef_[0, 0]), float(m.intercept_[0])])
    return dict(temperature=float(temp), sigmoid=coefs)


def apply_cal(p, fit):
    a, bias = np.array(fit["sigmoid"]).T
    s = expit(a * logit(p.clip(1e-9, 1 - 1e-9)) + bias).clip(1e-12, 1)
    return dict(
        raw=p,
        temperature=softmax(np.log(p.clip(1e-9, 1)) / fit["temperature"], axis=1),
        sigmoid=s / s.sum(1, keepdims=True),
    )


def interval(values, seq):
    unique, groups = np.unique(seq, return_inverse=True)
    if len(unique) < 5 or len(values) < 15:
        return None
    draws = np.random.default_rng(83).integers(len(unique), size=(2000, len(unique)))
    means = np.bincount(groups, weights=values)[draws].sum(1) / np.bincount(groups)[
        draws
    ].sum(1)
    return np.percentile(means, [2.5, 97.5]).tolist()


def curve(p, actual, seq):
    idx = np.minimum((p * 10).astype(int), 9)
    bins = []
    for i in range(10):
        mask = idx == i
        n = int(mask.sum())
        bins.append(
            dict(
                n=n,
                x=float(p[mask].mean()) if n else None,
                y=float(actual[mask].mean()) if n >= 15 else None,
                ci=interval(actual[mask], seq[mask]),
            )
        )
    slope = None
    if np.ptp(p) > 1e-6 and min(int(actual.sum()), len(p) - int(actual.sum())) >= 20:
        slope = float(
            LogisticRegression(C=1e6)
            .fit(logit(p.clip(1e-8, 1 - 1e-8))[:, None], actual)
            .coef_[0, 0]
        )
    return dict(bins=bins, slope=slope)


def report(p, y, seq):
    m = b.metrics(y, p)
    m.update(
        mce=max(abs(a - c) for _, a, c in m["bins"]),
        ci=interval(b.loss(y, p), seq),
        curves=[curve(p.max(1), p.argmax(1) == y, seq)]
        + [curve(p[:, i], y == i, seq) for i in range(3)],
    )
    return m


def disagreement(ps):
    if len(ps) < 3:
        return dict(state="INSUFFICIENT_EVIDENCE")
    a = np.asarray(ps)

    def entropy(x):
        return -(x * np.log(x.clip(1e-12, 1))).sum(-1)

    mean = a.mean(0)
    vote = np.bincount(a.argmax(1), minlength=3).max() / len(a)
    h = entropy(mean)
    state = (
        "HIGH_UNCERTAINTY"
        if h > 0.98 * np.log(3)
        else (
            "STRONG_AGREEMENT"
            if vote >= 0.85
            else "MODERATE_AGREEMENT" if vote >= 0.65 else "CONFLICTING_FORECASTS"
        )
    )
    return dict(
        state=state,
        agreement=vote,
        entropy=h,
        margin=np.diff(np.sort(mean)[-2:])[0],
        js=float(max(0, h - entropy(a).mean())),
        dispersion=a.std(0).tolist(),
        mean=mean.tolist(),
    )


def withhold(
    d: dict,
    *,
    quality=False,
    fresh=False,
    mandatory=False,
    regime=False,
    in_range=False,
    spread=False,
    validated=False
) -> list:
    reasons = [
        name
        for name, ok in [
            ("quality", quality),
            ("freshness", fresh),
            ("features", mandatory),
            ("regime", regime),
            ("distribution", in_range),
            ("spread", spread),
            ("calibration", validated),
        ]
        if not ok
    ]
    if d["state"] in (
        "HIGH_UNCERTAINTY",
        "CONFLICTING_FORECASTS",
        "INSUFFICIENT_EVIDENCE",
    ):
        reasons.append(d["state"])
    return reasons


def selective(p, y, seq, thresholds):
    results = []
    for q, t in zip([0, 25, 50, 75], thresholds):
        mask = p.max(1) >= t
        n = int(mask.sum())
        loss = b.loss(y, p)[mask]
        acc = (p.argmax(1) == y)[mask]
        results.append(
            dict(
                q=q,
                n=n,
                withheld=1 - n / len(p),
                accuracy=acc.mean() if n else None,
                loss=loss.mean() if n else None,
                classes=np.bincount(y[mask], minlength=3).tolist(),
                ci=interval(loss, seq[mask]),
                accuracy_ci=interval(acc, seq[mask]),
            )
        )
    return results


def drift(a, b):
    x, y = [np.array(v, float) for v in (a, b)]
    miss = float(np.isnan(y).mean() - np.isnan(x).mean())
    x, y = x[np.isfinite(x)], y[np.isfinite(y)]
    if min(len(x), len(y)) < 50:
        return dict(status="INSUFFICIENT_EVIDENCE", missing=miss)
    edges = np.r_[-np.inf, np.unique(np.quantile(x, np.arange(0.1, 1, 0.1))), np.inf]

    def proportions(v):
        n = np.histogram(v, edges)[0] + 0.5
        return n / n.sum()

    f, g = map(proportions, (x, y))
    return dict(
        status="DESCRIPTIVE",
        missing=miss,
        psi=float(((f - g) * np.log(f / g)).sum()),
        ks=float(ks_2samp(x, y, method="asymp").statistic),
        wasserstein=wasserstein_distance(x, y),
        outside=int(((y < x.min()) | (y > x.max())).sum()),
    )


def category(a, b):
    from collections import Counter

    u, v = Counter(a), Counter(b)
    return {k: v[k] / len(b) - u[k] / len(a) for k in sorted(set(a + b))}
