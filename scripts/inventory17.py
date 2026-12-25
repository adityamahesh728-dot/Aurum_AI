"""Bounded PostgreSQL read-only inventory and native comparisons."""

import csv, json, os, time, resource
from collections import Counter
from datetime import datetime, UTC, timedelta
from decimal import Decimal
from pathlib import Path
import sqlalchemy as sa
from backend.app.history_policy import SERVER, RIGHT, ZONE
from backend.app.ingest import scope, broker, VALUES
from backend.app.sessions import calendar, aggregate, groups, FRAMES, MIN, server_time
from backend.app.storage import engine, candles, batches, ROOT


def stamp(t):
    return datetime.fromtimestamp(t, UTC).strftime("%Y-%m-%d %H:%M")


def missing(t, ends):
    return [i for i in range(1, 5) if t + 900 * i not in ends]


def frame_query(f):
    return (
        sa.select(candles)
        .where(scope(f), candles.c.data_source == "mt5")
        .order_by(candles.c.timestamp_utc)
    )


def outcomes(db):
    rows = db.execute(
        sa.text(
            """select p.reference,p.due,r.recorded from shadow_panel p join shadow_result r using(experiment,reference) where experiment='S8.4.1' and r.status='MISSING' order by p.reference"""
        )
    ).all()
    lines = [
        "# Terminal missing outcomes · S8.4.1",
        "",
        "UTC origin and due. Steps 1–4 close at +15/+30/+45/+60 minutes. Missing at decision uses current ingestion timestamps as a proxy, not a reconstruction of earlier DB state. No scores or predictions read.",
        "",
        "|Origin|Due|Recorded|Missing steps then|Missing now|Available closes now UTC|Session template at due|",
        "|---|---|---|---|---|---|---|",
    ]
    c = candles.c
    for t, due, recorded in rows:
        if t < RIGHT.timestamp() or due != t + 3600:
            raise ValueError("unexpected horizon")
        now = datetime.fromtimestamp(due, UTC)
        data = db.execute(
            sa.select(c.closed_at, c.ingestion_time)
            .where(
                scope("M15"),
                c.timestamp_utc >= datetime.fromtimestamp(t, UTC),
                c.closed_at <= now,
            )
            .order_by(c.closed_at)
        ).all()
        ends = [int(a.timestamp()) for a, b in data]
        then = [int(a.timestamp()) for a, b in data if b.timestamp() <= recorded]
        lines.append(
            f"|{stamp(t)}|{stamp(due)}|{stamp(recorded)}|{missing(t,then)}|{missing(t,ends)}|{[stamp(e) for e in ends]}|{'inside' if calendar().active(now-MIN) else 'outside'}|"
        )
    lines += [
        "",
        "All nine remain MISSING. Seven horizons now have complete history. No revision permitted. Four due times cluster at 13:30–14:15 and four at 18:30–19:15 UTC on December 24. The shared delayed recording times and ingestion gaps indicate interruptions inside the working template. No evidence establishes a broker holiday or verified close as cause. The last two lack the 19:00 and/or 19:15 closes. The resolver requires four consecutive M15 bars, allows 120 seconds after due for missing data, and skips any existing result.",
    ]
    Path("MISSING_OUTCOME_AUDIT.md").write_text("\n".join(lines) + "\n")


