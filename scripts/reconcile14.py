"""Operational metadata only. No predictions, outcome values or fitting."""

import csv, subprocess, re, bisect
from datetime import datetime, UTC
from pathlib import Path
from collections import Counter
import sqlalchemy as sa
from backend.app.ml.reliability82 import STREAM, read_lines
from backend.app.ml.shadow84 import VERSION, DEADLINE
from backend.app.storage import engine, candles
from backend.app.ingest import scope


def sleep_windows():
    start = None
    for line in subprocess.check_output(["pmset", "-g", "log"], text=True).splitlines():
        m = re.match(
            r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4})\s+(Sleep|Wake|DarkWake)\s",
            line,
        )
        if not m:
            continue
        t = datetime.strptime(m[1], "%Y-%m-%d %H:%M:%S %z").timestamp()
        if m[2] == "Sleep" and "Entering Sleep" in line:
            start = t
        elif (
            m[2] != "Sleep"
            and start
            and "Wake Requests" not in line
            and ("Wake from" in line or "Wake to FullWake" in line)
        ):
            yield start, t
            start = None


def classify(reason, t, r, export, sleep):
    if not reason:
        return "Issued"
    if reason == "CLOCK":
        return "Ineligible clock"
    if sleep:
        return "Sleep interruption"
    if reason in ("LATE", "MISSED"):
        if export and export > t + DEADLINE:
            return "Export delay"
        if r.get("ingested", 0) > t + DEADLINE:
            return (
                "Late ingestion (upstream unresolved)"
                if not export
                else "Ingestion delay"
            )
        if r.get("arrival", 0) <= t + DEADLINE < r.get("available", 0):
            return "Feature delay"
    return "Unknown"


def main():
    windows = list(sleep_windows())
    from backend.app.ops.runtime import BASE, write

    write(BASE / "sleep15.json", dict(intervals=windows[-12:]))
    polls = sorted(x["at"] for x in read_lines(Path("data/ml/latency82/poll.jsonl")))
    stream = {x["end"]: x for x in read_lines(STREAM) if "end" in x}
    stages = {
        x["end"]: x
        for x in read_lines(Path("data/ml/latency82/stages.jsonl"))
        if "end" in x
    }
    with engine().connect() as db:
        db.execute(sa.text("set transaction read only"))
        rows = db.execute(
            sa.text(
                """select reference,issued,reason,status from shadow_panel left join shadow_result using(experiment,reference) where experiment=:v order by reference"""
            ),
            dict(v=VERSION),
        ).all()
        c = candles.c
        data = db.execute(
            sa.select(c.closed_at, c.ingestion_time, c.high - c.low)
            .where(
                scope("M15"),
                c.closed_at >= datetime.fromtimestamp(rows[0].reference, UTC),
            )
            .order_by(c.closed_at)
        ).all()
        by = {int(t.timestamp()): (i.timestamp(), float(v)) for t, i, v in data}
        assert len(by) == len(data)
    report = []
    for n, (t, issued, reason, status) in enumerate(rows, 1):
        r = stream.get(t, {})
        exp = stages.get(t, {}).get("export")
        sleep = next(((a, b) for a, b in windows if a <= t and b >= t + DEADLINE), None)
        ingest, vol = by.get(t, (None, None))
        result = classify(reason, t, r or {"ingested": ingest or 0}, exp, sleep)
        report.append(
            dict(
                n=n,
                utc=datetime.fromtimestamp(t, UTC).isoformat(),
                reference=t,
                deadline=t + DEADLINE,
                observer_polls=(
                    bisect.bisect_right(polls, t + DEADLINE)
                    - bisect.bisect_left(polls, t)
                    if polls and polls[0] <= t and polls[-1] >= t + DEADLINE
                    else None
                ),
                export=exp,
                db=ingest,
                arrival=r.get("arrival"),
                available=r.get("available"),
                recorded=issued,
                reason=reason or "ISSUED",
                feature_eligible=r.get("eligible"),
                cause=result,
                sleep=sleep,
                regime=r.get("features", {}).get("regime"),
                range_proxy=vol,
                status=status or ("PENDING" if not reason else None),
            )
        )
    out = Path("data/reports/phase14")
    out.mkdir(exist_ok=True, parents=True)
    with (out / f"ledger-{len(rows)}-{int(datetime.now(UTC).timestamp())}.csv").open(
        "x"
    ) as f:
        w = csv.DictWriter(f, fieldnames=report[0])
        w.writeheader()
        w.writerows(report)
    for subset in (report[:49], report[49:106], report[:106], report):
        print(
            len(subset),
            *[
                Counter(x[k] for x in subset)
                for k in ["reason", "cause", "status", "feature_eligible"]
            ],
        )
    for key in [
        lambda x: int(x["utc"][11:13]) // 6,
        lambda x: x["regime"],
        lambda x: (x["range_proxy"] or 0) >= 5,
    ]:
        print(Counter((key(x), x["reason"] == "ISSUED") for x in report[49:106]))


if __name__ == "__main__":
    main()
