"""Native MT5 M1 archive. A wall clock is never a UTC instant by default."""

import csv
import hashlib
import io
import json
import os
import re
from datetime import datetime, UTC
from pathlib import Path

import sqlalchemy as sa
from fastapi import APIRouter, HTTPException
from .ingest import broker, money, VALUES, persist
from .sessions import calendar, MIN, server_time, utc
from .storage import engine, native, imports, candles
from .diagnostics import consensus

HEADER = "<DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> <TICKVOL> <VOL> <SPREAD>".split()
FORMAT = "%Y.%m.%d %H:%M:%S"
router = APIRouter()


def parse_native(raw: bytes, *, server: str, symbol: str, frame: str) -> list[dict]:
    """Validate explicit metadata and all values before starting a transaction."""
    if server != broker() or symbol != "XAUUSD" or frame != "M1":
        raise ValueError("Expected configured server and XAUUSD M1")
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    reader = csv.reader(io.StringIO(raw.decode(encoding)), delimiter="\t", strict=True)
    if next(reader, None) != HEADER:
        raise ValueError("Incorrect native MT5 header")
    digest = hashlib.sha256(raw).hexdigest()
    rows = []
    for n, fields in enumerate(reader, 2):
        try:
            day, clock, o, h, l, c, ticks, real, spread = fields
            label = day + " " + clock
            wall = datetime.strptime(label, FORMAT)
            if (
                wall.strftime(FORMAT) != label
                or wall.second
                or not 1970 <= wall.year <= 2100
            ):
                raise ValueError("Incorrect M1 timestamp")
            if rows and wall <= rows[-1]["broker_time"]:
                raise ValueError("Duplicate or non-increasing timestamp")
            prices = [money(v) for v in (o, h, l, c)]
            a, b, d, e = prices
            if not d <= min(a, e) <= max(a, e) <= b:
                raise ValueError("Invalid OHLC bounds")
            sizes = [ticks, real, spread]
            if not all(re.fullmatch("[0-9]{1,15}", v) for v in sizes):
                raise ValueError("Invalid volume or spread")
            rows.append(
                dict(
                    broker=server,
                    symbol=symbol,
                    timeframe=frame,
                    broker_time=wall,
                    file_sha256=digest,
                    source_row=n,
                    **dict(zip(VALUES, prices + list(map(int, sizes)), strict=True)),
                )
            )
        except ValueError as error:
            raise ValueError(f"Native row {n}: {error}") from None
    if not rows:
        raise ValueError("No native candles")
    return rows


def scope() -> sa.ColumnElement:
    return sa.and_(
        native.c.broker == broker(),
        native.c.symbol == "XAUUSD",
        native.c.timeframe == "M1",
    )


def stage(path: Path, *, server: str, symbol: str, frame: str) -> dict:
    rows = parse_native(path.read_bytes(), server=server, symbol=symbol, frame=frame)
    with engine().begin() as db:
        if db.dialect.name == "postgresql":
            db.execute(
                sa.text("select pg_advisory_xact_lock(hashtext(:name))"),
                {"name": server},
            )
        q = sa.select(native).where(
            scope(),
            native.c.broker_time.between(
                rows[0]["broker_time"], rows[-1]["broker_time"]
            ),
        )
        existing = {r.broker_time: r for r in db.execute(q).mappings()}
        fresh = []
        for r in rows:
            previous = existing.get(r["broker_time"])
            if previous is None:
                fresh.append(r)
            elif any(previous[k] != r[k] for k in VALUES):
                raise ValueError(
                    f"Conflicting native row {r['source_row']}. Archive unchanged."
                )
        if fresh:
            db.execute(native.insert(), fresh)
        db.execute(
            imports.insert().values(
                broker=server,
                is_synthetic=False,
                event_time=datetime.now(UTC),
                filename=path.name,
                status="native staged",
                inserted=len(fresh),
                duplicates=len(rows) - len(fresh),
            )
        )
    return dict(
        file=path.name,
        sha256=rows[0]["file_sha256"],
        records=len(rows),
        added=len(fresh),
        repeated=len(rows) - len(fresh),
    )


