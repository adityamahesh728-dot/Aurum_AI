"""As-of closed-bar API. Cache only calculations, never health or interpretation gates."""

from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Literal
from .continuity import Mode, explain_gap, availability
import json
import sqlalchemy as sa
from fastapi import APIRouter, Depends, Query, HTTPException
from ..api import configured
from ..history_policy import allowed as history_allowed
from ..storage import engine, candles, quotes
from ..sessions import calendar, utc, MIN, FRAMES, Calendar
from ..ingest import broker, scope
from ..quality import health
from .indicators import calculate
from .rules import CONFIG, detect, classify, Settings

router = APIRouter(prefix="/api/technical", dependencies=[Depends(configured)])
Frame = Literal["M1", "M5", "M15", "H1", "H4"]
FRAMES_USED = ("M1", "M5", "M15", "H1", "H4")
c = candles.c


def gap(start: datetime, end: datetime, cal: Calendar) -> bool:
    while start < end:
        if cal.active(start):
            return True
        start += MIN
    return False


def segment(
    db: sa.Connection, frame: str, end: datetime, cal: Calendar,
    mode: Mode = "strict", *, since: datetime | None = None,
) -> tuple[list[dict], list[dict]]:
    """Page backwards to the first unresolved active minute. No floating EMA seed."""
    breaks = []
    bars = []
    cursor = end
    while True:
        batch = (
            db.execute(
                sa.select(candles)
                .where(
                    scope(frame), c.closed_at <= cursor, c.timestamp_utc < cursor,
                    c.closed_at > since if since else True,
                )
                .order_by(c.timestamp_utc.desc())
                .limit(1500)
            )
            .mappings()
            .all()
        )
        for r in batch:
            finish = utc(r.closed_at)
            if bars and finish < cursor:
                evidence = explain_gap(db, cal, finish, cursor, frame)
                if evidence["kind"] != "scheduled":
                    evidence["bridged"] = (
                        mode == "research" and evidence["kind"] == "unverified midnight"
                    )
                    breaks.append(evidence)
                    if not evidence["bridged"]:
                        return bars[::-1], breaks
            cursor = utc(r.timestamp_utc)
            bars.append(
                dict(
                    time=int(cursor.timestamp()),
                    end=int(finish.timestamp()),
                    tick_volume=r.tick_volume,
                    **{k: float(r[k]) for k in ("open", "high", "low", "close")},
                )
            )
        if len(batch) < 1500:
            return bars[::-1], breaks


@lru_cache(maxsize=40)
def studies(
    store: sa.Engine,
    server: str,
    cal: Calendar,
    frame: str,
    latest: datetime,
    count: int,
    config: Settings,
    mode: Mode = "strict",
) -> dict:
    with store.connect() as db:
        rows, breaks = segment(db, frame, latest, cal, mode)
    reset = bool(breaks and not breaks[-1]["bridged"])
    data = calculate(rows, config.rank_window, config.volume_spike, config.macd_signal)
    points = json.loads(data.to_json(orient="records", double_precision=15))
    events, fib, structure = detect(points, frame, config)
    last = points[-1]
    return dict(
        frame=frame,
        values=last,
        series=points[-500:],
        events=events[-100:],
        fibonacci=fib,
        samples=len(rows),
        reset=reset,
        last_gap=breaks[0] if breaks else None,
        bridged=sum(b["bridged"] for b in breaks),
        availability=availability(points, config.rank_window, reset),
        **classify(last, structure, config),
    )


