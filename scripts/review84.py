"""Separate asynchronous explanations and scheduled descriptive review."""

import fcntl, json, time
from collections import Counter
import numpy as np
import sqlalchemy as sa
from threadpoolctl import threadpool_limits
from scripts import shadow84 as w, reliability83 as rel
from scripts.shadow84 import s, b, sha, verified
from backend.app.ml.schema import digest
from backend.app.ml.feature_store import save

MILESTONES = (50, 100, 250, 500)


def independent(rows: list) -> int:
    due = 0
    n = 0
    for x in rows:
        if x["reference"] >= due:
            due = x["reference"] + 3600
            n += 1
    return n


def describe(rows: list) -> dict:
    y = np.array([s.LABELS.index(a["label"]) for a in rows])
    days = np.array([a["reference"] // 86400 for a in rows])
    values = {}
    for name in s.MODELS:
        p = np.array([s.probabilities(a["forecasts"][name]["p"]) for a in rows])
        scores = b.metrics(y, p)
        losses = b.loss(y, p)
        if name == "frequency":
            baseline = losses
        diff = losses - baseline
        ci = None
        if len(set(days)) >= 10:
            distinct, idx = np.unique(days, return_inverse=True)
            sampled = np.random.default_rng(84).integers(
                len(distinct), size=(2000, len(distinct))
            )
            bootstrap = np.bincount(idx, weights=diff)[sampled].sum(1) / np.bincount(
                idx
            )[sampled].sum(1)
            ci = np.percentile(bootstrap, [2.5, 97.5]).tolist()
        scores.update(delta=diff.mean(), interval=ci)
        values[name] = scores
    return dict(
        n=len(rows), nonoverlap=independent(rows), days=len(set(days)), models=values
    )


def monitor(rows: list, fit) -> dict:
    """Descriptive only. Compare equal-length first and last panels after 100."""
    ref = json.loads(verified(fit["reference"]))
    x = [s.projected(a["snapshot"]) for a in rows]
    fields = {
        k: rel.drift(v, [r.get(k, np.nan) for r in x]) for k, v in ref["fields"].items()
    }

    def categorical(base, current):
        return rel.category(list(Counter(base).elements()), current)

    stats = dict(
        features=fields,
        labels=categorical(ref["labels"], [a["label"] for a in rows]),
        regimes=categorical(ref["regimes"], [r.get("regime", "Uncertain") for r in x]),
        r84=Counter(s.regime(r) for r in x),
    )
    if len(rows) >= 100:

        def shift(v):
            return rel.drift(v[:50], v[-50:])

        stats["js"] = shift([a["forecasts"]["LR"]["disagreement"]["js"] for a in rows])
        stats["changes"] = {}
        for name in s.MODELS:
            p = np.array([a["forecasts"][name]["p"] for a in rows])
            loss = b.loss(np.array([s.LABELS.index(a["label"]) for a in rows]), p)
            stats["changes"][name] = dict(
                prediction=[shift(t) for t in p.T],
                loss_change=loss[-50:].mean() - loss[:50].mean(),
            )
    return stats


def checkpoints(rows: list, fit: dict) -> None:
    terminal = []
    for a in rows:
        if not a["status"]:
            break
        if a["status"] == "RESOLVED":
            terminal.append(a)
    for n in MILESTONES:
        path = s.ROOT / (s.VERSION + "-" + str(n) + ".json")
        if len(terminal) < n or path.exists():
            continue
        block = terminal[:n]
        value = dict(
            describe(block),
            drift=monitor(block, fit),
            fingerprint=digest([a["reference"] for a in block]),
            experiment=s.VERSION,
        )
        save(path, dict(value=value, checksum=digest(value)))


def explain(row, fit, models):
    import shap

    x = s.projected(row.snapshot)
    forecasts = w.forecasts(models, fit, row.snapshot, s.VERSION)
    detail = {}
    for k, v in forecasts.items():
        saved = row.forecasts[k]
        if (
            saved["id"] != v["id"]
            or saved["features"] != v["features"]
            or saved["hash"] != v["hash"]
            or saved["snapshot"] != v["snapshot"]
            or not np.allclose(saved["p"], v["p"], rtol=0, atol=1e-10)
        ):
            raise ValueError("Forecast mismatch")
        if k == "frequency":
            detail[k] = dict(
                unit="probability",
                method="constant",
                base=v["p"],
                output=v["p"],
                values={},
            )
            continue
        m, p, xtrain = models["RF-G" if k == "RF-T" else k]
        z = b.transform([dict(x=x)], p)
        unit = "probability"
        out = np.array(v["p"])
        if k == "LR":
            unit = "logit"
            method = "Linear SHAP"
            weights, intercept = np.asarray(m["weights"]), np.asarray(m["intercept"])
            out = (z @ weights.T + intercept)[0]
            ex = shap.LinearExplainer(
                (weights, intercept),
                shap.maskers.Independent(xtrain, max_samples=len(xtrain)),
            )
            phi = ex.shap_values(z)[0]
            base = np.asarray(ex.expected_value)
        elif k == "RF-T":
            method = "Permutation SHAP (approximate)"
            bg = xtrain[np.linspace(0, len(xtrain) - 1, 8, dtype=int)]

            def predict(a):
                return w.softmax(
                    np.log(m.predict_proba(a).clip(1e-9, 1)) / fit["temperature"],
                    axis=1,
                )

            result = shap.PermutationExplainer(predict, bg, seed=84)(
                z, max_evals=2 * z.shape[1] + 1, silent=True
            )
            phi, base = result.values[0], result.base_values[0]
        else:
            method = "Tree SHAP"
            ex = shap.TreeExplainer(m, feature_perturbation="tree_path_dependent")
            phi = ex.shap_values(z)[0]
            base = np.asarray(ex.expected_value)
        if not np.allclose(base + phi.sum(0), out, rtol=0, atol=1e-6):
            raise ValueError("Additivity failed")
        detail[k] = dict(
            unit=unit,
            method=method,
            base=base.tolist(),
            output=out.tolist(),
            values=dict(zip(p["columns"], phi.tolist())),
        )
    return detail


def cycle(proto, models):
    with w.engine().connect() as db:
        w.active(db, proto)
        row = (
            db.execute(
                sa.text(
                    """select p.reference,p.forecasts,p.snapshot from shadow_panel p
        left join shadow_explanation x using(experiment,reference)
        where p.experiment=:e and p.reason is null and x.reference is null order by p.reference limit 1"""
                ),
                dict(e=s.VERSION),
            )
            .mappings()
            .first()
        )
        rows = (
            db.execute(
                sa.text(
                    """select p.reference,p.snapshot,p.forecasts,r.status,r.detail->>'label' as label
        from shadow_panel p left join shadow_result r using(experiment,reference)
        where p.experiment=:e and p.reason is null order by p.reference limit 5000"""
                ),
                dict(e=s.VERSION),
            )
            .mappings()
            .all()
        )
    if row:
        value = explain(row, proto["fit"], models)
        with w.engine().begin() as db:
            db.execute(
                sa.text(
                    "insert into shadow_explanation(experiment,reference,detail) values(:e,:t,cast(:d as jsonb)) on conflict do nothing"
                ),
                dict(
                    e=s.VERSION, t=row.reference, d=json.dumps(value, allow_nan=False)
                ),
            )
    checkpoints(rows, proto["fit"])


def main():
    with (s.ROOT / "review.lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        proto = w.protocol()
        models = w.load_models(proto["fit"])
        while True:
            status = "online"
            try:
                cycle(proto, models)
            except (sa.exc.SQLAlchemyError, ValueError, OSError) as exc:
                status = type(exc).__name__
                print(status, flush=True)
            save(s.ROOT / "review.json", dict(status=status, at=time.time()))
            time.sleep(30)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
