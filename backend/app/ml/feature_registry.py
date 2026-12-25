"""Schema is independent of which market states happen to occur."""

from .schema import VERSION, WINDOWS, FRAMES

CANDLES = "Dragonfly doji|Gravestone doji|Doji|Hammer|Hanging man|Inverted hammer|Shooting star|Spinning top|Bullish pin bar|Bearish pin bar|Marubozu|Inside bar|Outside bar|Bullish engulfing|Bearish engulfing|Bullish harami|Bearish harami|Tweezer bottom|Tweezer top|Morning star|Evening star|Three white soldiers|Three black crows".split(
    "|"
)


def flag(name: str) -> str:
    return "candle_" + name.lower().replace(" ", "_")


def registry(windows=WINDOWS) -> dict:
    specs = {}

    def add(name, formula, n=1, bounds=(None, None), kind="float"):
        if name in specs:
            raise ValueError(name)
        specs[name] = dict(
            name=name,
            definition=name.replace("_", " "),
            formula=formula,
            source=source,
            lookback=n,
            dtype=kind,
            range=bounds,
            version=VERSION,
            frame="selected" if source != "asof" else "M15 context",
            availability="source close ≤ prediction",
            missing="null if undefined, uninitialized or evidence absent",
            quality="Q7.1 contiguous verified closed bars",
        )

    unit = (0, 1)
    pos = (0, None)
    direction = (-1, 1)
    pct = (0, 100)
    source = "OHLC"
    for n in windows:
        if type(n) != int or n < 1:
            raise ValueError("window")
        add(f"return_{n}", f"C/C[-{n}] − 1", n + 1)
        add(f"log_return_{n}", f"ln(C/C[-{n}])", n + 1)
        for k, expr in [
            ("high_distance", "(max(H) − C)/C"),
            ("low_distance", "(C − min(L))/C"),
            ("position", "(C − min(L))/(max(H) − min(L))"),
        ]:
            add(
                f"{k}_{n}", f"{expr} over {n} bars", n, unit if k == "position" else pos
            )
    for name, expr in dict(
        span="H − L",
        body="abs(C − O)",
        signed_body="C − O",
        upper_wick="(H − max(O,C))/span",
        lower_wick="(min(O,C) − L)/span",
        body_ratio="body/span",
        close_location="(C − L)/span",
        gap="O − previous close",
        range_atr="span/ATR14",
        body_atr="body/ATR14",
        bull_run="consecutive C>O",
        bear_run="consecutive C<O",
        acceleration="one-bar return minus prior one-bar return",
    ).items():
        add(
            name,
            expr,
            (
                14
                if name.endswith("_atr")
                else 3 if name == "acceleration" else 2 if name == "gap" else 1
            ),
            (
                unit
                if "/" in expr and "span" in expr and name != "range_atr"
                else (
                    (None, None)
                    if name in ("signed_body", "gap", "acceleration")
                    else pos
                )
            ),
        )
    source = "P3 SMA-seeded EMA / Wilder 14 / EMA signal"
    for n in (9, 20, 50, 100, 200):
        add(f"ema_distance_{n}", f"C/EMA{n} − 1", n)
        add(f"ema_atr_{n}", f"(C − EMA{n})/ATR14", max(14, n))
        add(f"slope{n}", f"EMA{n} first difference", n + 1)
    studies = dict(
        rsi=(15, "Wilder RSI14"),
        macd=(26, "EMA12 − EMA26"),
        signal=(34, "EMA9 of MACD"),
        histogram=(34, "MACD − signal"),
        adx=(28, "Wilder ADX14"),
        plus_di=(15, "+DI14"),
        minus_di=(15, "−DI14"),
        roc=(13, "100 × 12-bar return"),
        stoch_k=(30, "SMA3 of stochastic RSI14"),
        stoch_d=(32, "SMA3 of K"),
        percent_b=(20, "(C − lower)/(upper − lower)"),
        bandwidth=(20, "400 × population SD20 / SMA20"),
        atr=(14, "Wilder mean true range 14"),
        natr=(14, "100 ATR/C"),
        atr_pct=(63, "ATR rank over 50"),
        realized=(21, "100 × sample SD of 20 log returns"),
        relative_volume=(21, "ticks / previous 20-bar mean ticks"),
    )
    for k, (n, expr) in studies.items():
        add(
            k,
            expr,
            n,
            (
                pct
                if k
                in (
                    "rsi",
                    "adx",
                    "plus_di",
                    "minus_di",
                    "atr_pct",
                    "stoch_k",
                    "stoch_d",
                )
                else (
                    pos
                    if k in ("bandwidth", "atr", "natr", "realized", "relative_volume")
                    else (None, None)
                )
            ),
        )
    for k, n, expr, b in [
        ("ema_spread", 50, "EMA20 − EMA50", None),
        ("cross", 50, "sign(ema_spread)", direction),
        ("cross_age", 51, "bars since EMA spread sign change", pos),
        ("rsi_change", 16, "Δ RSI", None),
        ("rsi_slope", 18, "(RSI − RSI[-3])/3", None),
        ("macd_change", 35, "Δ histogram", None),
        ("di_delta", 15, "+DI − −DI", None),
        ("super_direction", 10, "sign(C − Supertrend(10,3))", direction),
        ("squeeze", 69, "bandwidth rank50 ≤ 10", unit),
        ("return_sd", 21, "sample SD20 of simple returns", pos),
        ("expansion", 15, "ATR > prior ATR", unit),
        ("compression", 15, "ATR < prior ATR", unit),
    ]:
        add(k, expr, n, b or (None, None))
    source = "M1 bar spread / quote ticks"
    for k, n, expr in [
        ("tick_volume", 1, "tick count"),
        ("tick_change", 2, "Δ ticks"),
        ("tick_pct", 50, "tick rank over 50"),
        ("spread_points", 1, "M1 reported points only"),
        ("spread_usd", 1, "M1 points × verified point size"),
        ("spread_atr", 14, "M1 spread USD/ATR"),
        ("spread_pct", 50, "M1 spread rank over 50"),
    ]:
        add(
            k,
            expr,
            n,
            pct if k.endswith("pct") else (None, None) if k == "tick_change" else pos,
        )
    source = "P4 DBSCAN"
    for role in ("support", "resistance"):
        for key, expr in dict(
            distance="distance to nearest eligible band USD",
            atr="distance / ATR",
            score="Phase 4 evidence points",
            touches="independent reactions",
            age="seconds since formation close",
            width="upper − lower",
            inside="distance = 0",
            confluence="overlapping same-role frames including self",
            strongest="USD distance to strongest nearby band",
            pending="break pending",
            retest="active retest observed",
            reversed="role reversals > 0",
        ).items():
            add(
                role + "_" + key,
                role + " " + expr,
                14,
                (
                    pct
                    if key == "score"
                    else (
                        unit
                        if key in ("inside", "pending", "retest", "reversed")
                        else pos
                    )
                ),
            )
    add("zone_break", "latest broken role direction in 20 bars", 14, direction)
    add("rejection_age", "seconds since last zone rejection", 14, pos)
    source = "P5.1"
    for k, expr in dict(
        family="nominal family",
        type="detector name",
        bias="initial signed bias",
        maturity="detector maturity where defined",
        quality="last observed quality points",
        age="bars since detection",
        duration="formation bars",
        height="formation span / detection ATR",
        error="fit residual",
        pivots="confirmed anchor count",
        state="current lifecycle",
        confirmed="break observed",
        break_side="direction of confirmed cross",
        retest="retest pending",
        invalidation="absolute distance to invalidation USD",
        confluence="nearby roles at detection",
        count="active candidates",
        conflict="opposing active biases",
    ).items():
        add(
            "pattern_" + k,
            expr,
            14,
            (
                direction
                if k in ("bias", "break_side")
                else (
                    unit
                    if k in ("confirmed", "retest", "conflict")
                    else (
                        pct
                        if k == "quality"
                        else (
                            (None, None)
                            if k in ("error", "maturity", "family", "type", "state")
                            else pos
                        )
                    )
                )
            ),
            "category" if k in ("family", "type", "state") else "float",
        )
    for c in CANDLES:
        add(flag(c), c + " detected on close", 14, unit)
    source = "S6.5"
    for k in ("internal", "external"):
        add(k, k + " confirmed structural sign", 15, direction)
    for k in ("hh", "hl", "lh", "ll"):
        add(k, k.upper() + " internal confirmations in trailing 20 bars", 20, pos)
    for k in ("bos", "choch", "mss", "sweep"):
        add(k + "_age", "seconds since confirmed " + k, 15, pos)
    for k, expr in dict(
        last_break="latest structural break sign",
        sweep_side="latest rejection sign",
        protected_high="absolute distance to protected high USD",
        protected_low="absolute distance to protected low USD",
        displacement="latest displacement body / previous ATR",
        trend_age="seconds since internal direction established",
        dealing_position="(C − swing low)/(swing high − swing low)",
        sweep_penetration="original penetration ATR",
        sweep_rejection="reclaimed distance ATR",
        buy_liquidity="nearest potential buy-side USD",
        sell_liquidity="nearest potential sell-side USD",
        overlap="overlapping active area pairs",
        confluence="internal and external agree on nonzero trend",
    ).items():
        add(
            k,
            expr,
            15,
            (
                direction
                if k in ("last_break", "sweep_side")
                else (None, None) if k == "dealing_position" else pos
            ),
        )
    for k in ("swing", "region", "regime"):
        add(
            k,
            (
                "latest confirmed " + k
                if k != "regime"
                else "P3 classification with internal structure"
            ),
            15,
            kind="category",
        )
    for side in ("bull", "bear"):
        for k, expr in dict(
            fvg="nearest active gap USD",
            width="gap width USD",
            fill="maximum penetrated fraction",
            age="bars since gap confirmation",
            block="nearest block proxy USD",
            fresh="block is fresh",
            visits="block revisits",
        ).items():
            add(
                side + "_" + k,
                side + " " + expr,
                15,
                unit if k in ("fill", "fresh") else pos,
            )
    source = "UTC close"
    for k, v in [("hour", 24), ("weekday", 7)]:
        add(k, "UTC " + k + " starting at zero", 1, (0, v - 1))
        for f in ("sin", "cos"):
            add(k + "_" + f, f + "(2π × " + k + "/" + str(v) + ")", 1, direction)
    for k in ("since_open", "until_close", "session_overlap"):
        add(
            k,
            "verified session minutes or overlap flag only",
            1,
            unit if k == "session_overlap" else pos,
        )
    source = "asof"
    for f in FRAMES:
        if f == "M15":
            continue
        for k in (
            "internal",
            "histogram",
            "rsi",
            "natr",
            "support_atr",
            "resistance_atr",
            "age",
        ):
            add(
                f + "_" + k,
                f + " last eligible " + ("age seconds" if k == "age" else k),
                1 if k == "age" else specs[k]["lookback"],
                pos if k == "age" else specs[k]["range"],
            )
    for k in ("agreement", "disagreement"):
        add(k, "count of supporting directions in " + k + " with M15", 15, (0, 4))
    return specs
