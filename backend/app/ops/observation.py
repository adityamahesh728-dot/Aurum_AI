"""Owner-scoped idle sleep prevention. Never manage ingestion or model processes."""

import atexit, fcntl, os, subprocess, time, threading
from fastapi import HTTPException
from datetime import UTC, datetime
import sqlalchemy as sa
from sqlalchemy import text
from ..storage import candles
from ..ingest import scope
from .runtime import BASE, command, read, write, health
from ..storage import engine
from ..ml.observation83 import MONITOR, locked

LOCK = MONITOR / "awake15.lock"
STATE = BASE / "observation15.json"
mutex = threading.Lock()
child = None
handle = None


def stop():
    global child, handle
    with mutex:
        if child is not None:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=4)
            child = None
        if handle is not None:
            handle.close()
            handle = None


atexit.register(stop)


def start():
    global child, handle
    with mutex:
        if child is not None and child.poll() is None:
            raise HTTPException(409, "Observation already active")
        MONITOR.mkdir(exist_ok=True, parents=True)
        if handle is not None:
            handle.close()
        handle = LOCK.open("a")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if locked(MONITOR / "session.lock"):
                raise BlockingIOError()
            write(STATE, dict(start=time.time(), owner=os.getpid()))
            child = subprocess.Popen(
                ["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())],
                start_new_session=True,
            )
        except OSError as exc:
            handle.close()
            handle = None
            raise HTTPException(
                409, "Session already active or sleep prevention unavailable"
            ) from exc


def status():
    with mutex:
        owned = child is not None and child.poll() is None
        info = read(STATE) if owned else {}
    cli = read(MONITOR / "session.json") if locked(MONITOR / "session.lock") else {}
    since = info.get("start", cli.get("started"))
    if cli and not since and cli.get("pid"):
        # Existing pre-15 foreground sessions did not persist a start field.
        try:
            stamp = command("ps", "-p", str(int(cli["pid"])), "-o", "lstart=")
            since = datetime.strptime(stamp, "%a %b %d %H:%M:%S %Y").timestamp()
        except (ValueError, OSError, subprocess.SubprocessError):
            pass
    result = dict(
        active=owned or bool(cli),
        owned=owned,
        awake=owned or "awake" in cli.get("owned", []),
        start=since,
    )
    if since:
        with engine().connect() as db:
            result["expected"] = db.scalar(
                sa.select(sa.func.count()).select_from(candles).where(
                    scope("M15"),
                    candles.c.closed_at.between(datetime.fromtimestamp(since, UTC), datetime.now(UTC)),
                )
            )
            rows = db.execute(
                text(
                    """select coalesce(reason,'ISSUED'),count(*) from shadow_panel
            where experiment='S8.4.1' and reference >= :start group by 1"""
                ),
                dict(start=since),
            ).all()
        counts = dict(rows)
        result.update(counts=counts, total=sum(counts.values()))
    try:
        result["power"] = command("pmset", "-g", "batt").splitlines()[0]
    except (OSError, subprocess.SubprocessError, IndexError):
        result["power"] = "Unavailable"
    result["sleep"] = read(BASE / "sleep15.json").get("intervals", [])
    return result
