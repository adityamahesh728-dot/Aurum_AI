"""Reproduce the December 21 feed validation from local evidence and the broker database."""

import csv
import json
import os
import statistics
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
import pandas as pd
import sqlalchemy as sa
from backend.app.storage import engine, candles, ROOT
from backend.app.ingest import broker, VALUES, parse, scope
from backend.app.sessions import calendar, server_time, utc

folder = ROOT / "data/monitor"


def require(ok: bool, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def compare_reference() -> dict:
    """Native frames remain reference data only."""
    result = {}

    def read(frame: str) -> pd.DataFrame:
        path = folder / f"reference_{frame}_1797861670.csv"
        data = pd.read_csv(path, parse_dates=["server_time"], index_col="server_time")
        require(
            data.index.is_unique
            and data.index.is_monotonic_increasing
            and data["broker"].eq(broker()).all()
            and data["symbol"].eq("XAUUSD").all()
            and data["is_closed"].eq(1).all(),
            "Reference identity or chronology",
        )
        return data[VALUES]

    minute = read("M1")
    for frame, frequency in [("H4", "4h"), ("D1", "1D")]:
        native = read(frame)
        groups = minute.groupby(minute.index.floor(frequency))
        derived = groups.agg(
            dict(
                open="first",
                high="max",
                low="min",
                close="last",
                tick_volume="sum",
                real_volume="sum",
                spread="last",
            )
        ).loc[native.index]
        match = derived[VALUES[:-1]].eq(native[VALUES[:-1]]).all(axis=1)
        minimum = groups.spread.min().loc[native.index]
        result[frame] = dict(
            native=len(native),
            ohlcv_matches=int(match.sum()),
            last_spread_matches=int(derived.spread.eq(native.spread).sum()),
            min_spread_matches=int(minimum.eq(native.spread).sum()),
        )
        require(match.all(), "Native " + frame + " OHLCV mismatch")
    return result


def verify() -> dict:
    result = compare_reference()
    cal = calendar()
    ref = folder / "reference_M1_1797861670.csv"
    now = datetime.now(UTC)
    rows = parse(ref.read_text(), cal, now, False)
    with engine().connect() as db:
        stored = {
            utc(r.timestamp_utc): r
            for r in db.execute(sa.select(candles).where(scope("M1"))).mappings()
        }
        stored_h4 = db.execute(sa.select(candles).where(scope("H4"))).mappings().all()
        require(
            not db.scalar(
                sa.select(sa.func.count()).select_from(candles).where(scope("D1"))
            ),
            "D1 gate",
        )

    def compare(r: dict) -> None:
        t = r["timestamp_utc"]
        require(
            t in stored
            and all(r[k] == stored[t][k] for k in VALUES)
            and utc(stored[t].closed_at) == t + timedelta(minutes=1),
            f"M1 mismatch {t}",
        )

    for row in rows:
        compare(row)
    with (folder / "reference_H4_1797861670.csv").open() as inp:
        higher = {
            server_time(r["server_time"], cal.zone): r for r in csv.DictReader(inp)
        }
    overlapping = [r for r in stored_h4 if utc(r.timestamp_utc) in higher]
    require(
        overlapping
        and all(
            all(Decimal(higher[utc(r.timestamp_utc)][k]) == r[k] for k in VALUES)
            for r in overlapping
        ),
        "Stored H4 OHLCV or spread mismatch",
    )
    result["stored_h4_matches"] = len(overlapping)
    result["gated_h4"] = len(higher) - len(overlapping)
    result["native_m1_matches"] = len(rows)
    exported = {}
    for path in sorted((Path(os.environ["MT5_DIR"]) / "archive").glob("*_bars_*.csv")):
        for r in parse(path.read_text(), cal, now, False):
            t = r["timestamp_utc"]
            if t.date() != rows[-1]["timestamp_utc"].date():
                continue
            compare(r)
            exported[t] = r
    times = sorted(exported)
    result["exported_matches"] = len(times)
    result["overlap_with_independent_MT5_read"] = len(
        set(times) & {r["timestamp_utc"] for r in rows}
    )
    result["closed_to_ingest_s"] = [
        round((utc(stored[t].ingestion_time) - t).total_seconds() - 60, 3)
        for t in times
    ]
    samples = {}
    with (folder / "quotes_1797861519542406000.csv").open() as f:
        for q in csv.DictReader(f):
            if q.get("connected") != "1":
                continue
            tick = server_time(q["server_time"], cal.zone)
            ask, bid, spread = [Decimal(q[k]) for k in ("ask", "bid", "spread")]
            beat = int(q["heartbeat_utc"])
            require(
                q["broker"] == broker()
                and q["symbol"] == "XAUUSD"
                and ask - bid == spread >= 0
                and tick.timestamp() <= beat,
                "Quote/clock mismatch",
            )
            samples[beat] = (tick, bid, ask)
    require(
        result["overlap_with_independent_MT5_read"] >= 5,
        "Insufficient independent candle checks",
    )
    result["valid_quote_values"] = len(samples)
    result["delayed_heartbeats"] = sum(
        beat - tick.timestamp() > 10 for beat, (tick, _, _) in samples.items()
    )
    result["bid_changes"] = sum(
        a[1] != b[1] for a, b in zip(samples.values(), list(samples.values())[1:])
    )
    observed = set()
    result["empty_browser_samples"] = 0
    delays = []
    ui_times = set()

    def clock(s: str) -> datetime:
        return datetime.strptime(s[-23:], "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=UTC)

    for line in (folder / "browser_1797861794430.jsonl").read_text().splitlines():
        b = json.loads(line)
        if set(b) == {"seen"} or b.get("heartbeat") == "Heartbeat · — UTC":
            result["empty_browser_samples"] += 1
            continue
        beat = int(clock(b["heartbeat"]).timestamp())
        if beat not in samples:
            continue
        tick, bid, ask = samples[beat]
        require(
            tick == clock(b["tick"])
            and bid == Decimal(b["bid"].replace(",", ""))
            and ask == Decimal(b["ask"].replace(",", "")),
            "DOM quote mismatch",
        )
        delays.append(b["seen"] / 1000 - tick.timestamp())
        observed.add(beat)
        text = b["closed"].splitlines()
        t = datetime.fromisoformat(text[2][:19]).replace(tzinfo=UTC)
        values = [Decimal(v.replace(",", "")) for v in text[6::4]]
        require(
            len(values) == 4 and values == [stored[t][k] for k in VALUES[:4]],
            "DOM OHLC mismatch",
        )
        ui_times.add(t)
    seq = sorted(ui_times)
    require(
        len(seq) >= 6
        and all(b - a == timedelta(minutes=1) for a, b in zip(seq, seq[1:]))
        and ui_times <= set(exported),
        "Need five consecutive UI rollovers",
    )
    require(len(observed) > 10, "Insufficient quote overlap")
    result.update(
        browser_quote_matches=len(observed),
        browser_closes=[t.isoformat() for t in seq],
        tick_to_dom_median_s=round(statistics.median(delays), 3),
        tick_to_dom_max_s=round(max(delays), 3),
    )
    return result


if __name__ == "__main__":
    result = verify()
    (folder / "audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)
