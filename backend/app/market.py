"""Strict historical XAUUSD bar contract. Never sort, fill or repair input."""

import csv
import io
import math
import random
import re
from datetime import UTC, datetime, timedelta
from typing import TypedDict

MAX_ROWS = 50_000
FIELDS = ("time", "open", "high", "low", "close")


class Bar(TypedDict):
    time: int
    open: float
    high: float
    low: float
    close: float


def parse_csv(raw: bytes) -> tuple[list[Bar], bool]:
    """Accept UTC ISO timestamps or MT5 date/time already converted to UTC."""
    try:
        data = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("Export as UTF-8.") from None
    reader = csv.reader(
        io.StringIO(data),
        delimiter="\t" if "\t" in data.partition("\n")[0] else ",",
        strict=True,
    )
    names = [s.strip().lower().strip("<>") for s in next(reader, [])]
    if "timestamp" in names:
        names[names.index("timestamp")] = "time"
    if len(set(names)) != len(names) or not set(FIELDS) <= set(names):
        raise ValueError("Provide unique time, open, high, low and close columns.")
    bars: list[Bar] = []
    synthetic_label = False
    for i, values in enumerate(reader, 2):
        if len(bars) >= MAX_ROWS:
            raise ValueError("Maximum 50,000 bars per file.")
        if len(values) != len(names):
            raise ValueError(f"Row {i} has missing or extra fields.")
        row = dict(zip(names, values))
        synthetic_label |= row.get("source", "").strip().lower() == "synthetic"
        if row.get("symbol", "XAUUSD").strip().upper() != "XAUUSD":
            raise ValueError(f"Row {i} must be XAUUSD.")
        try:
            if "date" not in row and not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:Z|\+00:00)", row["time"]
            ):
                raise ValueError
            dt = (
                datetime.strptime(
                    row["date"] + " " + row["time"], "%Y.%m.%d %H:%M:%S"
                ).replace(tzinfo=UTC)
                if "date" in row
                else datetime.fromisoformat(row["time"])
            )
            if (
                dt.utcoffset() != timedelta(0)
                or dt.microsecond
                or dt.year < 1970
                or dt > datetime.now(UTC)
            ):
                raise ValueError
            t = int(dt.timestamp())
        except ValueError:
            raise ValueError(
                f"Row {i} needs a historical UTC timestamp in whole seconds."
            ) from None
        if bars and t <= bars[-1]["time"]:
            raise ValueError(f"Row {i} has a duplicate or out-of-order timestamp.")
        try:
            o, h, low, c = [float(row[k]) for k in FIELDS[1:]]
        except ValueError:
            raise ValueError(f"Row {i} needs numeric OHLC prices.") from None
        if (
            not all(
                math.isfinite(p) and 0 < p < 1e9 and round(p, 6) == p
                for p in (o, h, low, c)
            )
            or not low <= min(o, c) <= max(o, c) <= h
        ):
            raise ValueError(f"Row {i} has invalid OHLC prices or bounds.")
        bars.append(Bar(time=t, open=o, high=h, low=low, close=c))
    if not bars:
        raise ValueError("At least one candle is required.")
    return bars, synthetic_label


def synthetic() -> list[Bar]:
    """Deterministic fictional candles for UI exercises only."""
    rng = random.Random(42)
    price = 2640.0
    bars: list[Bar] = []
    for i in range(288):
        drift = [0.22, -0.27, 0.35, -0.2, 0.46, -0.34, 0.28, 0.14][i // 36]
        close = round(price + rng.gauss(drift, 1.14), 2)
        bars.append(
            Bar(
                time=1738540800 + i * 300,
                open=price,
                close=close,
                high=round(max(price, close) + rng.uniform(0.1, 1.6), 2),
                low=round(min(price, close) - rng.uniform(0.1, 1.6), 2),
            )
        )
        price = close
    return bars
