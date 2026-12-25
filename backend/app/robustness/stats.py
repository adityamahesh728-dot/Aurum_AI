"""Conservative outcomes. Descriptive sequence intervals, no discovery tests."""

from collections import defaultdict, Counter
from statistics import mean, median
import numpy as np
from ..backtesting.statistics import completed, metrics, divide


def interval(trades: list, key: str = "R", width: int = 1) -> dict:
    blocks = defaultdict(list)
    for v in trades:
        blocks[v["seq"]].append(v[key])
    n = len(blocks)
    if n < 10 or len(trades) < 30:
        return {}
    groups = [np.asarray(v) for v in blocks.values()]
    rng = np.random.default_rng(101)
    data = []
    for starts in rng.integers(0, n - width + 1, (500, (n + width - 1) // width)):
        indices = (starts[:, None] + np.arange(width)).ravel()[:n]
        x = np.concatenate([groups[j] for j in indices])
        y = np.r_[0, x.cumsum()]
        loss = -x[x < 0].sum()
        data.append(
            [
                x.mean(),
                (np.maximum.accumulate(y) - y).max(),
                x[x > 0].sum() / loss if loss else np.nan,
            ]
        )
    return {
        k: np.percentile(v, [2.5, 97.5]).tolist()
        for k, v in zip(("expectancy", "drawdown", "factor"), np.asarray(data).T)
        if np.isfinite(v).all()
    }


def category(m: dict, adverse: float | None = None, replicated: bool = False) -> str:
    if not m.get("ci"):
        return "INSUFFICIENT DATA"
    if (
        m["grossR"] > 0 >= m["total"]
        or m["total"] > 0
        and adverse is not None
        and adverse <= 0
    ):
        return "COST SENSITIVE"
    low, high = m["ci"]["expectancy"]
    if high < 0:
        return "HISTORICALLY NEGATIVE"
    if (
        low > 0
        and m["closed"] >= 100
        and adverse is not None
        and adverse > 0
        and m["positiveSequences"] > m["sequences"] / 2
    ):
        return "AWAITING FORWARD VALIDATION" if replicated else "RESEARCH CANDIDATE"
    return "HISTORICALLY INCONCLUSIVE"


def attribution(trades: list, bars: list):
    if not trades:
        return {}
    sums = Counter()
    winners = converted = 0
    reward = []
    for v in trades:
        u = v["risk"]
        b = bars[v["index"]]
        spread = v["spread"]
        slip = 2 * v["slip"]
        fee = v["fee"]
        finance = v["financing"]
        residual = v["charges"] - spread - slip - fee - finance
        if abs(v["grossR"] - v["charges"] / u - v["R"]) > 1e-7:
            raise ValueError("Settlement drift")
        gap = v["side"] * (bars[v["index"] + 1]["open"] - v["reference"])
        for k, x in dict(
            spreadR=spread,
            slipR=slip,
            commissionR=fee,
            financingR=finance,
            roundingR=residual,
            entryGapR=gap,
        ).items():
            sums[k] += x / u
        sums["timeoutR"] += v["R"] if v["reason"] == "timeout" else 0
        sums["risk"] += u
        sums["costATR"] += v["charges"] / b["atr"]
        if v["target"] is not None:
            reward.append(v["charges"] / abs(v["target"] - v["entry"]))
        if v["grossR"] > 1e-9:
            winners += 1
            converted += int(v["R"] < 0)
    n = len(trades)
    return dict(
        **sums,
        meanRisk=sums["risk"] / n,
        meanCostATR=sums["costATR"] / n,
        costReward=mean(reward) if reward else None,
        grossWinners=winners,
        converted=converted,
        convertedFraction=divide(converted, winners)
    )


def summary(
    rows: list, bars: list, adverse: float | None = None, bootstrap: bool = True
) -> dict:
    m = metrics(rows, len(bars))
    t = completed(rows)
    n = len(t)
    times = [
        (v["exitTime"] - v["entryTime"]) / 60
        for v in t
        if v["reason"] in ("target", "gap target")
    ]
    seq = Counter()
    for v in t:
        seq[str(v["seq"])] += v["R"]
    m.update(
        ci=interval(t) if bootstrap else {},
        positiveSequences=sum(x > 0 for x in seq.values()),
        targetHits=len(times),
        stopHits=sum(v["reason"] in ("stop", "gap stop") for v in t),
        medianMinutes=median(times) if times else None,
        hitRate=divide(len(times), n),
        censorRate=divide(m["counts"]["censored"], len(rows)),
        grossMean=divide(m["grossR"], n),
        meanCostR=divide(m["costR"], n),
        **attribution(t, bars)
    )
    if bootstrap:
        m["category"] = category(m, adverse)
    return m


def paired(rows: list, baseline: list) -> dict:
    def key(x):
        return (x["strategy"], x["side"], x["confirmation"])

    b = {key(x): x["R"] for x in completed(baseline)}
    pairs = [dict(x, delta=x["R"] - b[key(x)]) for x in completed(rows) if key(x) in b]
    return dict(
        pairs=len(pairs),
        delta=mean(x["delta"] for x in pairs) if pairs else None,
        pairedCI=interval(pairs, "delta").get("expectancy"),
    )


def concentration(rows: list) -> dict:
    t = completed(rows)
    xs = sorted(v["R"] for v in t)
    if not xs:
        return {}
    wins = [v for v in reversed(xs) if v > 0]
    seq = Counter()
    for v in t:
        seq[str(v["seq"])] += v["R"]
    k = len(xs) // 10
    return dict(
        median=median(xs),
        trimmed=mean(xs[k : len(xs) - k]),
        withoutOne=sum(xs) - sum(wins[:1]),
        withoutFive=sum(xs) - sum(wins[:5]),
        sequenceR=seq,
    )
