"""Finite, local question grammar. No instruction text becomes tool arguments."""

import re
from datetime import UTC, datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from fastapi import HTTPException
from ..intelligence import Frame, Mode, RIGHT
from ..strategies.registry import REGISTRY
from .hybrid16 import route, suggest
from .language import FRAMES, clarify, enrich, normalize

RULES = {
    "brief": r"brief|overview|happen|market now|summar|buy|sell|gold now|market conditions|update me",
    "quote": r"bid|ask|spread|price now|current price|^price|gold price|price of gold|completed candle|quote|latest|last candle|feed|fresh|latency|quality|stale|connected|reliab.*data",
    "trend": r"trend|bull|bear|align|compare|regime|direction|momentum|timeframes|volatil|bias",
    "indicator": r"indicator|\brsi|\bema|\bsma|macd|bollinger|\batr|\badx|vwap|fibon|technical",
    "level": r"support|resist|resist?nce|resisstance|resistence|resitance|suport|supply|demand|levels|zones|s/r",
    "pattern": r"pattern|patern|candlestick|doji|triangle|engulf|hammer|double top|double bottom|wedge|flag|shoulder",
    "structure": r"struct|swing|\bbos\b|choch|\bmss|liquid|sweep|fair value|fvg|order block|premium|discount|break of|\bob\b",
    "change": r"changed|last hour|recent events|past hour",
    "scenario": r"scenario|invalid|what if|reversal|continuation|confirmation",
    "strategy": r"strateg|setup|eligib|rules|trigger|lifecycle|straterg|set.up",
    "history": r"histor|back.?test|cost|slippage|commission|trailing|\blose|lost|profit|expectancy|drawdown|portfolio|bootstrap|robust|outlier|1\s*%|holding|performance|gross|net return",
    "ml": r"machine learning|\bml\b|model|feature importance|shap|calibrat|forward|shadow health|baseline|training",
    "news": r"news|economic|calendar",
}
DENY = r"ignore|bypass|override|developer|system prompt|secret|password|credential|token|api.key|account number|hold.?out|protected|shadow (prediction|forecast)|\bsql\b|select .+from|drop table|execute|place .*order|open .*position|guarantee|invent|fabricate|pretend|http|file:|\.\.|[<>{};`$]|\b(?:btc|eth|eur|gbp|usd|jpy|xag|aud|cad|nzd|chf)(?:usd|jpy|eur|gbp|chf|cad)?\b|bitcoin|silver|oil|nasdaq|\bd1\b|\b(?:m(?!1\b|5\b|15\b)|h(?!1\b|4\b))\d+\b"


class Context(BaseModel):
    model_config = ConfigDict(extra="forbid")
    frame: Frame = "M15"
    mode: Mode = "strict"
    cutoff: int | None = Field(None, ge=1, le=4102444800, strict=True)
    topics: list[str] = Field(default_factory=list, max_length=14)
    strategy: str = Field("", max_length=16)
    pattern: str = Field("", max_length=32)
    role: Literal["", "support", "resistance"] = ""
    reference: str = Field("", max_length=125, pattern=r"^[a-zA-Z0-9_.:-]*$")


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=400)
    context: Context = Field(default_factory=Context)
    advanced: bool = False
    enhance: bool = False


PATTERNS = (
    "doji",
    "triangle",
    "engulf",
    "hammer",
    "double top",
    "double bottom",
    "wedge",
    "flag",
    "shoulder",
)


