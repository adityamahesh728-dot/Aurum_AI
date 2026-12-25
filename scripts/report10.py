"""Rebuild readable local comparisons without touching the source archive."""

import json, csv
from backend.app.backtesting.jobs import BASE, RUNS, load, REGISTRY
from backend.app.backtesting.statistics import uncertainty


def write(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    ref = json.loads((BASE / "audit.json").read_bytes())
    write(
        BASE / "audit.csv",
        [
            dict(frame="M5", strategyDirection=k, condition=reason, n=n)
            for k, counts in ref["counts"].items()
            for reason, n in counts.items()
        ],
    )
    for matrix in RUNS.glob("*/matrix"):
        folder = matrix.parent
        if not (folder / "report").exists():
            continue
        r = load(folder / "report")
        if r["pin"] != ref["pin"]:
            continue
        rows = []
        uncertainty_by_rule = {}
        for rule in REGISTRY:
            subset = [v for v in r["ledger"] if v["strategy"] == rule.id]
            uncertainty_by_rule[rule.id] = uncertainty(subset)
        (folder / "uncertainty.json").write_text(
            json.dumps(uncertainty_by_rule, indent=2)
        )
        for method, values in load(matrix).items():
            for rule in REGISTRY:
                for s in (1, -1):
                    d = values["signed"].get(rule.id + str(s), {})
                    rows.append(
                        dict(
                            frame=r["request"]["frame"],
                            strategy=rule.id,
                            side=s,
                            simulation=method,
                            signals=d.get("signals", 0),
                            entered=d.get("entered", 0),
                            closed=d.get("closed", 0),
                            **{
                                k: d.get(k) if d.get("closed") else None
                                for k in (
                                    "total",
                                    "grossR",
                                    "drawdown",
                                    "expectancy",
                                    "profitFactor",
                                    "winRate",
                                    "optimisticR",
                                    "breakEvenCost",
                                    "independentProxy",
                                )
                            }
                        )
                    )
        write(folder / "comparison.csv", rows)
        print(folder.name, r["request"]["frame"], len(rows))


if __name__ == "__main__":
    main()
