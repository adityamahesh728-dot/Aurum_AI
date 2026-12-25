"""Realized one-risk units. Never annualize an irregular trade series."""

from collections import Counter, defaultdict
from itertools import groupby
from statistics import mean
import random
import numpy as np
from .replay import dt


def divide(a, b):
    return a / b if b else None


def path(xs: list) -> dict:
    balance = peak = dd = age = duration = 0
    curve = []
    for x in xs:
        balance += x
        peak = max(peak, balance)
        age = age + 1 if balance < peak else 0
        duration = max(duration, age)
        dd = max(dd, peak - balance)
        curve.append((balance, peak - balance))
    return dict(
        curve=curve,
        total=balance,
        drawdown=dd,
        duration=duration,
        winningStreak=max(
            (
                sum(1 for _ in g)
                for positive, g in groupby(xs, key=lambda v: v > 0)
                if positive
            ),
            default=0,
        ),
        losingStreak=max(
            (
                sum(1 for _ in g)
                for negative, g in groupby(xs, key=lambda v: v < 0)
                if negative
            ),
            default=0,
        ),
    )


def completed(records):
    return sorted(
        (v for v in records if v["state"] in ("resolved", "ambiguous")),
        key=lambda v: v["exitTime"],
    )


def metrics(records: list, length: int, details=False) -> dict:
    trades = completed(records)
    rs = [v["R"] for v in trades]
    n = len(rs)
    pos = [x for x in rs if x > 0]
    neg = [x for x in rs if x < 0]
    p = path(rs)
    curve = p.pop("curve")
    occupancy = set()
    independent = 0
    last = -1
    for v in trades:
        if v["entryTime"] >= last:
            independent += 1
            last = v["exitTime"]
    for v in records:
        if "entry" in v:
            occupancy.update(range(v["last"] - v["holding"] + 1, v["last"] + 1))
    m = dict(
        **p,
        signals=len(records),
        entered=sum("entry" in v for v in records),
        closed=n,
        counts=Counter(v["state"] for v in records),
        reasons=Counter(v["reason"] for v in records),
        independentProxy=independent,
        sequences=len({v["seq"] for v in trades}),
        timeout=sum(v["reason"] == "timeout" for v in trades),
        wins=len(pos),
        losses=len(neg),
        flat=n - len(pos) - len(neg),
        winRate=divide(len(pos), n),
        positiveR=sum(pos),
        negativeR=sum(neg),
        profitFactor=divide(sum(pos), -sum(neg)),
        averageWin=mean(pos) if pos else None,
        averageLoss=mean(neg) if neg else None,
        grossR=sum(v["grossR"] for v in trades),
        costR=sum(v["charges"] / v["risk"] for v in trades),
        expectancy=divide(p["total"], n),
        optimisticR=sum(v["upperR"] for v in trades),
        unambiguousR=sum(v["R"] for v in trades if v["state"] == "resolved"),
        recovery=divide(p["total"], p["drawdown"]),
        exposure=divide(len(occupancy), length),
        averageHold=divide(sum(v["holding"] for v in trades), n),
        mfe=max((v["mfe"] for v in trades), default=None),
        mae=min((v["mae"] for v in trades), default=None),
        breakEvenCost=divide(
            sum(v["grossR"] for v in trades), sum(1 / v["risk"] for v in trades)
        ),
        eligibleEntries=sum("entry" in v for v in records),
        sharpe=None,
        sortino=None
    )
    if details:
        months = Counter()
        for v in trades:
            months[dt(v["exitTime"]).strftime("%Y-%m")] += v["R"]
        m.update(months=months, curve=curve)
    return m


def table(records, key, length):
    groups = defaultdict(list)
    for v in records:
        groups[str(key(v))].append(v)
    return {k: metrics(v, length) for k, v in groups.items()}


def walk(records, bars, horizon):
    groups = list(dict.fromkeys(b["seq"] for b in bars))
    out = []
    for i in range(3, len(groups)):

        def sample(seq):
            rows = [v for v in records if bars[v["index"]]["seq"] in seq]
            return dict(
                start=seq[0],
                end=seq[-1],
                **metrics(rows, sum(b["seq"] in seq for b in bars))
            )

        boundary = next(j for j, b in enumerate(bars) if b["seq"] == groups[i])
        purged = [v for v in records if boundary - horizon <= v["index"] < boundary]
        dev = [v for v in records if v["index"] < boundary - horizon]
        rolling = [v for v in dev if bars[v["index"]]["seq"] in groups[i - 3 : i]]
        out.append(
            dict(
                at=groups[i],
                purged=len(purged),
                expanding=metrics(dev, boundary)["expectancy"],
                rolling=metrics(rolling, boundary)["expectancy"],
                test=sample([groups[i]]),
            )
        )
    return out


def uncertainty(records, seed=1042, reps=500):
    trades = completed(records)
    blocks = defaultdict(list)
    for v in trades:
        blocks[v["seq"]].append(v)
    if len(trades) < 30 or len(blocks) < 10:
        return dict(
            status="Withheld · requires 30 closes across 10 sequences",
            n=len(trades),
            blocks=len(blocks),
        )
    rng = random.Random(seed)
    values = defaultdict(list)
    blocks = list(blocks.values())
    for _ in range(reps):
        sample = [v for block in rng.choices(blocks, k=len(blocks)) for v in block]
        xs = [v["R"] for v in sample]
        p = path(xs)
        for key in ("drawdown", "total", "duration", "losingStreak"):
            values[key].append(p[key])
        values["expectancy"].append(mean(xs))
        values["winRate"].append(sum(x > 0 for x in xs) / len(xs))
        pf = divide(sum(x for x in xs if x > 0), -sum(x for x in xs if x < 0))
        if pf is not None:
            values["profitFactor"].append(pf)
        stressed = [
            v["R"] - (v["spread"] + 2 * v["slip"] * rng.uniform(0, 2)) / v["risk"]
            for v in sample
        ]
        values["additionalCostTotal"].append(sum(stressed))
    return dict(
        status="Exploratory sequence bootstrap",
        blocks=len(blocks),
        n=len(trades),
        seed=seed,
        reps=reps,
        pfDefined=len(values["profitFactor"]),
        intervals={
            k: np.percentile(v, [2.5, 50, 97.5]).tolist()
            for k, v in values.items()
            if len(v) == reps
        },
    )
