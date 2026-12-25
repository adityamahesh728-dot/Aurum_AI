"""Frozen chronological oracle and exclusion audit, no performance outcomes."""

import json
from collections import Counter, defaultdict
from backend.app.backtesting.freeze import BASE, fingerprint
from backend.app.strategies.api import scan
from backend.app.strategies.lifecycle import advance


def main():
    BASE.mkdir(exist_ok=True, parents=True)
    pin = fingerprint()
    print(pin, flush=True)
    counts = defaultdict(Counter)
    oracle = {}
    prev = {}
    for t in range(1797936600, 1797963601, 300):
        d = scan("M5", "strict", t)
        assert d["stamp"] == t
        oracle[t] = {}
        for r in d["rows"]:
            k = r["id"] + str(r["side"])
            v = advance(prev.get(k), r, t, 300)
            prev[k] = v
            counts[k].update(
                [r["status"], *r["risks"], *r["contradictions"], *r["missing"]]
            )
            if v["confirmed"] == t:
                counts[k]["first"] += 1
            oracle[t][k] = [
                r[j]
                for j in (
                    "status",
                    "score",
                    "boundary",
                    "invalidation",
                    "missing",
                    "risks",
                )
            ]
    assert pin == fingerprint()
    (BASE / "audit.json").write_text(
        json.dumps(dict(pin=pin, counts=counts, oracle=oracle))
    )
    print(sum(counts.values(), Counter()))


if __name__ == "__main__":
    main()
