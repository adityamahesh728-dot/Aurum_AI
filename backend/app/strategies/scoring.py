"""Eligibility is independent of optional points."""

from .registry import Rule, P, COMPONENTS

OK = "Conditions satisfied"
BLOCK = "Data quality blocked"


def scenario(x: dict, stop: float) -> dict:
    s, c, a = x["side"], x["price"], x["atr"]
    risk = abs(c - stop)
    room = x["room"]
    return dict(
        label="Hypothetical · unvalidated research",
        reference=c,
        structuralStop=stop,
        atrStop=c - s * a * P.atr_stop,
        structuralTarget=c + s * room if room else None,
        atrTarget=c + s * a * P.atr_target,
        fixedR=c + s * risk * P.multiple,
        underlyingOnePercent=c * (1 + s * P.objective),
        grossR=room / risk if room else None,
        spreadAdjustedDistance=room - x["spread"] if room else None,
        timeExitBars=P.horizon,
    )


def evaluate(rule: Rule, x: dict) -> dict:
    s = x["side"]
    k = rule.id
    tests = x["checks"]
    required = rule.geometry + rule.confirmation
    passed = [v for v in required if tests.get(v)]
    missing = [v for v in required if v not in passed]
    risks = list(x["risks"])
    regime = x["regime"]
    match = (
        "Aligned trend"
        if regime == ("Bullish trend" if s > 0 else "Bearish trend")
        else regime
    ) in rule.regimes
    opposition = []
    stop = x["stops"].get(k, x.get("stop"))
    if any(tests.get(v) is None for v in required):
        risks.append(
            "SESSION DATA UNVERIFIED"
            if rule.family == "Session"
            else "Missing required history"
        )
    aligned = x.get("structure") == s
    if x.get("structure") == -s:
        opposition.append("Opposite structure")
    if rule.family == "Trend" and not aligned:
        opposition.append("Trend structure required")
    if x.get("higher") is False:
        opposition.append("Conflicting higher timeframe")
    if tests and rule.family == "Trend" and not tests["Positive impulse"]:
        opposition.append("MACD histogram opposes continuation")
    if stop is not None:
        width = s * (x["price"] - stop) / x["atr"]
        if not 0 < width <= P.max_stop:
            opposition.append("Invalidation outside allowed ATR distance")
        if x["room"] is not None and x["room"] < max(
            P.room * x["atr"], x["spread"] or 0
        ):
            opposition.append("Opposing boundary too close")
    geometry = all(tests.get(v) for v in rule.geometry)
    support = tests.get(rule.optional)
    evidence = (
        match,
        aligned if x.get("structure") else None,
        geometry,
        x["room"] >= P.room * x["atr"] if x.get("room") is not None else None,
        tests.get("Positive impulse") if rule.family == "Trend" else support,
        (
            (x["values"].get("atr_pct") < P.high_rank)
            if x["values"].get("atr_pct") is not None
            else None
        ),
        x.get("higher"),
    )
    points = {
        name: (w if v else 0) if v is not None else None
        for name, w, v in zip(COMPONENTS, P.weights, evidence)
    }
    if risks:
        status = BLOCK if tests else "Unavailable"
    elif k == "retest" and x.get("failed"):
        status = "Invalidated"
        opposition.append("Breakout failed on return through boundary")
    elif not match or opposition:
        status = "Incompatible market"
    elif not missing:
        status = OK
    elif geometry:
        status = "Awaiting confirmation"
    elif rule.geometry[0] in passed:
        status = "Developing"
    else:
        status = "Monitoring"
    if not match:
        opposition.append("Regime outside definition")
    link = x["links"].get(k)
    boundary = x["edges"].get(k)
    return dict(
        id=k,
        name=rule.name,
        family=rule.family,
        version=rule.version,
        side=s,
        status=status,
        score=sum(v or 0 for v in points.values()),
        points=points,
        required=required,
        passed=passed,
        missing=missing,
        optional=rule.optional,
        support=support,
        risks=risks,
        contradictions=opposition,
        boundary=boundary,
        invalidation=stop,
        linked=link,
        group=link or f"{s}/{boundary if boundary is not None else k}",
        reference=x.get("price"),
        spread=x.get("spread"),
        retestAbsent=k == "retest" and x.get("retestAbsent", False),
        trigger=rule.confirmation,
        target=rule.target,
        horizon=P.horizon,
        scenario=scenario(x, stop) if status == OK else None,
        explanation=f"{regime} · {len(passed)}/{len(required)} setup checks. "
        + (
            "; ".join(risks or opposition)
            or (
                "Needs " + ", ".join(missing)
                if missing
                else "All mandatory gates passed."
            )
        ),
    )
