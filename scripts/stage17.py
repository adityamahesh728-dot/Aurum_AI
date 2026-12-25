"""Separate, content-addressed native observation ledger. No promotion path."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
import argparse, csv, hashlib, io, json, os, re, sqlite3
from collections import Counter
from backend.app.storage import ROOT
from backend.app.history_policy import SPLIT, END, SERVER
from backend.app.sessions import FRAMES

FIELDS = "broker symbol frame server_time open high low close tick_volume real_volume spread closed".split()
EPOCH = datetime(1970, 1, 1)


def bounds(name: str):
    m = re.fullmatch(r"MQ17_(M1|M5|M15|H1|H4|D1)_(\d{1,10})_(\d{1,10})\.tsv", name)
    if not m:
        raise ValueError("filename")
    f, a, b = m.groups()
    start, stop = (EPOCH + timedelta(seconds=int(t)) for t in (a, b))
    if (
        not timedelta(0) < stop - start <= timedelta(days=7)
        or start < END
        and stop > SPLIT
    ):
        raise ValueError("invalid or protected batch")
    return f, start, stop


def payload(row: list[str]):
    if len(row) != 12 or row[-1] != "1":
        raise ValueError("incomplete")
    vals = row[4:11]
    if not all(re.fullmatch(r"\d{1,10}(?:\.\d{1,6})?", n) for n in vals[:4]) or not all(
        re.fullmatch(r"\d{1,18}", n) for n in vals[4:]
    ):
        raise ValueError("invalid number")
    o, h, l, c = map(Decimal, vals[:4])
    if not 0 < l <= min(o, c) <= max(o, c) <= h:
        raise ValueError("invalid envelope")
    return tuple(map(Decimal, vals))


def stage(db: sqlite3.Connection, path: Path, *, apply=False):
    frame, start, stop = bounds(path.name)
    if path.is_symlink() or path.stat().st_size > 3000000:
        raise ValueError("invalid source")
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    source = csv.reader(io.StringIO(raw.decode("utf-8-sig")), delimiter="\t")
    if next(source, None) != FIELDS:
        raise ValueError("header")
    span = timedelta(minutes=FRAMES[frame])
    # Conservative broker wall upper bound. No UTC assignment.
    upper = datetime.now(UTC).replace(tzinfo=None)
    stats = Counter()
    prev = prior = None
    db.execute("BEGIN IMMEDIATE" if apply else "BEGIN")
    try:
        db.execute(
            "create table if not exists receipts(sha text primary key, filename text unique, received text, original blob)"
        )
        db.execute(
            "create table if not exists native(frame text, wall text, sha text, fields text, primary key(frame,wall))"
        )
        if db.execute(
            "select 1 from receipts where sha=? and filename=?", (sha, path.name)
        ).fetchone():
            return dict(checkpoint=1)
        if db.execute(
            "select 1 from receipts where filename=?", (path.name,)
        ).fetchone():
            raise ValueError("changed checkpoint")
        for row in source:
            if row[:3] != [SERVER, "XAUUSD", frame]:
                raise ValueError("source")
            v = payload(row)
            t = datetime.strptime(row[3], "%Y.%m.%d %H:%M:%S")
            if not start <= t or t + span > min(stop, upper) or (t - EPOCH) % span:
                raise ValueError("time")
            if prev is None:
                stats["leading_unobserved_minutes"] = int(
                    (t - start).total_seconds() / 60
                )
            if prev is not None:
                if t <= prev:
                    raise ValueError("duplicate or regression")
                stats["gaps"] += t > prev + span
                stats["repeat"] += prior == v
                stats["extreme"] += abs(v[3] - prior[3]) > prior[3] * Decimal(".02")
            prev, prior = t, v
            key = frame, t.isoformat()
            known = db.execute(
                "select fields from native where frame=? and wall=?", key
            ).fetchone()
            if known:
                if tuple(map(Decimal, json.loads(known[0]))) != v:
                    raise ValueError("conflict")
                stats["duplicates"] += 1
            else:
                db.execute(
                    "insert into native values(?,?,?,?)",
                    (*key, sha, json.dumps(row[4:11])),
                )
                stats["new"] += 1
        if prev is None:
            raise ValueError("empty")
        stats["trailing_unobserved_minutes"] = int(
            (stop - prev - span).total_seconds() / 60
        )
        db.execute(
            "insert into receipts values(?,?,?,?)",
            (sha, path.name, datetime.now(UTC).isoformat(), raw),
        )
        if apply:
            db.commit()
        return dict(stats)
    finally:
        if db.in_transaction:
            db.rollback()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", action="store_true")
    parser.add_argument("--limit", type=int, default=12)
    args = parser.parse_args()
    if not 1 <= args.limit <= 260:
        parser.error("limit 1..260")
    os.umask(0o077)
    folder = Path(os.environ["MT5_DIR"]).expanduser() / "history17"
    store = ROOT / "data/history17.sqlite"
    if not args.stage and not store.exists():
        db = sqlite3.connect(":memory:")
    else:
        db = sqlite3.connect(store)
    count = 0
    for path in sorted(folder.glob("MQ17_*.tsv"), reverse=True):
        report = stage(db, path, apply=args.stage)
        if "checkpoint" in report:
            continue
        print(path.name, report)
        count += 1
        if count >= args.limit:
            break
    print("staged" if args.stage else "dry-run", count)
