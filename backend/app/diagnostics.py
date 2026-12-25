"""Validate the MetaQuotes-Demo diagnostic protocol without inferring historical DST."""

import csv
import hashlib
import io
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from .ingest import money, VALUES

FORMAT = "%Y.%m.%d %H:%M:%S"
DAYS = "MONDAY TUESDAY WEDNESDAY THURSDAY FRIDAY SATURDAY SUNDAY".split()
PROFILE = {
    "anchor": 0,
    "week": {str(i): [[0, 1380]] for i in range(5)},
    "exceptions": {},
}


def completed(fields: list[str]) -> dict:
    stamp, *values = fields
    t = datetime.strptime(stamp, FORMAT)
    o, h, l, c = [money(v) for v in values[:4]]
    tick, real, spread = map(int, values[4:])
    if (
        t.second
        or not l <= min(o, c) <= max(o, c) <= h
        or min(tick, real, spread) < 0
        or any(v * 100 != int(v * 100) for v in (o, h, l, c))
    ):
        raise ValueError("Invalid diagnostic M1")
    return dict(
        broker_time=t,
        **dict(zip(VALUES, [o, h, l, c, tick, real, spread], strict=True)),
    )


def diagnostic(path: Path) -> dict:
    raw = path.read_bytes()
    fields = {}
    sessions = {}
    for key, *values in csv.reader(
        io.StringIO(raw.decode("utf-8-sig")), delimiter="\t", strict=True
    ):
        if key in ("no_session_returned", "session_seconds_from_midnight"):
            day, *window = values
            if day in sessions:
                raise ValueError("Unexpected extra session")
            sessions[day] = window if key == "session_seconds_from_midnight" else None
        else:
            if key in fields:
                raise ValueError("Duplicate diagnostic field")
            fields[key] = values
    expected = {day: ["0", "0", "82800"] for day in DAYS[:5]}
    expected.update(SATURDAY=["0", "0", "0"], SUNDAY=None)
    if sessions != expected:
        raise ValueError("Session profile changed, review required")
    for k, v in dict(
        server="MetaQuotes-Demo",
        symbol="XAUUSD",
        description="Gold vs US Dollar",
        digits="2",
        point="0.01",
    ).items():
        if fields[k] != [v]:
            raise ValueError("Instrument mismatch")
    if (
        fields["M1"]
        != "server_time open high low close tick_volume real_volume spread_points".split()
    ):
        raise ValueError("M1 schema mismatch")

    def clock(key: str) -> datetime:
        return datetime.strptime(fields[key][0], FORMAT)

    now = clock("server_estimate")
    gmt = clock("gmt_computer")
    offset = int((now - gmt).total_seconds())
    if (
        offset != int(fields["offset_estimate_seconds"][0])
        or path.stem != f"diagnostic_{int(gmt.replace(tzinfo=UTC).timestamp())}"
        or any(
            abs((now - clock(k)).total_seconds()) > 2
            for k in ("tick_server_time", "server_last_quote")
        )
    ):
        raise ValueError("Clock disagreement")
    bid, ask = money(fields["bid"][0]), money(fields["ask"][0])
    if bid > ask or any(v % Decimal(".01") for v in (bid, ask)):
        raise ValueError("Invalid quote")
    prev = completed(fields["previous"])
    tail = completed(fields["export_tail"])
    if not tail["broker_time"] < prev["broker_time"] <= now - timedelta(minutes=1):
        raise ValueError("No later closed candle")
    return dict(
        name=path.name,
        digest=hashlib.sha256(raw).hexdigest(),
        offset=offset,
        now=now,
        gmt=gmt,
        bid=bid,
        ask=ask,
        previous=prev,
        tail=tail,
    )


def consensus(samples: list[dict], original: dict) -> dict:
    if len({s["gmt"] for s in samples}) < 4:
        raise ValueError("Need four distinct samples")
    tail = samples[0]["tail"]
    seen = {}
    for s in samples:
        prev = s["previous"]
        if (
            s["offset"] != 7200
            or s["tail"] != tail
            or seen.setdefault(prev["broker_time"], prev) != prev
        ):
            raise ValueError("Inconsistent offset or completed records")
    if (
        tail["broker_time"] != original["broker_time"]
        or tail["open"] != original["open"]
        or tail["tick_volume"] <= original["tick_volume"]
        or tail["high"] < original["high"]
        or tail["low"] > original["low"]
        or tail["real_volume"] < original["real_volume"]
    ):
        raise ValueError("Completed candle inconsistent with partial observation")
    return tail