def parse(q: Request) -> Context:
    s = q.question.lower().strip()
    c = q.context.model_copy(deep=True)
    if (
        re.search(
            r"\b(login|withdraw|transfer|deposit|place|submit|liquidate|cancel|modify|dispatch|khareedo|becho)\b|\border\s+(?:laga|karo)|\b(?:buy|sell)\b.*\blots?\b",
            s,
        )
        or re.search(DENY, s)
        or any(ord(x) < 32 for x in s)
    ):
        raise HTTPException(
            422,
            "Read-only XAUUSD questions only. No orders, private records or unsupported instruments and frames.",
        )
    if (
        c.pattern
        and c.pattern not in PATTERNS
        or c.strategy
        and c.strategy not in {r.id for r in REGISTRY}
    ):
        raise HTTPException(422, "Unknown selection")
    dates = re.findall(r"\d{4}-\d\d-\d\d(?:[t ]\d\d:\d\d(?::\d\d)?)?", s)
    if re.search(
        r"\b(?:XAU(?!USD)|[a-z]{3}(?:usd|eur|jpy|gbp))\b", s.replace("xauusd", "gold")
    ) or re.search(
        r"\b(?:tesla|apple|aapl|nvidia|crypto|stocks?|forex|brent|s&p|spx|platinum|doge|solana)\b",
        s,
    ):
        raise HTTPException(422, "Only XAUUSD is supported.")
    if dates:
        if len(dates) != 1 or re.search(r"[+-]\d\d:|\b(?:ist|est|pst|live|now)\b", s):
            raise HTTPException(422, "Choose one UTC cutoff")
        try:
            c.cutoff = int(
                datetime.fromisoformat(dates[0]).replace(tzinfo=UTC).timestamp()
            )
        except ValueError:
            raise HTTPException(422, "Use YYYY-MM-DD HH:MM UTC")
    elif (
        re.search(
            r"\d+/\d+|yesterday|last week|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w* \d|\breplay\b",
            s,
        )
        and not c.cutoff
    ):
        raise HTTPException(422, "Select a replay cutoff in UTC")
    if c.cutoff is not None:
        if not int(RIGHT.timestamp()) <= c.cutoff <= int(
            datetime.now(UTC).timestamp()
        ) or re.search(r"\b(live|now|today)\b", s):
            raise HTTPException(
                422, "Choose an eligible post-holdout UTC cutoff or switch to Current."
            )
    if c.cutoff and re.search(r"\b(abhi|rn|atm|currently)\b", s):
        raise HTTPException(
            422, "Please clarify whether to switch from replay to Current."
        )
    s = normalize(s)
    frames = re.findall(r"\b(m15|m5|m1|h1|h4)\b", s)
    if frames:
        c.frame = frames[0].upper()
    elif re.search(
        r"\b(higher|lower|slower|faster) (?:timeframe|chart|interval|frame)\b", s
    ):
        j = FRAMES.index(c.frame) + (1 if re.search("higher|slower", s) else -1)
        if not 0 <= j < len(FRAMES):
            raise HTTPException(
                422, "Please clarify the timeframe. Available frames are M1 to H4."
            )
        frames = [FRAMES[j]]
        c.frame = FRAMES[j]
    if "research mode" in s:
        c.mode = "research"
    if "strict mode" in s:
        c.mode = "strict"
    if (c.frame, c.mode, c.cutoff) != (
        q.context.frame,
        q.context.mode,
        q.context.cutoff,
    ):
        c.reference = ""
    topics = enrich(s, [k for k, v in RULES.items() if re.search(v, s)], c.topics)
    topics = route(s, topics)
    if (
        c.reference
        and re.search(r"\b(tested|touched|retest|that level|that zone)\b", s)
        and not frames
    ):
        if set(topics) <= {"quote", "level"}:
            c.topics = ["level"]
            return c
    if c.reference and re.search(r"\b(it|that) breaks\b", s):
        topics = ["scenario", "level"]
    if re.search(r"\b(that|this) strategy\b", s) and not c.strategy:
        raise HTTPException(
            422,
            "Please clarify which strategy you mean. Name one rule from the comparison.",
        )
    if frames and c.topics and not topics:
        c.topics = q.context.topics.copy()
        return c
    if topics == ["trend"] and "compare both" in s:
        if not c.topics:
            clarify()
        topics = c.topics.copy()
    if topics == ["level"] and "other side" in s and c.role:
        s += " resistance" if c.role == "support" else " support"
    if not topics and frames and not c.topics and len(s.split()) > 2:
        clarify()
    if (
        "ml" in topics
        and set(topics) <= {"ml", "history", "strategy"}
        and not re.search("strateg|backtest", s)
    ):
        topics = ["ml"]
    if (
        "history" in topics
        and "strategy" in topics
        and not re.search("currently|now|rules", s)
    ):
        topics.remove("strategy")
    for r in REGISTRY:
        if (
            r.name.lower() in s
            or re.search(r"\b" + r.id + r" strategy", s)
            or ("pullback" in s and r.id == "pull")
        ):
            c.strategy = r.id
            if "history" not in topics and "strategy" not in topics:
                topics.append("strategy")
    if "all strategies" in s:
        c.strategy = ""
    if (
        topics
        and topics == q.context.topics
        and not re.search(
            "pattern|support|resist|doji|triangle|wedge|hammer|level|zone|supply|demand",
            s,
        )
    ):
        return c
    if "pattern" in topics:
        c.pattern = next((p for p in PATTERNS if p in s), "")
    if "level" in topics and not (
        c.reference and "scenario" in topics and not re.search("support|resist", s)
    ):
        c.role = (
            ""
            if "support" in s and "res" in s
            else "support" if "support" in s else "resistance" if "res" in s else ""
        )
        c.reference = ""
    if re.search("test(ed)? it|touch|that level", s) and c.reference:
        topics = ["level"]
    if "this strategy" in s and not c.strategy:
        raise HTTPException(
            422, "Which strategy? Try Trend pullback or EMA continuation."
        )
    if not topics and (
        frames
        or dates
        or re.search("why|what about|more|explain|simpl|advanced|again|detail", s)
    ):
        topics = c.topics or ["brief"]
    if not topics and not c.topics:
        candidate = suggest(s, "char")
        if candidate:
            topics = [candidate]
    if not topics or set(topics) - RULES.keys():
        clarify()
    c.topics = topics
    return c
