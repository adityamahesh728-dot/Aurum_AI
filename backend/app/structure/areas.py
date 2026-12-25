"""OHLC proxies only. Each transition references its immutable source event."""

from statistics import median
from ..zones.detection import cluster, DEFAULT


def displacement(rows, i, cfg):
    if i < 20 or not rows[i - 1]["atr"]:
        return 0, {}
    b = rows[i]
    r = b["high"] - b["low"]
    span = median(x["high"] - x["low"] for x in rows[i - 20 : i])
    if r <= 0 or span <= 0:
        return 0, {}
    s = 1 if b["close"] > b["open"] else -1
    body = abs(b["close"] - b["open"])
    loc = (b["close"] - b["low"] if s > 0 else b["high"] - b["close"]) / r
    streak = 0
    for x in reversed(rows[max(0, i - 9) : i + 1]):
        if s * (x["close"] - x["open"]) <= 0:
            break
        streak += 1
    magnitude = body / rows[i - 1]["atr"]
    evidence = dict(
        magnitude=magnitude,
        expansion=r / span,
        body_fraction=body / r,
        location=loc,
        relative_ticks=b.get("relative_volume"),
        streak=streak,
        median_range=span,
    )
    ok = (
        magnitude >= cfg.body
        and r / span >= cfg.expansion
        and body / r >= cfg.fraction
        and loc >= cfg.location
    )
    return (s if ok else 0), evidence


def fvg(a, b, c):
    if a["end"] != b["time"] or b["end"] != c["time"]:
        return None
    if c["low"] > a["high"]:
        return 1, a["high"], c["low"]
    if c["high"] < a["low"]:
        return -1, c["high"], a["low"]


def block(rows, i, s, style):
    for j in range(i - 1, max(-1, i - 7), -1):
        r = rows[j]
        if r["end"] != rows[j + 1]["time"]:
            break
        if s * (r["close"] - r["open"]) < 0:
            lo, hi = sorted((r["close"], r["open"]))
            return (
                r["time"],
                r["low"] if style == "range" or style == "wick" and s > 0 else lo,
                r["high"] if style == "range" or style == "wick" and s < 0 else hi,
            )


def area(kind, s, lo, hi, i, atr, emit, **kw):
    data = dict(
        low=lo,
        high=hi,
        mid=(lo + hi) / 2,
        width=hi - lo,
        width_atr=(hi - lo) / atr,
        **kw
    )
    ref = emit(kind, s, "areas", **data)
    return dict(
        **data,
        id=ref,
        kind=kind,
        side=s,
        born=i,
        fill=0.0,
        visits=0,
        inside=False,
        state="New" if kind == "FVG" else "Fresh"
    )


def update(z, b, i, cfg, emit):
    s = z["side"]
    lo, hi = z["low"], z["high"]
    hit = b["high"] >= lo and b["low"] <= hi
    old = z["fill"]
    invalid = b["close"] < lo if s > 0 else b["close"] > hi
    if hit:
        depth = (hi - b["low"] if s > 0 else b["high"] - lo) / (hi - lo)
        z["fill"] = max(old, min(1.0, depth))
        if not z["inside"]:
            z["visits"] += 1
            emit(
                z["kind"] + " revisit",
                s,
                "areas",
                parent=z["id"],
                fill=z["fill"],
                low=lo,
                high=hi,
            )
    z["inside"] = hit
    if invalid:
        state = "Invalidated"
    elif z["fill"] >= 1:
        state = "Filled" if z["kind"] == "FVG" else "Mitigated"
    elif i - z["born"] >= cfg.lifetime:
        state = "Expired"
    elif z["fill"] >= 0.5:
        state = "Midpoint"
    elif z["fill"] > 0:
        state = "Partial"
    elif z["visits"]:
        state = "Tested"
    else:
        state = "Active" if z["kind"] == "FVG" else "Fresh"
    if state != z["state"] or z["fill"] != old:
        z["state"] = state
        emit(
            z["kind"] + " " + state,
            s,
            "areas",
            parent=z["id"],
            fill=z["fill"],
            visits=z["visits"],
            low=lo,
            high=hi,
        )
    return state not in ("Filled", "Mitigated", "Invalidated", "Expired")


def liquidity(p, history, i, cfg, emit):
    policy = DEFAULT.model_copy(update={"epsilon": cfg.equal, "width": cfg.equal * 2})
    points = [
        q for q in history if q["kind"] == p["kind"] and i - q["at"] <= cfg.lifetime
    ]
    group = next((g for g in cluster(points, policy, "distance") if p in g), [p])
    pad = max(0.01, cfg.equal * p["atr"] / 2)
    hi = max(x["price"] for x in group) + pad
    lo = min(x["price"] for x in group) - pad
    s = 1 if p["kind"] == "high" else -1
    src = "Equal" if len(group) > 1 else "Major swing" if p["major"] else "Swing"
    return pool(
        lo, hi, s, i, src, len(group), p["prominence"] / p["atr"], emit, p["time"]
    )


def pool(lo, hi, s, i, source, n, prominence, emit, origin):
    data = dict(
        low=lo, high=hi, source=source, contacts=n, prominence=prominence, origin=origin
    )
    ref = emit("Potential liquidity zone", s, "liquidity", **data)
    return dict(
        **data,
        id=ref,
        kind="Potential liquidity zone",
        side=s,
        born=i,
        visits=0,
        state="Active",
        inside=False
    )


def sweep(z, b, i, atr, cfg, emit):
    s = z["side"]
    level = z["high" if s > 0 else "low"]
    ext = b["high" if s > 0 else "low"]
    pen = s * (ext - level) / atr
    wick = (
        abs(ext - (max(b["open"], b["close"]) if s > 0 else min(b["open"], b["close"])))
        / atr
    )
    beyond = s * (b["close"] - level) / atr
    hit = b["high"] >= z["low"] and b["low"] <= z["high"]
    meta = dict(
        parent=z["id"],
        level=level,
        source=z["source"],
        penetration=pen,
        wick=wick,
        close_side=beyond,
    )
    if hit and not z["inside"]:
        z["visits"] += 1
    z["inside"] = hit
    if "attempt" not in z and i - z["born"] >= cfg.lifetime:
        emit("Liquidity expired", s, "liquidity", **meta)
        return "expired"
    if beyond > cfg.buffer:
        emit("Liquidity breakout", s, "liquidity", **meta)
        return "broken"
    if "attempt" in z:
        if beyond < 0:
            emit(
                "Sweep",
                -s,
                "liquidity",
                **meta,
                attempt=z["attempt"],
                original_penetration=z["penetration"]
            )
            return "swept"
        if i - z["started"] >= cfg.reclaim:
            emit("Unresolved", s, "liquidity", **meta)
            return "expired"
    elif pen >= cfg.penetration and wick >= cfg.wick:
        z.update(
            attempt=emit("Sweep candidate", s, "liquidity", **meta),
            started=i,
            penetration=pen,
            state="Candidate",
        )
    elif pen > 0:
        emit("Penetration", s, "liquidity", **meta)
    return "active"
