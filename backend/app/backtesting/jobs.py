"""One local worker per workspace. Atomic prefix and candidate checkpoints."""

import fcntl, os, subprocess, time, sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator
from ..analysis.api import Frame, Mode
from ..strategies.registry import VERSION
from ..storage import ROOT
from .engine import evaluate, children, Config, matrix
from .replay import (
    BASE,
    LIMIT,
    REGISTRY,
    archive,
    digest,
    guard,
    extract,
    fingerprint,
    save,
    load,
    dt,
)

START = 1795392000
RUNS = BASE / "runs"


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    frame: Frame = "M15"
    mode: Mode = "strict"
    start: int = START
    end: int = LIMIT
    method: Literal["A", "B", "C", "D", "E"] = "A"
    cost: Literal["gross", "reference", "spread", "slippage", "adverse"] = "reference"
    strategy: str = "all"
    side: Literal[-1, 0, 1] = 0
    pooled: bool = False
    hold: int = Field(8, ge=1, le=100)
    delay: int = Field(0, ge=0, le=20)
    capacity: int = Field(1, ge=1, le=15)
    spread_floor: float = Field(0.15, gt=0, le=50)
    slip: float = Field(0.02, gt=0, le=10)
    fee: float = Field(0.08, gt=0, le=10)
    account_units: float | None = Field(None, gt=0, le=1000000)

    @model_validator(mode="after")
    def valid(self):
        guard(self.start, self.end)
        if self.start < START or self.strategy not in [
            "all",
            *[r.id for r in REGISTRY],
        ]:
            raise ValueError("Outside study design")
        return self


def build_id():
    return digest({p.name: p.read_text() for p in Path(__file__).parent.glob("*.py")})


def execute(q: Request, folder: Path, notify=lambda **kw: None, full=False):
    start = time.perf_counter()
    pin = fingerprint()
    build = build_id()
    notify(stage="Reading verified archive", percent=1)
    a = archive(q.end, q.mode)
    if pin != a["pin"]:
        raise ValueError("Source version changed")
    size = sum(q.start < b["end"] <= q.end for g in a["groups"][q.frame] for b in g)
    if q.mode == "research" and sum(len(g) for g in a["groups"]["M1"]) > 50000:
        raise ValueError("Research memory bound exceeded")
    if not size:
        raise ValueError("No eligible candles")
    key = digest([pin, build, a["source"], q.frame, q.mode, q.start, q.end])
    path = BASE / "signals" / key

    def progress(n):
        if n % 25 == 0:
            notify(stage="Chronological replay", percent=5 + int(65 * n / size))

    if path.exists():
        x = load(path)
    else:
        x = extract(a, q.frame, q.start + 1, progress)
        save(path, x)
    if len(x["bars"]) != size:
        raise ValueError("Prefix mismatch")
    notify(stage="Execution", percent=71)
    cfg = Config(
        **{k: v for k, v in q.model_dump().items() if k in Config.__dataclass_fields__}
    )
    lower = children(a, x["bars"], q.frame)
    report = evaluate(
        x,
        lower,
        cfg,
        q.method,
        q.cost,
        q.strategy,
        q.side,
        q.pooled,
        lambda n: notify(stage="Exit and cost sensitivity", percent=70 + 5 * n),
    )
    if full:
        save(folder / "matrix", matrix(x, lower, cfg))
    b = x["bars"]
    gaps = [g for g in a["gaps"].get(q.frame, []) if g["end"] >= q.start]
    meta = dict(
        id=folder.name,
        version="BT10.1",
        strategyVersion=VERSION,
        pin=pin,
        code=build,
        checkpoint=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        request=q.model_dump(),
        dataset=a["source"],
        created=datetime.now(UTC).isoformat(),
        seconds=time.perf_counter() - start,
        quality=dict(
            first=b[0]["time"],
            last=b[-1]["end"],
            bars=size,
            coreEligible=size - x["warm"].get("core", 0),
            warm=x["warm"],
            gaps=gaps,
            sequences=len(set(r["seq"] for r in b)),
            evaluations=30 * size,
            checks=x["counts"],
        ),
    )
    if fingerprint() != pin or build != build_id():
        raise ValueError("Version changed during experiment")
    notify(stage="Saving records", percent=98)
    save(folder / "evidence", dict(signals=x["signals"], bars=b))
    save(folder / "report", dict(**meta, **report))
    return meta


def worker(token):
    folder = RUNS / token
    with (BASE / "worker.lock").open("a") as lock:

        def status(**kw):
            save(folder / "status", kw)

        def notify(**kw):
            if (folder / "cancel").exists():
                raise InterruptedError
            status(**kw)

        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            execute(Request(**load(folder / "request")), folder, notify)
            status(stage="Complete", percent=100)
        except BlockingIOError:
            status(stage="Busy", percent=0)
        except InterruptedError:
            status(stage="Cancelled", percent=0)
        except Exception as exc:
            status(
                stage="Failed",
                error=str(exc) if isinstance(exc, ValueError) else type(exc).__name__,
                percent=0,
            )
            raise


if __name__ == "__main__":
    os.nice(10)
    worker(sys.argv[1])