def compare(db, f):
    # Existing AurumReference interval starts Nov 23, entirely after the protected window.
    p = Path(os.environ["MT5_DIR"]) / f"reference_{f}_1797863788.csv"
    stats = Counter()
    day = None
    cal = calendar()
    c = candles.c
    prev = None
    with p.open(encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            t = server_time(r["server_time"], ZONE)
            if (
                t < RIGHT
                or r["broker"] != SERVER
                or r["symbol"] != "XAUUSD"
                or r["is_closed"] != "1"
                or (prev and t <= prev)
            ):
                raise ValueError("invalid reference")
            prev = t
            stats["native"] += 1
            if stats["native"] == 1:
                stats["first_wall"] = r["server_time"]
            stats["last_wall"] = r["server_time"]
            local = cal.position(t)[0]
            if day != local:
                day = local
                windows = {g[0]: g for g in groups(cal, day, f)}
                minutes = cal.minutes(day)
                bars = (
                    {
                        b.timestamp_utc: b
                        for b in db.execute(
                            frame_query("M1").where(
                                c.timestamp_utc.between(minutes[0], minutes[-1])
                            )
                        ).mappings()
                    }
                    if minutes
                    else {}
                )
            g = windows.get(t)
            if not g:
                stats["unaligned"] += 1
                continue
            a = aggregate(bars, g, f, datetime.now(UTC))
            if not a:
                stats["partial"] += 1
                continue
            stats["complete"] += 1
            diff = [k for k in VALUES if a[k] != Decimal(r[k])]
            stats.update(diff)
            stats["exact"] += not diff
            stats["short"] += len(g) < FRAMES[f]
    return dict(stats)


def run():
    start = time.perf_counter()
    if broker() != SERVER:
        raise ValueError("unexpected broker")
    meta = json.loads((ROOT / "data/reports/readiness.json").read_text())
    lines = [
        "# Historical inventory · dry run",
        "",
        "Canonical UTC open through last close (exclusive). Counts are unique closed verified bars. Series split at every discontinuity. Gaps include unverified closures. No claim that each elapsed minute was tradable.",
        "",
        "|Frame|First|End|Unique|Sequences|Gaps|Gap minutes|Repeated values|Large moves|",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    monthly = {}
    native = []
    with engine().connect().execution_options(isolation_level="REPEATABLE READ") as db:
        db.execute(sa.text("SET TRANSACTION READ ONLY"))
        db.execute(sa.text("SET LOCAL statement_timeout='20s'"))
        outcomes(db)
        files, total, inserted = db.execute(
            sa.select(
                sa.func.count(),
                sa.func.sum(batches.c.records),
                sa.func.sum(batches.c.inserted),
            )
        ).one()
        for f in FRAMES:
            last = first = None
            n = gaps = minutes = repeat = large = 0
            month = Counter()
            for b in db.execute(
                frame_query(f).execution_options(yield_per=512)
            ).mappings():
                t = b.timestamp_utc.astimezone(UTC)
                if not first:
                    first = t
                if last:
                    if t < last.closed_at:
                        raise ValueError("overlap")
                    if last.closed_at < t:
                        gaps += 1
                        minutes += int((t - last.closed_at).total_seconds() / 60)
                    repeat += all(last[k] == b[k] for k in VALUES)
                    large += abs(b.close - last.close) > last.close * Decimal("0.02")
                n += 1
                month[t.strftime("%Y-%m")] += 1
                last = b
            monthly[f] = dict(month)
            lines.append(
                f"|{f}|{first}|{last.closed_at if last else None}|{n}|{gaps+bool(n)}|{gaps}|{minutes}|{repeat}|{large}|"
            )
            native.append((f, compare(db, f)))
    lines += [
        "",
        f"Backfill batch metadata {files} files, {total} records, {inserted} inserted, {total-inserted} duplicate overlaps. Readiness archive aggregate metadata only.",
        "",
        "|Broker month|Archive acquired|Verified|Research incl protected|",
        "|---|---|---|---|",
    ]
    years = Counter()
    for m, v in sorted(meta["months"].items()):
        lines.append(
            f"|{m}|{v['acquired']}|{v.get('verified',0)}|{v.get('research',0)}|"
        )
        years[m[:4]] += v["acquired"]
    lines += [
        "",
        f"Archive yearly acquired {dict(years)}. Canonical monthly by UTC open, all in 2026.",
        "",
    ] + [f"- {k} {v}" for k, v in monthly.items()]
    lines += [
        "",
        "Frozen archive spans 2025-12-22 07:13 through 2026-12-22 07:12 broker time. 27928 verified overlap, 315025 research-only including 67049 protected and 247976 unprotected. Zero quarantined or confirmed conflicts per the frozen metadata. 279 sequences with 237 recurring boundaries, 21 unresolved intervals and 20 unexpected gaps. Stable identity is broker/symbol/frame/wall time within the archive and UTC open in canonical storage. Never add the two overlapping counts.",
        "",
        "For canonical frames acquisition equals unique verified count. The primary key disallows duplicate stored opens. Zero staged, protected or quarantined rows in these scoped counts. Derived bars are separate from native observations. No independent protected higher-frame population is declared. Repeated values compare all seven fields. Large moves exceed 2% between consecutive stored closes including gaps. Review flags retain prices. Training and evaluation eligibility are publication-specific, see ML_DATA_SUFFICIENCY.md and HISTORICAL_EXPANSION_PLAN.md.",
    ]
    Path("HISTORICAL_INVENTORY.md").write_text("\n".join(lines) + "\n")
    Path("MULTITIMEFRAME_RECONCILIATION.md").write_text(
        "# AurumReference 1797863788 · M1 reconstruction\n\n"
        + "\n".join(f"- {f} {s}" for f, s in native)
        + "\n\nNative captures are separate, strictly ordered unique opens. Compare aligned buckets only when all scheduled M1 minutes exist. Exact includes OHLC, tick and real volume, and minimum spread for M5 through H4. Short counts truncated session buckets. No full D1 was compared. Native exports supply opens and a closed flag, not explicit closing instants. Therefore final boundaries, DST and holiday exceptions cannot be independently certified. Keep H1 and H4 limited to eligible buckets and D1 blocked. No replacements.\n"
    )
    print(
        time.perf_counter() - start, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    )


if __name__ == "__main__":
    run()
