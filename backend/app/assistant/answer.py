"""Render traceable evidence directly. No model-authored financial claims."""

from datetime import datetime, UTC
from typing import Literal
from pydantic import BaseModel, ConfigDict
from fastapi import HTTPException
from ..provenance15 import identity
from .query import Request, Context, parse
from .source import TOOLS
from .local import lens
from ..intelligence import pick
from ..strategies.api import REGISTRY, observe, evaluate, VERSION, OK


class Evidence(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    id: str
    module: str
    symbol: Literal["XAUUSD"] = "XAUUSD"
    frame: str
    observed: int | None
    available: int
    mode: str
    record: str
    value: dict
    unit: str
    quality: str
    version: str
    title: str
    explanation: str
    kind: Literal["Observation", "Interpretation", "Scenario", "Research", "Limitation"]
    highlight: float | None = None


class Answer(BaseModel):
    snapshot_id: str | None = None
    version: Literal["assistant-1"] = "assistant-1"
    context: Context
    as_of: int
    status: str
    inference: str
    evidence: list[Evidence]
    bars: list[dict]
    summary: str
    expanded: bool


def historical(c: Context, add) -> None:
    study = TOOLS["history"]()
    p = study["protocol"]
    data = study["reports"].get(c.frame)
    add(
        "Modeled execution assumptions",
        pick(p, "costs controls categories"),
        "robustness",
        "protocol",
        "Broker fills and commissions remain unverified.",
        version=p["version"],
        kind="Research",
        observed=p["end"],
        quality="Modeled",
    )
    if not data:
        add(
            "No registered study for this timeframe",
            {},
            "history",
            "reports",
            kind="Limitation",
        )
        return

    def emit(title, key, row, why=""):
        add(
            title,
            pick(
                row,
                "category closed grossR total costR spreadR slipR commissionR expectancy profitFactor drawdown meanCostR targetHits withoutOne withoutFive costs ci",
            ),
            "robustness",
            c.frame + "." + key,
            why,
            kind="Research",
            version=p["version"],
            observed=p["end"],
            unit="R per initial risk except counts, ratios and classification · total is net",
            quality="Strict development sample · modeled fills",
        )

    if c.strategy:
        row = data["rules"].get(c.strategy)
        if row:
            emit(c.strategy + " · baseline", "rules." + c.strategy, row)
        else:
            add("No matching rule sample", {}, "history", "rules", kind="Limitation")
    emit(
        "All rules · gross to net",
        "baseline",
        data["baseline"],
        "Spread, slippage and commission are modeled deductions. Negative net means modeled losses. The bootstrap interval describes sampling uncertainty.",
    )
    e = data["exits"]["E"]
    emit(
        "Trailing exit · exceptional winners",
        "exits.E",
        e,
        "Compare total with the result excluding the largest winner and five largest winners. "
        + (
            "Removing the five changes the sign."
            if e["total"] > 0 > e["withoutFive"]
            else "Check dependence on rare outcomes."
        ),
    )
    for k, row in data["portfolio"].items():
        emit(
            "Single position · cooldown " + k,
            "portfolio." + k,
            row,
            "An expectancy interval spanning zero leaves profitability unresolved.",
        )
    for k, row in data["targets"].items():
        if k.startswith("1.0%"):
            emit(
                "Price objective · " + k,
                "targets." + k,
                row,
                "A price objective does not imply an equal return on account equity.",
            )
    for k, row in data["holds"].items():
        emit("Holding minutes · " + k, "holds." + k, row)
    candidates = [
        f + "/" + name
        for f, v in study["reports"].items()
        for name, x in v["rules"].items()
        if x["category"] == "RESEARCH CANDIDATE"
    ]
    add(
        "Research candidates" if candidates else "No qualifying baseline rule",
        dict(candidates=candidates, start=p["start"], end=p["end"]),
        "robustness",
        "reports.*.rules.category",
        "Exploratory comparisons cannot establish future performance.",
        kind="Research",
        version=p["version"],
        observed=p["end"],
    )


def models(add) -> None:
    m = TOOLS["ml"]()
    if m:
        add(
            "Training scope and limitations",
            pick(m["meta"], "target deployment limitations status frame labels"),
            "ml",
            "meta",
            "Only the frozen research scope is evaluated. No model is authorized for trading.",
            version="8.3",
            frame="M15",
            kind="Research",
            observed=m["clocks"][-1],
        )
        add(
            "Historical frequency baseline",
            pick(m["frequency"], "accuracy brier ece"),
            "ml",
            "frequency",
            "Historical classification accuracy does not establish deployment reliability.",
            kind="Research",
            frame="M15",
            version="8.3",
            observed=m["clocks"][-1],
            unit="fractions and scores",
        )
        for name, x in list(m["models"].items())[:7]:
            features = x["shap"][0]["features"] if x["shap"] else {}
            top = sorted(
                features, key=lambda k: features[k]["magnitude"], reverse=True
            )[:4]
            values = {k: pick(v, "accuracy brier ece") for k, v in x["scores"].items()}
            values["firstFoldImportance"] = {k: features[k]["magnitude"] for k in top}
            add(
                name + " · experimental",
                values,
                "ml",
                "models." + name,
                "Lower calibration error means closer agreement with historical frequencies. SHAP measures contribution, not causation.",
                kind="Research",
                frame="M15",
                version="8.3",
                observed=m["clocks"][-1],
                unit="fractions, scores and SHAP magnitudes",
            )
    else:
        add(
            "No registered historical model results",
            {},
            "ml",
            "registry",
            kind="Limitation",
        )
    f = TOOLS["progress"]()
    add(
        "Forward testing · health only",
        f,
        "forward",
        "aggregate",
        "Resolved opportunities count independent origins. Forecasts count individual model outputs. No shadow predictions or performance comparisons.",
        frame="M15",
        version=f.get("version") or "unavailable",
        unit="counts and coverage fraction",
    )


def answer(q: Request) -> Answer:
    c = parse(q)
    topics = set(c.topics)
    full = "brief" in topics
    if full:
        topics.update(
            [
                "quote",
                "trend",
                "level",
                "pattern",
                "structure",
                "strategy",
                "indicator",
                "scenario",
            ]
        )
    if c.cutoff and topics & {"ml", "history"}:
        raise HTTPException(
            422,
            "Research publication excluded from replay. Switch to Current for a separate retrospective review.",
        )
    if c.mode == "research" and topics & {"ml", "history"}:
        raise HTTPException(422, "Select strict mode for registered studies.")
    snapshot_id = None
    cards = []
    bars = []
    now = int(datetime.now(UTC).timestamp())
    stamp = c.cutoff or now
    status = "OFFLINE STUDY"
    last = None

    def add(
        title: str,
        value: dict,
        module: str,
        record: str,
        why: str = "",
        *,
        kind="Observation",
        frame=None,
        observed=None,
        version="intel-1",
        quality=None,
        unit="USD price · UTC epoch seconds · counts and dimensionless scores",
        highlight=None,
    ):
        t = observed if observed is not None else last
        if t and t > stamp:
            raise ValueError("Future evidence")
        cards.append(
            Evidence(
                id=f"E{len(cards)+1}",
                module=module,
                frame=frame or c.frame,
                observed=t,
                available=stamp,
                mode=c.mode,
                record=record,
                value=value,
                unit=unit,
                quality=quality
                or ("Historical research" if kind == "Research" else status),
                version=version,
                title=title,
                explanation=why,
                kind=kind,
                highlight=highlight,
            )
        )

    if topics - {"history", "ml", "news"}:
        d, e = TOOLS["market"](c)
        snapshot_id = identity(d)
        stamp = d["as_of"]
        status = d["status"]
        bars = d["bars"][-120:]
        m = next(r for r in d["matrix"] if r["frame"] == c.frame)
        last = m["last"]
        if not bars or m["late"] or (not c.cutoff and status != "LIVE"):
            add(
                "No current setup · observations may be stale",
                {"warnings": d["warnings"]},
                "quality",
                "warnings",
                "Wait for a fresh eligible close and a verified feed.",
                kind="Limitation",
            )
        if d["quote"]:
            quote = d["quote"]
            add(
                "Quote at capture",
                pick(quote, "bid ask spread age tick connected"),
                "stream",
                "quote",
                "Ask minus bid is the quoted spread. Age is in seconds.",
                observed=quote.get("tick") or stamp,
            )
        if full or "quote" in topics:
            add(
                "Completed candle" if bars else "No available candle",
                d["latest"] or {},
                "intelligence",
                "latest",
                highlight=(d["latest"] or {}).get("close"),
            )
        if "level" in topics:
            for role in [c.role] if c.role else ["resistance", "support"]:
                z = min(
                    (
                        z
                        for z in d["levels"]
                        if z["role"] == role
                        and (not c.reference or c.reference == z["id"])
                        and z["distance"] is not None
                    ),
                    key=lambda z: z["distance"],
                    default=None,
                )
                if z:
                    add(
                        role.title() + " · " + z["grade"],
                        z,
                        "zones",
                        z["id"],
                        "Touches count prior interactions. Distances use the selected completed close and its ATR.",
                        frame=z["frame"],
                        highlight=z["lower" if role == "resistance" else "upper"],
                    )
                    if c.role:
                        c.reference = z["id"]
                else:
                    add(
                        "No matching " + role + " in the eligible ladder",
                        {},
                        "zones",
                        "levels",
                        kind="Limitation",
                    )
        if "trend" in topics or "structure" in topics:
            for r in sorted(d["matrix"], key=lambda x: x["frame"] != c.frame):
                label = {1: "Bullish", -1: "Bearish", 0: "Range"}.get(
                    r["direction"], "Unresolved"
                )
                add(
                    r["frame"] + " · " + label + " structure",
                    pick(
                        r,
                        "direction sequence latest technical volatility transition position buy sell bos choch bars late",
                    ),
                    "structure",
                    "matrix." + r["frame"],
                    "Swing order sets direction. A negative vote opposes rising prices. Position above midpoint indicates premium, below indicates discount.",
                    kind="Interpretation",
                    frame=r["frame"],
                    observed=r["last"] or stamp,
                    quality="Unavailable" if r["late"] or not r["bars"] else status,
                )
        if "indicator" in topics and d.get("fibonacci"):
            add(
                "Fibonacci retracements",
                {"levels": d["fibonacci"]},
                "structure",
                "fibonacci",
            )
        if "indicator" in topics:
            add(
                "Indicators · last completed bar",
                (
                    pick(
                        e["rows"][-1],
                        "rsi adx atr atr_pct ema20 ema50 ema200 sma20 sma50 sma200 macd histogram signal upper lower vwap relative_volume plus_di minus_di supertrend natr stoch_k stoch_d",
                    )
                    if e["rows"]
                    else {}
                ),
                "analysis",
                "studies.last",
                "ATR measures typical movement. ADX measures strength without direction. Missing fields are unavailable. "
                + str(m["technical"].get("reason", "")),
                kind="Interpretation",
            )
        if "pattern" in topics:
            ps = [x for x in e["patterns"] if c.pattern in x["name"].lower()]
            if not ps:
                add(
                    "No matching active pattern",
                    {},
                    "patterns",
                    "active",
                    kind="Limitation",
                )
            for p in ps[-6:]:
                add(
                    p["name"] + " · " + p["state"],
                    pick(
                        p,
                        "family formation detected confirmation levels upper lower direction evidence confirmation_limits invalidation",
                    ),
                    "patterns",
                    p["id"],
                    "Formation alone does not confirm a breakout.",
                    highlight=p.get("upper")
                    or (p["levels"][0] if p.get("levels") else None),
                )
        if "structure" in topics:
            for k in ["Sweep", "MSS", "High", "Low", "BOS", "CHoCH"]:
                item = next((x for x in reversed(d["marks"]) if x["kind"] == k), None)
                if item:
                    add(
                        k,
                        item,
                        "structure",
                        item["id"],
                        observed=item["at"],
                        highlight=item.get("level") or item.get("price"),
                    )
                elif k in ("Sweep", "MSS"):
                    add(
                        "No " + k + " in recent marks",
                        {},
                        "structure",
                        "marks",
                        kind="Limitation",
                    )
            for z in d["areas"][-6:]:
                add(
                    z["kind"] + " · " + str(z.get("state", "")),
                    pick(z, "low high mid side origin state invalidation"),
                    "structure",
                    z["id"],
                    highlight=z.get("mid"),
                )
        if "change" in topics or "pattern" in topics:
            events = [
                x for x in d["timeline"] if "change" in topics or " · " in x["kind"]
            ]
            add(
                "Past hour · newest events",
                dict(events=events[:10], allEvents=d["total"]),
                "intelligence",
                "timeline",
                "Event time is confirmation or observation time. Coverage is bounded to recent events.",
            )
        add(
            "Agreement and limitations",
            dict(
                conflicts=d["brief"].get("conflicts", []),
                warnings=d["warnings"],
                session=d["session"],
            ),
            "intelligence",
            "brief.conflicts + warnings",
            "Opposing signals warrant further confirmation. Economic news is unavailable.",
            kind="Interpretation",
        )
        if "scenario" in topics:
            for x in d["scenarios"]:
                add(
                    x["name"] + " conditions",
                    x,
                    "intelligence",
                    "scenarios." + x["name"],
                    "A close against the prevailing structure could signal reversal. Confirmation remains necessary.",
                    kind="Scenario",
                )
            if not d["scenarios"]:
                add(
                    "Scenarios withheld",
                    {},
                    "intelligence",
                    "scenarios",
                    kind="Limitation",
                )
        if "strategy" in topics:
            rows = [
                evaluate(r, x)
                for x in (observe(d, e, 1), observe(d, e, -1))
                for r in REGISTRY
                if not c.strategy or r.id == c.strategy
            ]
            rows.sort(key=lambda r: (r["status"] != OK, -r["score"]))
            eligible = [r["name"] for r in rows if r["status"] == OK]
            if m["late"] or (not c.cutoff and status != "LIVE"):
                eligible = []
            add(
                "Compatible rules" if eligible else "No eligible setup",
                dict(
                    eligible=eligible,
                    states={
                        s: sum(r["status"] == s for r in rows)
                        for s in sorted({r["status"] for r in rows})
                    },
                ),
                "strategies",
                "snapshot",
                "Alignment scores measure rule agreement only. Historical studies must be reviewed separately.",
                version=VERSION,
                kind="Interpretation",
            )
            history = TOOLS["episodes"](c, stamp)
            add(
                "Recorded lifecycle" if history else "No eligible recorded transitions",
                dict(observations=history),
                "strategies",
                "scans",
                "Sparse observations only. Current rules are evaluated independently.",
                version=VERSION,
                observed=history[0]["at"] if history else stamp,
            )
            if not m["late"] and (c.cutoff or status == "LIVE"):
                for r in rows:
                    add(
                        r["name"] + (" ↑ " if r["side"] == 1 else " ↓ ") + r["status"],
                        pick(
                            r,
                            "missing risks contradictions invalidation trigger score passed required explanation",
                        ),
                        "strategies",
                        r["id"] + "/" + str(r["side"]),
                        r["explanation"],
                        version=VERSION,
                        kind="Interpretation",
                    )
    if "history" in topics or full and not c.cutoff and c.mode == "strict":
        try:
            historical(c, add)
        except (HTTPException, OSError, ValueError, KeyError):
            add(
                "Pinned study unavailable", {}, "history", "registry", kind="Limitation"
            )
    if "ml" in topics:
        models(add)
    if "news" in topics:
        add("No authorized news feed", {}, "calendar", "unavailable", kind="Limitation")
    if "history" in topics:
        focus = (
            "exits.E"
            if "trail" in q.question.lower()
            else (
                "targets.1.0%"
                if "%" in q.question
                else "rules." + c.strategy if c.strategy else "baseline"
            )
        )
        cards.sort(key=lambda x: focus not in x.record)
    if "strategy" in topics and not full:
        cards.sort(key=lambda x: x.record != "snapshot")
    if "structure" in topics and not full:
        cards.sort(key=lambda x: x.module != "structure")
    if "scenario" in topics and not full:
        cards.sort(key=lambda x: x.kind != "Scenario")
    if "pattern" in topics and not full:
        cards.sort(key=lambda x: x.module != "patterns")
    if "ml" in topics:
        cards.sort(key=lambda x: x.module != "forward")
    for keyword, kind in [
        ("sweep", "Sweep"),
        ("mss", "MSS"),
        ("bos", "BOS"),
        ("choch", "CHoCH"),
        ("fvg", "FVG"),
        ("fair value", "FVG"),
        ("order block", "Block"),
    ]:
        if keyword in q.question.lower() and "structure" in topics:
            cards.sort(key=lambda x: kind not in x.title)
    first = (
        lens(
            {
                x.id: x.explanation
                for x in cards[:6]
                if x.explanation
                and not any(i.isdigit() for i in x.explanation)
                and x.module != "strategies"
            }
        )
        if q.enhance
        else None
    )
    if first:
        cards.sort(key=lambda x: x.id != first)
    result = Answer(
        snapshot_id=snapshot_id,
        summary=summarize(cards, c, full),
        context=c,
        as_of=stamp,
        status=status,
        inference=(
            "Local lens"
            if first
            else "Deterministic fallback" if q.enhance else "Deterministic"
        ),
        evidence=cards,
        bars=bars,
        expanded=q.advanced or "advanced" in q.question.lower(),
    )

    verify(result, full)
    return result


def verify(result: Answer, full: bool) -> None:
    cards = result.evidence
    if (
        not cards
        or len({x.id for x in cards}) != len(cards)
        or result.summary != summarize(cards, result.context, full)
    ):
        raise ValueError("Unsupported claim")
    for x in cards:
        if (
            x.available > result.as_of
            or (x.observed or 0) > x.available
            or x.mode != result.context.mode
        ):
            raise ValueError("Inconsistent evidence clock")
        if result.context.cutoff and (
            x.module in {"stream", "forward", "ml", "robustness"} or x.quality == "LIVE"
        ):
            raise ValueError("Replay contamination")
    if result.context.cutoff and (
        result.status != "HISTORICAL"
        and result.status != "OFFLINE STUDY"
        or result.as_of != result.context.cutoff
    ):
        raise ValueError("Invalid cutoff")


def summarize(cards: list[Evidence], c: Context, full: bool) -> str:
    """Extractive summary. All numerical substitutions use the displayed record."""
    lines = []
    for x in cards:
        v = x.value
        line = x.title
        if x.module == "stream":
            if not full and "quote" not in c.topics:
                continue
            line = f"At capture the bid was {v.get('bid')} and the ask was {v.get('ask')}, with spread {v.get('spread')}."
        elif x.module == "forward":
            line += f". Resolved opportunities {(v.get('outcomes') or {}).get('RESOLVED','unavailable')}. Individual forecasts {v.get('forecasts')}. Experimental only."
        elif x.module == "analysis" and v:
            line += " · " + ", ".join(
                f"{k.upper()} {v[k]:.2f}"
                for k in ("rsi", "adx", "atr", "macd")
                if v.get(k) is not None
            )
        elif x.module == "zones" and v:
            line += f" spans {v['lower']:.2f} to {v['upper']:.2f} with {v['touches']} recorded touches."
        elif x.module == "robustness" and v.get("total") is not None:
            line += f" returned {v['total']:.2f}R net over {v['closed']} closed simulations ({v.get('category')})."
            if v.get("withoutFive") is not None:
                line += f" Excluding the five largest winners leaves {v['withoutFive']:.2f}R."
        elif x.record.startswith("matrix."):
            if full and x.frame != c.frame:
                continue
            if v.get("sequence"):
                line += " from recent swings " + " → ".join(v["sequence"])
            line += (
                ". Momentum is "
                + str(v["technical"].get("momentum", "unavailable")).lower()
                + "."
            )
        elif x.kind == "Scenario":
            line += (
                " · "
                + str(v.get("condition", v.get("missing")))
                + " · invalidation "
                + str(v.get("invalidation", "unavailable"))
            )
        elif x.record == "snapshot" and v["eligible"]:
            line += " · " + ", ".join(v["eligible"])
        elif x.record.startswith("brief."):
            line = (
                " / ".join(v["conflicts"] or v["warnings"]) or "No reported conflicts"
            )
        elif full and x.record != "snapshot" and x.module != "quality":
            continue
        lines.append(f"{line} [{x.id}]")
        if len(lines) >= (7 if full else 3):
            break
    signs = {}
    for item in cards:
        if item.record.startswith("matrix.") and item.quality != "Unavailable":
            value = item.value["technical"].get("momentum")
            if value in ("Positive", "Negative"):
                signs.setdefault(value, item)
    if len(signs) == 2:
        lines.append(
            "Momentum conflicts. "
            + " / ".join(f"{r.frame} {v.lower()} [{r.id}]" for v, r in signs.items())
        )
    return " ".join(lines) + " No trade instruction."
