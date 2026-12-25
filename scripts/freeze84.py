"""One explicit final development fit. Never invoked from a service."""

import json, pickle, hashlib
from collections import Counter
import numpy as np
from threadpoolctl import threadpool_limits
from scripts import compare82 as c, reliability83 as rel
from scripts.trees82 import create, proba, GROUP, FOREST
from backend.app.ml.shadow84 import ROOT, VERSION, MODELS, regime, LABELS
from backend.app.ml.feature_store import save, load, BASE, atomic, code_version
from backend.app.ml.schema import digest
from backend.app.ml.research81 import DATA, PIN
from backend.app.ml.eligibility import RIGHT_TS


def coverage():
    folder = BASE / "strict"
    parts = json.loads((folder / (DATA + ".manifest.json")).read_bytes())["parts"]
    counts = {k: Counter() for k in ["original", "R84"]}
    for part in [a for a in parts if a["frame"] == "M15"][:18]:
        prev = {}
        for row in load(folder, part["features"]):
            x = row["values"]
            for k, v in [
                (
                    "original",
                    (
                        x.get("regime", "Uncertain")
                        if "squeeze" in x
                        else "INSUFFICIENT_DATA"
                    ),
                ),
                ("R84", regime(x)),
            ]:
                q = counts[k]
                q["total"] += 1
                q[v] += 1
                if v not in ("INSUFFICIENT_DATA", "UNCERTAIN", "Uncertain"):
                    q["classified"] += 1
                    if k in prev:
                        q["adjacent"] += 1
                        q["switches"] += int(prev[k] != v)
                    prev[k] = v
                else:
                    prev.pop(k, None)
    return counts


def main():
    if (ROOT / "fit.json").exists():
        raise ValueError("Final fit already exists")
    rows = c.inputs()["direction_4"]
    if (
        len(rows) != 1249
        or min(r["first"] if "first" in r else r["prediction"] for r in rows) < RIGHT_TS
    ):
        raise ValueError("Development sample")
    y = c.encode(rows, "direction_4")

    def forest(train, name):
        alg, group = name.split("-")
        p = c.b.prepare(train, GROUP[group])
        x = c.b.transform(train, p)
        m = create(alg).fit(x, c.encode(train, "direction_4"))
        return m, p, x

    calibration = []
    for train, test, n in c.b.folds(rows, False, False):
        rf, p, _ = forest(train, "RF-G")
        calibration.extend(zip(test, proba(rf, c.b.transform(test, p))))
    cv, probs = zip(*calibration)
    temp = rel.fit_cal(
        np.array(probs), c.encode(cv, "direction_4"), [r["segment"] for r in cv]
    )["temperature"]
    models = {k: forest(rows, k) for k in ("Extra-G", "Extra-E", "RF-G")}
    lr = c.b.fit(rows, y, "D")
    models["LR"] = (lr, lr["preprocessing"], c.b.transform(rows, lr["preprocessing"]))
    freq = np.bincount(y, minlength=3) / len(y)

    def write(name, body):
        sha = hashlib.sha256(body).hexdigest()
        atomic(ROOT / (sha + ".bin"), body)
        return sha

    hashes = {k: write(k, pickle.dumps(m, protocol=5)) for k, m in models.items()}
    hashes["RF-T"] = digest([hashes["RF-G"], temp])
    hashes["frequency"] = digest(freq.tolist())
    fields = sorted(set().union(*(p["names"] for _, p, _ in models.values())))
    reference = dict(
        fields={k: [v["x"].get(k) for v in rows] for k in fields},
        regimes=Counter(r["x"].get("regime", "Uncertain") for r in rows),
        labels=Counter(r["value"] for r in rows),
    )
    ref = write("reference", json.dumps(reference, allow_nan=False).encode())
    manifest = dict(
        version=VERSION,
        dataset=DATA,
        pin=PIN,
        code=code_version(),
        fingerprint=digest(rows),
        artifacts=hashes,
        preprocessing={k: digest(p) for k, (_, p, _) in models.items()},
        reference=ref,
        models=MODELS,
        training=c.b.period(rows),
        last_outcome=max(v["outcome"] for v in rows),
        freq=freq.tolist(),
        temperature=temp,
        calibration=c.b.period(cv),
        lr=c.b.PARAM,
        forest=FOREST,
        coverage=coverage(),
    )
    save(ROOT / "fit.json", manifest)
    print(digest(manifest), manifest["training"], manifest["coverage"], temp)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
