"""Confirmed OHLC pivots and one-dimensional, diameter-limited clusters."""

from typing import Literal
from statistics import median
import os
from pydantic import BaseModel, ConfigDict, Field, model_validator

Method = Literal["dbscan", "distance"]
FRAMES = ("M1", "M5", "M15", "H1", "H4")


class Policy(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)
    left: int = Field(2, ge=1, le=12)
    right: int = Field(2, ge=1, le=12)
    prominence: float = Field(0.35, ge=0)
    major: float = Field(1.5, gt=0)
    epsilon: float = Field(0.55, gt=0, le=2)
    width: float = Field(1.1, gt=0, le=3)
    padding: float = Field(0.15, gt=0)
    departure: float = Field(0.45, gt=0)
    buffer: float = Field(0.25, gt=0)
    approach: float = Field(1, gt=0)
    nearby: float = Field(4, gt=0)
    touches: int = Field(2, ge=2, le=8)
    expiry: int = Field(120, ge=5, le=500)
    retest: int = Field(12, ge=2, le=50)
    lookback: int = Field(20, ge=5, le=200)
    step: float = Field(10, gt=0)
    weights: tuple[float, float, float, float, float, float] = (25, 20, 20, 15, 10, 10)
    frame_weights: tuple[float, float, float, float, float] = (
        0.15,
        0.30,
        0.50,
        0.75,
        1,
    )

    @model_validator(mode="after")
    def check(self) -> "Policy":
        if (
            self.padding * 2 >= self.width
            or min(self.weights) < 0
            or abs(sum(self.weights) - 100) > 1e-6
            or not all(0 <= x <= 1 for x in self.frame_weights)
        ):
            raise ValueError("Check zone width and weights")
        return self


DEFAULT = Policy.model_validate_json(os.getenv("ZONE_POLICY", "{}"))


def swings(rows: list[dict], frame: str, cfg: Policy = DEFAULT) -> list[dict]:
    """Leftmost local plateau point wins. Emit only on the rightmost close."""
    result = []
    previous = {}
    for i in range(cfg.left + cfg.right, len(rows)):
        j = i - cfg.right
        b = rows[j]
        atr = rows[i]["atr"]
        if not atr or atr <= 0:
            continue
        left = rows[j - cfg.left : j]
        right = rows[j + 1 : i + 1]
        for k, other, s, role in [
            ("high", "low", 1, "resistance"),
            ("low", "high", -1, "support"),
        ]:
            p = b[k]
            if any(s * (p - x[k]) <= 0 for x in left) or any(
                s * (p - x[k]) < 0 for x in right
            ):
                continue
            prominence = min(
                max(s * (p - x[other]) for x in part) for part in (left, right)
            )
            if prominence < cfg.prominence * atr:
                continue
            result.append(
                dict(
                    frame=frame,
                    role=role,
                    kind=k,
                    index=j,
                    at=i,
                    time=b["time"],
                    confirmed=rows[i]["end"],
                    price=p,
                    atr=atr,
                    prominence=prominence,
                    reaction=max(s * (p - x[other]) for x in right) / atr,
                    major=prominence >= cfg.major * atr,
                    equal=abs(p - previous.get(k, float("inf"))) <= 0.05 * atr
                    or any(x[k] == p for x in right),
                    volume=b["relative_volume"],
                )
            )
            previous[k] = p
    return result


def cluster(points: list[dict], cfg: Policy, method: Method) -> list[list[dict]]:
    """Exact DBSCAN in sorted 1D. Bisect finds the inclusive eps-neighborhood."""
    from bisect import bisect_left, bisect_right

    if len(points) < cfg.touches:
        return []
    ordered = sorted(points, key=lambda p: (p["price"], p["index"]))
    scale = median(p["atr"] for p in points)
    if scale <= 0:
        return []
    prices = [p["price"] for p in ordered]
    radius = scale * cfg.epsilon
    components = []
    if method == "distance":
        for i, price in enumerate(prices):
            if not components or price - prices[components[-1][0]] > radius:
                components.append([])
            components[-1].append(i)
    else:
        # Adjacent core points at most eps apart form a component. Border ties go left.
        last = None
        claimed = -1
        for i, price in enumerate(prices):
            lo = bisect_left(prices, price - radius)
            hi = bisect_right(prices, price + radius)
            if hi - lo < cfg.touches:
                continue
            if last is None or price - last > radius:
                components.append([])
            components[-1].extend(range(max(claimed + 1, lo), hi))
            claimed = hi - 1
            last = price
    result = []
    for group in components:
        chunk = []
        for idx in group:
            if (
                chunk
                and prices[idx] - chunk[0]["price"]
                > (cfg.width - 2 * cfg.padding) * scale
            ):
                if len(chunk) >= cfg.touches:
                    result.append(chunk)
                chunk = []
            chunk.append(ordered[idx])
        if len(chunk) >= cfg.touches:
            result.append(chunk)
    return result


def seeds(points: list[dict], rows: list[dict], cfg: Policy) -> dict | None:
    """Prune co-located tests that never departed. Never invent a touch."""
    scale = median(p["atr"] for p in points)
    lo = min(p["price"] for p in points) - cfg.padding * scale
    hi = max(p["price"] for p in points) + cfg.padding * scale
    if hi - lo > cfg.width * scale + 1e-9:
        return None
    chosen = []
    support = points[0]["role"] == "support"
    for p in sorted(points, key=lambda p: p["index"]):
        if chosen:
            between = rows[chosen[-1]["index"] + 1 : p["index"]]
            if not any(
                (x["close"] - hi if support else lo - x["close"])
                >= cfg.departure * scale
                for x in between
            ):
                continue
        chosen.append(p)
    if len(chosen) < cfg.touches:
        return None
    lo = min(p["price"] for p in chosen) - cfg.padding * scale
    hi = max(p["price"] for p in chosen) + cfg.padding * scale
    return dict(
        lower=lo,
        upper=hi,
        center=median(p["price"] for p in chosen),
        width=hi - lo,
        anchors=chosen,
    )