def interpret(selected: dict, matrix: list[dict]) -> list[str]:
    b = selected["values"]
    text = []
    if not b:
        return ["Insufficient closed history."]

    def fmt(key: str) -> str:
        return "unavailable" if b[key] is None else f"{b[key]:.3f}"

    text.append(
        f"{selected['frame']} direction is {(selected['trend'] or 'unavailable').lower()}. Close {fmt('close')}, EMA20 {fmt('ema20')}, EMA50 {fmt('ema50')}."
    )
    text.append(
        f"Momentum is {(selected['momentum'] or 'unavailable').lower()} (MACD histogram {fmt('histogram')}, RSI {fmt('rsi')}). Trend strength is {(selected['strength'] or 'unavailable').lower()} (ADX {fmt('adx')})."
    )
    text.append(
        f"{selected['regime']} · ATR {fmt('atr')}, ATR rank {fmt('atr_pct')}, band width rank {fmt('bandwidth_pct')}. {selected['reason']}"
    )
    if selected["trend"] and selected["trend"] != "Neutral":
        for group, label in [(True, "Higher"), (False, "Shorter")]:
            matches = []
            for row in matrix:
                if (
                    row["frame"] == selected["frame"]
                    or (FRAMES[row["frame"]] > FRAMES[selected["frame"]]) != group
                ):
                    continue
                state = (
                    "unavailable"
                    if not row["trend"] or row["late"]
                    else (
                        "neutral"
                        if row["trend"] == "Neutral"
                        else (
                            "agrees"
                            if row["score"] * selected["score"] > 0
                            else "conflicts"
                        )
                    )
                )
                matches.append(row["frame"] + " " + state)
            if matches:
                text.append(label + " timeframes · " + ", ".join(matches) + ".")
    if selected["late"]:
        text.append(
            "The last completed candle predates an expected close. This describes the last available bar only."
        )
    if selected["strength"]:
        votes = selected["votes"]
        if votes["di"] and votes["slope"]:
            alignment = (
                "agrees with" if votes["di"] == votes["slope"] else "diverges from"
            )
            text.append(
                f"DI+ {fmt('plus_di')} versus DI− {fmt('minus_di')}. Their direction {alignment} the EMA20 change ({fmt('slope20')})."
            )
    if selected["events"]:
        last = selected["events"][-1]
        text.append(
            f"Latest confirmation · {last['name']} at {datetime.fromtimestamp(last['time'],UTC):%Y-%m-%d %H:%M} UTC."
        )
    if selected.get("bridged"):
        text.insert(
            0,
            f"Research only. Crossed {selected['bridged']} unverified midnight intervals using observed bars.",
        )
    if selected["reset"]:
        text.append(
            f"History restarted after a schedule gap. {selected['samples']} eligible bars available."
        )
    if selected["trend"] is None:
        text.append(
            "Await sufficient eligible bars for direction. Missing studies are withheld."
        )
    return text


@router.get("")
@router.get("/{section}")
def technical(
    section: Literal[
        "overview",
        "availability",
        "values",
        "series",
        "trend",
        "regime",
        "matrix",
        "events",
        "fibonacci",
        "interpretation",
    ] = "overview",
    frame: Frame = "M15",
    mode: Mode = "strict",
    signal: Literal["ema", "sma"] | None = None,
    as_of: int | None = Query(None, ge=0, le=4102444800),
) -> dict:
    now = datetime.now(UTC)
    cutoff = datetime.fromtimestamp(as_of, UTC) if as_of is not None else now
    if cutoff > now:
        raise HTTPException(422, "Future cutoff")
    cal = calendar()
    store = engine()
    with store.connect() as db:
        ends = {
            f: (utc(last), n)
            for f, last, n in db.execute(
                sa.select(c.timeframe, sa.func.max(c.closed_at), sa.func.count())
                .where(
                    history_allowed(c),
                    c.broker == broker(),
                    c.is_synthetic.is_(False),
                    c.is_closed.is_(True),
                    c.closed_at <= cutoff,
                    c.timeframe.in_(FRAMES_USED),
                )
                .group_by(c.timeframe)
            )
        }
        if as_of is None:
            q = (
                db.execute(sa.select(quotes).where(quotes.c.broker == broker()))
                .mappings()
                .first()
            )
            status = health(q, now, cal)["status"]
            if status == "LIVE" and (
                "M1" not in ends or (now - ends["M1"][0]).total_seconds() > 75
            ):
                status = "DELAYED"
        else:
            status = "HISTORICAL"
    config = CONFIG.model_copy(update={"macd_signal": signal or CONFIG.macd_signal})
    full = {}
    matrix = []
    for f in FRAMES_USED:
        if f not in ends:
            item = dict(
                frame=f,
                values=None,
                trend=None,
                strength=None,
                momentum=None,
                regime=None,
                series=[],
                events=[],
                fibonacci=None,
                samples=0,
                availability=availability([], config.rank_window, False),
                bridged=0,
                last_gap=None,
                reset=False,
                late=True,
            )
        else:
            last, n = ends[f]
            item = studies(store, broker(), cal, f, last, n, config, mode)
            grace = timedelta(seconds=0 if as_of is not None else 15)
            late = last + FRAMES[f] * MIN + grace <= cutoff and gap(last, cutoff, cal)
            item = dict(item, late=late)
        full[f] = item
        matrix.append(
            {
                k: v
                for k, v in item.items()
                if k not in ("series", "events", "fibonacci")
            }
        )
    selected = full[frame]
    allowed = status in ("LIVE", "HISTORICAL") and (
        not selected["late"] or as_of is not None
    )
    result = dict(
        selected,
        matrix=matrix,
        interpretation=interpret(selected, matrix) if allowed else None,
        settings=config.model_dump(),
    )
    meta = dict(
        mode=mode,
        signal=config.macd_signal,
        status=status,
        as_of=int(cutoff.timestamp()),
        frame=frame,
        broker=broker(),
    )
    if section == "availability":
        return {**meta, "matrix": matrix}
    if section == "overview":
        return {**result, **meta}
    keys = {
        "trend": ["trend", "strength", "votes", "score"],
        "regime": ["regime", "reason"],
    }.get(section, [section])
    return {**meta, **{k: result.get(k) for k in keys}}
