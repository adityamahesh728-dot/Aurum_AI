from dataclasses import asdict
from fastapi import APIRouter, Depends, HTTPException, Query
from ..intelligence import assemble, Frame, Mode, configured, broker
from ..sessions import FRAMES
from .registry import REGISTRY, P, VERSION
from .context import observe
from .scoring import evaluate, OK
from .lifecycle import ledger, digest

router = APIRouter(prefix="/api/strategies", dependencies=[Depends(configured)])


@router.get("/definitions")
def definitions():
    return dict(
        version=VERSION, parameters=asdict(P), rules=[asdict(r) for r in REGISTRY]
    )


def scan(frame: Frame, mode: Mode, as_of: int | None, record: bool = False) -> dict:
    e = {}
    d = assemble(frame, mode, as_of, evidence=e)
    inputs = [observe(d, e, s) for s in (1, -1)]
    rows = [evaluate(r, x) for r in REGISTRY for x in inputs]
    stream = "/".join(
        (VERSION, broker(), frame, mode, "replay" if as_of is not None else "current")
    )
    stamp = d["latest"]["end"] if d["latest"] else None
    meta = dict(
        stream=stream,
        analysis=d["as_of"],
        fingerprint=digest(
            [stream, definitions(), inputs, e["rows"], d["matrix"], d["levels"]]
        ),
        broker=broker(),
        symbol="XAUUSD",
        frame=frame,
        mode=mode,
        version=VERSION,
        sources=[(m["frame"], m["last"]) for m in d["matrix"]],
        quality=d["status"],
        warnings=d["warnings"],
    )
    try:
        history = (
            ledger(stream, stamp, 60 * FRAMES[frame], rows, meta, record)
            if stamp
            else []
        )
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    # Preserve a recorded terminal transition on an identical prefix.
    if (
        history
        and history[0]["analysis"] <= d["as_of"]
        and history[0]["stamp"] == stamp
        and history[0]["fingerprint"] == meta["fingerprint"]
    ):
        terminal = {
            (r["id"], r["side"]): r
            for r in history[0]["rows"]
            if r["status"] in ("Expired", "Invalidated")
        }
        rows = [terminal.get((r["id"], r["side"]), r) for r in rows]
    rows.sort(key=lambda r: (r["status"] != OK, -r["score"]))
    eligible = [r for r in rows if r["status"] == OK]
    competing = len({r["side"] for r in eligible}) > 1
    developing = [
        r for r in rows if r["status"] in ("Developing", "Awaiting confirmation")
    ]
    top = next(iter(eligible or developing), None)
    brief = (
        "Competing hypotheses"
        if competing
        else f"{len(eligible)} eligible" if eligible else "NO ELIGIBLE SETUP"
    )
    if top:
        brief += (
            " · "
            + top["name"]
            + " "
            + ("↑" if top["side"] > 0 else "↓")
            + " · "
            + top["explanation"]
        )
    timeline = [
        dict(
            at=h["stamp"],
            available=h["available"],
            events=[
                {
                    k: r[k]
                    for k in (
                        "id",
                        "side",
                        "status",
                        "first",
                        "confirmed",
                        "expired",
                        "invalidated",
                    )
                }
                for r in h["rows"]
            ],
        )
        for h in history
        if h["analysis"] <= d["as_of"]
    ]
    return dict(
        **meta,
        stamp=stamp,
        rows=rows,
        eligible=len(eligible),
        competing=competing,
        brief=brief,
        regime=inputs[0]["regime"],
        values=[x["values"] for x in inputs],
        bars=d["bars"],
        levels=d["levels"],
        timeline=timeline,
        definitions=definitions(),
        original=next(m["technical"] for m in d["matrix"] if m["frame"] == frame),
    )


@router.get("")
def report(
    frame: Frame = "M15",
    mode: Mode = "strict",
    as_of: int | None = Query(None, ge=0, le=4102444800),
):
    return scan(frame, mode, as_of)


@router.post("/observe")
def capture(
    frame: Frame = "M15",
    mode: Mode = "strict",
    as_of: int | None = Query(None, ge=0, le=4102444800),
):
    return scan(frame, mode, as_of, True)
