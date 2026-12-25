"""Isolated local research issuer. No automatic fit, activation or execution."""

import fcntl, hashlib, json, math, pickle, sys, time
from datetime import UTC, datetime
from pathlib import Path
import numpy as np
import sqlalchemy as sa
from scipy.special import softmax
from backend.app.storage import ROOT as PROJECT, engine, candles, quotes
from backend.app.ingest import scope, broker
from backend.app.history_policy import SERVER
from backend.app.ml import shadow84 as s
from backend.app.ml.schema import digest
from backend.app.ml.feature_store import save, code_version
from backend.app.ml.reliability82 import read_lines, STREAM
from backend.app.ml.eligibility import RIGHT_TS, guard, sequences
from backend.app.ml.context import extract
from scripts import baselines81 as b
from scripts.reliability83 import disagreement

FIT = "54ef83385c06d7f8958923a526fa68bd4c5022588ca0c352094473c334717984"


def utc(t):
    return datetime.fromtimestamp(t, UTC)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def clock(db):
    return float(db.scalar(sa.text("select extract(epoch from clock_timestamp())")))


def verified(key):
    data = (s.ROOT / (key + ".bin")).read_bytes()
    if sha(data) != key:
        raise ValueError("Artifact mismatch")
    return data


def protocol():
    fit = json.loads((s.ROOT / "fit.json").read_bytes())
    if digest(fit) != FIT or fit["code"] != code_version() or broker() != SERVER:
        raise ValueError("Frozen fit changed")
    header = json.loads(STREAM.open().readline())
    if header["protocol"]["code"] != fit["code"] or header["protocol"][
        "collector"
    ] != digest((PROJECT / "scripts/forward81.py").read_text()):
        raise ValueError("Collector mismatch")
    sources = {
        k: sha((PROJECT / k).read_bytes())
        for k in [
            "scripts/shadow84.py",
            "scripts/freeze84.py",
            "backend/app/ml/shadow84.py",
            "scripts/baselines81.py",
            "scripts/trees82.py",
            "scripts/reliability83.py",
            "migrations/versions/84a001_shadow.py",
        ]
    }
    from importlib.metadata import version

    return dict(
        libraries={k: version(k) for k in ("numpy", "pandas", "scipy", "scikit-learn")},
        fit=fit,
        sources=sources,
        collector=digest(header),
        rules=(PROJECT / "PROSPECTIVE_EXPERIMENT.md").read_text(),
        checkpoint="eef9820",
        deadline=120,
        target="direction_4",
        neutral=0.0005,
        labels=s.LABELS,
        mode="strict",
        schema="X7.1",
        version=s.VERSION,
        frame="M15",
        broker=SERVER,
        symbol="XAUUSD",
    )


def load_models(fit):
    if digest(fit) != FIT:
        raise ValueError("Untrusted model reference")
    result = {}
    for k in ("LR", "Extra-E", "Extra-G", "RF-G"):
        obj = pickle.loads(verified(fit["artifacts"][k]))
        if digest(obj[1]) != fit["preprocessing"][k]:
            raise ValueError("Preprocessing mismatch")
        result[k] = obj
    return result


def calculate(models, fit, x):
    probs = {"frequency": fit["freq"]}
    for k, (m, p, _) in models.items():
        z = b.transform([{"x": x}], p)
        if not np.isfinite(z).all():
            raise ValueError("Nonfinite feature")
        probs[k] = s.probabilities(
            (b.predict(z, m) if k == "LR" else m.predict_proba(z))[0]
        )
    probs["RF-T"] = s.probabilities(
        softmax(np.log(np.clip(probs["RF-G"], 1e-9, 1)) / fit["temperature"])
    )
    if set(probs) != set(s.MODELS):
        raise ValueError("Incomplete panel")
    return probs


