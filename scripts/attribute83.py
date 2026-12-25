"""Publish private, content-addressed fold explanations for research diagnostics."""

from scripts.explain83 import attribution, NAMES, c, BASE, TARGET
from backend.app.ml.feature_store import save
from backend.app.ml.schema import digest
from threadpoolctl import threadpool_limits
from pathlib import Path
import time

OUT = BASE / "explanations83"


def main():
    start = time.time()
    rows = c.inputs()[TARGET]
    index = {}
    for j, (train, test, _) in enumerate(c.b.folds(rows, False, False)):
        for name in NAMES:
            print(j, name, flush=True)
            summary, records, _ = attribution(name, j, train, test)
            report = dict(
                model=name,
                fold=j,
                schema="X7.1",
                target=TARGET,
                frame="M15",
                summary=summary,
                records=records,
            )
            key = digest(report)
            save(OUT / (key + ".json"), report)
            index[f"{name}-{j}"] = key
    save(
        OUT / "index.json",
        dict(
            index=index,
            code=digest(Path("scripts/explain83.py").read_text()),
            start=start,
            seconds=time.time() - start,
            rss=c.rss(),
        ),
    )


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
