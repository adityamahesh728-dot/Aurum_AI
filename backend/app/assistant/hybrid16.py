"""Small conversational development corpus. Each tuple is a paraphrase group."""

from collections import Counter
from functools import lru_cache
from math import log, sqrt
import re

GROUPS = {
    "trend": [
        ("which way is the market leaning", "gold kis taraf ja raha"),
        ("who has control buyers or sellers", "buyers in control"),
        ("is direction positive", "direction kidhar"),
    ],
    "quote": [
        ("last traded value", "last traded rate kya"),
        ("closing value of gold", "candle close kitna"),
        ("how wide is spread", "spread btao"),
    ],
    "structure": [
        ("where are the unfilled imbalances", "imbalance kahan hai"),
        ("price took out old highs", "previous high swept"),
        ("show swing sequence", "swing points bata"),
    ],
    "pattern": [
        ("identify candle shapes", "candle shape kya"),
        ("detect any formations", "forming chart formation"),
        ("show candlestick pattrns", "candlstick pattrn"),
    ],
    "level": [
        ("sellers defending which area", "selling area kidhar"),
        ("nearby supply band", "supply band bata"),
        ("closest demand area", "nearest demand"),
    ],
    "indicator": [
        ("exponential average reading", "exp moving avg"),
        ("oscillator values", "oscillator dikhao"),
        ("band width reading", "bands width bata"),
    ],
    "scenario": [
        ("when does this thesis fail", "thesis failure point"),
        ("downside alternative", "alternate path"),
        ("where is invalidation", "invalidation kidhar"),
    ],
    "change": [
        ("difference from earlier", "pehle se farak"),
        ("what moved lately", "recent movement changes"),
        ("evidence changed recently", "recent change"),
    ],
    "strategy": [
        ("entry filters passing", "entry filter match"),
        ("valid trade setups", "setup valid hai"),
        ("rules satisfied", "rule ka status"),
    ],
    "history": [
        ("past win rate", "pichla win rate"),
        ("historical simulation losses", "simulation ka loss"),
        ("maximum drawdown", "drawdown kitna"),
    ],
    "ml": [
        ("probability estimates calibrated", "calibration quality"),
        ("prediction study progress", "prediction research"),
        ("model validation report", "model ka score"),
    ],
}


def features(s, kind):
    words = re.findall("[a-z0-9]+", s.lower())
    return Counter(
        (["w:" + w for w in words] if kind != "char" else [])
        + (
            ["c:" + w[i : i + 3] for w in words for i in range(len(w) - 2)]
            if kind != "word"
            else []
        )
    )


@lru_cache(maxsize=12)
def index(kind, omit):
    rows = [
        (k, features(q, kind))
        for k, groups in GROUPS.items()
        for j, g in enumerate(groups)
        if j != omit
        for q in g
    ]
    df = Counter(t for _, r in rows for t in r)
    weights = {t: 1 + log((1 + len(rows)) / (1 + n)) for t, n in df.items()}

    def unit(row):
        v = {t: n * weights.get(t, 5) for t, n in row.items()}
        norm = sqrt(sum(a * a for a in v.values())) or 1
        return {t: a / norm for t, a in v.items()}

    return unit, [(k, unit(r)) for k, r in rows]


def suggest(s: str, kind="both", omit=-1):
    unit, rows = index(kind, omit)
    query = unit(features(s, kind))
    scores = {}
    for k, v in rows:
        scores[k] = max(
            scores.get(k, 0), sum(a * query.get(t, 0) for t, a in v.items())
        )
    (first, a), (_, b) = sorted(scores.items(), key=lambda x: -x[1])[:2]
    return first if a >= 0.48 and a - b >= 0.15 else None


def route(text: str, initial: list[str]) -> list[str]:
    """Prefer explicit subjects. A modifier alone is not a second question."""
    topics = list(initial)
    for key, pattern in {
        "level": r"levels?|zones?|selling area|buying area|ceiling|price wall",
        "quote": r"close|last traded|closing value|candle band|band hua",
        "trend": r"control|leaning|strength|pressure|disha|range bound|sideways",
        "indicator": r"averages?|bands|oscillators?|weighted avg",
        "structure": r"swept|imbalances?|equilibrium|displacement|mitigation|character",
        "scenario": r"fail(?:s|ure)?|hypothesis|thesis|conditional|alternative|breaks",
        "strategy": r"filters?|pullback|entry criteria",
        "history": r"win rate|simulations?|losses",
        "change": r"earlier|ago|flipped|recently|previously",
        "ml": r"attribution|predictive|prospective|classifier",
    }.items():
        if re.search(r"\b(?:" + pattern + r")\b", text) and key not in topics:
            topics.append(key)
    if not re.search(r"\b(and|plus|aur|also|then)\b|\?\s*\w", text):
        for subject, modifier in [
            ("indicator", "directional index"),
            ("structure", "change of character"),
            ("pattern", "confirmation|invalidat"),
            ("change", "earlier|since|ago"),
        ]:
            if subject in topics and re.search(modifier, text):
                return [subject]
        if (
            "quote" in topics
            and len(topics) > 1
            and not re.search(
                r"\b(bid|ask|quote|spread|feed|close|ohlc|closing price)\b", text
            )
        ):
            topics.remove("quote")
    return topics
