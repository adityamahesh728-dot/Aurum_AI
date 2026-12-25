"""Summarize local evidence without changing the original pass criteria."""

from datetime import datetime, UTC
import json
from backend.app.ops.runtime import health, BASE

# Effective [start,end) UTC and dated evidence ID. No current verified closures.
CLOSURES = ()


def classify(feed, now, closures=CLOSURES):
    def age(key):
        if not feed.get(key):
            return None
        return (now - datetime.fromisoformat(feed[key])).total_seconds()

    beat, tick, bar = map(age, ["heartbeat", "tick_time", "latest_close"])
    proof = next(
        (source for start, end, source in closures if start <= now < end and source),
        None,
    )
    session = "VERIFIED_MARKET_CLOSED" if proof else "SESSION_UNVERIFIED"
    if not feed:
        state = "UNKNOWN"
    elif not feed.get("connected") or beat is None or not 0 <= beat <= 15:
        state = "DISCONNECTED"
    elif proof:
        state = session
    elif tick is None or bar is None:
        state = "UNKNOWN"
    elif (
        feed.get("status") == "LIVE"
        and not feed.get("stale")
        and 0 <= tick <= 10
        and 0 <= bar <= 75
    ):
        state = "LIVE"
    else:
        state = "STALE"
    return dict(
        state=state,
        session=session,
        evidence=proof,
        heartbeat_s=beat,
        quote_s=tick,
        closed_s=bar,
    )


if __name__ == "__main__":
    from scripts.ops12 import ready

    d = health()
    x = classify(d.get("feed") or {}, datetime.now(UTC))
    x.update(
        application_ready=ready(),
        supervisor=d.get("state"),
        postgres=d.get("postgres"),
        issuer=d.get("forward", {}).get("issuer"),
        forward="CHECK FROZEN GATES" if x["state"] == "LIVE" else "UNCONFIRMED",
    )
    print(json.dumps(x))
    for p in sorted(BASE.glob("soak-*.jsonl"), key=lambda p: p.stat().st_mtime)[-4:]:
        if not p.stat().st_size:
            continue
        with p.open() as file:
            for line in file:
                pass
        a = json.loads(line).get("summary")
        if a:
            print(
                p.stem,
                dict(
                    transport_continuous=bool(
                        a["events"]
                        and not a["missing"]
                        and not a["reconnects"]
                        and a["max_sse_gap"] <= 5
                        and abs(a["wall_s"] - 10 * a["expected"]) <= 2
                    ),
                    original_live_pass=a["passed"],
                ),
            )
