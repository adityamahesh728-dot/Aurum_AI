"""Fixed observational replay. No labels, future price paths or trading returns."""

from collections import Counter
from statistics import median
from time import perf_counter
from backend.app.strategies.api import scan
from backend.app.strategies.lifecycle import advance
from backend.app.strategies.scoring import OK


def main() -> None:
    counts = Counter()
    timers = []
    last = {}
    new = Counter()
    for t in range(1797936600, 1797963601, 300):
        before = perf_counter()
        d = scan("M5", "strict", t)
        timers.append(perf_counter() - before)
        assert d["stamp"] == t and len(d["rows"]) == 30
        for row in d["rows"]:
            counts[row["status"]] += 1
            key = row["id"], row["side"]
            event = advance(last.get(key), row, t, 300)
            last[key] = event
            if event["confirmed"] == t and event["status"] == OK:
                new[row["id"]] += 1
            if row["status"] == OK:
                print(
                    t, key, row["score"], event["status"], row["scenario"], flush=True
                )
    print(
        counts,
        new,
        len(timers),
        median(timers),
        sorted(timers)[int(0.95 * len(timers))],
        max(timers),
    )


if __name__ == "__main__":
    main()