def forecasts(models, fit, row, experiment):
    x = s.projected(row)
    p = calculate(models, fit, x)
    comparison = disagreement(list(p.values()))
    snap = digest(row)
    return {
        k: dict(
            id=digest([experiment, row["end"], k]),
            version=s.VERSION,
            model=k,
            hash=fit["artifacts"][k],
            snapshot=snap,
            features=digest(x),
            p=a,
            top=s.LABELS[a.index(max(a))],
            entropy=-sum(v * math.log(v) for v in a if v),
            disagreement=comparison,
        )
        for k, a in p.items()
    }


def feed(db, now):
    q = (
        db.execute(sa.select(quotes).where(quotes.c.broker == SERVER))
        .mappings()
        .first()
    )
    return bool(
        q
        and q.connected
        and all(
            t and 0 <= now - t.timestamp() <= age
            for t, age in [(q.heartbeat, 10), (q.received, 10), (q.tick_time, 15)]
        )
    )


def source(db, end):
    c = candles.c
    return sa.select(candles).where(
        scope("M15"),
        c.data_source == "mt5",
        c.timestamp_utc >= utc(RIGHT_TS),
        c.closed_at <= utc(end),
    )


def replay(db, row):
    end = row["end"]
    records = (
        db.execute(source(db, end).order_by(candles.c.timestamp_utc.desc()).limit(200))
        .mappings()
        .all()
    )
    bars = []
    for record in reversed(records):
        bar = dict(
            time=int(record.timestamp_utc.timestamp()),
            end=int(record.closed_at.timestamp()),
            spread=record.spread,
            tick_volume=record.tick_volume,
            **{k: float(record[k]) for k in ("open", "high", "low", "close")}
        )
        guard(dict(record, **bar))
        if bar["end"] - bar["time"] != 900:
            raise ValueError("Incomplete interval")
        bars.append(bar)
    group = sequences(bars)[-1]
    if (
        len(group) == 200
        or bars[-1]["end"] != end
        or bars[-1]["close"] != row["close"]
        or records[0].ingestion_time.timestamp() != row["ingested"]
    ):
        raise ValueError("Reference mismatch")
    if any(
        r.ingestion_time.timestamp() > row["arrival"] for r in records[: len(group)]
    ):
        raise ValueError("Later input")
    study = extract(group, "M15", "strict", SERVER, 0.01)
    if study.times[-1] != row["events"]:
        raise ValueError("Event drift")
    x = study.outputs[-1]
    if x.keys() != row["features"].keys():
        raise ValueError("Schema drift")
    for k, v in x.items():
        other = row["features"][k]
        if not (
            other == v
            if isinstance(v, str)
            else math.isclose(v, other, rel_tol=1e-8, abs_tol=1e-9)
        ):
            raise ValueError("Feature drift")


def insert_panel(db, e, t, reason, row=None, ps=None):
    db.execute(
        sa.text(
            """INSERT INTO shadow_panel(experiment,reference,reason,snapshot,forecasts)
    VALUES(:e,:t,:why,cast(:r as jsonb),cast(:p as jsonb)) ON CONFLICT DO NOTHING"""
        ),
        dict(
            e=e,
            t=t,
            why=reason,
            r=json.dumps(row, allow_nan=False) if row else None,
            p=json.dumps(ps, allow_nan=False) if ps else None,
        ),
    )


def issue(db, e, activated, fit, frozen):
    c = candles.c
    now = clock(db)
    q = (
        source(db, now)
        .with_only_columns(c.closed_at)
        .where(
            c.timestamp_utc >= utc(activated - 900),
            c.closed_at > utc(activated),
            sa.text(
                "NOT EXISTS (SELECT 1 FROM shadow_panel p WHERE p.experiment=:e AND p.reference=extract(epoch from candles.closed_at))"
            ),
        )
    )
    ends = list(db.scalars(q.order_by(c.timestamp_utc).limit(200), dict(e=e)))
    if not ends:
        return
    records = read_lines(STREAM)
    by_time = {r["end"]: r for r in records if "end" in r}
    for stamp in ends:
        t = int(stamp.timestamp())
        row = by_time.get(t)
        now = clock(db)
        if not row:
            if now > t + 120:
                insert_panel(db, e, t, "MISSED")
            continue
        why = s.reason(row, t, now, activated)
        if why:
            insert_panel(db, e, t, why)
            continue
        if not feed(db, now):
            insert_panel(db, e, t, "STALE_FEED")
            continue
        try:
            if digest(records[0]) != frozen["collector"] or digest(
                protocol()
            ) != digest(frozen):
                raise ValueError("Writer changed")
            replay(db, row)
            ps = forecasts(load_models(fit), fit, row, e)
        except (ValueError, KeyError, IndexError, OSError, TypeError) as exc:
            print("Rejected", t, type(exc).__name__, flush=True)
            insert_panel(db, e, t, "INTEGRITY")
            continue
        now = clock(db)
        if abs(time.time() - now) > 2 or now - t > 120 or not feed(db, now):
            insert_panel(db, e, t, "LATE_OR_STALE")
            continue
        insert_panel(db, e, t, None, row, ps)


