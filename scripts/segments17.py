"""MQ42.1 segment-level comparison without archive file or protected-row access."""

import argparse, csv, hashlib, json, os, time, resource
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from decimal import Decimal
import sqlalchemy as sa
from backend.app.history_policy import FIRST, STOP, END, SPLIT, candidate, SERVER
from backend.app.ingest import scope, VALUES, broker
from backend.app.storage import engine, backfill, candles, ROOT
from scripts.stage17 import payload


def windows(start, stop):
    if not FIRST <= start < stop <= STOP:
        raise ValueError("outside MQ42.1")
    for a, b in [(start, min(SPLIT, stop)), (max(END, start), stop)]:
        while a < b:
            end = min(a + timedelta(days=7), b)
            yield a, end
            a = end


def run(start, stop):
    then = time.perf_counter()
    meta = json.loads((ROOT / "data/reports/readiness.json").read_text())
    sources = set(meta["sources"])
    ref = Path(os.environ["MT5_DIR"]).expanduser() / "reference_M1_1797863788.csv"
    if (
        broker() != SERVER
        or hashlib.sha256(ref.read_bytes()).hexdigest() != meta["reference_sha256"]
    ):
        raise ValueError("untrusted reference")
    b = backfill.c
    c = candles.c
    totals = Counter()
    with ref.open(encoding="utf-8-sig") as handle:
        rows = iter(csv.reader(handle))
        next(rows)

        def advance():
            r = next(rows, None)
            if not r:
                return None
            if r[:2] != [SERVER, "XAUUSD"]:
                raise ValueError("source")
            return datetime.strptime(r[2], "%Y.%m.%d %H:%M:%S"), payload(
                r[:2] + ["M1"] + r[2:]
            )

        current = advance()
        for a, end in windows(start, stop):
            with engine().connect().execution_options(
                isolation_level="REPEATABLE READ"
            ) as db:
                db.execute(sa.text("SET TRANSACTION READ ONLY"))
                db.execute(sa.text("SET LOCAL statement_timeout='10s'"))
                lo, hi = candidate(a), candidate(end - timedelta(minutes=1))
                known = {
                    r.timestamp_utc: r
                    for r in db.execute(
                        sa.select(candles).where(
                            scope("M1"), c.timestamp_utc.between(lo, hi)
                        )
                    ).mappings()
                }
                q = (
                    sa.select(backfill)
                    .where(
                        b.broker == SERVER,
                        b.symbol == "XAUUSD",
                        b.broker_time >= a,
                        b.broker_time < end,
                    )
                    .order_by(b.broker_time)
                )
                week = Counter()
                for row in db.execute(q.execution_options(yield_per=512)):
                    w = row.broker_time
                    while current and current[0] < w:
                        current = advance()
                    try:
                        t = candidate(w)
                        v = tuple(Decimal(row.payload[k]) for k in VALUES)
                        exact = current and current[0] == w
                        if row.source_hash not in sources:
                            status = "unknown provenance"
                        elif exact and v != current[1]:
                            status = "reference conflict"
                        elif t in known:
                            r = known[t]
                            good = (
                                tuple(r[k] for k in VALUES) == v
                                and r.closed_at == t + timedelta(minutes=1)
                                and r.data_source == "mt5"
                            )
                            status = (
                                "verified overlap" if good else "canonical conflict"
                            )
                        elif exact and w >= datetime(2026, 11, 23):
                            status = "review required"
                        else:
                            status = "no dated corroboration"
                    except (KeyError, ValueError, ArithmeticError):
                        status = "invalid"
                    week[status] += 1
                totals.update(week)
                print(a, end, dict(week), flush=True)
    print(
        dict(totals),
        time.perf_counter() - then,
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--start", type=datetime.fromisoformat, default=FIRST)
    cli.add_argument("--stop", type=datetime.fromisoformat, default=STOP)
    args = cli.parse_args()
    run(args.start, args.stop)
