"""Read existing timing evidence. No forecasts, outcomes or private payloads."""

import time, shutil, os
from datetime import UTC, datetime
from collections import Counter
from pathlib import Path
import sqlalchemy as sa
from .runtime import BASE, BACK, ROOT, command, event, write, read
from .costs import diagnostic
from ..storage import engine, quotes, candles
from ..ingest import scope, broker
from ..sessions import calendar
from ..quality import health
from ..ml.forward84 import dashboard
from ..ml.reliability82 import MONITOR, read_lines, stats


def breakdown(rows: list, stages: list) -> dict:
    by = {a["end"]: a for a in stages}
    samples = []
    for r in rows:
        a = by.get(r.reference, {})
        samples.append(
            dict(
                close=r.reference,
                reason=r.reason,
                export=a.get("export_s"),
                ingestion=a.get("ingestion_s"),
                worker=a.get("worker_s"),
                queue=a.get("queue_s"),
                feature=a.get("feature_s"),
                available=a.get("total_s"),
                issued=r.issued - r.reference if not r.reason else None,
                after_features=(
                    r.issued - a["available"] if a and not r.reason else None
                ),
                outcome_delay=r.recorded - r.due if r.recorded else None,
            )
        )
    groups = {}
    for key in (
        "export",
        "ingestion",
        "worker",
        "queue",
        "feature",
        "available",
        "issued",
        "after_features",
        "outcome_delay",
    ):
        values = [x[key] for x in samples if x[key] != None]
        if values:
            groups[key] = stats(values)
    return dict(
        seconds=groups,
        recent=samples[:8],
        late_causes=dict(
            Counter(
                (
                    "ingestion over 120s"
                    if (x["ingestion"] or 0) > 120
                    else (
                        "feature queue over 120s"
                        if (x["queue"] or 0) > 120
                        else "unattributed"
                    )
                )
                for x in samples
                if x["reason"] == "LATE"
            )
        ),
    )


def database() -> dict:
    with engine().connect() as db:
        size, connections, skew = db.execute(
            sa.text(
                "select pg_database_size(current_database()),count(*),extract(epoch from clock_timestamp()) from pg_stat_activity where datname=current_database()"
            )
        ).one()
        q = (
            db.execute(sa.select(quotes).where(quotes.c.broker == broker()))
            .mappings()
            .first()
        )
        c = candles.c
        bars = db.execute(
            sa.select(c.closed_at, c.ingestion_time)
            .where(scope("M1"))
            .order_by(c.timestamp_utc.desc())
            .limit(61)
        ).all()
        rows = db.execute(
            sa.text(
                "select reference,issued,reason,due,recorded from shadow_panel left join shadow_result using(experiment,reference) where experiment='S8.4.1' order by reference desc limit 500"
            )
        ).all()
    now = datetime.now(UTC)
    f = health(q, now, calendar())
    if f["tick_time"]:
        f["tick_time"] = f["tick_time"].isoformat()
    if f["status"] == "MARKET CLOSED":
        f["status"] = "Scheduled closure · template only"
    f.update(
        latest_close=bars[0][0].isoformat() if bars else None,
        ingestion_s=(bars[0][1] - bars[0][0]).total_seconds() if bars else None,
        gap_intervals=sum(
            (a[0] - b[0]).total_seconds() > 60 for a, b in zip(bars, bars[1:])
        ),
        heartbeat=q["heartbeat"].isoformat() if q and q["heartbeat"] else None,
    )
    d = dashboard()
    forward = {
        k: d.get(k)
        for k in "version protocol issuer review collector opportunities issued forecasts outcomes reasons coverage latency".split()
    }
    resolved = (d.get("outcomes") or {}).get("RESOLVED", 0)
    forward.update(
        resolution=resolved / d["issued"] if d.get("issued") else None,
        next_review=next((n for n in (50, 100, 250, 500) if n > resolved), None),
    )
    return dict(
        postgres="HEALTHY",
        database_MB=size / 1e6,
        connections=connections,
        clock_delta_s=round(now.timestamp() - float(skew), 3),
        feed=f,
        forward=forward,
        timing=breakdown(rows, read_lines(MONITOR / "stages.jsonl")),
    )


