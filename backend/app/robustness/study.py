"""Pre-registered sensitivity cells. No parameter selection."""

from collections import defaultdict
from ..backtesting.engine import children, mirrored
from ..backtesting.execution import run, Config, EXITS
from ..backtesting.replay import REGISTRY, load, save
from ..backtesting.statistics import completed
from .source import OUT, archive, study, protocol
from .variants import horizon, screen, equity, portfolio, percent_signals
from .stats import summary, paired, interval, concentration


def frame_report(p: dict, a: dict, frame: str) -> dict:
    x, control, matrix = study(p, frame)
    bars = x["bars"]
    signals = x["signals"]
    ages = load(OUT / (frame + ".age"))
    for sig in signals:
        sig["segment"] = bars[sig["i"]]["seq"]
    lower = children(a, bars, frame)
    calls = 0

    def replay(method="A", cost="reference", cfg=Config(), items=signals, source=bars):
        nonlocal calls
        calls += 1
        return run(items, source, lower, method, cost, cfg)

    def describe(rows, adverse=None, bootstrap=True):
        return summary(rows, bars, adverse, bootstrap)

    base = replay()
    if [(v["state"], v.get("R")) for v in base] != [
        (v["state"], v.get("R")) for v in control["ledger"]
    ]:
        raise ValueError("Control mismatch")
    stress = replay(cost="adverse")
    free = replay(cost="gross")
    benchmark = replay(items=[mirrored(s) for s in signals])
    for v in benchmark:
        v["side"] *= -1

    def total(rows):
        return sum(v["R"] for v in completed(rows)) if completed(rows) else None

    result = dict(
        frame=frame,
        baseline=describe(base, total(stress)),
        block2=interval(completed(base), width=2),
        paired=paired(base, benchmark),
        rules={},
        cuts={},
        holds={},
        targets={},
        exits={},
        filters={},
        portfolio={},
        stability={},
    )

    def subset(rows, k):
        return [v for v in rows if v["strategy"] == k]

    for r in REGISTRY:
        result["rules"][r.id] = dict(
            describe(subset(base, r.id), total(subset(stress, r.id))),
            freeR=total(subset(free, r.id)),
            **paired(subset(base, r.id), subset(benchmark, r.id)),
        )
    bykey = {(s["at"], s["row"]["id"], s["row"]["side"]): s for s in signals}
    cuts = defaultdict(list)
    for v in base:
        sig = bykey[v["confirmation"], v["strategy"], v["side"]]
        vals = sig["values"]
        rank = vals["atr_pct"]
        for dim, level in dict(
            side=v["side"],
            regime=sig["regime"],
            structure=vals["structure"],
            score=10 * (sig["row"]["score"] // 10),
            volatility=(
                "missing"
                if rank is None
                else "low" if rank <= 20 else "high" if rank >= 80 else "middle"
            ),
            medianSpread="<=0.15" if vals["median"] <= 0.15 else ">0.15",
            riskATR=(
                "<=1"
                if abs(sig["row"]["reference"] - sig["row"]["invalidation"])
                <= vals["atr"]
                else ">1"
            ),
        ).items():
            for k in ("all", v["strategy"]):
                cuts[f"{k}/{dim}/{level}"].append(v)
    result["cuts"] = {k: describe(v) for k, v in cuts.items()}
    result["holdRules"] = {}
    for minutes in p["minutes"]:
        rows = replay(cfg=horizon(frame, minutes))
        result["holds"][minutes] = describe(rows)
        for rule in REGISTRY:
            result["holdRules"][f"{rule.id}/{minutes}"] = describe(
                subset(rows, rule.id)
            )
    for pct in p["percent"]:
        variants = {}
        for cost in ("reference", "adverse"):
            items = percent_signals(signals, bars, pct, cost)
            variants[cost] = replay("D", cost, horizon(frame, 120), items)
        for s in (1, -1):
            ref, adv = ([v for v in z if v["side"] == s] for z in variants.values())
            result["targets"][f"{pct}% {'up' if s==1 else 'down'}"] = dict(
                describe(ref, total(adv)), adverse=describe(adv)
            )
    for m in EXITS:
        rows = base if m == "A" else replay(m)
        costs = {
            k.split("/")[1]: v["summary"]["total"]
            for k, v in matrix.items()
            if k.startswith(m + "/")
        }
        if abs((total(rows) or 0) - costs["reference"]) > 1e-7:
            raise ValueError("Exit drift")
        result["exits"][m] = dict(
            describe(rows, costs["adverse"]), costs=costs, **concentration(rows)
        )
    if frame == "M5":
        for factor in (0.8, 1.2):
            modified = [
                dict(b, atr=b["atr"] * factor if b["atr"] else None) for b in bars
            ]
            result["stability"][f"{factor} ATR"] = describe(
                replay("E", source=modified)
            )
        for hold in (6, 10):
            result["stability"][f"{hold} bars"] = describe(
                replay("E", cfg=Config(hold=hold))
            )
        result["stability"]["Delay 1"] = describe(replay("E", cfg=Config(delay=1)))

    def ids(rows):
        return {
            (v["confirmation"], v["strategy"], v["side"]) for v in rows if "entry" in v
        }

    original = ids(base)
    for i, label in enumerate(p["filters"]):
        selected = screen(signals, ages, i)
        rows = replay(items=selected)
        shared = ids(rows) & original
        result["filters"][label] = dict(
            describe(rows),
            original=len(original),
            retained=len(shared),
            excluded=len(original - shared),
            newlyAdmitted=len(ids(rows) - original),
            reduction=1 - len(shared) / len(original),
            **paired(rows, base),
        )
    for c in (0, 1):
        rows, skipped = portfolio(signals, bars, lower, c)
        calls += 1
        result["portfolio"][c] = dict(
            describe(rows), skipped=skipped, equity=equity(rows, bars)
        )
    result["runs"] = calls
    return result


def main() -> None:
    p = protocol()
    # Reject designs over the limit before reading any market data.
    planned = (
        len(p["evidence"])
        * (8 + len(p["minutes"]) + 2 * len(p["percent"]) + len(p["filters"]) + 2)
        + 5
    )
    if planned > p["budget"]:
        raise ValueError("Experiment limit")
    a = archive(p)
    reports = {}
    for frame in p["evidence"]:
        path = OUT / (frame + ".report")
        d = frame_report(p, a, frame)
        save(path, d)
        reports[frame] = d
        print(frame, d["runs"], d["baseline"]["total"], flush=True)
    count = sum(d["runs"] for d in reports.values())
    if count != planned or count > p["budget"]:
        raise ValueError("Experiment limit")
    save(
        OUT / "summary",
        dict(
            protocol=p,
            runs=count,
            bonferroni=0.05 / (p["budget"] * 30),
            reports=reports,
        ),
    )


if __name__ == "__main__":
    main()
