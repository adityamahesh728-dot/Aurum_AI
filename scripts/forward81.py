"""Single-writer prospective M15 capture. No retroactive forecasts."""

import fcntl, json, os, sys, time
from datetime import datetime, UTC
from pathlib import Path
from importlib.metadata import distributions
import sqlalchemy as sa
from backend.app.ml.eligibility import guard, eligible, sequences, RIGHT_TS
from backend.app.ml.context import extract
from backend.app.ml.feature_store import BASE, code_version
from backend.app.ml.schema import digest
from backend.app.storage import engine, candles
from backend.app.ingest import scope, broker
from backend.app.history_policy import SERVER

DATA = "89aa5b2be149dd818d87e5b7236bb287f53fa3e1e0b8f996e01ccdfe5dcb7476"


def append(file, row: dict) -> None:
    file.write(json.dumps(row, allow_nan=False) + "\n")
    file.flush()
    os.fsync(file.fileno())


def settle(history: list, current: dict) -> list:
    results = []
    for i, start in enumerate(history[-4:]):
        if not start.get("eligible"):
            continue
        n = len(history[-4:]) - i
        if current["end"] != start["end"] + 900 * n:
            value = "CENSORED"
        elif n == 4:
            change = (current["close"] - start["close"]) / start["close"]
            value = (
                "UP" if change > 0.0005 else "DOWN" if change < -0.0005 else "NEUTRAL"
            )
        else:
            continue
        results.append(dict(origin=start["end"], value=value))
    return results


def capture(db, file, history: list, cutoff: float) -> None:
    c = candles.c
    last = history[-1]["end"] if history else cutoff
    q = (
        sa.select(candles)
        .where(
            scope("M15"),
            c.closed_at <= datetime.now(UTC),
            c.timestamp_utc >= datetime.fromtimestamp(RIGHT_TS, UTC),
        )
        .order_by(c.timestamp_utc.desc())
    )
    with db.connect() as conn:
        if conn.dialect.name != "postgresql" or broker() != SERVER:
            raise ValueError("Profile")
        latest = conn.execute(q.limit(1)).mappings().first()
        if not latest or latest.closed_at.timestamp() <= last:
            return
        rows = (
            conn.execute(q.where(c.closed_at <= latest.closed_at).limit(200))
            .mappings()
            .all()
        )
    arrived = time.time()
    bars = []
    for row in reversed(rows):
        bar = dict(
            time=int(row.timestamp_utc.timestamp()),
            end=int(row.closed_at.timestamp()),
            tick_volume=row.tick_volume,
            spread=row.spread,
            **{k: float(row[k]) for k in ("open", "high", "low", "close")}
        )
        guard({**row, **bar})
        if bar["end"] - bar["time"] != 900:
            raise ValueError("Interval")
        bars.append(bar)
    group = sequences(bars)[-1]
    if len(group) == 200:
        raise ValueError("Unknown initialization")
    study = extract(group, "M15", "strict", SERVER, 0.01)
    x = study.outputs[-1]
    now = time.time()
    end = bars[-1]["end"]
    if (
        not end <= latest.ingestion_time.timestamp() <= arrived <= now
        or max(study.times[-1].values(), default=end) > end
    ):
        raise ValueError("Clock")
    record = dict(
        end=end,
        close=bars[-1]["close"],
        arrival=arrived,
        available=now,
        ingested=latest.ingestion_time.timestamp(),
        gap=end - last > 900,
        eligible=eligible(x) and now - end <= 120,
        quality="late" if now - end > 120 else "Q7.1" if eligible(x) else "warmup",
        features=x,
        events=study.times[-1],
        schema="X7.1",
        horizon=4,
    )
    record["outcomes"] = settle(history, record)
    append(file, record)
    if record["gap"]:
        history.clear()
    history.append(record)
    del history[:-4]
    print(end, record["quality"], flush=True)


def main() -> None:
    path = BASE / "forward81"
    path.mkdir(exist_ok=True, parents=True)
    protocol = dict(
        dataset=DATA,
        source="MetaQuotes-Demo mt5 strict XAUUSD M15",
        code=code_version(),
        collector=digest(Path(__file__).read_text()),
        environment=digest(
            [sys.version, sorted((d.name, d.version) for d in distributions())]
        ),
        policy="Y7.2 direction4 gross ±0.0005, contiguous only, 120s deadline, no predictions, review after 30 sessions and three regimes, one bar embargo",
    )
    with (path / "stream.jsonl").open("a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        f.seek(0)
        rows = [json.loads(line) for line in f]
        if not rows:
            rows = [dict(protocol=protocol, cutoff=time.time())]
            append(f, rows[0])
        if rows[0]["protocol"] != protocol:
            raise ValueError("Protocol changed")
        history = []
        for row in rows[1:]:
            if "end" in row:
                if row["gap"]:
                    history.clear()
                history.append(row)
        db = engine()
        print("Active", rows[0]["cutoff"], flush=True)
        failed = False
        while True:
            try:
                capture(db, f, history, rows[0]["cutoff"])
                failed = False
            except sa.exc.OperationalError:
                if not failed:
                    append(f, dict(outage=time.time()))
                failed = True
            time.sleep(5)


if __name__ == "__main__":
    main()
