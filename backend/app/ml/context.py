"""Capture the state visible on each close. Never project terminal lifecycle state backward."""

from collections import defaultdict
from ..structure.engine import process, SWINGS, BREAKS
from ..structure.core import Rules
from ..structure.report import distance
from ..zones.detection import DEFAULT
from ..zones.evidence import score, nearest, proximity
from ..zones.lifecycle import PENDING
from ..patterns.lifecycle import DEAD, edges
from ..analysis.rules import classify
from .feature_registry import CANDLES, flag, registry
from .price_features import numeric
from .schema import WINDOWS


class Capture:
    def __init__(self, frame: str, point: float | None, windows: tuple):
        self.frame = frame
        self.point = point
        self.windows = windows
        self.zone = []
        self.references = []
        self.changes = defaultdict(list)
        self.active = {}
        self.seen = 0
        self.last = {}
        self.swings = []
        self.trend = None
        self.start = None
        self.rejected = None
        self.broken = None
        self.outputs = []
        self.times = []
        self.specs = registry(windows)

    def bands(self, i: int, b: dict, active: list):
        a, c, t = b["atr"], b["close"], b["end"]
        x = {}
        refs = {}
        if a:
            rated = {}
            for z in active:
                rated[z["id"]] = proximity(
                    score(z, active, i, a, DEFAULT), c, a, DEFAULT
                )
                for e in reversed(z["events"]):
                    if e["time"] != t:
                        break
                    if e["state"] == "Rejected":
                        self.rejected = t
                    if e["state"] == "Broken":
                        self.broken = (i, 1 if e["role"] == "resistance" else -1)
            rank = nearest(list(rated.values()), c, a, DEFAULT)
            for role in ("support", "resistance"):
                relevant = [z for z in active if z["role"] == role]
                x[role + "_pending"] = int(any(z["state"] in PENDING for z in relevant))
                x[role + "_retest"] = int(
                    any(z["state"] in ("Retested", "Retest pending") for z in relevant)
                )
                if not rank[role]:
                    continue
                z = rated[rank[role][0]]
                strong = rated.get(rank["strongest_" + role])
                refs[role] = (z["lower"], z["upper"])
                for k, v in dict(
                    distance=z["distance"],
                    atr=z["atr_distance"],
                    score=z["score"],
                    touches=z["touches"],
                    age=t - z["confirmed"],
                    width=z["width"],
                    inside=int(z["inside"]),
                    confluence=len(z["frames"]),
                    strongest=strong and strong["distance"],
                    reversed=int(z["reversals"] > 0),
                ).items():
                    x[role + "_" + k] = v
            if self.rejected:
                x["rejection_age"] = t - self.rejected
            if self.broken and i - self.broken[0] < 20:
                x["zone_break"] = self.broken[1]
        self.zone.append(x)
        self.references.append(refs)

    def prepare(self, rows: list, patterns: list):
        self.base = numeric(rows, self.frame, self.windows, self.point)
        for p in patterns:
            if any(a["confirmed"] > p["detected"] for a in p["anchors"]):
                raise ValueError("Premature pattern")
            for e in p["events"]:
                self.changes[e["at"]].append((p, e))

    def pattern(self, x: dict, i: int, b: dict) -> None:
        if not b["atr"]:
            return
        candles = set()
        for p, e in self.changes[b["end"]]:
            if e["state"] == "Candidate":
                if p["family"] == "Candlestick":
                    candles.add(p["name"])
                self.active[p["id"]] = [p, i, e, 0, None]
            item = self.active[p["id"]]
            item[2] = e
            if e["state"] == "Confirmed":
                hi, lo = e["levels"]
                side = 1 if e["close"] > hi else -1
                item[3:] = [side, (hi if side == 1 else lo) - side * p["pad"]]
            if e["state"] in DEAD:
                del self.active[p["id"]]
        x.update({flag(c): int(c in candles) for c in CANDLES})
        signs = {p["bias"] for p, *_ in self.active.values()}
        x.update(pattern_count=len(self.active), pattern_conflict=int({-1, 1} <= signs))
        if not self.active:
            return
        p, start, e, side, invalid = max(
            self.active.values(), key=lambda v: (bool(v[3]), v[2]["quality"], v[1])
        )
        if p["one_way"] and not side:
            hi, lo = edges(p, i - start)
            invalid = lo - p["pad"] if p["bias"] > 0 else hi + p["pad"]
        f = p["features"]
        x.update(
            pattern_family=p["family"],
            pattern_type=p["name"],
            pattern_bias=p["bias"],
            pattern_maturity=f["maturity"],
            pattern_quality=e["quality"],
            pattern_age=i - start,
            pattern_duration=p["duration"],
            pattern_height=f["height_atr"],
            pattern_error=f["error"],
            pattern_pivots=f["pivots"],
            pattern_state=e["state"],
            pattern_confirmed=int(bool(side)),
            pattern_break_side=side or None,
            pattern_retest=int(e["state"] == "Retest pending"),
            pattern_invalidation=(
                abs(b["close"] - invalid) if invalid is not None else None
            ),
            pattern_confluence=sum(
                v is not None and v <= 1 for v in f["distances"].values()
            ),
        )
        self.times[-1].update(pattern_detected=p["detected"], pattern_state=e["at"])

    def close(self, i: int, b: dict, state) -> None:
        t = b["end"]
        price = b["close"]
        x = {**self.base[i], **self.zone[i]}
        self.times.append({})
        self.pattern(x, i, b)
        internal, external = state.layers
        for e in state.events[self.seen :]:
            if e["at"] != t:
                raise ValueError("Event clock")
            k = e["kind"]
            if e["layer"] == "external":
                continue
            self.last[k] = e
            if k in SWINGS:
                self.swings.append((i, k))
                self.last["swing"] = e
            if k in BREAKS:
                self.last["break"] = e
        self.seen = len(state.events)
        for name, layer in [("internal", internal), ("external", external)]:
            if len(layer.last) == 2:
                x[name] = layer.trend
        if "internal" in x:
            if x["internal"] != self.trend:
                self.trend = x["internal"]
                self.start = t
            x["trend_age"] = t - self.start
            if "external" in x:
                x["confluence"] = int(x["internal"] * x["external"] > 0)
        if internal.protected:
            x["protected_" + internal.protected["kind"]] = abs(
                price - internal.protected["price"]
            )
        if i >= 19:
            self.swings = [v for v in self.swings if v[0] > i - 20]
            for k in ("HH", "HL", "LH", "LL"):
                x[k.lower()] = sum(s == k for _, s in self.swings)
        for k in ("BOS", "CHoCH", "MSS", "Sweep", "break", "swing", "Displacement"):
            if k not in self.last:
                continue
            e = self.last[k]
            self.times[-1][k] = e["at"]
            if k == "break":
                x["last_break"] = e["side"]
                if e["at"] == t:
                    self.references[i]["break"] = (e["level"], e["side"])
            elif k == "swing":
                x["swing"] = e["kind"]
            elif k == "Displacement":
                x["displacement"] = e["magnitude"]
            else:
                x[k.lower() + "_age"] = t - e["at"]
            if k == "Sweep":
                x.update(
                    sweep_side=e["side"],
                    sweep_penetration=e["original_penetration"],
                    sweep_rejection=-e["close_side"],
                )
        if state.range:
            x.update(
                region=state.range["region"], dealing_position=state.range["position"]
            )
        if b["atr"] and i >= 14:
            x["regime"] = classify(b, x.get("internal"))["regime"]
            for s, prefix in ((1, "bull_"), (-1, "bear_")):

                def near(zs):
                    return min(zs, key=lambda z: distance(z, price), default=None)

                pool = near(
                    [
                        z
                        for z in state.pools
                        if z["side"] == s
                        and ((z["low"] + z["high"]) / 2 - price) * s >= 0
                    ]
                )
                if pool:
                    x["buy_liquidity" if s == 1 else "sell_liquidity"] = distance(
                        pool, price
                    )
                for kind in ("Block", "FVG"):
                    z = near(
                        [z for z in state.zones if z["kind"] == kind and z["side"] == s]
                    )
                    if z:
                        values = (
                            dict(
                                fvg=distance(z, price),
                                width=z["width"],
                                fill=z["fill"],
                                age=i - z["born"],
                            )
                            if kind == "FVG"
                            else dict(
                                block=distance(z, price),
                                fresh=int(z["state"] == "Fresh"),
                                visits=z["visits"],
                            )
                        )
                        x.update({prefix + k: v for k, v in values.items()})
            areas = state.zones + state.pools
            x["overlap"] = sum(
                max(z["low"], w["low"]) <= min(z["high"], w["high"])
                for j, z in enumerate(areas)
                for w in areas[:j]
            )
        if x.keys() - self.specs.keys():
            raise ValueError(x.keys() - self.specs.keys())
        self.outputs.append({k: v for k, v in x.items() if v is not None})


def extract(
    rows: list,
    frame: str,
    mode: str,
    broker: str,
    point: float | None = None,
    windows: tuple = WINDOWS,
) -> Capture:
    capture = Capture(frame, point, windows)
    process(rows, frame, mode, broker, Rules(), observer=capture)
    return capture
