"""Sparse, explicit observation streams. Never infer intervening transitions."""

from datetime import datetime, UTC
import hashlib, json, sqlite3
from ..storage import ROOT
from .scoring import OK, BLOCK
from .registry import P


def digest(data: object) -> str:
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def advance(prev: dict | None, row: dict, stamp: int, step: int) -> dict:
    active = ("Developing", "Awaiting confirmation", OK)
    out = dict(
        row, at=stamp, first=None, confirmed=None, invalidated=None, expired=None
    )
    if (
        prev
        and prev["status"] in active
        and not (prev["linked"] and row["linked"] and prev["linked"] != row["linked"])
        and row["status"] not in (BLOCK, "Unavailable")
    ):
        out.update(
            first=prev["first"],
            confirmed=prev["confirmed"],
            invalidation=prev["invalidation"],
            boundary=prev["boundary"],
        )
        if row["side"] * (row["reference"] - prev["invalidation"]) <= 0:
            out.update(
                status="Invalidated",
                scenario=None,
                explanation="Close breached the recorded invalidation boundary.",
            )
        elif stamp >= prev["first"] + P.horizon * step:
            out.update(
                status="Expired",
                expired=stamp,
                scenario=None,
                explanation="Observation horizon elapsed.",
            )
        elif row["status"] == OK and prev["confirmed"]:
            out.update(scenario=prev["scenario"])
        elif row["status"] == OK:
            out.update(invalidation=row["invalidation"], boundary=row["boundary"])
    if out["status"] in active:
        out["first"] = out["first"] or stamp
    if out["status"] == OK:
        out["confirmed"] = out["confirmed"] or stamp
    if out["status"] == "Invalidated":
        out["invalidated"] = stamp
    out["setup"] = (
        digest([row["version"], row["id"], row["side"], out["first"]])
        if out["first"]
        else None
    )
    return out


def ledger(
    stream: str,
    stamp: int,
    step: int,
    rows: list,
    meta: dict,
    record: bool,
    path=ROOT / "data" / "strategies.sqlite",
) -> list:
    if not record and not path.exists():
        return []
    path.parent.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(path)
    try:
        with db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS scans(stream TEXT,stamp INTEGER,payload TEXT,PRIMARY KEY(stream,stamp))"
            )
            for op in ("UPDATE", "DELETE"):
                db.execute(
                    f"CREATE TRIGGER IF NOT EXISTS block_{op} BEFORE {op} ON scans BEGIN SELECT RAISE(ABORT,'immutable'); END"
                )
            if record:
                db.execute("BEGIN IMMEDIATE")
            history = [
                json.loads(r[0])
                for r in db.execute(
                    "SELECT payload FROM scans WHERE stream=? AND stamp<=? ORDER BY stamp DESC LIMIT 32",
                    (stream, stamp),
                )
            ]
            if record:
                last = db.execute(
                    "SELECT max(stamp) FROM scans WHERE stream=?", (stream,)
                ).fetchone()[0]
                if last and last > stamp:
                    raise ValueError("Chronological stream only")
                if last == stamp:
                    if meta["fingerprint"] != history[0]["fingerprint"]:
                        raise ValueError("Observation changed")
                    return history
                prev = (
                    {(r["id"], r["side"]): r for r in history[0]["rows"]}
                    if history
                    else {}
                )
                events = [
                    advance(prev.get((r["id"], r["side"])), r, stamp, step)
                    for r in rows
                ]
                for event in events:
                    if event["setup"]:
                        event["setup"] = digest([stream, event["setup"]])
                entry = dict(
                    meta,
                    available=datetime.now(UTC).timestamp(),
                    stamp=stamp,
                    rows=events,
                )
                db.execute(
                    "INSERT INTO scans VALUES(?,?,?)",
                    (stream, stamp, json.dumps(entry, allow_nan=False)),
                )
                history.insert(0, entry)
            return history
    finally:
        db.close()
