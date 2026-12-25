"""Independent decimal-grid candle audit. Never supplies frozen features."""

from decimal import Decimal
from fractions import Fraction

VERSION = "P15.1"


def classify(bar: dict, point: str = "0.01") -> dict:
    step = Fraction(Decimal(str(point)))
    if step <= 0:
        raise ValueError("Invalid tick size")
    prices = [
        Fraction(Decimal(str(bar[k]))) / step for k in ("open", "high", "low", "close")
    ]
    if any(x.denominator != 1 for x in prices):
        raise ValueError("Off-grid price")
    o, h, l, c = map(int, prices)
    width = h - l
    body = abs(o - c)
    u = h - max(o, c)
    d = min(o, c) - l
    if min(u, d) < 0:
        raise ValueError("Invalid range")
    label = None
    atr = bar.get("atr")
    if width and atr and atr > 0 and width * step * 100 >= 15 * Fraction(str(atr)):
        if body * 10 <= width:
            label = (
                "Dragonfly doji"
                if u * 10 <= width
                else "Gravestone doji" if d * 10 <= width else "Doji"
            )
        elif 100 * body <= 35 * width and 100 * min(u, d) >= 22 * width:
            label = "Spinning top"
    return dict(
        version=VERSION,
        point=str(point),
        name=label,
        body_ticks=body,
        range_ticks=width,
        at=bar.get("end"),
    )
