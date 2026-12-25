"""Current evidence and a separate fixed-horizon descriptive study."""

from math import sqrt, floor
from statistics import mean
from .detection import FRAMES, Policy
from .lifecycle import DEAD, invalidation


def overlap(a: dict, b: dict) -> bool:
    return max(a["lower"], b["lower"]) <= min(a["upper"], b["upper"])


def score(z: dict, peers: list[dict], index: int, atr: float, cfg: Policy) -> dict:
    frames = sorted(
        {
            p["frame"]
            for p in peers
            if p["role"] == z["role"]
            and p["state"] not in {"Broken", "Retest pending", "Retested"}
            and overlap(z, p)
        }
        | {z["frame"]},
        key=FRAMES.index,
    )
    strength = max(cfg.frame_weights[FRAMES.index(f)] for f in frames)
    history = z["reactions"]
    n = len(history)
    rejection = mean(min(1, r["rejection"] / 2) for r in history)
    activity = mean(min(1, (r["volume"] or 0) / 2) for r in history)
    components = dict(
        touches=min(n / 4, 1) / (1 + 0.15 * max(0, n - 4)),
        rejection=rejection,
        timeframe=strength,
        recency=max(0, 1 - (index - z["last_index"]) / cfg.expiry),
        activity=activity,
        structure=min(
            1, mean(int(p["major"]) for p in z["anchors"]) + 0.25 * z["reversals"]
        ),
    )
    contributions = {
        k: round(v * w, 3) for (k, v), w in zip(components.items(), cfg.weights)
    }
    total = min(100, round(sum(contributions.values()), 2))
    grade = (
        "Very strong"
        if total >= 80
        else "Strong" if total >= 60 else "Moderate" if total >= 40 else "Weak"
    )
    return dict(
        z,
        components=components,
        contributions=contributions,
        score=total,
        grade=grade,
        frames=frames,
        touches=n,
        invalidation=invalidation(z, atr, cfg),
        overlaps=[p["id"] for p in peers if p["id"] != z["id"] and overlap(z, p)],
    )


def proximity(z: dict, price: float, atr: float | None, cfg: Policy) -> dict:
    distance = max(0, z["lower"] - price, price - z["upper"])
    return dict(
        z,
        distance=distance,
        percent=100 * distance / price if price > 0 else None,
        atr_distance=distance / atr if atr else None,
        inside=distance == 0,
        approaching=bool(atr and 0 < distance <= cfg.approach * atr),
    )


def nearest(zones: list[dict], price: float, atr: float | None, cfg: Policy) -> dict:
    result = {}
    for role in ("support", "resistance"):
        valid = []
        for z in zones:
            if z["role"] != role or z["state"] in DEAD | {
                "Broken",
                "Retest pending",
                "Retested",
            }:
                continue
            if price < z["lower"] if role == "support" else price > z["upper"]:
                continue
            valid.append(proximity(z, price, atr, cfg))
        # Keep identities in the table, collapse overlapping bands in the ranked cards.
        ranked = []
        for z in sorted(valid, key=lambda x: (x["distance"], -x["score"], x["id"])):
            if not any(overlap(z, y) for y in ranked):
                ranked.append(z)
        result[role] = [z["id"] for z in ranked[:3]]
        nearby = [
            z
            for z in valid
            if z["atr_distance"] is not None and z["atr_distance"] <= cfg.nearby
        ]
        result["strongest_" + role] = (
            max(nearby, key=lambda z: z["score"])["id"] if nearby else None
        )
    return result


def references(rows: list[dict], fib: dict | None, cfg: Policy) -> dict:
    levels = {
        "previous_session": None,
        "weekly": None,
        "fibonacci": fib,
        "round": [],
        "rolling": None,
        "consolidation": None,
    }
    if not rows:
        return levels
    base = floor(rows[-1]["close"] / cfg.step) * cfg.step
    levels["round"] = [base, base + cfg.step]
    if len(rows) >= cfg.lookback:
        sample = rows[-cfg.lookback :]
        lo = min(b["low"] for b in sample)
        hi = max(b["high"] for b in sample)
        levels["rolling"] = dict(low=lo, high=hi, bars=cfg.lookback)
        if rows[-1]["atr"] and hi - lo <= 3 * rows[-1]["atr"]:
            levels["consolidation"] = levels["rolling"]
    return levels


def interval(k: int, n: int) -> dict:
    if not n:
        return dict(count=k, rate=None, interval=None)
    p = k / n
    a = 1.96**2 / n
    d = 1.96 * sqrt((p * (1 - p) + a / 4) / n)
    return dict(
        count=k,
        rate=p,
        interval=[max(0, (p + a / 2 - d) / (1 + a)), min(1, (p + a / 2 + d) / (1 + a))],
    )


def evaluate(
    rows: list[dict], touches: list[dict], cfg: Policy, horizon: int = 10
) -> dict:
    """Freeze a zone at touch close. Fixed-horizon outcomes never enter run()."""
    counts = dict(rejection=0, breakout=0, failed=0)
    eligible = skipped = partial = 0
    blocked = -1
    favorable = []
    adverse = []
    delays = []
    magnitude = []
    for t in sorted(touches, key=lambda x: (x["index"], x["zone"])):
        i = t["index"]
        if i <= blocked:
            skipped += 1
            continue
        blocked = i + horizon
        eligible += 1
        window = rows[i + 1 : i + 1 + horizon]
        if len(window) < horizon:
            partial += 1
            continue
        sign = 1 if t["role"] == "support" else -1
        entry = t["close"]
        atr = t["atr"]
        edge = t["lower"] if sign == 1 else t["upper"]
        high, low = ("high", "low") if sign == 1 else ("low", "high")
        favorable.append(max(0, max(sign * (r[high] - entry) for r in window)) / atr)
        adverse.append(max(0, max(sign * (entry - r[low]) for r in window)) / atr)
        pending = False
        for j, b in enumerate(window, 1):
            breach = sign * (b["close"] - edge) < -cfg.buffer * atr
            change = sign * (b["close"] - entry) / atr
            if pending or change >= 1 and not breach:
                label = ("breakout" if breach else "failed") if pending else "rejection"
                counts[label] += 1
                delays.append((b["end"] - t["time"]) / 60)
                magnitude.append(abs(change))
                break
            pending = breach
    resolved = sum(counts.values())
    return dict(
        eligible=eligible,
        skipped=skipped,
        resolved=resolved,
        unresolved=eligible - resolved,
        partial=partial,
        complete=len(favorable),
        horizon=horizon,
        outcomes={k: interval(v, resolved) for k, v in counts.items()},
        favorable=mean(favorable) if favorable else None,
        adverse=mean(adverse) if adverse else None,
        reaction_atr=mean(magnitude) if magnitude else None,
        minutes=mean(delays) if delays else None,
    )
