"""Bounded causal replay. An exact prefix extension advances only new closes."""

from collections import OrderedDict, defaultdict
from threading import Lock
from copy import deepcopy
from hashlib import sha256
import json
from ..analysis.indicators import calculate
from ..zones.lifecycle import run
from ..zones.detection import DEFAULT
from ..patterns.lifecycle import scan
from ..patterns.base import DEFAULT as PATTERN
from .areas import area, update, liquidity, sweep, displacement, block, fvg, pool
from .core import Rules, Structure, dealing, pivots, VERSION

SWINGS = {"HH", "LL", "HL", "LH", "EQH", "EQL", "High", "Low"}
BREAKS = {"BOS", "CHoCH", "Trend confirmed", "Range break"}


class Replay:
    def __init__(self, key, frame, cfg):
        self.prefix = sha256(repr(key).encode()).hexdigest()[:12]
        self.frame = frame
        self.cfg = cfg
        self.layers = [Structure("internal"), Structure("external")]
        self.events = []
        self.pools = []
        self.zones = []
        self.last_disp = 0
        self.history = []
        self.previous = []
        self.studies = []
        self.patterns = []
        self.bands = []
        self.follow = []
        self.broken = []
        self.range = None
        self.last_box = -10
        self.ob_sources = set()

    def advance(self, rows, i, confirmed, signals, levels):
        """Use old levels first and publish newly confirmed pivots last."""
        b = rows[i]
        cfg = self.cfg
        atr = rows[i - 1]["atr"] if i else None
        if not atr:
            return
        start = len(self.events)

        def emit(kind, side, layer, **data):
            eid = f"{self.prefix}-{b['end']}-{len(self.events)-start}"
            self.events.append(
                dict(
                    id=eid,
                    kind=kind,
                    side=side,
                    layer=layer,
                    frame=self.frame,
                    time=b["time"],
                    at=b["end"],
                    close=b["close"],
                    atr=atr,
                    **data,
                )
            )
            return eid

        move, stats = displacement(rows, i, cfg)
        for t, side, ref in self.follow[:]:
            if move == side:
                emit("Sweep displacement", side, "liquidity", parent=ref)
            if move == side or i - t >= cfg.reclaim:
                self.follow.remove((t, side, ref))
        results = []
        for layer in self.layers:
            result = layer.advance(i, b, atr, move, cfg, emit)
            if result:
                results.append(result)
        if move:
            emit("Displacement", move, "price", **stats, breaks=[x[0] for x in results])
        for t, s, edge, ref in self.broken[:]:
            failure = s * (b["close"] - edge) < 0
            if failure:
                emit(
                    "Failed liquidity breakout", -s, "liquidity", parent=ref, level=edge
                )
            if failure or i - t >= cfg.reclaim:
                self.broken.remove((t, s, edge, ref))
        for z in self.pools[:]:
            state = sweep(z, b, i, atr, cfg, emit)
            if state != "active":
                self.pools.remove(z)
                if state == "broken":
                    event = self.events[-1]
                    self.broken.append((i, z["side"], event["level"], event["id"]))
                if state == "swept":
                    self.follow.append((i, -z["side"], self.events[-1]["id"]))
        self.zones = [z for z in self.zones if update(z, b, i, cfg, emit)]
        void = fvg(*rows[i - 2 : i + 1]) if i >= 2 else None
        if void:
            s, lo, hi = void
            if not cfg.displacement_only or self.last_disp == s:
                z = area(
                    "FVG",
                    s,
                    lo,
                    hi,
                    i,
                    atr,
                    emit,
                    origin=rows[i - 2]["time"],
                    displacement=self.last_disp == s,
                    middle=rows[i - 1]["time"],
                    middle_evidence=displacement(rows, i - 1, cfg)[1],
                )
                self.zones.append(z)
                for old in self.zones:
                    if (
                        old["kind"] == "Block"
                        and old["born"] == i - 1
                        and old["side"] == s
                    ):
                        old["fvg"] = z["id"]
                        emit(
                            "Block FVG link", s, "areas", parent=old["id"], fvg=z["id"]
                        )
        self.last_disp = move
        if move and any(s == move for _, s in results):
            source = block(rows, i, move, cfg.block)
            if source and source[1] < source[2] and source[0] not in self.ob_sources:
                origin, lo, hi = source
                self.ob_sources.add(origin)
                refs = [ref for ref, s in results if s == move]
                self.zones.append(
                    area(
                        "Block",
                        move,
                        lo,
                        hi,
                        i,
                        atr,
                        emit,
                        origin=origin,
                        source_ohlc={
                            k: next(
                                row[k]
                                for row in rows[i - 6 : i]
                                if row["time"] == origin
                            )
                            for k in ("open", "high", "low", "close")
                        },
                        displacement=b["time"],
                        breaks=refs,
                        style=cfg.block,
                        invalidation=lo if move > 0 else hi,
                    )
                )
        for layer in self.layers:
            for p in confirmed.get((layer.layer, i), []):
                layer.pivot(p, rows, cfg, emit)
                if layer.layer == "internal":
                    self.history = [
                        q for q in self.history if i - q["at"] <= cfg.lifetime
                    ]
                    self.history.append(p)
                    z = liquidity(p, self.history, i, cfg, emit)
                    self.pools.append(z)
        if i >= 10 and i - self.last_box >= 10:
            part = rows[i - 9 : i + 1]
            hi = max(x["high"] for x in part)
            lo = min(x["low"] for x in part)
            if hi - lo <= 2 * atr and all(
                x["end"] == y["time"] for x, y in zip(part, part[1:])
            ):
                for s, v in ((1, hi), (-1, lo)):
                    near = [
                        k
                        for k, x in enumerate(part)
                        if abs(x["high" if s > 0 else "low"] - v) <= cfg.equal * atr
                    ]
                    if len(near) > 1 and near[-1] - near[0] >= 3:
                        pad = max(0.01, cfg.equal * atr / 2)
                        self.pools.append(
                            pool(
                                v - pad,
                                v + pad,
                                s,
                                i,
                                "Consolidation",
                                2,
                                None,
                                emit,
                                part[0]["time"],
                            )
                        )
                        self.last_box = i
        st = self.layers[0]
        self.range = dealing(st.last.get(1), st.last.get(-1), b["close"])
        for e in self.events[start:]:
            if e["kind"] not in BREAKS | {
                "Sweep",
                "Block",
                "FVG",
                "Displacement",
                "MSS",
            }:
                continue
            low = e.get("low", e.get("level", e["close"]))
            high = e.get("high", low)
            prior = [
                z["zone"]
                for z in levels.values()
                if z["state"]
                not in (
                    "Invalidated",
                    "Broken",
                    "Expired",
                    "Retest pending",
                    "Retested",
                )
                and z["lower"] <= high + 0.25 * atr
                and z["upper"] >= low - 0.25 * atr
            ]
            e["evidence"] = dict(
                movement=f"{self.frame}/{b['end']}",
                zones=prior,
                patterns=signals.get(b["end"], []),
                rsi=b.get("rsi"),
                macd=b.get("histogram"),
                ticks=b.get("relative_volume"),
                tick_increase=b["tick_volume"] > rows[i - 1]["tick_volume"],
                fibonacci=[
                    k
                    for k, v in (self.range or {}).get("fib", {}).items()
                    if low <= v <= high
                ],
            )


