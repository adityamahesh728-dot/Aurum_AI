from uuid import uuid4
import subprocess, sys, io, csv
from fastapi import APIRouter, HTTPException, Response
from .jobs import RUNS, ROOT, Request, load, save

router = APIRouter(prefix="/api/backtests")


def directory(token: str):
    if (
        len(token) != 32
        or any(c not in "0123456789abcdef" for c in token)
        or not (RUNS / token).is_dir()
    ):
        raise HTTPException(404, "Unknown research run")
    return RUNS / token


@router.get("")
def recent():
    return [
        dict(id=p.parent.name, **load(p.parent / "request"))
        for p in sorted(RUNS.glob("*/report"), key=lambda p: -p.stat().st_mtime)[:40]
    ]


@router.post("")
def submit(q: Request):
    token = uuid4().hex
    path = RUNS / token
    save(path / "request", q.model_dump())
    save(path / "status", dict(stage="Queued", percent=0))
    with (path / "worker.log").open("w") as log:
        subprocess.Popen(
            [sys.executable, "-m", "backend.app.backtesting.jobs", token],
            cwd=ROOT,
            stdout=log,
            stderr=log,
        )
    return dict(id=token)


@router.get("/{token}")
def status(token: str):
    return load(directory(token) / "status")


@router.post("/{token}/cancel")
def cancel(token: str):
    path = directory(token)
    if not (path / "report").exists():
        (path / "cancel").touch()
    return status(token)


def result(token: str):
    p = directory(token) / "report"
    if not p.exists():
        raise HTTPException(409, "Run incomplete")
    return load(p)


@router.get("/{token}/report")
def report(token: str):
    return result(token)


@router.get("/{token}/csv")
def export(token: str):
    rows = result(token)["ledger"]
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf, fieldnames=sorted({"strategy", "state"} | {k for v in rows for k in v})
    )
    writer.writeheader()
    writer.writerows(rows)
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=simulation.csv"},
    )


@router.get("/{token}/trade/{index}")
def inspect(token: str, index: int):
    rows = result(token)["ledger"]
    if not 0 <= index < len(rows):
        raise HTTPException(404)
    v = rows[index]
    i = v["index"]
    e = load(directory(token) / "evidence")
    s = next(
        x
        for x in e["signals"]
        if x["i"] == i
        and x["row"]["id"] == v["strategy"]
        and x["row"]["side"] == v["side"]
    )
    return dict(signal=s, bars=e["bars"][max(0, i - 45) : v.get("last", i) + 1])
