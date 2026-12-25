"""Fixed-slot observation. Gaps consume slots, never extend the sample budget."""

import argparse, fcntl, time, json, http.client, uuid, threading, math, os
from backend.app.ops.runtime import BASE


def request(path):
    c = http.client.HTTPConnection("127.0.0.1", 8120, timeout=6)
    c.request("GET", path)
    r = c.getresponse()
    if r.status != 200:
        raise OSError()
    return r


def issues(d, previous, events, age):
    failures = []
    if d.get("state") != "HEALTHY":
        failures.append(d.get("state", "UNKNOWN"))
    if d.get("postgres") != "HEALTHY":
        failures.append("database")
    feed = d.get("feed") or {}
    if feed.get("stale") or feed.get("status") != "LIVE":
        failures.append("feed")
    if not events or age > 5:
        failures.append("stream")
    p = d.get("processes")
    if not isinstance(p, list):
        failures.append("processes unknown")
    else:
        now = {x["component"]: x["pid"] for x in p}
        # A preview or CLI probe is not a restart of the monitored process.
        for x in p:
            if previous.get(x["component"]) == x["pid"]:
                now[x["component"]] = x["pid"]
        for k in (
            "backend.app.ops.web",
            "backend.app.worker",
            "scripts.shadow84",
            "scripts.forward81",
            "scripts.review84",
            "scripts.ops12",
        ):
            if k not in now:
                failures.append("absent " + k)
            elif k in previous and previous[k] != now[k]:
                failures.append("restart " + k)
        previous.update(now)
    return failures


def run(seconds: int):
    output = BASE / ("soak-" + uuid.uuid4().hex + ".jsonl")
    stream = dict(events=0, reconnects=0, last=None, longest=0, bad_payloads=0)
    stop = threading.Event()

    def observe():
        while not stop.is_set():
            try:
                with request("/api/stream?frame=M1") as r:
                    while not stop.is_set():
                        line = r.readline()
                        if not line:
                            raise OSError()
                        if line.startswith(b"data:"):
                            t = time.monotonic()
                            event = json.loads(line[5:])
                            if (
                                event.get("status") != "LIVE"
                                or event.get("database") != "Connected"
                            ):
                                stream["bad_payloads"] += 1
                            stream["bar_id"] = "XAUUSD/M1/" + str(
                                (event.get("latest") or {}).get("time")
                            )
                            stream["tick"] = event.get("tick")
                            stream["received"] = time.time()
                            stream["longest"] = max(
                                stream["longest"], t - (stream["last"] or origin)
                            )
                            stream["last"] = t
                            stream["events"] += 1
            except (OSError, ValueError, AttributeError, http.client.HTTPException) as exc:
                if stop.is_set():
                    return
                stream["last_error"] = dict(at=time.time(), kind=type(exc).__name__)
                stream["reconnects"] += 1
                stop.wait(1)

    origin = time.monotonic()
    utc = time.time()
    expected = math.ceil(seconds / 10)
    previous = {}
    healthy = recorded = 0
    last = -1
    slots = set()
    prior_errors = 0
    print(output, flush=True)
    with output.open("x") as log:

        def save(**data):
            print(json.dumps(data), file=log, flush=True)

        save(
            start=utc,
            monotonic=origin,
            seconds=seconds,
            expected=expected,
            criteria="14.1",
        )
        threading.Thread(target=observe, daemon=True).start()
        while True:
            elapsed = time.monotonic() - origin
            wall = time.time() - utc
            if max(elapsed, wall) >= seconds:
                break
            slot = int(max(elapsed, wall) // 10)
            if slot <= last:
                time.sleep(min(1, seconds - max(elapsed, wall)))
                continue
            last = slot
            slots.add(slot)
            start = time.monotonic()
            row = dict(
                utc=time.time(), slot=slot, elapsed=elapsed, clock_delta=wall - elapsed
            )
            try:
                with request("/") as page:
                    page.read()
                with request("/api/ops") as resp:
                    d = json.load(resp)
                row.update(
                    {
                        k: d.get(k)
                        for k in (
                            "state",
                            "postgres",
                            "processes",
                            "feed",
                            "at",
                            "clock_delta_s",
                            "restarts",
                            "disk_GB",
                        )
                    }
                )
            except (OSError, ValueError, http.client.HTTPException):
                d = dict(state="OFFLINE")
                row.update(d)
            if slot == 0 and not stream["events"]:
                stop.wait(1)
            flags = issues(
                d,
                previous,
                stream["events"],
                time.monotonic() - (stream["last"] or origin),
            )
            if abs(wall - elapsed) > 2 or abs(d.get("clock_delta_s") or 0) > 2:
                flags.append("clock or sleep")
            if max(elapsed, wall) - slot * 10 > 2:
                flags.append("sampling gap")
            if time.monotonic() - start > 5:
                flags.append("slow")
            if stream["bad_payloads"] > prior_errors:
                flags.append("unhealthy SSE payload")
            prior_errors = stream["bad_payloads"]
            recorded += 1
            healthy += int(not flags)
            save(**row, **stream, flags=flags, ms=1000 * (time.monotonic() - start))
        stop.set()
        duration = time.monotonic() - origin
        wall = time.time() - utc
        gap = max(stream["longest"], time.monotonic() - (stream["last"] or origin))
        summary = dict(
            expected=expected,
            recorded=recorded,
            missing=expected - recorded,
            healthy=healthy,
            unavailable=recorded - healthy,
            observed_s=duration,
            missing_slots=sorted(set(range(expected)) - slots),
            wall_s=wall,
            max_sse_gap=gap,
            passed=healthy == expected
            and abs(duration - seconds) <= 2
            and abs(wall - seconds) <= 2
            and not stream["reconnects"]
            and gap <= 5
            and not stream["bad_payloads"],
            **stream
        )
        save(summary=summary)
        print(summary, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--seconds", type=int, default=900)
    args = p.parse_args()
    if not 1 <= args.seconds <= 86400:
        p.error("Use 1 to 86400 seconds")
    os.umask(0o077)
    BASE.mkdir(parents=True, exist_ok=True)
    with (BASE / "launch.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args.seconds)