def resolve(db, e):
    now = clock(db)
    pending = (
        db.execute(
            sa.text(
                """SELECT p.* FROM shadow_panel p LEFT JOIN shadow_result r USING(experiment,reference)
    WHERE p.experiment=:e AND p.reason IS NULL AND r.status IS NULL AND p.due<=:now ORDER BY p.reference LIMIT 50"""
            ),
            dict(e=e, now=now),
        )
        .mappings()
        .all()
    )
    for row in pending:
        t = row.reference
        bars = (
            db.execute(
                source(db, row.due)
                .where(candles.c.timestamp_utc >= utc(t))
                .order_by(candles.c.timestamp_utc)
            )
            .mappings()
            .all()
        )
        result = s.outcome(
            t,
            row.snapshot["close"],
            [(int(x.closed_at.timestamp()), float(x.close)) for x in bars],
            now,
        )
        if any((x.closed_at - x.timestamp_utc).total_seconds() != 900 for x in bars):
            result = dict(status="INVALID")
        if not result:
            continue
        if result["status"] == "RESOLVED":
            result["scores"] = {
                k: s.score(v["p"], result["label"]) for k, v in row.forecasts.items()
            }
        db.execute(
            sa.text(
                "insert into shadow_result(experiment,reference,status,detail) values(:e,:t,:s,cast(:d as jsonb)) on conflict do nothing"
            ),
            dict(e=e, t=t, s=result["status"], d=json.dumps(result)),
        )


def active(db, proto):
    p = (
        db.execute(
            sa.text("select * from shadow_protocol where experiment=:e"),
            dict(e=s.VERSION),
        )
        .mappings()
        .one()
    )
    if digest(p.protocol) != digest(proto):
        raise ValueError("Different frozen protocol")
    return p.activated


def activate():
    proto = protocol()
    fit = proto["fit"]
    load_models(fit)
    with engine().begin() as db:
        now = clock(db)
        if now <= fit["last_outcome"] + 900 or abs(now - time.time()) > 2:
            raise ValueError("Clock")
        db.execute(
            sa.text(
                "insert into shadow_protocol(experiment,protocol) values(:e,cast(:p as jsonb)) on conflict do nothing"
            ),
            dict(e=s.VERSION, p=json.dumps(proto)),
        )
        print(s.VERSION, utc(active(db, proto)), digest(proto))


def run():
    with (s.ROOT / "issuer.lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        proto = protocol()
        while True:
            status = "online"
            try:
                with engine().begin() as db:
                    start = active(db, proto)
                    if not db.scalar(
                        sa.text("select pg_try_advisory_xact_lock(hashtext('S8.4.1'))")
                    ):
                        raise RuntimeError("Another issuer")
                    issue(db, s.VERSION, start, proto["fit"], proto)
                    resolve(db, s.VERSION)
            except sa.exc.SQLAlchemyError as exc:
                status = type(exc).__name__
                print(status, flush=True)
            save(s.ROOT / "pulse.json", dict(at=time.time(), status=status))
            time.sleep(3)


if __name__ == "__main__":
    if sys.argv[1:] == ["activate"]:
        activate()
    elif sys.argv[1:] == ["run"]:
        run()
    else:
        raise SystemExit("Choose activate or run")
