"""Foreground observation supervision with per-process ownership and retry delay."""

import fcntl, os, signal, subprocess, sys, time
from pathlib import Path
from backend.app.ml.observation83 import STREAM, MONITOR, locked
from backend.app.ml.feature_store import save
from backend.app.ml.shadow84 import ROOT


def commands():
    jobs = {
        k: (path, [sys.executable, "-u", "-m", k])
        for k, path in [
            ("scripts.forward81", STREAM),
            ("scripts.observe82", MONITOR / "stages.jsonl"),
            (
                "backend.app.worker",
                Path(os.environ["MT5_DIR"]).expanduser() / ".aurum-worker.lock",
            ),
        ]
    }
    if (ROOT / "fit.json").is_file():
        jobs["issuer"] = (
            ROOT / "issuer.lock",
            ["sh", "scripts/run83.sh", "-u", "-m", "scripts.shadow84", "run"],
        )
        jobs["review"] = (
            ROOT / "review.lock",
            ["sh", "scripts/run83.sh", "-u", "-m", "scripts.review84"],
        )
    return jobs


def maintain(jobs, children, after, now):
    for job, (path, cmd) in jobs.items():
        if job in children and children[job].poll() is None:
            continue
        if locked(path) or now < after.get(job, 0):
            continue
        children[job] = subprocess.Popen(cmd, start_new_session=True)
        after[job] = now + 30


def shutdown(children):
    for child in children.values():
        if child.poll() is None:
            child.terminate()
    for child in children.values():
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def main():
    jobs = commands()
    MONITOR.mkdir(exist_ok=True, parents=True)
    shared = (MONITOR / "awake15.lock").open("a")
    try:
        fcntl.flock(shared, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("Observation session already active")
    started = time.time()
    lock = (MONITOR / "session.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("An observation session is already running")
    children = {}
    after = {}
    stopping = False

    def stop(*args):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        if "--awake" in sys.argv:
            children["awake"] = subprocess.Popen(
                ["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())],
                start_new_session=True,
            )
        print(
            "Observation session active. Control-C stops session-owned processes.",
            flush=True,
        )
        next_poll = 0
        while not stopping:
            if time.monotonic() >= next_poll:
                maintain(jobs, children, after, time.monotonic())
                save(
                    MONITOR / "session.json",
                    dict(
                        at=time.time(),
                        started=started,
                        pid=os.getpid(),
                        owned=list(children),
                        locks={k: locked(v[0]) for k, v in jobs.items()},
                    ),
                )
                next_poll = time.monotonic() + 5
            time.sleep(0.25)
    finally:
        shutdown(children)
        lock.close()
        print("Observation session stopped", flush=True)


if __name__ == "__main__":
    main()
