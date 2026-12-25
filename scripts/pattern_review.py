"""Frozen pre-Phase 6 cohort and separate December discovery windows."""

from datetime import datetime, UTC
import json
from collections import Counter
from backend.app.patterns.api import compute, DEFAULT, BLOCK, MINUTES
from backend.app.sessions import calendar
from backend.app.analysis.api import segment
from backend.app.storage import engine
from backend.app.ingest import broker


def sample(db, t, frame, mode):
    width = BLOCK * MINUTES[frame] * 60
    rows, _ = segment(
        db,
        frame,
        datetime.fromtimestamp(t, UTC),
        calendar(),
        mode,
        since=datetime.fromtimestamp(((t - 1) // width - 2) * width, UTC),
    )
    return compute(broker(), mode, frame, DEFAULT, json.dumps(rows))[0]


def main():
    original = set()
    with engine().connect() as db:
        for f, m in [("M1", "strict"), ("M15", "strict"), ("M15", "research")]:
            records = sample(db, 1797936600, f, m)
            original.update(x["name"] for x in records)
            assert len({x["id"] for x in records}) == len(records)
            for k in ("Candlestick", "Reversal", "Continuation"):
                a = [p for p in records if p["family"] == k]
                conf = [p for p in a if p["confirmation"]]
                print(
                    "Within 1/5/15",
                    *[
                        sum(
                            (p["confirmation"] - p["detected"]) <= n * 60 * MINUTES[f]
                            for p in conf
                        )
                        for n in (1, 5, 15)
                    ]
                )
                print(
                    f,
                    m,
                    k,
                    len(a),
                    len(conf),
                    len({p["detected"] for p in a}),
                    sum(p["bias"] * p["direction"] < 0 for p in a),
                    dict(Counter(p["state"] for p in a if not p["confirmation"])),
                    dict(Counter(p["state"] for p in conf)),
                    flush=True,
                )
        additional = {}
        for day in range(1, 22):
            t = int(datetime(2026, 12, day, 18, tzinfo=UTC).timestamp())
            for p in sample(db, t, "M1", "strict"):
                if p["name"] not in original:
                    additional[p["id"]] = p["name"]
        print("Additional", Counter(additional.values()))


if __name__ == "__main__":
    main()
