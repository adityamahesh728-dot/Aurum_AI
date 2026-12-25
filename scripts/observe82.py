"""Independent clock observer. No feature generation, inference or database writes."""

import fcntl, json, os, time
from pathlib import Path
from datetime import datetime, UTC
import sqlalchemy as sa
from backend.app.storage import candles, engine
from backend.app.sessions import calendar
from backend.app.ingest import scope
from backend.app.ml.feature_store import save
from backend.app.ml.reliability82 import STREAM, MONITOR, read_lines, stages
from scripts.forward81 import append


def stamp(end: int, ingested: float) -> float | None:
    # Only exact final-minute matches, no guesses from recovery batches.
    wall = datetime.fromtimestamp(end, UTC).astimezone(calendar().zone)
    finish = int(wall.replace(tzinfo=UTC).timestamp())
    path = Path(os.environ["MT5_DIR"]).expanduser() / "archive"
    matches = [p.stat().st_mtime for p in path.glob(f"*_bars_{finish-60}_{finish}.csv")]
    valid = [v for v in matches if end <= v <= ingested]
    return valid[0] if len(valid) == 1 else None


def updates(path: Path, offset: int) -> tuple:
    """Read only complete records since the last committed stream offset."""
    rows = []
    with path.open("rb") as f:
        f.seek(offset)
        while line := f.readline():
            if not line.endswith(b"\n"):
                break
            obj = json.loads(line)
            if "end" in obj:
                rows.append(obj)
            offset = f.tell()
    return rows, offset


def main() -> None:
    MONITOR.mkdir(exist_ok=True, parents=True)
    db = engine()
    q = (
        sa.select(candles.c.closed_at)
        .where(
            scope("M15"), candles.c.timestamp_utc >= datetime(2026, 11, 22, tzinfo=UTC)
        )
        .order_by(candles.c.timestamp_utc.desc())
        .limit(1)
    )
    with (MONITOR / "stages.jsonl").open("a+") as log:
        fcntl.flock(log, fcntl.LOCK_EX | fcntl.LOCK_NB)
        watermark = max((r["end"] for r in read_lines(Path(log.name))), default=0)
        last = time.time()
        size = 0
        end = None
        while True:
            now = time.time()
            pulse = dict(at=now, poll_gap=now - last)
            last = now
            try:
                # No new completed bucket can exist before the next M15 close.
                if end is None or now >= end.timestamp() + 900:
                    with db.connect() as conn:
                        end = conn.scalar(q)
                        pulse["query_ms"] = (time.time() - now) * 1000
                pulse["db_end"] = end.timestamp() if end else None
                pulse["cached"] = "query_ms" not in pulse
            except sa.exc.OperationalError:
                pulse["db_error"] = True
            if STREAM.exists() and STREAM.stat().st_size != size:
                info = STREAM.stat()
                rows, offset = updates(STREAM, size)
                for r in rows:
                    if r["end"] <= watermark:
                        continue
                    snap = (
                        info.st_mtime
                        if r is rows[-1]
                        and r["available"] <= info.st_mtime < r["available"] + 2
                        else None
                    )
                    record = stages(r, stamp(r["end"], r["ingested"]), snap)
                    append(log, record)
                    watermark = r["end"]
                size = offset
            save(MONITOR / "pulse.json", pulse)
            with (MONITOR / "poll.jsonl").open("a") as poll:
                poll.write(json.dumps(pulse) + "\n")
            time.sleep(5)


if __name__ == "__main__":
    main()
