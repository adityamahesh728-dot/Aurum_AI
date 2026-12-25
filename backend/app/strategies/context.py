"""Translate a single scoped market snapshot into signed, point-in-time tests."""

from ..sessions import FRAMES
from .registry import P
from .session import opening


def observe(d: dict, e: dict, s: int) -> dict:
    rows = e["rows"]
    frame = d["frame"]
    m = next(x for x in d["matrix"] if x["frame"] == frame)
    risk = []
    base = dict(
        side=s,
        risks=risk,
        checks={},
        regime="Insufficient data",
        links={},
        edges={},
        stops={},
        values={},
    )
    if (
        len(rows) < P.window + 2
        or any(
            rows[-1].get(k) is None
            for k in ("atr", "rsi", "adx", "relative_volume", "histogram", "slope20")
        )
        or not rows[-1]["atr"]
    ):
        risk.append("Incomplete indicator history")
        return base
    b, p = rows[-1], rows[-2]
    a, c = b["atr"], b["close"]
    h = rows[-P.window - 2 : -2]
    end = b["end"]
    step = 60 * FRAMES[frame]
    up, down = ("high", "low") if s == 1 else ("low", "high")
    edge = s * max(s * r[up] for r in h)
    touch = [i for i, r in enumerate(h) if abs(r[up] - edge) <= P.near * a]
    prior = s * (p["close"] - edge) > P.pad * a
    close = s * (c - edge) > P.pad * a
    body = s * (c - b["open"]) / a
    tick = b["relative_volume"]
    strong = b["adx"] >= P.strength
    direction = m["direction"]
    higher = [
        x["direction"]
        for x in d["matrix"]
        if FRAMES[x["frame"]] > FRAMES[frame] and x["direction"]
    ]
    alignment = all(i == s for i in higher) if higher else None
    rank = b["atr_pct"]
    regime = (
        "Conflicting evidence"
        if direction and direction * b["slope20"] < 0 and strong
        else (
            "Volatility expansion"
            if (b["high"] - b["low"]) / a >= P.expansion
            else (
                "Compression"
                if rank is not None and rank <= P.compression_rank
                else (
                    "Transitional"
                    if m["transition"]
                    else (
                        "Range-bound"
                        if not strong
                        else (
                            "Bullish trend"
                            if direction == 1
                            else "Bearish trend" if direction == -1 else "Transitional"
                        )
                    )
                )
            )
        )
    )
    baseline = d["spread_median"]
    spread = (
        (d["quote"] or {}).get("spread")
        if d["status"] != "HISTORICAL"
        else (e["spreads"][0] * 0.01 if e["spreads"] and d["broker_zone"] else None)
    )
    if (
        d["status"] not in ("LIVE", "HISTORICAL")
        or m["late"]
        or d["as_of"] - end >= step + 15
    ):
        risk.append("Stale or incomplete feed")
    if not baseline or spread is None:
        risk.append("Spread evidence missing")
    elif spread > P.spread_limit * baseline:
        risk.append("Elevated spread")
    if tick < P.min_activity:
        risk.append("Low tick activity")
    if rank is not None and rank >= P.high_rank:
        risk.append("Extreme ATR rank")
    if (
        any(r["end"] > d["as_of"] for r in rows)
        or any(v["at"] > end for v in e["events"])
        or any((p.get("confirmation") or p["detected"]) > end for p in e["patterns"])
    ):
        raise ValueError("Future evidence")
    if any(r["end"] - r["time"] != step for r in rows[-P.window - 2 :]):
        risk.append("Partial interval")
    zones = [
        z for z in d["levels"] if z["confirmed"] <= b["time"] and z["state"] == "Active"
    ]
    own = "support" if s > 0 else "resistance"
    z = next(
        iter(
            sorted(
                (
                    z
                    for z in zones
                    if z["role"] == own
                    and z["touches"] >= P.reaction_count
                    and z["lower"] <= b["high"]
                    and z["upper"] >= b["low"]
                ),
                key=lambda z: z["distance"],
            )
        ),
        None,
    )
    far, near = ("lower", "upper") if s > 0 else ("upper", "lower")
    opposing = [
        s * (v[far] - c) for v in zones if v["role"] != own and s * (v[near] - c) >= 0
    ]
    room = min(opposing) if opposing else None
    events = [v for v in e["events"] if end - P.horizon * step < v["at"] <= end]

    def last(kind: str) -> dict:
        return next(
            (v for v in reversed(events) if v["side"] == s and v["kind"] == kind), {}
        )

    sweep = last("Sweep")
    shift = last("CHoCH")
    bos = last("BOS")
    ema = b["ema20"]
    band = "lower" if s == 1 else "upper"
    tests = {
        "EMA stack": s * (ema - b["ema50"]) > 0 if b["ema50"] is not None else None,
        "Rising EMA": s * b["slope20"] > 0,
        "Strong ADX": strong,
        "Weak ADX": not strong,
        "Pullback": abs(b[down] - ema) <= P.near * a and s * (c - ema) > 0,
        "EMA reclaim": s * (p["close"] - p["ema20"]) <= 0 < s * (c - ema),
        "Directional close": body > 0,
        "Positive impulse": s * b["histogram"] > 0,
        "Displacement": body >= P.impulse,
        "Prior extreme broken": s * (c - p[up]) > 0,
        "Rejection": s * (c - b[down]) >= P.impulse * a and body > 0,
        "Zone reaction": bool(z and s * (c - z[near]) > 0),
        "Confirmed swing": bool(m["sequence"]),
        "Repeated boundary": touch[-1] - touch[0] >= P.separation
        and any(abs(h[i][up] - edge) > P.near * a for i in range(touch[0], touch[-1])),
        "Contracting": sum(r["high"] - r["low"] for r in h[-P.contraction_window :])
        < sum(r["high"] - r["low"] for r in h[: P.contraction_window]),
        "Prior breakout": prior and s * (h[-1]["close"] - edge) <= 0,
        "Range close": close and not prior,
        "Retest held": prior and abs(b[down] - edge) <= P.near * a and close,
        "Activity surge": tick > P.activity_surge,
        "Change of character": bool(shift),
        "Subsequent BOS": bool(shift and bos and shift["at"] < bos["at"] == end),
        "Outside band": s * (p["close"] - p[band]) < 0,
        "Band return": s * (c - b[band]) > 0,
        "Mean ahead": s * (b["sma20"] - c) > 0,
        "Sweep reclaim": bool(
            sweep and sweep["original_penetration"] >= P.pad and sweep["close_side"] < 0
        ),
        "Linked displacement": bool(
            sweep
            and any(
                v["kind"] == "Sweep displacement" and v["parent"] == sweep["id"]
                for v in events
            )
        ),
        "Structural break": bool(
            sweep and any(v and v["at"] > sweep["at"] for v in (shift, bos))
        ),
        "Divergence": s * (c - rows[-1 - P.divergence_lag]["close"])
        < 0
        < s * (b["rsi"] - rows[-1 - P.divergence_lag]["rsi"]),
    }
    edges = dict(
        retest=edge,
        range=edge,
        bands=b[band],
        ema=ema,
        pull=ema,
        momentum=p[up],
        reject=z[near] if z else None,
        shift=shift.get("level"),
        sweep=sweep.get("level"),
    )
    stops = {}
    links = {}
    if z:
        stops["reject"] = z[far] - s * P.pad * a
        links["reject"] = z["id"]
    if sweep:
        links["sweep"] = sweep["id"]
    if shift:
        links["shift"] = shift["id"]
    for key, shape, label, trigger in (
        ("triangle", "Triangle", "Triangle", "Triangle close"),
        (
            "double",
            "Double Bottom" if s > 0 else "Double Top",
            "Double shape",
            "Neckline close",
        ),
    ):
        pat = next(
            (
                q
                for q in reversed(e["patterns"])
                if shape in q["name"]
                and q["detected"] < end
                and q["direction"] in (0, s)
            ),
            None,
        )
        tests[label] = bool(pat)
        tests[trigger] = bool(
            pat and pat["confirmation"] == end and pat["direction"] == s
        )
        if pat:
            edges[key] = pat.get("break_level") or pat["levels"][0 if s > 0 else 1]
            links[key] = pat["id"]
    for key, kind, label in (("gap", "FVG", "FVG"), ("block", "Block", "block")):
        area = next(
            (
                v
                for v in reversed(e["areas"])
                if v["kind"] == kind
                and v["side"] == s
                and 0 < e["total"] - 1 - v["born"] <= P.area_age
                and v["inside"]
                and v["visits"] == 1
                and v["fill"] < 1
            ),
            None,
        )
        tests["First " + label + " visit"] = bool(area)
        tests[("Block" if key == "block" else "FVG") + " reclaim"] = bool(
            area and s * (c - area["mid"]) > 0
        )
        if area:
            links[key] = area["id"]
            stops[key] = area[down] - s * P.pad * a
            edges[key] = area["mid"]
    for key, city in (("ny", "New York"), ("london", "London")):
        level = opening(rows, frame, d["broker_zone"], city, s)
        edges[key] = level
        tests[city + " opening range"] = True if level is not None else None
        tests[city + " close"] = (
            level is not None
            and s * (p["close"] - level) <= 0
            and s * (c - level) > P.pad * a
        )
    base.update(
        regime=regime,
        checks=tests,
        links=links,
        edges=edges,
        stops=stops,
        structure=direction,
        higher=alignment,
        room=room,
        stop=s * min(s * r[down] for r in rows[-P.stop_window :]) - s * P.pad * a,
        price=c,
        atr=a,
        spread=spread,
        failed=tests["Repeated boundary"] and prior and s * (c - edge) < 0,
        retestAbsent=prior and s * (b[down] - edge) > P.near * a,
        values={
            **{
                k: b[k]
                for k in (
                    "ema20",
                    "ema50",
                    "slope20",
                    "atr",
                    "adx",
                    "rsi",
                    "histogram",
                    "relative_volume",
                    "atr_pct",
                    "upper",
                    "lower",
                    "sma20",
                )
            },
            "spread": spread,
            "median": baseline,
            "room": room,
            "bodyATR": body,
            "depthATR": s * (ema - b[down]) / a,
            "breakATR": s * (c - edge) / a,
            "wickOnly": s * (b[up] - edge) > 0 and not close,
            "higher": higher,
            "structure": direction,
            "touches": len(touch),
        },
    )
    return base
