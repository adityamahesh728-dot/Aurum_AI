"""Read-only projections. Cross-frame facts belong to the cutoff, not earlier events."""

from .engine import SWINGS, BREAKS


def distance(z, price):
    return max(0, z["low"] - price, price - z["high"])


def latest(state, kind, layer=None):
    return next(
        (
            x
            for x in reversed(state.events)
            if x["kind"] == kind and (not layer or x["layer"] == layer)
        ),
        None,
    )


def describe(state, late):
    r = state.previous
    close = r[-1]["close"] if r else None

    def nearest(zones):
        return min(zones, key=lambda z: distance(z, close), default=None)

    def price(z):
        return None if not z else (z["low"] + z["high"]) / 2

    def event(kind):
        x = latest(state, kind, "internal")
        return dict(at=x["at"], side=x["side"], level=x["level"]) if x else None

    return dict(
        frame=state.frame,
        bars=len(r),
        events=len(state.events),
        last=r[-1]["end"] if r else None,
        late=late,
        trend=state.layers[0].trend,
        external=state.layers[1].trend,
        sequence=[
            e["kind"]
            for e in state.events
            if e["kind"] in SWINGS and e["layer"] == "internal"
        ][-5:],
        bos=event("BOS"),
        choch=event("CHoCH"),
        position=state.range and state.range["position"],
        blocks=sum(z["kind"] == "Block" for z in state.zones),
        **{
            key: price(
                nearest(
                    [
                        z
                        for z in state.pools
                        if z["side"] == s
                        and s * ((z["low"] + z["high"]) / 2 - close) >= 0
                    ]
                )
            )
            for s, key in ((1, "buy"), (-1, "sell"))
        },
        **{
            key: price(
                nearest(
                    [z for z in state.zones if z["side"] == s and z["kind"] == "FVG"]
                )
            )
            for s, key in ((1, "bull"), (-1, "bear"))
        },
    )


def project(state, matrix, cutoff, status, session):
    meta = next(x for x in matrix if x["frame"] == state.frame)
    rows = state.previous
    last = meta["last"]
    price = rows[-1]["close"] if rows else None
    conflict = [
        m["frame"] for m in matrix if not m["late"] and m["trend"] * meta["trend"] < 0
    ]
    if meta["external"] * meta["trend"] < 0:
        conflict.append("external")
    zones = []
    for z in state.zones + state.pools:
        matches = [
            m["frame"]
            for m in matrix
            if not m["late"]
            and m != meta
            and any(
                m[k] is not None and z["low"] <= m[k] <= z["high"]
                for k in ("buy", "sell", "bull", "bear")
            )
        ]
        zones.append(
            dict(
                z,
                age=len(rows) - 1 - z["born"],
                time=rows[z["born"]]["time"],
                distance=distance(z, price),
                aligned=matches,
            )
        )
    zones.sort(key=lambda z: z["distance"])

    def nearest(kind):
        return next((z for z in zones if z["kind"] == kind), {})

    st = state.layers[0]
    sweep = latest(state, "Sweep") or {}
    disp = latest(state, "Displacement") or {}

    def ago(kind):
        return last - meta[kind]["at"] if meta[kind] else None

    def dist(side):
        return price - st.last[side]["price"] if side in st.last else None

    facts = dict(
        direction=st.trend,
        structural_confluence=next(
            (
                e.get("evidence")
                for e in reversed(state.events)
                if e["kind"] in BREAKS and e["layer"] == "internal"
            ),
            None,
        ),
        high_distance=dist(1),
        low_distance=dist(-1),
        seconds_since_bos=ago("bos"),
        seconds_since_choch=ago("choch"),
        sweep=sweep.get("side"),
        penetration_atr=sweep.get("original_penetration"),
        fvg_distance=nearest("FVG").get("distance"),
        fvg_fill=nearest("FVG").get("fill"),
        block_distance=nearest("Block").get("distance"),
        position=meta["position"],
        displacement_atr=disp.get("magnitude"),
        conflicts=conflict,
        alignment=[
            m["frame"]
            for m in matrix
            if m != meta and not m["late"] and m["trend"] * st.trend > 0
        ],
    )
    protected = st.protected and st.protected["price"]
    trace = next(
        (
            e
            for e in reversed(state.events)
            if e["kind"] in BREAKS and e["layer"] == "internal"
        ),
        None,
    )
    lines = []
    if status not in ("LIVE", "HISTORICAL") or meta["late"]:
        lines.append("Interpretation withheld. Feed or frame overdue.")
    elif not meta["sequence"]:
        lines.append("Insufficient confirmed swings.")
    else:
        tag = {1: "Bullish", -1: "Bearish", 0: "Undetermined"}
        lines.append(
            f"{tag[st.trend]} internal structure · {' → '.join(meta['sequence'])}."
        )
        if trace:
            lines.append(f"Latest {trace['kind']} at {trace['level']:.2f}.")
        if state.range:
            lines.append(
                f"{state.range['region']} · {state.range['position']:.0%} of range."
            )
        if st.shift:
            lines.append("Change pending a further break.")
        if protected is not None:
            lines.append(
                f"Protected level {protected:.2f}. A buffered opposing close challenges this trend."
            )
        if conflict:
            lines.append("Opposing structure on " + ", ".join(conflict) + ".")
        if trace:
            graph = trace["evidence"]
            if graph["macd"] is not None:
                lines.append(
                    "MACD histogram "
                    + (
                        "aligned"
                        if graph["macd"] * trace["side"] > 0
                        else "opposed or flat"
                    )
                    + " at that break."
                )
            if graph["patterns"]:
                lines.append(
                    "Same-close patterns · "
                    + ", ".join(
                        p["name"]
                        + (
                            " aligned"
                            if p["direction"] == trace["side"]
                            else " opposed"
                        )
                        for p in graph["patterns"]
                    )
                    + "."
                )
        if sweep:
            lines.append(f"Last sweep reclaimed {sweep['level']:.2f}.")
        lines.append(
            f"{sum(z['kind']=='FVG' for z in zones)} open FVGs and {meta['blocks']} valid block proxies."
        )
        for key, label in (("buy", "Buy-side"), ("sell", "Sell-side")):
            if meta[key] is not None:
                lines.append(f"{label} candidate {meta[key]:.2f}.")
    return dict(
        matrix=matrix,
        summary=" ".join(lines[:4]),
        interpretation=lines,
        levels=session,
        protected=[
            dict(layer=x.layer, shift=x.shift, anchor=x.protected) for x in state.layers
        ],
        dealing=state.range,
        zones=zones,
        features=dict(
            schema="structure-1",
            values={k: dict(value=v, available=cutoff) for k, v in facts.items()},
        ),
    )
