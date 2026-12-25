"""Run the predeclared development matrix, one frame at a time."""

from uuid import uuid4
import os
from backend.app.backtesting.jobs import Request, RUNS, save, execute


def main():
    os.nice(10)
    for f in ("M15", "M5", "M1"):
        path = RUNS / uuid4().hex
        q = Request(frame=f)
        save(path / "request", q.model_dump())
        meta = execute(q, path, full=True)
        save(path / "status", dict(stage="Complete", percent=100))
        print(f, path.name, meta["seconds"], flush=True)


if __name__ == "__main__":
    main()
