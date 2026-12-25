"""Replayable pattern state machine. Future observations never enter detection."""

from threading import Lock
from collections import OrderedDict
from .diagnostics import inspect
from hashlib import sha256
from .base import VERSION, Settings, Detector
from . import candlesticks, geometry
from .scoring import context, score

DEAD = {"Failed breakout", "Invalidated", "Expired", "Retest confirmed"}
DETECTORS: tuple[Detector, ...] = (
    candlesticks.detect,
    geometry.rounding,
    geometry.reversals,
    geometry.formations,
)


def edges(p: dict, delta: int) -> tuple:
    u, l = p["slopes"]
    return p["upper"] + u * delta, p["lower"] + l * delta


def track(
    raw: dict,
    rows: list[dict],
    i: int,
    cfg: Settings,
    frame: str,
    mode: str,
    zone_events: list[dict],
    server: str = "",
) -> dict:
    p = dict(raw, evidence=raw["evidence"].copy())
    b = rows[i]
    start = p["start"]
    end = b["end"]
    key = (
        VERSION,
        server,
        cfg.model_dump_json(),
        mode,
        frame,
        p["name"],
        rows[start]["time"],
        end,
    )
    pad = max(cfg.point, cfg.buffer * b["atr"])
    zones = context(zone_events, end, b["close"], b["atr"], edges(p, 0))
    p.update(
        id=sha256(repr(key).encode()).hexdigest()[:20],
        frame=frame,
        symbol="XAUUSD",
        version=VERSION,
        mode=mode,
        formation=rows[start]["time"],
        detected=end,
        confirmation=None,
        direction=0,
        pad=pad,
        events=[],
        zones=zones,
        duration=i - start + 1,
        atr=b["atr"],
        expiry=cfg.wait,
        age=0,
    )
    p["score"] = score(p, b, cfg)
    e = p["evidence"]
    adx = b.get("adx")
    p["features"] = dict(
        schema="pattern-1",
        available=end,
        pattern=p["name"],
        frame=frame,
        duration=p["duration"],
        height_atr=(
            max(r["high"] for r in rows[start : i + 1])
            - min(r["low"] for r in rows[start : i + 1])
        )
        / b["atr"],
        width_atr=(p["upper"] - p["lower"]) / b["atr"],
        slopes_atr=[m / b["atr"] for m in p["slopes"]],
        error=e.get("residual"),
        pivots=len(p["anchors"]),
        maturity=e.get("maturity"),
        distances={
            k: zones[k]["distance_atr"] if zones[k] else None
            for k in ("support", "resistance")
        },
        regime=(
            None
            if adx is None
            else "strong" if adx >= 25 else "weak" if adx < 20 else "middle"
        ),
        confirmed=False,
        **{k: b.get(k) for k in ("atr", "rsi", "adx", "macd", "relative_volume")}
    )

    def emit(state, j):
        p["state"] = state
        p["events"].append(
            dict(
                state=state,
                at=rows[j]["end"],
                time=rows[j]["time"],
                levels=edges(p, j - i),
                close=rows[j]["close"],
                quality=p["score"]["value"],
            )
        )

    emit("Candidate", i)
    emit("Awaiting confirmation", i)
    stop = i
    for j in range(i + 1, min(len(rows), i + cfg.wait + cfg.retest + 1)):
        stop = j
        r = rows[j]
        up, lo = edges(p, j - i)
        close = r["close"]
        if not p["direction"]:
            if up <= lo:
                emit("Expired", j)
                break
            direction = 1 if close > up + pad else -1 if close < lo - pad else 0
            if direction:
                if p["one_way"] and direction != p["bias"]:
                    emit("Invalidated", j)
                    break
                p.update(
                    direction=direction,
                    confirmation=r["end"],
                    entry=close,
                    break_level=up if direction == 1 else lo,
                    at_break=context(zone_events, r["end"], close, r["atr"], (up, lo)),
                )
                p["score"] = score(p, b, cfg, True)
                confirmed = j
                emit("Confirmed", j)
                emit("Breakout" if direction > 0 else "Breakdown", j)
            elif j - i >= cfg.wait:
                emit("Expired", j)
                break
        else:
            s = p["direction"]
            level = p["break_level"]
            if s * (close - level) < -pad:
                emit("Failed breakout", j)
                break
            if (
                r["low"] <= level + pad
                and r["high"] >= level - pad
                and s * (close - level) > pad
            ):
                emit("Retest confirmed", j)
                break
            if j - confirmed >= cfg.retest:
                emit("Expired", j)
                break
            if p["state"] != "Retest pending":
                emit("Retest pending", j)
    if p["confirmation"]:
        p["confirmation_features"] = dict(
            available=p["confirmation"],
            confirmed=True,
            direction=p["direction"],
            quality=p["score"]["value"],
        )
    p["age"] = stop - i
    p["active"] = p["state"] not in DEAD
    p["levels"] = edges(p, stop - i)
    p["confirmation_limits"] = [p["levels"][0] + pad, p["levels"][1] - pad]
    p["invalidation"] = (
        p["break_level"] - p["direction"] * pad
        if p["direction"]
        else (
            p["confirmation_limits"][1 if p["bias"] > 0 else 0]
            if p["one_way"]
            else None
        )
    )
    p["expires_after"] = cfg.retest if p["confirmation"] else cfg.wait
    if p.get("at_break"):
        ahead = p["at_break"]["resistance" if p["direction"] > 0 else "support"]
        p["approaching"] = ahead["distance_atr"] <= 1 if ahead else None
    p["drawing"] = dict(
        first=rows[start]["time"],
        left=edges(p, start - i),
        last=b["time"],
        right=edges(p, 0),
        through=rows[stop]["time"],
        projected=p["levels"],
    )
    if e.get("impulse_start") is not None:
        pole = rows[e["impulse_start"]]
        p["drawing"]["pole"] = [pole["time"], pole["close"], rows[start]["close"]]
    p["anchors"] = [
        {k: x[k] for k in ("time", "price", "kind", "confirmed")} for x in p["anchors"]
    ]
    return p


