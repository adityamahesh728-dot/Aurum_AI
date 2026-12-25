"""Audit one concurrent watch_quotes, watch_db and observe.mjs capture."""

import csv, json, os, sys, statistics
from pathlib import Path
from datetime import datetime, UTC
from decimal import Decimal
import sqlalchemy as sa
from backend.app.storage import engine, candles
from backend.app.sessions import server_time, calendar, utc
from backend.app.ingest import parse, scope, VALUES, broker
from .audit_stream import require


def clock(value: str) -> int:
    return int(
        datetime.strptime(value[-23:], "%Y-%m-%d %H:%M:%S UTC")
        .replace(tzinfo=UTC)
        .timestamp()
    )


def dec(value: str) -> Decimal:
    return Decimal(str(value).replace(",", ""))


def audit(raw: Path, db: Path, ui: Path) -> dict:
    cal = calendar()
    with raw.open() as f:
        source = {
            int(q["heartbeat_utc"]): q
            for q in csv.DictReader(f)
            if q["connected"] == "1"
        }
    snapshots = {r["beat"]: r for r in map(json.loads, db.read_text().splitlines())}
    shared = source.keys() & snapshots.keys()
    require(len(shared) > 10, "Insufficient paired heartbeats")
    for key in shared:
        q = source[key]
        s = snapshots[key]
        require(
            q["broker"] == s["broker"] == broker()
            and q["symbol"] == "XAUUSD"
            and server_time(q["server_time"], cal.zone)
            == datetime.fromisoformat(s["tick_time"]),
            "Identity or clock mismatch",
        )
        require(
            all(dec(q[k]) == dec(s[k]) for k in ("bid", "ask", "spread"))
            and dec(q["ask"]) - dec(q["bid"]) == dec(q["spread"]),
            "Database quote mismatch",
        )
        if bar := s["forming"]:
            require(
                bar["is_closed"] is False and bar["time"] >= s["closed_until"],
                "Provisional bar overlaps history",
            )
    beats = set()
    native = set()
    closed = {}
    skipped = 0
    for view in map(json.loads, ui.read_text().splitlines()):
        if (
            not view.get("heartbeat", "").endswith(" UTC")
            or "—" in view["heartbeat"]
            or (key := clock(view["heartbeat"])) not in shared
        ):
            skipped += 1
            continue
        q = source[key]
        require(
            all(dec(q[k]) == dec(view[k]) for k in ("bid", "ask", "spread"))
            and clock(view["tick"])
            == int(server_time(q["server_time"], cal.zone).timestamp()),
            "Browser quote mismatch",
        )
        beats.add(key)
        for name in ("forming", "closed"):
            lines = view[name].splitlines()
            if len(lines) < 7:
                continue
            t = clock(lines[2].split(" · ")[0])
            prices = [dec(v) for v in lines[6::4]]
            if name == "forming":
                b = snapshots[key]["forming"]
                require(
                    b["time"] == t and prices == [dec(b[k]) for k in VALUES[:4]],
                    "Browser forming mismatch",
                )
                if b["source"] == "MT5 M1":
                    native.add(key)
            else:
                require(
                    closed.setdefault(t, prices) == prices, "Browser revised a close"
                )
    seq = sorted(closed)
    require(
        len(seq) >= 6
        and all(b - a == 60 for a, b in zip(seq, seq[1:]))
        and len(native) > 10,
        "Insufficient consecutive closes or native samples",
    )
    exported = {}
    for path in (Path(os.environ["MT5_DIR"]) / "archive").glob("*_bars_*.csv"):
        if path.stat().st_mtime < seq[0]:
            continue
        for row in parse(path.read_text(), cal, datetime.now(UTC), False):
            t = int(row["timestamp_utc"].timestamp())
            if t in closed:
                values = [row[k] for k in VALUES]
                require(exported.setdefault(t, values) == values, "Conflicting export")
    times = [datetime.fromtimestamp(t, UTC) for t in seq]
    with engine().connect() as conn:
        rows = (
            conn.execute(
                sa.select(candles).where(
                    scope("M1"), candles.c.timestamp_utc.in_(times)
                )
            )
            .mappings()
            .all()
        )
    require(len(rows) == len(seq), "Missing or duplicate closes")
    lag = []
    for row in rows:
        t = int(utc(row.timestamp_utc).timestamp())
        require(
            exported[t] == [row[k] for k in VALUES]
            and exported[t][:4] == closed[t]
            and utc(row.closed_at).timestamp() == t + 60,
            "Closed mismatch",
        )
        lag.append((utc(row.ingestion_time) - utc(row.closed_at)).total_seconds())
    return dict(
        db_matches=len(shared),
        browser_matches=len(beats),
        unpaired_samples=skipped,
        native_ui=len(native),
        closed_matches=len(seq),
        first=str(times[0]),
        last=str(times[-1]),
        median_insert_seconds=statistics.median(lag),
        max_insert_seconds=max(lag),
    )


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path, sys.argv[1:])), indent=2))
