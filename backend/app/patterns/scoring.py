"""Freeze context at detection, update only the confirmation component."""

from .base import Settings

KEYS = (
    "Fit",
    "Pivots",
    "Structure",
    "Trend",
    "Zones",
    "Momentum",
    "Ticks",
    "Confirmation",
)


def context(events: list[dict], t: int, price: float, atr: float, edges: tuple) -> dict:
    state = {}
    for e in events:
        if e["time"] > t:
            break
        state[e["zone"]] = e
    result = {}
    for role in ("support", "resistance"):
        possible = []
        for e in state.values():
            if e["role"] != role or e["state"] in (
                "Expired",
                "Invalidated",
                "Broken",
                "Retest pending",
                "Retested",
            ):
                continue
            lo, hi = e["lower"], e["upper"]
            if (role == "support" and lo > price) or (
                role == "resistance" and hi < price
            ):
                continue
            distance = max(0, lo - price, price - hi) / atr
            possible.append(
                dict(
                    id=e["zone"],
                    lower=lo,
                    upper=hi,
                    distance_atr=distance,
                    near=distance <= 0.5,
                    upper_overlap=lo <= edges[0] <= hi,
                    lower_overlap=lo <= edges[1] <= hi,
                    touches=e["touches"],
                    available=e["time"],
                )
            )
        result[role] = min(possible, key=lambda x: x["distance_atr"], default=None)
    result["breaks"] = [
        e["zone"]
        for e in events
        if e["time"] == t
        and e["state"] == "Broken"
        and any(e["lower"] <= v <= e["upper"] for v in edges)
    ]
    return result


def score(p: dict, b: dict, cfg: Settings, confirmed=False) -> dict:
    e = p["evidence"]
    s = p["bias"]
    expected = -s if p["family"] == "Reversal" or p["one_way"] else s
    if p["family"] == "Candlestick" and p["name"] != "Marubozu":
        expected = -s
    zones = [p["zones"][k] for k in ("support", "resistance") if p["zones"][k]]
    momentum = b.get("histogram")
    volume = b.get("relative_volume")
    fractions = [
        (
            max(0, 1 - e["residual"] / max(cfg.tolerance, 2 * cfg.point / b["atr"]))
            if "residual" in e
            else None
        ),
        min(1, len(p["anchors"]) / 5) if p["anchors"] else None,
        e.get("symmetry", e.get("fit", 1.0)),
        min(1, max(0, expected * e["trend_atr"])) if expected else None,
        max(max(0, 1 - z["distance_atr"]) for z in zones) if zones else None,
        float(momentum * s > 0) if s and momentum is not None else None,
        min(1, volume / 1.5) if volume is not None else None,
        float(confirmed),
    ]
    total = sum(w for w, v in zip(cfg.weights, fractions) if v is not None)
    parts = {
        k: round(100 * w * v / total, 3) if v is not None else None
        for k, w, v in zip(KEYS, cfg.weights, fractions)
    }
    value = min(100, round(sum(v or 0 for v in parts.values())))
    return dict(
        value=value,
        grade=(
            "Very strong"
            if value >= 80
            else "Strong" if value >= 60 else "Moderate" if value >= 40 else "Weak"
        ),
        parts=parts,
        possible={
            k: round(100 * w / total, 2) if v is not None else None
            for k, w, v in zip(KEYS, cfg.weights, fractions)
        },
    )