_cache = OrderedDict()
_lock = Lock()


def scan(
    rows: list[dict],
    pivots: list[dict],
    events: list[dict],
    frame: str,
    mode: str,
    cfg: Settings,
    first: int,
    stop: int,
    server: str = "",
) -> tuple:
    """Reuse detector outputs exclusively on an exact, causal prefix extension."""
    key = (server, frame, mode, cfg, first, stop)
    history = [
        (
            b["time"],
            b["end"],
            b["open"],
            b["high"],
            b["low"],
            b["close"],
            b["tick_volume"],
            b["atr"],
        )
        for b in rows
        if b["end"] <= stop
    ]
    with _lock:
        saved = _cache.get(key)
    begin = 0
    recent = {}
    rejected = []
    detections = []
    if saved and history[: len(saved[0])] == saved[0]:
        begin = len(saved[0])
        recent = saved[1].copy()
        rejected = saved[2].copy()
        detections = saved[3].copy()
    by_close = {}
    for v in pivots:
        by_close.setdefault(v["at"], []).append(v)
    seq = []
    for i, b in enumerate(rows):
        if b["end"] > stop:
            break
        if i in by_close:
            seq = geometry.sequence(seq + by_close[i])[-6:]
        if i < begin or b["end"] <= first or not b["atr"] or b["atr"] <= 0:
            continue
        for fn in DETECTORS if i in by_close else DETECTORS[:2]:
            matches, trace = inspect(fn, rows[: i + 1], seq, cfg)
            if not matches:
                rejected.append(
                    dict(
                        at=b["end"],
                        detector=fn.__name__,
                        pivots=len(seq),
                        atr=b["atr"],
                        measurements=trace,
                    )
                )
            for p in matches:
                name = p["name"]
                if (
                    name.startswith("Rounding")
                    and i - recent.get(name, -1000) < cfg.curve_bars // 2
                ):
                    continue
                if p["anchors"] and p["anchors"][-1]["at"] != i:
                    continue
                pad = max(cfg.point, cfg.buffer * b["atr"])
                if p["lower"] - pad > b["close"] or b["close"] > p["upper"] + pad:
                    rejected.append(
                        dict(
                            at=b["end"],
                            detector=name,
                            reason="already outside",
                            close=b["close"],
                            upper=p["upper"],
                            lower=p["lower"],
                            buffer=pad,
                        )
                    )
                    continue
                recent[name] = i
                detections.append((i, p))
    with _lock:
        _cache[key] = (history, recent, rejected, detections)
        _cache.move_to_end(key)
        if len(_cache) > 30:
            _cache.popitem(last=False)
    return [
        track(p, rows, i, cfg, frame, mode, events, server) for i, p in detections
    ], rejected
