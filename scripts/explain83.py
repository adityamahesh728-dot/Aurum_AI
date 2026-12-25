"""Strict historical attributions. Never consume prospective data."""

from collections import Counter, defaultdict
from hashlib import sha256
import json, pickle
import numpy as np
import shap
from scripts import compare82 as c
from scripts.trees82 import proba
from backend.app.ml.feature_store import BASE, load
from backend.app.ml.research81 import DATA, PIN, read_checked, STORE
from backend.app.ml.eligibility import RIGHT_TS

REF = "52eb1de6b7d93669c67d554e265c5d314a1be07386631c7b55ce684aa69e7d1c"
TARGET = "direction_4"
NAMES = ["LR", "Extra-G", "RF-G", "XGB-G", "LGB-G", "Cat-G", "Hist-G", "Extra-E"]
GROUPS = {
    "Price action": "return_1 return_3 body_ratio upper_wick lower_wick position_10 body_atr",
    "Technical": "ema_distance_9 ema_distance_20 rsi histogram adx relative_volume",
    "Volatility": "atr return_sd bandwidth",
    "Support and resistance": "support_atr resistance_atr support_score resistance_score",
    "Chart patterns": "pattern_bias pattern_count pattern_quality",
    "Market structure": "internal recent_bos choch_age",
    "Liquidity": "sweep_age displacement",
    "Temporal": "",
}


def diagnosis(x: dict) -> tuple:
    votes = ["ema_distance_20", "ema_spread", "slope20", "di_delta", "histogram"]
    missing = [k for k in votes + ["adx", "atr_pct", "squeeze"] if x.get(k) is None]
    if missing:
        return "INSUFFICIENT_DATA", missing
    if x.get("regime", "Uncertain") != "Uncertain":
        return "CLASSIFIED_REGIME", []
    signs = [np.sign(x[k]) for k in votes]
    if min(signs) < 0 < max(signs):
        return "CONFLICTING_EVIDENCE", []
    if 20 <= x["adx"] < 25:
        return "TRANSITIONAL_MARKET", []
    return "UNCERTAIN_REGIME", []


def audit():
    root = BASE / "strict"
    raw = (root / (DATA + ".manifest.json")).read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Publication")
    coverage = defaultdict(Counter)
    context = {}
    for part in json.loads(raw)["parts"]:
        if part["start"] < RIGHT_TS:
            raise ValueError("Protected")
        for row in load(root, part["features"]):
            if not row["eligible"]:
                continue
            x = row["values"]
            code, missing = diagnosis(x)
            coverage[part["frame"]][code] += 1
            if row["frame"] == "M15":
                t = row["prediction"]
                e = row["events"]
                if max(e.values(), default=t) > t:
                    raise ValueError("Future confirmation")
                context[t] = dict(
                    reason=code,
                    missing=missing,
                    higher="H1" in row["support"],
                    pattern=x.get("pattern_type"),
                    detected=e.get("pattern_detected"),
                    confirmed=x.get("pattern_confirmed"),
                    active=x.get("pattern_count"),
                    atr=x.get("atr_pct"),
                    regime=x.get("regime", "Uncertain"),
                )
    coverage["H4"]["CLASSIFIED_REGIME"] += 0
    return coverage, context


def background(train, test, p):
    if (
        min(r["prediction"] for r in train) < RIGHT_TS
        or max(r["outcome"] for r in train) + 900 >= test[0]["prediction"]
    ):
        raise ValueError("Contaminated background")
    return c.b.transform(train, p)


def check_additivity(base, phi, output):
    residual = float(np.abs(np.asarray(base) + phi.sum(axis=1) - output).max())
    if not np.isfinite(residual) or residual > 1e-5:
        raise ValueError("Invalid SHAP sum")
    return residual


def attribution(name, j, train, test):
    old = read_checked(c.OUT / (REF + ".json"), REF)["runs"][0]["folds"][j]
    if old["train"] != c.b.period(train) or old["validation"] != c.b.period(test):
        raise ValueError("Fold")
    interaction = {}
    if name == "LR":
        m = read_checked(STORE / (c.REF + ".json"), c.REF)["runs"][0]["folds"][j][
            "models"
        ]["D"]
        p = m["preprocessing"]
        x = background(train, test, p)
        z = c.b.transform(test, p)
        w, bias = np.array(m["weights"]), np.array(m["intercept"])
        ex = shap.LinearExplainer(
            (w, bias), shap.maskers.Independent(x, max_samples=len(x))
        )
        phi = ex.shap_values(z)
        base = ex.expected_value
        output = z @ w.T + bias
        prob = c.b.predict(z, m)
        method = "Linear SHAP · logits"
    else:
        key = old["models"][name]["artifact"]["sha256"]
        payload = (c.OUT / "models" / (key + ".pkl")).read_bytes()
        if sha256(payload).hexdigest() != key:
            raise ValueError("Untrusted artifact")
        m, p = pickle.loads(payload)
        x = background(train, test, p)
        z = c.b.transform(test, p)
        output = prob = proba(m, z)
        if name.startswith(("Extra", "RF")):
            ex = shap.TreeExplainer(m, feature_perturbation="tree_path_dependent")
            phi = ex.shap_values(z)
            base = ex.expected_value
            method = "Tree SHAP · probability"
            if name == "Extra-E":
                pairs = np.abs(ex.shap_interaction_values(z)).mean(axis=(0, 3))
                interaction = {
                    p["columns"][i] + " × " + p["columns"][k]: float(pairs[i, k])
                    for i in range(len(pairs))
                    for k in range(i)
                }
        else:
            bg = x[np.linspace(0, len(x) - 1, 8, dtype=int)]
            ex = shap.PermutationExplainer(lambda a: proba(m, a), bg, seed=83)
            values = ex(z, max_evals=2 * z.shape[1] + 1, batch_size=512, silent=True)
            phi, base = values.values, values.base_values[0]
            method = "Permutation SHAP · probability (approximate)"
    y = c.encode(test, TARGET)
    if abs(c.b.loss(y, prob).mean() - old["models"][name]["scores"]["loss"]) > 1e-7:
        raise ValueError("Forecast mismatch")
    phi = np.asarray(phi)
    error = check_additivity(base, phi, output)
    columns = p["columns"]

    def stats(values):
        return dict(
            magnitude=float(abs(values).mean()),
            classes=abs(values).mean(0).tolist(),
            positive=values.clip(min=0).mean(0).tolist(),
            negative=values.clip(max=0).mean(0).tolist(),
        )

    features = {k: stats(phi[:, i]) for i, k in enumerate(columns)}
    groups = {}
    for k, names in GROUPS.items():
        indices = [
            i
            for i, f in enumerate(columns)
            if f.removesuffix("_missing") in names.split()
        ]
        if indices:
            groups[k] = stats(phi[:, indices].sum(axis=1))
    corr = np.corrcoef(x.T)
    warnings = [
        [columns[i], columns[k], float(corr[i, k])]
        for i, k in zip(*np.where(np.triu(abs(corr), 1) >= 0.85))
    ]
    summary = dict(
        method=method,
        version="8.1" if name == "LR" else "8.2",
        base=np.asarray(base).tolist(),
        error=error,
        features=features,
        groups=groups,
        correlations=warnings,
        interactions=interaction,
        columns=columns,
    )
    records = [
        dict(
            time=r["prediction"],
            inputs={k: r["x"].get(k) for k in p["names"]},
            standardized=z[i].tolist(),
            contributions=phi[i].tolist(),
            output=output[i].tolist(),
            probabilities=prob[i].tolist(),
        )
        for i, r in enumerate(test)
    ]
    return summary, records, prob
