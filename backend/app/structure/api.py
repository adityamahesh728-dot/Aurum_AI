"""Market structure API. All frame data shares a single closed-time cutoff."""

from datetime import datetime, UTC, timedelta
from typing import Literal
import gzip, hashlib, json, os, re
from tempfile import NamedTemporaryFile
from functools import lru_cache
from fastapi import APIRouter, Depends, HTTPException, Query
import sqlalchemy as sa
from ..analysis.api import segment, gap, Frame, Mode
from ..api import configured
from ..sessions import calendar, FRAMES, utc
from ..storage import ROOT, engine, candles, quotes
from ..ingest import scope, broker
from ..quality import health
from ..zones.api import calendar_levels
from ..patterns.base import FRAMES as ACTIVE
from .core import Rules, VERSION
from .engine import process, SWINGS, BREAKS
from .evaluation import evaluate
from .report import describe, project

router = APIRouter(prefix="/api/structure", dependencies=[Depends(configured)])


@lru_cache(maxsize=28)
def cached(source, mode, frame, cfg, payload):
    return process(json.loads(payload), frame, mode, source, cfg)


@router.get("")
@router.get("/{section}")
def report(
    section: Literal[
        "overview",
        "matrix",
        "events",
        "drawing",
        "features",
        "evaluation",
        "details",
        "interpretation",
    ] = "overview",
    frame: Frame = "M15",
    mode: Mode = "strict",
    as_of: int | None = Query(None, ge=0, le=4102444800),
    offset: int = Query(0, ge=0),
    limit: int = Query(40, ge=1, le=100),
    event_id: str | None = None,
    kind: str | None = Query(None, max_length=40),
    horizon: int = 10,
    cfg: Rules = Depends(),
):
    now = datetime.now(UTC)
    cutoff = datetime.fromtimestamp(as_of, UTC) if as_of is not None else now
    if cutoff > now or horizon not in (5, 10, 20):
        raise HTTPException(422, "Use a past cutoff and horizon 5, 10 or 20")
    states, matrix, status = load_states(cutoff, mode, cfg, as_of, now)
    state, breaks = states[frame]
    meta = dict(
        version=VERSION,
        broker=broker(),
        frame=frame,
        status=status,
        mode=mode,
        as_of=int(cutoff.timestamp()),
        settings=cfg.model_dump(),
        gaps=breaks,
    )
    if section == "matrix":
        return dict(**meta, matrix=matrix)
    if section == "evaluation":
        return dict(
            **meta,
            horizon=horizon,
            evaluation=evaluate(state.events, state.studies, horizon)
        )
    if section == "details":
        event = next((e for e in state.events if e["id"] == event_id), None)
        if not event:
            raise HTTPException(404, "Unknown event for this prefix")
        return dict(**meta, event=event)
    items = [e for e in reversed(state.events) if not kind or e["kind"] == kind]
    page = dict(events=items[offset : offset + limit], total=len(items), offset=offset)
    if section == "events":
        return dict(**meta, **page)
    detail = project(
        state,
        matrix,
        meta["as_of"],
        status,
        calendar_levels(meta["as_of"])["previous_session"],
    )
    if section in ("features", "interpretation"):
        return dict(**meta, **{section: detail[section]})
    marks = [
        {
            k: e[k]
            for k in ("id", "kind", "time", "at", "level", "origin", "side", "layer")
            if k in e
        }
        for e in state.events
        if e["kind"] in SWINGS | BREAKS | {"Sweep", "MSS", "Retest", "Displacement"}
    ]
    drawing = dict(
        bars=[
            {k: b[k] for k in ("time", "end", "open", "high", "low", "close")}
            for b in state.previous[-512:]
        ],
        marks=marks[-180:],
    )
    if section == "drawing":
        return dict(**meta, **drawing, zones=detail["zones"], dealing=detail["dealing"])
    return dict(**meta, **detail, **page, **drawing)


@router.post("/archive")
def archive(snapshot: dict = Depends(report)):
    if snapshot["status"] != "HISTORICAL" or "events" not in snapshot:
        raise HTTPException(422, "Choose a historical event page")
    raw = json.dumps(snapshot, sort_keys=True, allow_nan=False).encode()
    digest = hashlib.sha256(raw).hexdigest()
    directory = ROOT / "data" / "structure"
    directory.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=directory) as temp:
        temp.write(gzip.compress(raw))
        temp.flush()
        os.fchmod(temp.fileno(), 0o400)
        try:
            os.link(temp.name, directory / digest)
        except FileExistsError:
            archived(digest)
    return dict(version=digest)


@router.get("/archive/{version}")
def archived(version: str):
    if re.fullmatch("[a-f0-9]{64}", version):
        path = ROOT / "data" / "structure" / version
        if path.is_file():
            raw = gzip.decompress(path.read_bytes())
            if hashlib.sha256(raw).hexdigest() != version:
                raise HTTPException(409, "Archive changed")
            snapshot = json.loads(raw)
            if snapshot["broker"] == broker():
                return dict(archived=True, snapshot=snapshot)
    raise HTTPException(404, "Unknown archive")


def load_states(cutoff, mode, cfg, as_of, now, *, spread_samples=None):
    """Read the same eligible prefix for every module under one transaction."""
    cal = calendar()
    matrix = []
    states = {}
    c = candles.c
    with engine().connect() as db:
        if db.dialect.name == "postgresql":
            db.execution_options(isolation_level="REPEATABLE READ")
        status = (
            "HISTORICAL"
            if as_of is not None
            else health(
                db.execute(sa.select(quotes).where(quotes.c.broker == broker()))
                .mappings()
                .first(),
                now,
                cal,
            )["status"]
        )
        if spread_samples is not None:
            spread_samples.extend(
                db.scalars(
                    sa.select(c.spread)
                    .where(scope("M1"), c.closed_at <= cutoff)
                    .order_by(c.timestamp_utc.desc())
                    .limit(60)
                )
            )
        for f in ACTIVE:
            t = db.scalar(
                sa.select(c.closed_at)
                .where(scope(f), c.closed_at <= cutoff)
                .order_by(c.timestamp_utc.desc())
                .limit(1)
            )
            rows, breaks = [], []
            late = True
            if t:
                t = utc(t)
                rows, breaks = segment(db, f, t, cal, mode)
                late = t + timedelta(
                    minutes=FRAMES[f], seconds=0 if as_of is not None else 15
                ) <= cutoff and gap(t, cutoff, cal)
            if (
                f == "M1"
                and status == "LIVE"
                and (not t or (now - t).total_seconds() > 75)
            ):
                status = "DELAYED"
            # Avoid retaining many copies of very large research prefixes in the
            # small-response LRU. process() still keeps the latest exact prefix.
            state = (
                cached(broker(), mode, f, cfg, json.dumps(rows))
                if len(rows) <= 2000
                else process(rows, f, mode, broker(), cfg)
            )
            states[f] = state, breaks
            matrix.append(describe(state, late))
    return states, matrix, status
