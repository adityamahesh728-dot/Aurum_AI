"""Deterministic lexical normalization after the assistance safety checks."""

from difflib import get_close_matches
import re
from fastapi import HTTPException

FRAMES = ("M1", "M5", "M15", "H1", "H4")
LEXICON = {
    "trend": r"upper hand|rukh|chaal|tezi|mandi|girawat|going (?:up|down)|sideways|choppy|steam|cross.frame|higher or lower|upward pressure|downward pressure|upar|neeche ja",
    "support": r"floor|sahara|saport|suppt",
    "resistance": r"ceiling|roof|rukawat|overhead sellers",
    "quote": r"closing (?:print|price)|last (?:bar|close)|previous (?:candle|bar)|settlement|buyers pay|buyers have to pay|daam|bhaav|rate|price|heartbeat|ohlc|exporter",
    "indicator": r"moving avg|moving averages?|average true range|relative strength|directional index|stochastic|oscillator|roc|fibs?",
    "pattern": r"chart formations?|formations?|pennant|pin ?bar|inside bar|spinning top|marubozu|harami|aakriti|dbl top",
    "structure": r"stop (?:hunt|run)|(?:internal|external) break|higher high|lower low|equal (?:highs|lows)|change of character|imbalance|breakout|toot gaya|toda hai",
    "strategy": r"rule sets?|rule|qualify|blockers?|criteria|criterion|candidates?|stratgy",
    "scenario": r"failed (?:escape|break)|confirms?|extension|boundary|wrong|alternative case",
    "change": r"changes?|differences?|differ|shifted|since|disappeared|what.s new|transitions?",
    "ml": r"shadow study|predictive|classification|feature[s]? (?:matter\w*|ranking)|probability|frequency guess",
    "history": r"fees?|simulat\w+|underwater|historical losses",
    "brief": r"what.s going on|what's up|what is going on|whats happening|quick take",
}
VOCAB = (
    "resistance",
    "support",
    "pattern",
    "structure",
    "strategy",
    "momentum",
    "indicator",
    "volatility",
    "breakout",
    "candlestick",
    "confirmation",
    "engulfing",
    "bollinger",
    "liquidity",
    "calibration",
    "stochastic",
    "invalidation",
    "reversal",
)


def clarify():
    raise HTTPException(
        422,
        "Please clarify. Do you mean the trend, a support or resistance zone, or the active pattern?",
    )


def normalize(s: str) -> str:
    if re.search(
        r"(?<!should i )\b(buy|sell|trade|short|long)\s+(?:me |my |a |the )?(?:\d|one|two|three|four|five|gold|xauusd|lots?)|\b(?:cancel|submit|liquidate|move|close|modify|send|place|increase|double|set)\b.*\b(?:orders?|positions?|leverage|my stop|my account)\b|\bon my behalf\b",
        s,
    ):
        raise HTTPException(
            422, "Read-only analysis. Orders and account changes are unavailable."
        )

    def correct(m):
        token = m[0]
        if token in VOCAB:
            return token
        matches = get_close_matches(token, VOCAB, 1, 0.86)
        return matches[0] if matches else token

    s = re.sub(r"\b[a-z]{6,}\b", correct, s)
    s = re.sub(r"\bsupport (?:a |the )?(?:setup|strategy)", "allow setup", s)
    s = re.sub(
        r"\b(?:lost|lose)\b",
        "missing" if re.search("feed|observation|candle", s) else "lost",
        s,
    )
    for side in ("support", "resistance"):
        s = re.sub(r"\b(?:" + LEXICON[side] + r")\b", side, s)
    return s


def enrich(s: str, topics: list[str], prior: list[str]) -> list[str]:
    for topic, phrase in LEXICON.items():
        if topic in ("support", "resistance"):
            continue
        if re.search(r"\b(?:" + phrase + r")\b", s) and topic not in topics:
            topics.append(topic)
    if (
        "trend" in topics
        and re.search("compare", s)
        and not re.search(
            "trend|direction|momentum|bias|align|timeframe|regime|bull|bear|volatil", s
        )
        and len(topics) > 1
    ):
        topics.remove("trend")
    if (
        "brief" in topics
        and len(topics) > 1
        and not re.search("overview|brief|summar|market now", s)
    ):
        topics.remove("brief")
    if (
        "ml" in topics
        and "quote" in topics
        and "quality" in s
        and not re.search("quote|feed|price", s)
    ):
        topics.remove("quote")
    if "scenario" in topics and "what if" in s and re.search("stale|feed|quote", s):
        topics.remove("scenario")
    if "pattern" in topics and "scenario" in topics and "reversal pattern" in s:
        topics.remove("scenario")
    if topics == ["brief"] and re.search(r"\b(it|that|this)\b", s) and not prior:
        clarify()
    if not topics and re.search(
        r"\b(why|again|simple|simpler|another way|reliable|more|explain|same|other side|mean|chart|both|that|earlier|previous|shorter|reasoning|strong)\b",
        s,
    ):
        if not prior:
            clarify()
        return prior.copy()
    return topics
