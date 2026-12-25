"""Predeclared one-factor replays. BT10.1 and S9.1 remain unchanged."""

from dataclasses import asdict
from types import SimpleNamespace
from itertools import groupby
from collections import Counter
from ..backtesting.execution import Config, grid, COSTS, simulate
from ..backtesting.statistics import completed
from ..sessions import FRAMES


def horizon(frame: str, minutes: int) -> SimpleNamespace:
    step = FRAMES[frame]
    if minutes not in (30, 60, 120, 240, 480, 720, 1440) or minutes % step:
        raise ValueError("Unregistered horizon")
    return SimpleNamespace(**{**asdict(Config()), "hold": minutes // step})


def percent_signals(signals: list, bars: list, pct: float, cost: str) -> list:
    """Use BT's structural-target branch with a target fixed at the entry open."""
    out = []
    cfg = Config()
    mult, sl, _ = COSTS[cost]
    for x in signals:
        r = x["row"]
        s = r["side"]
        j = x["i"] + 1
        if j == len(bars):
            out.append(x)
            continue
        spread = grid(max(cfg.spread_floor, x["values"]["median"]) * mult, 1, cfg.tick)
        fill = grid(
            bars[j]["open"] + (spread if s == 1 else 0) + s * sl * cfg.slip, s, cfg.tick
        )
        out.append(
            dict(
                x,
                row=dict(r, scenario=dict(structuralTarget=fill * (1 + s * pct / 100))),
            )
        )
    return out


def screen(signals: list, ages: list, index: int) -> list:
    seen = set()
    result = []
    for x, age in zip(signals, ages, strict=True):
        v = x["values"]
        r = x["row"]
        s = r["side"]
        risk = abs(r["reference"] - r["invalidation"])
        spread = grid(max(0.15, v["median"]), 1, 0.01)
        key = (s, r["linked"] or (r["group"], x["at"]))
        tests = (
            spread <= 0.1 * risk,
            spread + 0.12 <= 0.1 * v["atr"],
            v["room"] is not None and v["room"] >= risk,
            bool(v["higher"]) and all(i == s for i in v["higher"]),
            v["adx"] >= 25 and s * v["slope20"] > 0,
            v["structure"] == s,
            x["regime"] == ("Bullish trend" if s == 1 else "Bearish trend"),
            age <= 2,
            (x["segment"], key) not in seen,
        )
        if tests[index]:
            result.append(x)
        seen.add((x["segment"], key))
    return result


def portfolio(
    signals: list, bars: list, lower: dict, cooldown: int
) -> tuple[list, Counter]:
    """One committed decision per close. Never fall through on a later fill failure."""
    if cooldown not in (0, 1):
        raise ValueError("Unsupported cooldown")
    until = -1
    rows = []
    skipped = Counter()
    for i, group in groupby(
        sorted(signals, key=lambda x: x["i"]), key=lambda x: x["i"]
    ):
        options = list(group)
        if i < until:
            skipped["occupied or cooling"] += len(options)
            continue
        chosen = min(
            options,
            key=lambda x: (-x["row"]["score"], x["row"]["id"], x["row"]["side"]),
        )
        skipped["simultaneous"] += len(options) - 1
        v = simulate(chosen, bars, lower, "A", "reference", Config())
        rows.append(v)
        if "entry" in v:
            until = v["last"] + cooldown
    return rows, skipped


def equity(rows: list, bars: list) -> list:
    settled = Counter()
    for v in completed(rows):
        settled[v["last"]] += v["R"]
    total = 0
    curve = []
    for i, b in enumerate(bars):
        total += settled[i]
        curve.append([b["end"], total])
    return curve
