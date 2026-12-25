"""Read one new LIVE M1 close, emit timing and comparisons only."""

import json, os, sys, csv
from datetime import datetime, UTC
from pathlib import Path
from sqlalchemy import select
from backend.app.storage import candles, engine
from backend.app.ingest import scope
from backend.app.sessions import calendar
from backend.app.history_policy import RIGHT


def main():
    result = json.load(sys.stdin)
    b = result.pop("bar")
    t = datetime.fromtimestamp(b["time"], UTC)
    if t < RIGHT:
        raise ValueError("Ineligible")
    with engine().connect() as db:
        row = (
            db.execute(
                select(candles).where(
                    scope("M1"),
                    candles.c.timestamp_utc == t,
                    candles.c.data_source == "mt5",
                )
            )
            .mappings()
            .one()
        )
    wall = int(t.astimezone(calendar().zone).replace(tzinfo=UTC).timestamp())
    files = list(
        (Path(os.environ["MT5_DIR"]).expanduser() / "archive").glob(
            f"*_bars_{wall}_{wall+60}.csv"
        )
    )
    keys = ["open", "high", "low", "close"]
    result.update(
        id="XAUUSD/M1/" + str(b["time"]),
        db=row["ingestion_time"].timestamp() * 1000,
        db_match=all(float(row[k]) == b[k] for k in keys),
    )
    if len(files) == 1:
        with files[0].open(encoding="utf-8-sig") as f:
            records = list(csv.DictReader(f))
        result.update(
            export=files[0].stat().st_mtime * 1000,
            export_match=len(records) == 1
            and records[0]["is_closed"] == "1"
            and all(float(records[0][k]) == b[k] for k in keys),
        )
    for k in ("export", "db", "sse", "api", "ui"):
        if result.get(k):
            result[k] = round(result[k] - (b["time"] + 60) * 1000, 1)
    print(result)


if __name__ == "__main__":
    main()
