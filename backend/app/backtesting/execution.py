"""Hypothetical fills on an assumed bid grid. No account or terminal interfaces."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING
from ..history_policy import ZONE
from .replay import dt

COSTS = {
    "gross": (0, 0, 0),
    "reference": (1, 1, 1),
    "spread": (2, 1, 1),
    "slippage": (1, 3, 1),
    "adverse": (2, 3, 1),
}
EXITS = ("A", "B", "C", "D", "E")


@dataclass(frozen=True)
class Config:
    tick: float = 0.01
    spread_floor: float = 0.15
    slip: float = 0.02
    fee: float = 0.08
    hold: int = 8
    delay: int = 0
    capacity: int = 1
    account_units: float | None = None
    financing: float | None = None

    def __post_init__(self):
        if not (
            0 < self.tick <= 1
            and min(self.spread_floor, self.slip, self.fee) > 0
            and 1 <= self.hold <= 100
            and 0 <= self.delay <= 20
            and 1 <= self.capacity <= 15
            and (self.account_units is None or self.account_units > 0)
        ):
            raise ValueError("Invalid cost or exposure settings")


def grid(v: float, side: int, tick: float) -> float:
    step = Decimal(str(tick))
    return float(
        (Decimal(str(round(v, 10))) / step).to_integral_value(
            rounding=ROUND_CEILING if side > 0 else ROUND_FLOOR
        )
        * step
    )


def boundaries(signal: dict, method: str, entry: float, a: float, tick: float):
    r = signal["row"]
    s = r["side"]
    stop = grid(entry - s * a if method in ("B", "E") else r["invalidation"], -s, tick)
    risk = s * (entry - stop)
    dest = {
        "A": entry + s * 2 * risk,
        "B": entry + s * 2 * a,
        "C": entry * (1 + s * 0.01),
        "D": r["scenario"]["structuralTarget"],
        "E": None,
    }[method]
    target = grid(dest, s, tick) if dest is not None else None
    if risk <= 0 or (method != "E" and (target is None or s * (target - entry) <= 0)):
        return None
    return stop, target, risk


def hit(b: dict, s: int, offset: float, stop: float, target: float | None):
    o = b["open"] + offset
    bad = b["low" if s > 0 else "high"] + offset
    good = b["high" if s > 0 else "low"] + offset
    if s * (o - stop) <= 1e-9:
        return "gap stop", o
    if target is not None and s * (o - target) >= -1e-9:
        return "gap target", o
    loss = s * (bad - stop) <= 1e-9
    win = target is not None and s * (good - target) >= -1e-9
    if loss and win:
        return "ambiguous", stop
    if loss:
        return "stop", stop
    if win:
        return "target", target
    return None, None


def resolve(
    b: dict, lower: dict, s: int, offset: float, stop: float, target: float | None
):
    reason, price = hit(b, s, offset, stop, target)
    children = lower.get(b["time"], [])
    if (
        reason
        and children
        and children[0]["time"] == b["time"]
        and children[-1]["end"] == b["end"]
        and all(x["end"] == y["time"] for x, y in zip(children, children[1:]))
        and (
            children[0]["open"],
            max(x["high"] for x in children),
            min(x["low"] for x in children),
            children[-1]["close"],
        )
        == tuple(b[k] for k in ("open", "high", "low", "close"))
    ):
        for child in children:
            why, v = hit(child, s, offset, stop, target)
            if why:
                return why, v, child
    return reason, price, b


def simulate(
    signal: dict, bars: list, lower: dict, method: str, cost: str, cfg: Config
) -> dict:
    r = signal["row"]
    s = r["side"]
    i = signal["i"]
    j = i + 1 + cfg.delay
    out = dict(
        strategy=r["id"],
        side=s,
        score=r["score"],
        regime=signal["regime"],
        confirmation=signal["at"],
        available=signal["available"],
        reference=r["reference"],
        index=i,
        exitMethod=method,
        cost=cost,
        seq=bars[i]["seq"],
        volatility=bars[i]["atr_pct"],
        last=i,
    )

    def end(reason, state="excluded"):
        return dict(out, reason=reason, state=state)

    if j >= len(bars):
        return end("no later open", "unresolved")
    first = bars[j]
    if any(
        bars[n]["time"] != bars[n - 1]["end"] or bars[n]["seq"] != bars[i]["seq"]
        for n in range(i + 1, j + 1)
    ):
        return end("interrupted entry", "censored")
    if first["time"] < signal["available"]:
        return end("not available")
    if any(s * (bars[n]["close"] - r["invalidation"]) <= 0 for n in range(i + 1, j)):
        return end("invalidated during delay")
    mult, sl, fee = COSTS[cost]
    spread = grid(max(cfg.spread_floor, signal["values"]["median"]) * mult, 1, cfg.tick)
    slip = cfg.slip * sl
    ask = spread if s > 0 else 0
    offset = spread - ask
    entry = grid(first["open"] + ask + s * slip, s, cfg.tick)
    bounds = boundaries(signal, method, entry, bars[i]["atr"], cfg.tick)
    if not bounds:
        return end("invalid or missing boundary")
    stop, target, risk = bounds
    if s * (first["open"] + offset - stop) <= 0:
        return end("stop already breached")
    out.update(
        entry=entry,
        entryTime=first["time"],
        stop=stop,
        target=target,
        risk=risk,
        spread=spread,
        fee=fee * cfg.fee,
        slip=slip,
        trail=[],
        mfe=0.0,
        mae=0.0,
        holding=0,
    )
    finance = 0
    for n in range(j, j + cfg.hold):
        if n >= len(bars):
            return end("archive end", "censored")
        b = bars[n]
        if b["seq"] != first["seq"] or b["time"] != bars[n - 1]["end"]:
            return end("interrupted horizon", "censored")
        if (
            dt(b["time"]).astimezone(ZONE).date()
            != dt(bars[n - 1]["time"]).astimezone(ZONE).date()
            and n > j
        ):
            if cfg.financing is None:
                return end("unknown rollover", "censored")
            finance += cfg.financing if cost != "gross" else 0
        out.update(last=n, holding=n - j + 1)
        reason, px, unit = resolve(b, lower, s, offset, stop, target)
        # Count only excursions known to precede the exit, including gap opens.
        bounds = [b["open"]] if reason else [b["low"], b["high"]]
        if reason:
            bounds.append(px - offset)
        moves = [s * (p + offset - entry) / risk for p in bounds]
        out.update(mfe=max(out["mfe"], *moves), mae=min(out["mae"], *moves))
        if not reason and n == j + cfg.hold - 1:
            reason, px = "timeout", b["close"] + offset
        if reason:
            fill = grid(px - s * slip, -s, cfg.tick)
            gross = s * (px - offset - first["open"])
            net = s * (fill - entry) - out["fee"] - finance
            upper = (
                s * (grid(target - s * slip, -s, cfg.tick) - entry)
                - out["fee"]
                - finance
                if reason == "ambiguous"
                else net
            )
            out.update(
                exitTime=unit["end"],
                exitOpen=unit["time"],
                exitPrice=fill,
                finalStop=stop,
                financing=finance,
                gross=gross,
                charges=gross - net,
                net=net,
                grossR=gross / risk,
                R=round(net / risk, 10),
                upperR=round(upper / risk, 10),
            )
            return end(reason, "ambiguous" if reason == "ambiguous" else "resolved")
        if method == "E" and b.get("atr"):
            candidate = grid(b["close"] - s * b["atr"], -s, cfg.tick)
            if s * (candidate - stop) > 0:
                stop = candidate
                out["trail"].append((b["end"], stop))
    raise AssertionError("Empty horizon")


def run(
    signals: list,
    bars: list,
    lower: dict,
    method: str,
    cost: str,
    cfg: Config,
    pooled=False,
) -> list:
    """Reserve until the exit candle closes. Independent sleeves by default."""
    live = []
    out = []
    seen = set()
    for sig in sorted(
        signals, key=lambda x: (x["i"], -x["row"]["score"], x["row"]["id"])
    ):
        r = sig["row"]
        k = (r["id"], r["side"])
        i = sig["i"]
        key = (k, sig["at"])
        if key in seen:
            continue
        seen.add(key)
        live = [(u, last) for u, last in live if last > i]
        reason = None
        if any(u == k for u, _ in live):
            reason = "overlap"
        elif pooled and any(u[1] != k[1] for u, _ in live):
            reason = "direction conflict"
        elif pooled and len(live) >= cfg.capacity:
            reason = "exposure limit"
        if reason:
            out.append(
                dict(
                    strategy=k[0],
                    side=k[1],
                    index=i,
                    confirmation=sig["at"],
                    reason=reason,
                    state="excluded",
                )
            )
            continue
        v = simulate(sig, bars, lower, method, cost, cfg)
        out.append(v)
        if "entry" in v:
            live.append((k, v["last"]))
    return out
