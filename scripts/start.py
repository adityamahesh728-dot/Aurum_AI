"""Run local services together, stopping only children started by this invocation."""

import fcntl
import os
import signal
import sys
import subprocess
from pathlib import Path
import urllib.request
import time
from backend.app.storage import ROOT
from backend.app.sessions import calendar
from backend.app.ingest import broker


def running(url: str, token: bytes) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            return token in response.read()
    except OSError:
        return False


def worker_busy(folder: Path) -> bool:
    with (folder / ".aurum-worker.lock").open("a") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
    return False


def main() -> None:
    calendar()
    broker()
    folder = Path(os.environ["MT5_DIR"]).expanduser()
    if not folder.is_dir():
        raise SystemExit("MT5_DIR unavailable. See MT5_SETUP.md.")
    api = "http://127.0.0.1:8000/openapi.json"
    ui = "http://127.0.0.1:5173/"
    children = []

    def launch(args: list[str], cwd: Path = ROOT) -> None:
        children.append(subprocess.Popen(args, cwd=cwd, start_new_session=True))

    def interrupt(*args: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)
    try:
        if not worker_busy(folder):
            launch([sys.executable, "-m", "backend.app.worker"])
        if not running(api, b"/api/stream"):
            launch(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "backend.app.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                ]
            )
        if not running(ui, b"AURUM"):
            launch(["npm", "run", "dev"], ROOT / "frontend")
        for _ in range(60):
            if any(p.poll() is not None for p in children):
                raise SystemExit("Service failed. Check ports and logs.")
            if (
                worker_busy(folder)
                and running(api, b"/api/stream")
                and running(ui, b"AURUM")
            ):
                break
            time.sleep(0.5)
        else:
            raise SystemExit("Startup timed out")
        print("AURUM AI ready at " + ui, flush=True)
        while children:
            if any(p.poll() is not None for p in children):
                raise SystemExit("Service stopped unexpectedly")
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in children:
            if p.poll() is None:
                try:
                    os.killpg(p.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
        for p in children:
            p.wait()


if __name__ == "__main__":
    main()
