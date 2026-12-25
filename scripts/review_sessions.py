"""Report scheduled boundaries and observations independently. Never infer a holiday."""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable
import json
import sys
from backend.app.ingest import broker


def review(rows: Iterable[dict]) -> dict:
    prior = None
    events = []
    gaps = 0
    count = 0
    waiting = None
    for row in rows:
        if row["broker"] != broker():
            continue
        now = datetime.fromisoformat(row["observed"])
        count += 1
        if prior:
            previous = datetime.fromisoformat(prior["observed"])
            if now <= previous:
                raise ValueError("Supply journal files once, in chronological order")
            gap = (
                now.replace(second=0, microsecond=0)
                - previous.replace(second=0, microsecond=0)
            ) // timedelta(minutes=1) - 1
            if gap > 0:
                gaps += gap
                if waiting:
                    waiting["continuous"] = False
            if prior["scheduled_open"] != row["scheduled_open"]:
                waiting = None
                item = dict(
                    first_sample=str(now),
                    schedule="open" if row["scheduled_open"] else "closed",
                    continuous=gap <= 0,
                    prior_tick=prior["tick"],
                    tick=row["tick"],
                    previous_close=prior["last_close"],
                )
                events.append(item)
                if row["scheduled_open"]:
                    waiting = item
            if waiting:
                if (
                    not row["heartbeat"]
                    or not row["terminal_connected"]
                    or not 0
                    <= (now - datetime.fromisoformat(row["heartbeat"])).total_seconds()
                    <= 15
                ):
                    waiting["continuous"] = False
                if (
                    row["tick_fresh"]
                    and row["tick"]
                    and datetime.fromisoformat(row["tick"])
                    >= datetime.fromisoformat(waiting["first_sample"]).replace(
                        second=0, microsecond=0
                    )
                ):
                    waiting.setdefault("first_fresh_tick", row["tick"])
                if (
                    "first_fresh_tick" in waiting
                    and row["last_close"]
                    and datetime.fromisoformat(row["last_close"])
                    > datetime.fromisoformat(waiting["first_fresh_tick"])
                ):
                    waiting["observed_close_after_tick"] = row["last_close"]
                    waiting = None
        prior = row
    return dict(samples=count, unobserved_minutes=gaps, boundaries=events)


def read(paths: list[str]) -> Iterable[dict]:
    for path in paths:
        with Path(path).open() as src:
            for line in src:
                yield json.loads(line)


if __name__ == "__main__":
    print(json.dumps(review(read(sys.argv[1:])), indent=2))