_cache = OrderedDict()
_lock = Lock()


def process(raw: list, frame: str, mode: str, server: str, cfg: Rules, *, observer=None):
    key = (VERSION, frame, mode, server, cfg)
    with _lock:
        saved = _cache.get(key) if observer is None else None
    if saved and saved.previous == raw:
        return saved
    if saved and raw[: len(saved.previous)] == saved.previous:
        # Append-only event records never mutate. Rebuild the other large derived
        # collections below instead of recursively copying entire research runs.
        state = deepcopy(
            saved,
            {
                id(saved.events): saved.events.copy(),
                id(saved.previous): saved.previous,
                **{
                    id(value): []
                    for value in (
                        saved.studies,
                        saved.patterns,
                        saved.bands,
                    )
                },
            },
        )
    else:
        state = Replay(key, frame, cfg)
    if not raw:
        return state
    rows = json.loads(calculate(raw).to_json(orient="records", double_precision=15))
    zones = run(rows, frame, DEFAULT, "dbscan", observer=observer.bands if observer else None)
    events = sorted(
        [e for z in zones["zones"] for e in z["events"]], key=lambda e: e["time"]
    )
    signals = defaultdict(list)
    patterns, _ = scan(
        rows,
        zones["swings"],
        events,
        frame,
        mode,
        PATTERN,
        raw[0]["time"],
        4102444800,  # scan receives only this cutoff prefix, reuse detection cache
        server,
    )
    if observer is not None:
        observer.prepare(rows, patterns)
    for p in patterns:
        if p["confirmation"]:
            signals[p["confirmation"]].append(
                dict(id=p["id"], direction=p["direction"], name=p["name"])
            )
    confirmed = defaultdict(list)
    for external in (False, True):
        for p in pivots(rows, cfg, external):
            confirmed[("external" if external else "internal", p["at"])].append(p)
    levels = {}
    k = 0
    for i in range(len(state.previous), len(rows)):
        while k < len(events) and events[k]["time"] < rows[i]["end"]:
            levels[events[k]["zone"]] = events[k]
            k += 1
        state.advance(rows, i, confirmed, signals, levels)
        if observer is not None:
            observer.close(i,rows[i],state)
    state.patterns = patterns
    state.bands = zones["zones"]
    state.previous = raw
    state.studies = rows
    if observer is not None:
        return state
    with _lock:
        _cache[key] = state
        _cache.move_to_end(key)
        if len(_cache) > 16:
            _cache.popitem(last=False)
    return state