def promote(
    evidence: dict,
    *,
    diagnostics: list[dict] | None = None,
    original: list[dict] | None = None,
) -> int:
    """Operator-confirmed historical profile and closed range, tied to one export."""
    if bool(evidence.get("diagnostic_review")) != (diagnostics is not None):
        raise ValueError("Diagnostic review requires validated samples")
    cal = calendar()
    if (
        evidence["server"] != broker()
        or evidence["zone"] != cal.zone.key
        or evidence["sessions"] != json.loads(os.environ["SESSION_JSON"])
        or not all(
            isinstance(evidence[k], str) and evidence[k].strip()
            for k in ("timezone_reference", "session_reference", "closure_reference")
        )
    ):
        raise ValueError("Missing or mismatched historical evidence")
    start = datetime.strptime(evidence["from"], FORMAT)
    stop = datetime.strptime(evidence["closed_before"], FORMAT)
    if start.second or stop.second or start >= stop:
        raise ValueError("Invalid verified window")
    now = datetime.now(UTC)
    match = sa.and_(
        scope(),
        native.c.file_sha256 == evidence["sha256"],
        native.c.broker_time >= start,
        native.c.broker_time < stop,
    )
    with engine().begin() as db:
        q = (
            sa.select(native)
            .where(match)
            .order_by(native.c.broker_time)
            .with_for_update()
        )
        rows = []
        updates = []
        source = list(db.execute(q).mappings())
        correction = None
        if diagnostics is not None:
            if (
                not original
                or len(original) != len(source)
                or any(
                    r[k] != raw[k]
                    for r, raw in zip(source, original)
                    for k in ["broker_time", "file_sha256", *VALUES]
                )
            ):
                raise ValueError("Staged records differ from original")
            correction = consensus(diagnostics, source[-1])
            if correction["broker_time"] + MIN != stop:
                raise ValueError("Incorrect correction window")
        for r in source:
            t = server_time(r.broker_time.strftime(FORMAT), cal.zone)
            if t + MIN > now or not cal.active(t):
                raise ValueError("Incomplete or out-of-session bar")
            if r.verified_utc:
                if utc(r.verified_utc) != t:
                    raise ValueError("Conflicting UTC mapping")
                continue
            values = (
                correction
                if correction and r.broker_time == correction["broker_time"]
                else r
            )
            rows.append(
                dict(
                    broker=broker(),
                    symbol="XAUUSD",
                    timeframe="M1",
                    timestamp_utc=t,
                    closed_at=t + MIN,
                    is_closed=True,
                    is_synthetic=False,
                    ingestion_time=now,
                    data_source="mt5",
                    **{k: values[k] for k in VALUES},
                )
            )
            updates.append(dict(wall=r.broker_time, instant=t))
        if not db.scalar(sa.select(sa.func.count()).select_from(native).where(match)):
            raise ValueError("No matching archive rows")
        if not rows:
            return 0
        count = persist(db, rows, cal, now, False)
        db.execute(
            native.update()
            .where(match, native.c.broker_time == sa.bindparam("wall"))
            .values(
                verified_utc=sa.bindparam("instant"), verification=json.dumps(evidence)
            ),
            updates,
        )
        db.execute(
            imports.insert().values(
                broker=broker(),
                is_synthetic=False,
                event_time=now,
                filename=evidence["sha256"],
                status="native verified",
                inserted=count,
                duplicates=len(rows) - count,
            )
        )
        return count


