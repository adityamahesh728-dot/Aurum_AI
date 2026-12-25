"""Paired development-only regime diagnostics. No targets or forecasts."""

from collections import Counter
import json
from backend.app.ml.feature_store import BASE, load
from backend.app.ml.research81 import DATA
from backend.app.ml.shadow84 import regime


def stability():
    folder = BASE / "strict"
    parts = json.loads((folder / (DATA + ".manifest.json")).read_bytes())["parts"]
    counts = Counter()
    for part in [p for p in parts if p["frame"] == "M15"][:18]:
        prev = None
        for row in load(folder, part["features"]):
            x = row["values"]
            pair = (
                x.get("regime", "Uncertain") if "squeeze" in x else "INSUFFICIENT_DATA",
                regime(x),
            )
            if prev:
                a, b = [
                    not {i, j}.intersection(
                        {"INSUFFICIENT_DATA", "UNCERTAIN", "Uncertain"}
                    )
                    for i, j in zip(prev, pair)
                ]
                key = (
                    "common"
                    if a and b
                    else "original only" if a else "R84 only" if b else "neither"
                )
                counts[key] += 1
                for i, ok in enumerate((a, b)):
                    if ok and prev[i] != pair[i]:
                        counts[key + (" original", " R84")[i]] += 1
                        if i:
                            counts[" → ".join((prev[i], pair[i]))] += 1
            prev = pair
    return counts


if __name__ == "__main__":
    print(stability())
