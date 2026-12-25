"""Descriptive rules. Every observation is dated at confirmation, never at pivot origin."""

import os
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    macd_signal: Literal["ema", "sma"] = "ema"
    low_rsi: float = Field(30, gt=0, lt=100)
    high_rsi: float = Field(70, gt=0, lt=100)
    adx_weak: float = Field(20, gt=0)
    adx_strong: float = Field(25, lt=100)
    quiet: float = Field(20, gt=0)
    extreme: float = Field(80, lt=100)
    rank_window: int = Field(50, ge=5, le=500)
    pivot: int = Field(2, ge=1, le=10)
    volume_spike: float = Field(2, gt=0)
    direction: int = Field(2, ge=1)
    strong: int = Field(5, le=6)

    @model_validator(mode="after")
    def ordered(self) -> "Settings":
        if not (
            self.low_rsi < self.high_rsi
            and self.adx_weak < self.adx_strong
            and self.quiet < self.extreme
            and self.direction < self.strong
        ):
            raise ValueError("Thresholds must increase")
        return self


CONFIG = Settings.model_validate_json(os.getenv("ANALYSIS_RULES", "{}"))


def fibonacci_levels(start: float, end: float) -> dict[str, float]:
    """Shared retracements, measured from the newer anchor."""
    return {str(r): end + r * (start - end) for r in (0, 0.236, 0.382, 0.5, 0.618, 0.786, 1)}


def detect(
    rows: list[dict], frame: str, cfg: Settings = CONFIG
) -> tuple[list, dict | None, int | None]:
    events = []
    pivots: dict[str, list] = {"low": [], "high": []}
    w = cfg.pivot

    def emit(label: str, **evidence: object) -> None:
        events.append(
            dict(
                id=f"{frame}/{bar['end']}/{label}",
                time=bar["end"],
                name=label,
                evidence=evidence,
            )
        )

    for i, bar in enumerate(rows):
        if i:
            prev = rows[i - 1]
            for a, b, bull, bear in [
                ("ema9", "ema20", "EMA bullish crossover", "EMA bearish crossover"),
                ("sma50", "sma200", "Golden cross", "Death cross"),
                ("macd", "signal", "MACD bullish crossover", "MACD bearish crossover"),
                (
                    "histogram",
                    0,
                    "Momentum turned positive",
                    "Momentum turned negative",
                ),
                ("rsi", cfg.low_rsi, "RSI above lower level", "RSI below lower level"),
                ("rsi", cfg.high_rsi, "RSI above upper level", "RSI below upper level"),
            ]:
                left = prev[b] if isinstance(b, str) else b
                right = bar[b] if isinstance(b, str) else b
                if None in (prev[a], bar[a], left, right):
                    continue
                old, new = prev[a] - left, bar[a] - right
                if old <= 0 < new or old >= 0 > new:
                    emit(
                        bull if new > 0 else bear,
                        study=a,
                        previous=prev[a],
                        current=bar[a],
                        reference=b,
                        previous_level=left,
                        level=right,
                    )
            for k, level, sign, label in [
                ("bandwidth_pct", cfg.quiet, -1, "Bollinger squeeze"),
                ("bandwidth_pct", cfg.extreme, 1, "Bollinger expansion"),
                ("atr_pct", cfg.extreme, 1, "Volatility spike"),
                ("relative_volume", cfg.volume_spike, 1, "Tick activity spike"),
            ]:
                if (
                    prev[k] is not None
                    and bar[k] is not None
                    and sign * (prev[k] - level) < 0 <= sign * (bar[k] - level)
                ):
                    emit(
                        label,
                        study=k,
                        previous=prev[k],
                        current=bar[k],
                        threshold=level,
                    )
        if i < 2 * w:
            continue
        j = i - w
        for k, sign in (("high", 1), ("low", -1)):
            value = rows[j][k]
            if not all(
                sign * (value - rows[p][k]) > 0
                for p in range(i - 2 * w, i + 1)
                if p != j
            ):
                continue
            point = dict(
                kind=k,
                price=value,
                time=rows[j]["time"],
                confirmed=bar["end"],
                rsi=rows[j]["rsi"],
            )
            hist = pivots[k]
            if hist:
                last = hist[-1]
                if (
                    None not in (last["rsi"], point["rsi"])
                    and sign * (value - last["price"]) > 0
                    and sign * (point["rsi"] - last["rsi"]) < 0
                ):
                    emit(
                        (
                            "Bearish RSI divergence"
                            if sign == 1
                            else "Bullish RSI divergence"
                        ),
                        first=last,
                        second=point,
                    )
            hist.append(point)
    highs, lows = pivots["high"], pivots["low"]
    structure = None
    if min(len(highs), len(lows)) >= 2:
        moves = [p[-1]["price"] - p[-2]["price"] for p in (highs, lows)]
        structure = 1 if min(moves) > 0 else -1 if max(moves) < 0 else 0
    fib = None
    if highs and lows:
        a, b = sorted((highs[-1], lows[-1]), key=lambda p: p["time"])
        if a["time"] < b["time"] and highs[-1]["price"] > lows[-1]["price"]:
            fib = dict(
                start=a,
                end=b,
                direction=(
                    "Pullback from swing high"
                    if b["kind"] == "high"
                    else "Bounce from swing low"
                ),
                levels=fibonacci_levels(a["price"], b["price"]),
            )
    return events, fib, structure


