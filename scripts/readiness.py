"""Mechanical reconciliation only. Default to rollback, publish after commit."""
import argparse
import hashlib
import json
import os
from collections import Counter, defaultdict
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import sqlalchemy as sa

from backend.app.history_policy import VERSION, SERVER, FIRST, STOP, SPLIT, END, ZONE, candidate, gap
from backend.app.ingest import VALUES, broker, parse, persist, scope
from backend.app.native import parse_native
from backend.app.sessions import calendar, utc, MIN
from backend.app.storage import ROOT, engine, backfill, batches, candles, imports


def fields(row) -> tuple:
    return tuple(Decimal(row[k]) for k in VALUES)


def sources(db, folder: Path) -> dict:
    """Reparse immutable inputs, indexing by original file and broker minute."""
    verified = {}
    for batch in db.execute(sa.select(batches)):
        name = batch.filename
        if not name.startswith("MetaQuotes-Demo_XAUUSD_M1_") or Path(name).name != name:
            continue
        raw = (folder / "backfill" / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != batch.digest:
            raise ValueError("Checkpoint digest mismatch")
        rows = parse_native(raw, server=SERVER, symbol="XAUUSD", frame="M1")
        if len(rows) != batch.records:
            raise ValueError("Checkpoint size mismatch")
        verified[batch.digest] = {r["broker_time"]: tuple(r[k] for k in VALUES) for r in rows}
    return verified


def audit(db, folder: Path) -> dict:
    cal = calendar()
    now = datetime.now(UTC)
    if broker() != SERVER or cal.zone.key != ZONE.key:
        raise ValueError("Unexpected configuration")
    db.execute(sa.text("select pg_advisory_xact_lock(hashtext('aurum-backfill'))"))
    originals = sources(db, folder)
    ref = (folder / "reference_M1_1797863788.csv").read_bytes()
    reference = {r["timestamp_utc"]: r for r in parse(ref.decode("utf-8-sig"), cal, now, False)}
    canonical = {utc(r.timestamp_utc): r for r in db.execute(
        sa.select(candles).where(scope("M1"), candles.c.timestamp_utc >= candidate(FIRST),
                                 candles.c.timestamp_utc < candidate(STOP-MIN)+MIN)
    ).mappings()}
    counts = Counter(verified=0, research=0, quarantined=0, protected=0)
    months = defaultdict(Counter)
    gaps, quarantine, additions = [], [], []
    seal = hashlib.sha256()
    previous = None
    covered = set()
    c = backfill.c
    query = sa.select(backfill).where(c.broker == SERVER, c.symbol == "XAUUSD",
        c.broker_time >= FIRST, c.broker_time < STOP).order_by(c.broker_time)
    for row in db.execution_options(stream_results=True).execute(query):
        w = row.broker_time
        if previous and w-previous > MIN:
            gaps.append(gap(previous, w))
        previous = w
        protected = SPLIT <= w < END
        month = months[w.strftime("%Y-%m")]
        month["acquired"] += 1
        if protected:
            counts["protected"] += 1
            seal.update((json.dumps([w.isoformat(), row.payload], sort_keys=True) + "\n").encode())
        try:
            t = candidate(w)
            values = fields(row.payload)
            if originals.get(row.source_hash, {}).get(w) != values:
                raise ValueError("Source mismatch")
            if t in covered:
                raise ValueError("Duplicate UTC")
            covered.add(t)
            if t in reference and fields(reference[t]) != values:
                raise ValueError("Reference conflict")
            category = "research"
            if t in canonical:
                old = canonical[t]
                if (fields(old) != values or old.data_source != "mt5"
                        or utc(old.closed_at) != t+MIN or old.symbol != "XAUUSD"):
                    raise ValueError("Canonical conflict")
                category = "verified"
            elif not protected and t in reference and w >= datetime(2026, 11, 23):
                additions.append(reference[t])
                category = "verified"
        except (ValueError, KeyError, InvalidOperation, TypeError):
            category = "quarantined"
            quarantine.append(w.isoformat())
        counts[category] += 1
        month[category] += 1
    db.execution_options(stream_results=False)
    if (previous != STOP-MIN or candidate(FIRST) not in covered
            or counts["protected"] != 67049):
        raise ValueError("Snapshot bounds changed")
    expected = "ae93cadb3153ae24e8481bfa3c55bf88cb747be856c20b443e51dbdda8e0cb9b"
    sealed = ROOT / "data/holdout/july-september-2026.broker.jsonl"
    if seal.hexdigest() != expected or hashlib.sha256(sealed.read_bytes()).hexdigest() != expected:
        raise ValueError("Holdout integrity changed")
    inserted = persist(db, additions, cal, now, False) if additions else 0
    digest = hashlib.sha256(ref).hexdigest()
    if inserted:
        db.execute(imports.insert().values(broker=SERVER, is_synthetic=False,
            event_time=now, filename=VERSION+"-"+digest, status="accepted",
            inserted=inserted, duplicates=0))
    return dict(policy=VERSION, audited=now.isoformat(), first=FIRST.isoformat(),
        last=previous.isoformat(), acquired=sum(m["acquired"] for m in months.values()),
        **counts, promoted=inserted, months=months, gaps=gaps, quarantine=quarantine,
        reference_sha256=digest, sources=sorted(originals))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--apply", action="store_true")
    apply = cli.parse_args().apply
    with engine().begin() as conn:
        result = audit(conn, Path(os.environ["MT5_DIR"]))
        if not apply:
            conn.rollback()
    if apply:
        path = ROOT / "data/reports/readiness.json"
        path.parent.mkdir(exist_ok=True, parents=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(result, indent=2))
        temp.replace(path)
    print({k:v for k,v in result.items() if isinstance(v, int)})
    print(Counter(g["category"] for g in result["gaps"]))
