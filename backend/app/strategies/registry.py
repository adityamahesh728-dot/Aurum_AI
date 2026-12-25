"""Immutable S9 definitions. Changes require a new version and stream."""

from dataclasses import dataclass

VERSION = "S9.1"
FRAMES = ("M1", "M5", "M15", "H1", "H4")
COMPONENTS = (
    "Regime",
    "Structure",
    "Geometry",
    "Zone",
    "Momentum",
    "Volatility",
    "Higher frame",
)


@dataclass(frozen=True)
class Parameters:
    expansion: float = 2
    compression_rank: int = 20
    separation: int = 3
    reaction_count: int = 2
    contraction_window: int = 5
    divergence_lag: int = 5
    stop_window: int = 3
    activity_surge: float = 1
    session_starts: tuple = (
        ("London", "Europe/London", 8, 0),
        ("New York", "America/New_York", 9, 30),
    )
    window: int = 20
    horizon: int = 8
    strength: int = 20
    pad: float = 0.1
    near: float = 0.25
    impulse: float = 0.45
    room: float = 0.5
    max_stop: float = 3
    min_activity: float = 0.35
    high_rank: int = 95
    spread_limit: float = 2
    atr_stop: float = 1.5
    atr_target: float = 2
    multiple: float = 2
    objective: float = 0.01
    opening_minutes: int = 30
    session_minutes: int = 180
    area_age: int = 30
    weights: tuple = (20, 20, 15, 15, 10, 10, 10)


P = Parameters()


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    family: str
    regimes: tuple
    geometry: tuple
    confirmation: tuple
    optional: str
    version: str = VERSION
    frames: tuple = FRAMES
    entry: str = "Observation close after all gates"
    stop: str = "Adverse breach of frozen structural edge"
    target: str = "Nearest opposing edge or explicit alternative"
    expiry: str = "Eight nominal intervals after first detection"
    disqualifiers: tuple = (
        "opposing direction",
        "higher frame conflict",
        "excessive width",
        "insufficient room",
        "quality failure",
    )
    features: tuple = (
        "OHLC",
        "ATR",
        "ADX",
        "RSI",
        "MACD histogram",
        "EMA20 slope",
        "relative ticks",
        "spread",
        "confirmed structure",
    )
    quality: str = (
        "Closed scoped prefix, initialized studies, activity, spread and freshness gates"
    )


T = ("Aligned trend", "Volatility expansion")
B = T + ("Compression", "Range-bound", "Transitional")
R = ("Range-bound", "Transitional", "Aligned trend", "Compression")
REGISTRY = (
    Rule(
        "pull",
        "Trend pullback",
        "Trend",
        T,
        ("EMA stack", "Pullback"),
        ("Rejection", "Positive impulse"),
        "Zone reaction",
    ),
    Rule(
        "ema",
        "EMA continuation",
        "Trend",
        T,
        ("EMA stack", "Rising EMA"),
        ("EMA reclaim", "Positive impulse"),
        "Strong ADX",
    ),
    Rule(
        "momentum",
        "Momentum continuation",
        "Trend",
        T,
        ("Strong ADX", "Rising EMA"),
        ("Displacement", "Prior extreme broken", "Positive impulse"),
        "Activity surge",
    ),
    Rule(
        "retest",
        "Breakout and retest",
        "Breakout",
        B,
        ("Repeated boundary", "Prior breakout"),
        ("Retest held", "Positive impulse"),
        "Activity surge",
    ),
    Rule(
        "triangle",
        "Triangle breakout",
        "Breakout",
        B,
        ("Triangle", "Contracting"),
        ("Triangle close", "Displacement"),
        "Activity surge",
    ),
    Rule(
        "range",
        "Range breakout",
        "Breakout",
        B,
        ("Repeated boundary", "Contracting"),
        ("Range close", "Displacement"),
        "Activity surge",
    ),
    Rule(
        "reject",
        "Support / resistance rejection",
        "Reversal",
        R,
        ("Zone reaction", "Confirmed swing"),
        ("Rejection", "Directional close"),
        "Divergence",
    ),
    Rule(
        "double",
        "Double top / bottom",
        "Reversal",
        R,
        ("Double shape", "Confirmed swing"),
        ("Neckline close", "Directional close"),
        "Divergence",
    ),
    Rule(
        "shift",
        "CHoCH and BOS reversal",
        "Reversal",
        R,
        ("Change of character",),
        ("Subsequent BOS", "Directional close"),
        "Divergence",
    ),
    Rule(
        "bands",
        "Bollinger reversion",
        "Mean reversion",
        ("Range-bound", "Compression"),
        ("Weak ADX", "Outside band"),
        ("Band return", "Mean ahead", "Directional close"),
        "Divergence",
    ),
    Rule(
        "sweep",
        "Liquidity sweep reversal",
        "Liquidity",
        R,
        ("Sweep reclaim",),
        ("Linked displacement", "Structural break"),
        "Divergence",
    ),
    Rule(
        "gap",
        "Fair value gap retracement",
        "Liquidity",
        B,
        ("First FVG visit",),
        ("FVG reclaim", "Directional close"),
        "Positive impulse",
    ),
    Rule(
        "block",
        "Order block retracement",
        "Liquidity",
        B,
        ("First block visit",),
        ("Block reclaim", "Directional close"),
        "Positive impulse",
    ),
    Rule(
        "london",
        "London breakout",
        "Session",
        B,
        ("London opening range",),
        ("London close", "Displacement"),
        "Activity surge",
        frames=FRAMES[:3],
    ),
    Rule(
        "ny",
        "New York breakout",
        "Session",
        B,
        ("New York opening range",),
        ("New York close", "Displacement"),
        "Activity surge",
        frames=FRAMES[:3],
    ),
)