def resources():
    result = []
    for line in command("ps", "-Ao", "pid,pcpu,rss,etime,command").splitlines():
        parts = line.split(None, 4)
        if len(parts) < 5:
            continue
        for label in [
            "scripts.ops12",
            "backend.app.ops.web",
            "scripts.forward81",
            "scripts.shadow84",
            "scripts.observe82",
            "scripts.review84",
            "backend.app.worker",
            "uvicorn backend.app.main",
            "frontend/node_modules/.bin/vite",
        ]:
            if label == "backend.app.ops.web" and "--port 8120" not in parts[4]:
                continue
            if label == "scripts.ops12" and "scripts.ops12 guardian" not in parts[4]:
                continue
            if label in parts[4] and (
                "python" in parts[4].split()[0] or "node" in parts[4].split()[0]
            ):
                result.append(
                    dict(
                        component=label,
                        pid=int(parts[0]),
                        cpu_pct=float(parts[1]),
                        rss_MB=int(parts[2]) / 1024,
                        uptime=parts[3],
                    )
                )
                break
    return result


def sample(restarts: dict) -> dict:
    x = dict(
        at=time.time(),
        version="12.0",
        disk_GB=round(shutil.disk_usage(ROOT).free / 1e9, 2),
        logs_bytes=sum(p.stat().st_size for p in BASE.glob("events.log*")),
        restarts=restarts,
        diagnostic=diagnostic(),
        backups=[read(p) for p in sorted(BACK.glob("*.json"))[-10:]],
        postgres="UNKNOWN",
        docker="UNKNOWN",
    )
    for k, fn in [
        ("processes", resources),
        ("git", lambda: command("git", "rev-parse", "--short", "HEAD")),
        (
            "docker",
            lambda: (
                "HEALTHY"
                if "postgres"
                in command(
                    "docker", "compose", "ps", "--services", "--status", "running"
                ).split()
                else "OFFLINE"
            ),
        ),
        ("memory", lambda: command("memory_pressure").splitlines()[-1]),
    ]:
        try:
            x[k] = fn()
        except Exception:
            x[k] = "UNKNOWN"
    try:
        x.update(database())
    except Exception as exc:
        x.update(postgres="UNKNOWN", error=type(exc).__name__)
    x["sample_ms"] = round((time.time() - x["at"]) * 1000, 1)
    x["at"] = time.time()
    return x


def track(x, previous):
    now = x["at"]
    f = x.get("forward", {})
    feed = x.get("feed", {})
    files = Path(os.environ.get("MT5_DIR", "")) / "quote.csv"
    try:
        modified = files.stat().st_mtime
        age = time.time() - modified
    except OSError:
        age = None
    x["export_age_s"] = age
    issues = {
        "database": x["postgres"] != "HEALTHY",
        "docker": x["docker"] != "HEALTHY",
        "storage": x["disk_GB"] < 5,
        "exporter": age is None or not 0 <= age <= 15,
        "feed": feed.get("status") not in ("LIVE", "Scheduled closure · template only"),
        "ingestion": not (f.get("collector") or {}).get("worker"),
        "collector": not (f.get("collector") or {}).get("collector"),
        "issuer": f.get("issuer") != "online",
        "review": f.get("review") != "online",
        "latency": (feed.get("ingestion_s") or 0) > 10,
        "backup": (x["backups"] or [{}])[-1].get("status") == "FAILED",
    }
    if feed.get("status") == "Scheduled closure · template only":
        issues["unverified_session"] = True
    prior = previous.get("issues", {})
    x["issues"] = {k: prior.get(k, now) for k, v in issues.items() if v}
    for k in x["issues"].keys() - prior.keys():
        event(k, "opened", "unavailable or threshold")
    for k in prior.keys() - x["issues"].keys():
        event(k, "restored", recovered=True, duration=now - prior[k])
    old = previous.get("forward", {})
    if old and f:
        if f["reasons"] != old.get("reasons"):
            event("issuer", "opportunity exception", "protocol")
        if f["next_review"] != old.get("next_review"):
            event("review", "milestone")
    if previous and now - previous["at"] > 50:
        event("monitor", "observation gap", "unknown", duration=now - previous["at"])
    x["state"] = "DEGRADED" if x["issues"] else "HEALTHY"
    return x
