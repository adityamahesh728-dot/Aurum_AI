"""Append-only transitions. An interaction is armed by a separate departure close."""

from .detection import Policy, Method, cluster, seeds, swings

DEAD = {"Invalidated", "Expired"}
PENDING = {"Breakout pending", "Breakdown pending"}


def invalidation(z: dict, atr: float, cfg: Policy) -> str:
    if z["state"] in ("Broken", "Retested", "Retest pending"):
        return f"Old role suspended. A buffered reclaim or no successful retest within {cfg.retest} bars invalidates this band."
    up = z["role"] == "resistance"
    limit = z["upper"] + cfg.buffer * atr if up else z["lower"] - cfg.buffer * atr
    return f"Two consecutive closes {'above' if up else 'below'} the buffered edge (currently {limit:.2f}). A failed retest invalidates the zone."


def emit(z: dict, state: str, b: dict, cfg: Policy, reason: str) -> None:
    if state == z["state"]:
        return
    z["events"].append(
        dict(
            zone=z["id"],
            frame=z["frame"],
            time=b["end"],
            previous=z["state"],
            state=state,
            role=z["role"],
            reason=reason,
            candle={
                k: b[k] for k in ("time", "end", "open", "high", "low", "close", "atr")
            },
            lower=z["lower"],
            upper=z["upper"],
            buffer=cfg.buffer * b["atr"],
            touches=len(z["reactions"]),
            invalidation=invalidation(z, b["atr"], cfg),
        )
    )
    z["state"] = state


def create(seed: dict, rows: list[dict], cfg: Policy, method: Method) -> dict:
    first, last = seed["anchors"][0], seed["anchors"][-1]
    role = first["role"]
    reactions = [
        dict(
            time=p["time"],
            confirmed=p["confirmed"],
            rejection=p["reaction"],
            volume=p["volume"],
            major=p["major"],
            origin="pivot",
        )
        for p in seed["anchors"]
    ]
    z = dict(
        seed,
        id=f"{method}-{first['frame']}-{role}-{first['time']}-{last['confirmed']}",
        frame=first["frame"],
        role=role,
        formed=first["time"],
        confirmed=last["confirmed"],
        last=last["time"],
        last_index=last["index"],
        state="Candidate",
        events=[],
        reactions=reactions,
        armed=False,
        reversals=0,
    )
    b = rows[last["at"]]
    emit(z, "Confirmed", b, cfg, "Independent pivots and departure confirmed")
    return z


def advance(z: dict, i: int, b: dict, cfg: Policy) -> dict | None:
    atr = b["atr"]
    if z["state"] in DEAD or not atr or atr <= 0:
        return None
    lo, hi = z["lower"], z["upper"]
    close = b["close"]
    resistance = z["role"] == "resistance"
    through = (close - hi if resistance else lo - close) / atr
    away = (lo - close if resistance else close - hi) / atr
    hit = b["high"] >= lo and b["low"] <= hi
    wick = b["high"] > hi if resistance else b["low"] < lo
    state = z["state"]
    if i - z["last_index"] > cfg.expiry:
        emit(z, "Expired", b, cfg, "Interaction age exceeded")
        return None
    if state in ("Broken", "Retest pending", "Retested"):
        if i - z["broken_at"] > cfg.retest or away > cfg.buffer:
            emit(
                z, "Invalidated", b, cfg, "Retest timed out or price reclaimed old side"
            )
        elif hit or state == "Retested":
            if hit and state != "Retested":
                emit(z, "Retested", b, cfg, "Return to broken band")
                z.update(last=b["end"], last_index=i)
            if through >= cfg.departure:
                z["role"] = "support" if resistance else "resistance"
                z["reversals"] += 1
                z["armed"] = True
                emit(z, "Role reversed", b, cfg, "Retest held on opposite side")
        else:
            emit(z, "Retest pending", b, cfg, "Await return to broken band")
        return None
    if state in PENDING:
        if through > cfg.buffer:
            z["broken_at"] = i
            emit(z, "Broken", b, cfg, "Second close beyond ATR buffer")
        else:
            emit(
                z,
                "Rejected",
                b,
                cfg,
                "Failed breakout" if resistance else "Failed breakdown",
            )
            z["armed"] = not hit and away >= cfg.departure
        return None
    interaction = None
    if hit:
        independent = z["armed"] and i - z["last_index"] > 1
        z.update(last=b["end"], last_index=i)
        if independent:
            z["armed"] = False
            z["reactions"].append(
                dict(
                    time=b["time"],
                    confirmed=b["end"],
                    rejection=max(0, away),
                    volume=b["relative_volume"],
                    major=False,
                    origin="test",
                )
            )
            interaction = dict(
                index=i,
                time=b["end"],
                zone=z["id"],
                role=z["role"],
                lower=lo,
                upper=hi,
                atr=atr,
                close=close,
            )
            emit(z, "Testing", b, cfg, "Independent return after departure")
    if through > cfg.buffer:
        z["armed"] = False
        emit(
            z,
            "Breakout pending" if resistance else "Breakdown pending",
            b,
            cfg,
            "First close beyond ATR buffer",
        )
    elif hit and wick and through <= 0:
        emit(z, "Rejected", b, cfg, "Wick-only penetration")
    elif (hit or state == "Testing") and away >= cfg.departure:
        emit(z, "Rejected", b, cfg, "Close departed on original side")
    elif hit:
        emit(z, "Testing", b, cfg, "Candle overlaps band")
    elif 0 < away <= cfg.approach and state != "Testing":
        emit(z, "Approaching", b, cfg, "Inside approach radius")
    elif state != "Testing":
        emit(z, "Active", b, cfg, "Outside approach radius")
    if away >= cfg.departure:
        if state == "Testing" and z["reactions"][-1]["origin"] == "test":
            z["reactions"][-1]["rejection"] = max(away, z["reactions"][-1]["rejection"])
        z["armed"] = not hit
    return interaction


def run(rows: list[dict], frame: str, cfg: Policy, method: Method, *, observer=None) -> dict:
    pivots = swings(rows, frame, cfg)
    by_time = {}
    for p in pivots:
        by_time.setdefault(p["at"], []).append(p)
    pool = {"support": [], "resistance": []}
    zones = []
    active = []
    interactions = []
    for i, b in enumerate(rows):
        for z in active:
            touch = advance(z, i, b, cfg)
            if touch:
                interactions.append(touch)
        active = [z for z in active if z["state"] not in DEAD]
        for pivot in by_time.get(i, []):
            role = pivot["role"]
            if any(
                z["lower"] <= pivot["price"] <= z["upper"] and z["role"] == role
                for z in active
            ):
                continue
            pool[role] = points = [
                p for p in pool[role] if i - p["at"] <= cfg.expiry
            ] + [pivot]
            for group in cluster(points, cfg, method):
                if pivot not in group:
                    continue
                seed = seeds(group, rows, cfg)
                if not seed or seed["anchors"][-1] != pivot:
                    continue
                if any(
                    z["role"] == role
                    and z["lower"] <= seed["upper"]
                    and z["upper"] >= seed["lower"]
                    for z in active
                ):
                    continue
                zone = create(seed, rows, cfg, method)
                zones.append(zone)
                active.append(zone)
                pool[role] = [p for p in points if p not in group]
                # Confirmation close can arm a future test but is never a post-formation outcome.
                away = (
                    zone["lower"] - b["close"]
                    if role == "resistance"
                    else b["close"] - zone["upper"]
                )
                zone["armed"] = away >= cfg.departure * b["atr"]
        if observer is not None:
            observer(i,b,active)
    return dict(zones=zones, swings=pivots, interactions=interactions)
