"""Independent strategy sleeves and an optional capped pool."""

from dataclasses import asdict
from .execution import run, Config, COSTS, EXITS
from .statistics import metrics, table, walk, uncertainty
from .replay import FRAMES, REGISTRY


def children(a: dict, bars: list, frame: str) -> dict:
    if frame == "M1":
        return {}
    minutes = {v["time"]: v for g in a["groups"]["M1"] for v in g}
    return {
        b["time"]: [minutes[t] for t in range(b["time"], b["end"], 60) if t in minutes]
        for b in bars
    }


def mirrored(sig: dict) -> dict:
    r = sig["row"]
    ref = r["reference"]
    dest = r["scenario"]["structuralTarget"]
    return dict(
        sig,
        row=dict(
            r,
            side=-r["side"],
            invalidation=2 * ref - r["invalidation"],
            scenario=dict(
                structuralTarget=2 * ref - dest if dest is not None else None
            ),
        ),
    )


def evaluate(
    source: dict,
    lower: dict,
    cfg: Config,
    method="A",
    cost="reference",
    strategy="all",
    side=0,
    pooled=False,
    progress=lambda n: None,
):
    bars = source["bars"]
    n = len(bars)
    signals = [
        s
        for s in source["signals"]
        if (strategy == "all" or s["row"]["id"] == strategy)
        and (not side or s["row"]["side"] == side)
    ]

    def execute(m, c, items=signals):
        return run(items, bars, lower, m, c, cfg, pooled)

    scenarios = {}
    records = []
    for m in EXITS:
        scenarios[m] = {}
        for c in COSTS:
            progress(len(scenarios))
            rows = execute(m, c)
            scenarios[m][c] = metrics(rows, n)
            if (m, c) == (method, cost):
                records = rows

    def group(key):
        return table(records, key, n)

    strategies = group(lambda v: v["strategy"])
    for rule in REGISTRY:
        if strategy in ("all", rule.id):
            strategies.setdefault(rule.id, metrics([], n))
    summary = metrics(records, n, True)
    if cfg.account_units:
        summary["account"] = [cfg.account_units + x for x, _ in summary["curve"]]
    detail = {(s["i"], s["row"]["id"], s["row"]["side"]): s for s in signals}
    for v in records:
        s = detail[v["index"], v["strategy"], v["side"]]
        v.update(
            score=s["row"]["score"],
            regime=s["regime"],
            volatility=bars[v["index"]]["atr_pct"],
        )
    report = dict(
        summary=summary,
        strategies=strategies,
        scenarios=scenarios,
        direction=group(lambda v: v["side"]),
        regime=group(lambda v: v["regime"]),
        volatility=group(
            lambda v: (
                "unknown"
                if v["volatility"] is None
                else (
                    "low"
                    if v["volatility"] <= 20
                    else "high" if v["volatility"] >= 80 else "normal"
                )
            )
        ),
        score=group(lambda v: 10 * (v["score"] // 10)),
        baseline=metrics(execute(method, cost, [mirrored(s) for s in signals]), n),
        walk=walk(records, bars, cfg.delay + cfg.hold),
        statistics=uncertainty(records),
        ledger=records,
        config=asdict(cfg),
    )
    return report


def matrix(source: dict, lower: dict, cfg: Config):
    out = {}
    bars = source["bars"]
    n = len(bars)
    for m in EXITS:
        for cost in COSTS:
            rows = run(source["signals"], bars, lower, m, cost, cfg)
            out[m + "/" + cost] = dict(
                summary=metrics(rows, n),
                strategies=table(rows, lambda v: v["strategy"], n),
                signed=table(rows, lambda v: v["strategy"] + str(v["side"]), n),
            )
    return out
