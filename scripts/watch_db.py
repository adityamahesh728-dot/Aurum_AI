"""Record changing PostgreSQL snapshots for a bounded local comparison."""

import json, time, sys
import sqlalchemy as sa
from backend.app.storage import ROOT, engine, quotes, candles
from backend.app.ingest import broker, scope
from backend.app.sessions import utc


def capture(seconds: int) -> None:
    folder = ROOT / "data/monitor"
    folder.mkdir(exist_ok=True, parents=True)
    stop = time.monotonic() + seconds
    prev = None
    with (folder / f"db_{time.time_ns()}.jsonl").open("x") as out:
        while time.monotonic() < stop:
            with engine().connect() as db:
                q = (
                    db.execute(sa.select(quotes).where(quotes.c.broker == broker()))
                    .mappings()
                    .first()
                )
                if q and q.heartbeat != prev:
                    prev = q.heartbeat
                    latest = db.scalar(
                        sa.select(sa.func.max(candles.c.closed_at)).where(scope("M1"))
                    )
                    print(
                        json.dumps(
                            dict(
                                q,
                                beat=int(utc(prev).timestamp()),
                                closed_until=(
                                    int(utc(latest).timestamp()) if latest else None
                                ),
                            ),
                            default=str,
                        ),
                        file=out,
                        flush=True,
                    )
            time.sleep(0.35)


if __name__ == "__main__":
    capture(int(sys.argv[1]))