def classify(b: dict, structure: int | None, cfg: Settings = CONFIG) -> dict:
    def compare(a: str, k: str | None = None) -> int | None:
        x, y = b[a], b[k] if k else 0
        return None if x is None or y is None else (x > y) - (x < y)

    votes = dict(
        price=compare("close", "ema20"),
        alignment=compare("ema20", "ema50"),
        slope=compare("slope20"),
        di=compare("plus_di", "minus_di"),
        momentum=compare("histogram"),
        structure=structure,
    )
    score = sum(v for v in votes.values() if v is not None)
    direction = None
    if all(
        votes[k] is not None for k in ("price", "alignment", "slope", "di", "momentum")
    ):
        direction = (
            "Strong bullish"
            if score >= cfg.strong
            else (
                "Bullish"
                if score >= cfg.direction
                else (
                    "Strong bearish"
                    if score <= -cfg.strong
                    else "Bearish" if score <= -cfg.direction else "Neutral"
                )
            )
        )
    adx = b["adx"]
    strength = (
        None
        if adx is None
        else (
            "Strong"
            if adx >= cfg.adx_strong
            else "Weak" if adx < cfg.adx_weak else "Developing"
        )
    )
    momentum = {1: "Positive", -1: "Negative", 0: "Flat", None: None}[votes["momentum"]]
    atr, width = b["atr_pct"], b["bandwidth_pct"]
    regime, why = (
        "Uncertain",
        "Insufficient history for ADX, volatility ranks or trend.",
    )
    if None not in (atr, width, adx, direction):
        if min(atr, width) >= cfg.extreme:
            regime, why = (
                "High-volatility expansion",
                "Both ATR and band width are in the upper tail.",
            )
        elif width <= cfg.quiet and (
            b["close"] > b["upper"] or b["close"] < b["lower"]
        ):
            regime, why = (
                "Potential breakout",
                "Close outside compressed bands. Await follow-through.",
            )
        elif max(width, atr) <= cfg.quiet:
            regime, why = (
                "Low-volatility consolidation",
                "Both volatility ranks are in the lower tail.",
            )
        elif (
            adx >= cfg.adx_strong
            and abs(score) >= cfg.direction
            and votes["slope"] * score > 0
            and structure is not None
            and structure * score > 0
        ):
            regime, why = (
                "Trending upward" if score > 0 else "Trending downward"
            ), "ADX, EMA20 slope and confirmed highs and lows agree."
        elif adx < cfg.adx_weak and structure == 0:
            regime, why = "Range-bound", "Weak ADX and mixed confirmed swings."
        else:
            why = "Evidence is mixed. Await agreement between ADX, slope and confirmed swings."
    return dict(
        trend=direction,
        strength=strength,
        momentum=momentum,
        regime=regime,
        reason=why,
        votes=votes,
        score=score if direction else None,
    )
