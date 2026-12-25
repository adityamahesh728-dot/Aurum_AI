"""Confirmed structural pivots and forward-only level decisions."""

from dataclasses import dataclass, field
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal
from ..analysis.rules import fibonacci_levels
from ..zones.detection import DEFAULT, swings

VERSION = "S6.5"


class Rules(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)
    sensitivity: int = Field(2, ge=1, le=6)
    equal: float = Field(0.15, gt=0, le=1)
    buffer: float = Field(0.15, gt=0, le=1)
    closes: int = Field(1, ge=1, le=3)
    body: float = Field(1.1, gt=0)
    expansion: float = Field(1.3, gt=0)
    fraction: float = Field(0.65, gt=0, le=1)
    location: float = Field(0.8, gt=0, le=1)
    penetration: float = Field(0.10, gt=0)
    wick: float = Field(0.20, gt=0)
    reclaim: int = Field(3, ge=1, le=8)
    lifetime: int = Field(60, ge=5, le=200)
    displacement_only: bool = False
    block: Literal["range", "body", "wick"] = "range"


def pivots(rows, cfg, external=False):
    n = cfg.sensitivity * (2 if external else 1)
    policy = DEFAULT.model_copy(update=dict(left=n, right=n))
    return [p for p in swings(rows, "", policy) if not external or p["major"]]


def classify(high: bool, delta: float, tolerance: float) -> str:
    if abs(delta) <= tolerance:
        return "EQH" if high else "EQL"
    return ("HH" if delta > 0 else "LH") if high else ("HL" if delta > 0 else "LL")


def dealing(high, low, close):
    if (
        not high
        or not low
        or high["price"] <= low["price"]
        or high["time"] == low["time"]
    ):
        return None
    h, l = high["price"], low["price"]
    pos = (close - l) / (h - l)
    a, b = sorted([high, low], key=lambda x: x["time"])
    return dict(
        high=h,
        low=l,
        mid=(h + l) / 2,
        position=pos,
        outside=not 0 <= pos <= 1,
        region="Premium" if pos > 0.5 else "Discount" if pos < 0.5 else "Equilibrium",
        anchors=[a["time"], b["time"]],
        available=max(a["confirmed"], b["confirmed"]),
        fib=fibonacci_levels(a["price"], b["price"]),
    )


@dataclass
class Structure:
    layer: str
    trend: int = 0
    shift: int = 0
    shift_at: int = -1
    last: dict = field(default_factory=dict)
    labels: dict = field(default_factory=dict)
    protected: dict | None = None
    consumed: set = field(default_factory=set)
    pending: dict = field(default_factory=dict)
    retests: list = field(default_factory=list)

    def pivot(self, p, rows, cfg, emit):
        s = 1 if p["kind"] == "high" else -1
        old = self.last.get(s)
        diff = p["price"] - old["price"] if old else None
        tolerance = max(0.01, cfg.equal * p["atr"])
        label = classify(s == 1, diff, tolerance) if old else p["kind"].title()
        self.labels[s] = label
        self.last[s] = p
        if not self.protected or self.trend != -s:
            self.pending.pop(s, None)
        if (
            not self.trend
            and not self.shift
            and not any((k, v["time"]) in self.consumed for k, v in self.last.items())
        ):
            pair = self.labels.get(1), self.labels.get(-1)
            if pair in (("HH", "HL"), ("LH", "LL")):
                self.trend = 1 if pair[0] == "HH" else -1
                self.protected = self.last[-self.trend]
        if (
            self.trend == -s
            and (
                not self.protected
                or s * (p["price"] - self.protected["price"]) < -tolerance
            )
            and s not in self.pending
        ):
            self.protected = p
        divergence = False
        r1 = r2 = None
        if old and diff * s > tolerance:
            r1, r2 = rows[old["index"]].get("rsi"), rows[p["index"]].get("rsi")
            divergence = r1 is not None and r2 is not None and s * (r2 - r1) < 0
        emit(
            label,
            s,
            self.layer,
            level=p["price"],
            origin=p["time"],
            previous=old and old["price"],
            previous_time=old and old["time"],
            delta=diff,
            normalized=diff / p["atr"] if old else None,
            tolerance=tolerance,
            major=p["major"],
            prominence=p["prominence"] / p["atr"],
            divergence=divergence,
            previous_rsi=r1,
            pivot_rsi=r2,
            trend=self.trend,
            reference_atr=p["atr"],
        )

    def advance(self, i, b, atr, displacement, cfg, emit):
        for test in self.retests[:]:
            s, level, pad, at, ref = test
            side = s * (b["close"] - level)
            if side < -pad:
                emit("Failed break", -s, self.layer, level=level, parent=ref)
            elif b["low"] <= level + pad and b["high"] >= level - pad and side > pad:
                emit("Retest", s, self.layer, level=level, parent=ref)
            elif i - at < 10:
                continue
            self.retests.remove(test)
        for s in (1, -1):
            opposing = self.trend == -s and self.protected is not None
            p = self.protected if opposing else self.last.get(s)
            if not p or (s, p["time"]) in self.consumed:
                continue
            if self.shift == s and p["confirmed"] <= self.shift_at:
                continue
            level = p["price"]
            old = self.pending.get(s)
            pad = old[1] if old else max(0.01, cfg.buffer * atr)
            side = s * (b["close"] - level)
            wick = s * (b["high" if s > 0 else "low"] - level)
            details = dict(
                level=level,
                origin=p["time"],
                swing_confirmed=p["confirmed"],
                buffer=pad,
                threshold=level + s * pad,
                previous_trend=self.trend,
                penetration=side / atr,
            )
            if side <= pad:
                if old:
                    emit(
                        "Failed CHoCH" if opposing else "Failed pending",
                        s,
                        self.layer,
                        **details
                    )
                    self.pending.pop(s)
                elif wick > 0:
                    emit(
                        "Wick" if side <= 0 else "Inside buffer",
                        s,
                        self.layer,
                        **details
                    )
                continue
            streak = old[0] + 1 if old else 1
            if streak < cfg.closes:
                self.pending[s] = (streak, pad)
                emit(
                    "Potential CHoCH" if opposing else "Pending",
                    s,
                    self.layer,
                    streak=streak,
                    **details
                )
                continue
            self.pending.clear()
            self.consumed.add((s, p["time"]))
            if opposing:
                name = "CHoCH"
                self.trend = 0
                self.shift = s
                self.shift_at = b["end"]
                self.protected = None
            elif self.trend == s:
                name = "BOS"
                self.protected = self.last.get(-s)
            elif self.shift == s:
                name = "Trend confirmed"
                self.trend = s
                self.shift = 0
                self.protected = self.last.get(-s)
            else:
                name = "Range break"
                self.shift = 0
            ref = emit(
                name,
                s,
                self.layer,
                **details,
                closes=streak,
                displacement=displacement == s
            )
            if opposing and displacement == s:
                emit("MSS", s, self.layer, parent=ref, **details)
            self.retests.append((s, level, pad, i, ref))
            return ref, s
        return None
