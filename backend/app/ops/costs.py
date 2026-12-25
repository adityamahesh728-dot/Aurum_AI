"""Validate one current MetaQuotes snapshot without changing research inputs."""

from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
import os, hashlib, re


def parse(raw: bytes, epoch: int) -> dict:
    if len(raw) > 16384:
        raise ValueError()
    rows = [r.split("\t") for r in raw.decode("utf-8-sig").splitlines()]
    if (
        rows[0] != ["source", "MetaQuotes-Demo", "XAUUSD"]
        or rows[3] != ["profit_currency", "USD"]
        or rows[17] != ["commission", "unverified"]
    ):
        raise ValueError()

    def stamp(x):
        return int(
            datetime.strptime(x, "%Y.%m.%d %H:%M:%S").replace(tzinfo=UTC).timestamp()
        )

    if (
        rows[1][0] != "computer_gmt"
        or len(rows[1]) != 2
        or stamp(rows[1][1]) != epoch
        or epoch > datetime.now(UTC).timestamp()
    ):
        raise ValueError()
    name, server, *prices = rows[2]
    offset = stamp(server) - epoch
    if name != "server_quote" or offset != 7200:
        raise ValueError("Unexpected clock difference for this snapshot")

    def num(x):
        if not re.fullmatch(r"-?\d{1,12}(?:\.\d{1,18})?", x):
            raise ValueError()
        return Decimal(x)

    bid, ask, spread = map(num, prices)
    spec = {}
    for row, key in zip(
        rows[4:17],
        "CHART_MODE DIGITS TRADE_MODE TRADE_STOPS_LEVEL SWAP_MODE SWAP_ROLLOVER3DAYS POINT TRADE_TICK_SIZE TRADE_TICK_VALUE_PROFIT TRADE_TICK_VALUE_LOSS TRADE_CONTRACT_SIZE SWAP_LONG SWAP_SHORT".split(),
    ):
        k, v = row
        if k != "SYMBOL_" + key:
            raise ValueError()
        spec[key] = num(v)
    point = spec["POINT"]
    if (
        list(spec.values())[:6] != [0, 2, 4, 0, 1, 3]
        or point != Decimal("0.01")
        or spec["TRADE_TICK_SIZE"] != point
        or spec["TRADE_CONTRACT_SIZE"] <= 0
        or any(
            spec["TRADE_TICK_VALUE_" + k] != point * spec["TRADE_CONTRACT_SIZE"]
            for k in ("PROFIT", "LOSS")
        )
    ):
        raise ValueError()
    if (
        not 0 < bid <= ask
        or bid % point
        or ask % point
        or abs(ask - bid - spread) > Decimal("0.00000001")
    ):
        raise ValueError()
    sessions = {}
    for kind, day, i, a, b in rows[18:]:
        if (
            kind not in ("quote", "trade")
            or day
            not in "MONDAY TUESDAY WEDNESDAY THURSDAY FRIDAY SATURDAY SUNDAY".split()
            or i != "0"
            or not 0 <= int(a) <= int(b) <= 86400
            or kind + day in sessions
        ):
            raise ValueError()
        sessions[kind + day] = [int(a), int(b)]
    if len(sessions) < 10 or any(
        sessions.get("quote" + d) != [0, 82800]
        or sessions.get("trade" + d) != [0, 82800]
        for d in "MONDAY TUESDAY WEDNESDAY THURSDAY FRIDAY".split()
    ):
        raise ValueError()
    return dict(
        status="Validated snapshot",
        source="MetaQuotes-Demo XAUUSD",
        utc=rows[1][1],
        server=server,
        bid=float(bid),
        ask=float(ask),
        spread_points=int((ask - bid) / point),
        profit_currency="USD",
        commission="unverified",
        spec={k: float(v) for k, v in spec.items()},
        sessions_seconds=sessions,
        sha256=hashlib.sha256(raw).hexdigest(),
    )


def diagnostic() -> dict:
    try:
        folder = Path(os.environ["MT5_DIR"]).expanduser()
        files = sorted(
            p
            for p in folder.glob("costs101_*.tsv")
            if re.fullmatch(r"costs101_\d{10}\.tsv", p.name)
        )
        if not files:
            return dict(status="UNKNOWN")
        p = files[-1]
        if p.is_symlink() or p.stat().st_size > 16384:
            raise ValueError()
        return dict(file=p.name, **parse(p.read_bytes(), int(p.stem.split("_")[1])))
    except (ArithmeticError, ValueError, IndexError, KeyError, OSError, OverflowError):
        return dict(status="Unverified format or specification change")