def reconciliation(rows: list[dict]) -> dict:
    """Coverage is a wall-clock density until a historical session calendar is verified."""
    gaps = []
    for left, right in zip(rows, rows[1:]):
        a, b = left["broker_time"], right["broker_time"]
        missing = (b - a) // MIN - 1
        if missing:
            gaps.append(
                dict(
                    previous=str(a),
                    following=str(b),
                    minutes=missing,
                    pattern=(
                        "Friday to Monday"
                        if a.weekday() == 4 and b.weekday() == 0
                        else "Overnight" if a.date() != b.date() else "Intraday"
                    ),
                    classification="Unverified gap",
                )
            )
    total = len(rows)
    absent = sum(g["minutes"] for g in gaps)
    verified = sum(r["verified_utc"] is not None for r in rows)
    covered = None
    if verified == total and rows[-1].get("verification"):
        proof = json.loads(rows[-1]["verification"])
        if proof.get("diagnostic_review") and rows[0]["file_sha256"] == proof["sha256"]:
            covered = review_gaps(gaps, total)
    return dict(
        server=broker(),
        symbol="XAUUSD",
        frame="M1",
        records=total,
        verified=verified,
        staged=total - verified,
        first=str(rows[0]["broker_time"]),
        last=str(rows[-1]["broker_time"]),
        tail_verified=rows[-1]["verified_utc"] is not None,
        high=float(max(r["high"] for r in rows)),
        low=float(min(r["low"] for r in rows)),
        missing_wall_minutes=absent,
        wall_minutes=absent + total,
        wall_density=round(100 * total / (total + absent), 3),
        gaps=gaps,
        live=False,
        session_coverage=covered,
    )


def review_gaps(gaps: list[dict], total: int) -> dict:
    """Decompose the reviewed 2026 export by observed weekday trading windows."""
    closed = weekend = unresolved = 0
    for gap in gaps:
        start = datetime.fromisoformat(gap["previous"])
        counts = [0, 0, 0]
        for i in range(1, gap["minutes"] + 1):
            t = start + i * MIN
            counts[0 if t.weekday() >= 5 else 1 if t.hour == 23 else 2] += 1
        w, c, u = counts
        weekend += w
        closed += c
        unresolved += u
        parts = [f"{c} scheduled", f"{u} unresolved"]
        if w:
            parts.insert(0, f"{w} weekend")
        if start.date().isoformat() in ("2026-11-26", "2026-11-27"):
            parts.append("possible holiday hours")
        gap.update(
            classification=" · ".join(parts), weekend=w, scheduled=c, unresolved=u
        )
    return dict(
        weekend=weekend,
        scheduled=closed,
        unresolved=unresolved,
        expected=total + unresolved,
        percent=round(100 * total / (total + unresolved), 3),
    )


def archive() -> list[dict]:
    with engine().connect() as db:
        return list(
            db.execute(
                sa.select(native).where(scope()).order_by(native.c.broker_time)
            ).mappings()
        )


@router.get("/api/native")
def preview_native() -> dict:
    try:
        rows = archive()
    except ValueError:
        raise HTTPException(503, "Database or broker not configured") from None
    if not rows:
        raise HTTPException(404, "Connected · No native history for this server")
    summary = reconciliation(rows)
    if summary["session_coverage"]:
        with engine().connect() as db:
            c = candles.c
            where = sa.and_(
                c.broker == broker(),
                c.is_synthetic.is_(False),
                c.timestamp_utc >= rows[0]["verified_utc"],
                c.closed_at <= rows[-1]["verified_utc"] + MIN,
            )
            counts = dict(
                db.execute(
                    sa.select(c.timeframe, sa.func.count())
                    .where(where)
                    .group_by(c.timeframe)
                ).all()
            )
            tail = (
                db.execute(
                    sa.select(candles).where(
                        where,
                        c.timeframe == "M1",
                        c.timestamp_utc == rows[-1]["verified_utc"],
                    )
                )
                .mappings()
                .one()
            )
            summary["frames"] = {
                f: counts.get(f, 0) for f in ("M1", "M5", "M15", "H1", "H4", "D1")
            }
            summary["correction"] = {
                "original": float(rows[-1]["close"]),
                "completed": float(tail["close"]),
                "ticks": tail["tick_volume"],
            }
            rows[-1] = dict(rows[-1], **{k: tail[k] for k in VALUES})
    return dict(
        summary,
        bars=[
            dict(
                brokerTime=str(r["broker_time"]), **{k: float(r[k]) for k in VALUES[:4]}
            )
            for r in rows
        ],
    )
