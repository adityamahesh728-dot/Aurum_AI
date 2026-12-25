"""Incrementally project frozen development SHAP features, never future observations."""

from scripts.explain83 import NAMES
from scripts.attribute83 import OUT
from backend.app.ml.research81 import read_checked
from backend.app.ml.schema import digest
from backend.app.ml.feature_store import save
import json


def project(summary: dict, row: dict) -> dict:
    """Merge missing flags with parent contributions without changing additive output."""
    groups = {}
    for k, v in zip(summary["columns"], row["contributions"], strict=True):
        key = k.removesuffix("_missing")
        prev = groups.setdefault(key, [0.0, 0.0, 0.0])
        for j in range(3):
            prev[j] += v[j]
    return groups


def main():
    # A new fold invalidates only its own projection.
    index = json.loads((OUT / "index.json").read_bytes())["index"]
    for name in NAMES:
        for j in range(3):
            key = index[f"{name}-{j}"]
            dest = OUT / (key + ".projection.json")
            if dest.exists():
                continue
            source = read_checked(OUT / (key + ".json"), key)
            rows = {
                str(r["time"]): project(source["summary"], r) for r in source["records"]
            }
            save(dest, dict(data=rows, checksum=digest(rows)))


if __name__ == "__main__":
    main()
