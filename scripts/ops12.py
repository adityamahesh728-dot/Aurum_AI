"""No login item. A detached monitor protects workers independently of web stop."""

import fcntl, os, time, sys, socket, subprocess, http.client
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from backend.app.ops.runtime import BASE, ROOT, URL, command, write, read, event, health
from backend.app.ops.frontend import built, entries
from backend.app.ops.monitor import sample, track
from backend.app.storage import engine
from backend.app.ingest import broker
from backend.app.sessions import calendar
from scripts.session83 import commands, locked, MONITOR
import sqlalchemy as sa

LOCK = BASE / "guardian.lock"
CONTROL = BASE / "web.json"
PULSE = BASE / "health.json"


def ready() -> bool:
    def get(path, types, headers=None):
        h = http.client.HTTPConnection("127.0.0.1", 8120, timeout=3)
        try:
            h.request("GET", path, headers=headers or {})
            with h.getresponse() as r:
                if r.status != 200 or r.headers.get_content_type() not in types:
                    raise ValueError("Invalid frontend response")
                body = r.read()
                if not body.strip():
                    raise ValueError("Empty response")
                return body
        finally:
            h.close()

    try:
        if b"aurum12" not in get("/api/ready12", {"application/json"}):
            return False
        assets = entries(get("/", {"text/html"}))
        if (
            entries(
                get(
                    "/",
                    {"text/html"},
                    {
                        "Sec-Fetch-Site": "cross-site",
                        "Sec-Fetch-Mode": "navigate",
                        "Sec-Fetch-Dest": "document",
                    },
                )
            )
            != assets
        ):
            return False
        for path, kind in assets.items():
            get(
                path,
                (
                    {"text/css"}
                    if kind == "css"
                    else {"text/javascript", "application/javascript"}
                ),
            )
        return True
    except (OSError, ValueError, http.client.HTTPException):
        return False


def free() -> bool:
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", 8120))
        except OSError:
            return False
    return True


def check(start: bool):
    if not (ROOT / ".env").is_file() or (ROOT / ".env").stat().st_mode & 0o077:
        raise SystemExit("Private .env required. Run chmod 600 .env")
    calendar()
    broker()
    if (
        engine().url.host not in ("127.0.0.1", "localhost")
        or engine().url.database != "aurum"
    ):
        raise SystemExit("Expected local aurum database")
    import backend.app.main

    if os.getenv("MT5_DIR") and not os.path.isabs(
        os.path.expanduser(os.environ["MT5_DIR"])
    ):
        raise SystemExit("Use an absolute MT5_DIR.")

    if not built(ROOT / "frontend/dist"):
        raise SystemExit("Build required. Run cd frontend && npm run build")
    command("docker", "compose", "version")
    if (
        "postgres"
        not in command(
            "docker", "compose", "ps", "--status", "running", "--services"
        ).split()
    ):
        if not start:
            raise SystemExit("PostgreSQL offline")
        subprocess.run(
            [
                "docker",
                "compose",
                "up",
                "--pull",
                "never",
                "--no-recreate",
                "-d",
                "--wait",
                "postgres",
            ],
            check=True,
            timeout=90,
        )
    with engine().connect() as db:
        v = db.scalar(sa.text("select version_num from alembic_version"))
    if v != command(".venv/bin/alembic", "heads").split()[0]:
        raise SystemExit("Schema mismatch. Review migrations after backup.")
    print("Local configuration, dependencies, build and PostgreSQL schema", v, "OK")
    from pathlib import Path

    p = Path(os.environ.get("MT5_DIR", "")).expanduser() / "quote.csv"
    print(
        "Exporter file recent"
        if p.is_file() and time.time() - p.stat().st_mtime <= 15
        else "Exporter offline or stale. Historical access available."
    )


def retry(n: int) -> int:
    return min(300, 2 ** min(n, 9))


def finish(child):
    if child and child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=15)
        except subprocess.TimeoutExpired:
            event("web", "shutdown pending", "timeout")


def spawn(args):
    return subprocess.Popen(
        args,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def guardian():
    with LOCK.open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        MONITOR.mkdir(exist_ok=True, parents=True)
        jobs = commands() if os.getenv("MT5_DIR") else {}
        jobs["web"] = (
            None,
            [
                sys.executable,
                "-m",
                "uvicorn",
                "backend.app.ops.web:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8120",
                "--no-access-log",
                "--timeout-graceful-shutdown",
                "12",
            ],
        )
        children = {}
        failures = Counter()
        restarts = Counter()
        due = {}
        started = {}
        interval = 0
        previous = read(PULSE)
        pool = ThreadPoolExecutor(1)
        future = None
        while True:
            now = time.monotonic()
            control = read(CONTROL)
            if (
                control.get("enabled")
                and "web" not in children
                and not free()
                and not ready()
            ):
                if now >= due.get("web", 0):
                    event("web", "port conflict", "occupied")
                    due["web"] = now + 30
            for name, (path, args) in jobs.items():
                child = children.get(name)
                if name == "web" and not control.get("enabled"):
                    finish(child)
                    if child and child.poll() is not None:
                        children.pop(name)
                    continue
                if child:
                    if child.poll() is None:
                        continue
                    children.pop(name)
                    if now - started[name] > 300:
                        failures[name] = 0
                    failures[name] += 1
                    due[name] = now + retry(failures[name])
                    event(name, "exit", "child stopped")
                if now < due.get(name, 0):
                    continue
                try:
                    if path and (
                        not path.parent.exists()
                        or locked(path)
                        or locked(MONITOR / "session.lock")
                    ):
                        continue
                    if not path and not free():
                        continue
                    children[name] = spawn(args)
                    if name in started:
                        restarts[name] += 1
                    started[name] = now
                    event(name, "started")
                except OSError as exc:
                    due[name] = now + 60
                    event(name, "launch failure", type(exc).__name__)
            write(
                BASE / "guardian.json",
                dict(at=time.time(), owned=list(children), web="web" in children),
            )
            if future and future.done():
                try:
                    result = track(future.result(), previous)
                    write(PULSE, result)
                    if result["sample_ms"] > 10000:
                        event(
                            "monitor", "slow sample", "latency", ms=result["sample_ms"]
                        )
                    previous = result
                except Exception as exc:
                    event("monitor", "sample failed", type(exc).__name__)
                future = None
            if now >= interval and not future:
                future = pool.submit(sample, dict(restarts))
                interval = now + 15
            time.sleep(1)


def sampler_active() -> bool:
    """Block maintenance during a local timed observation, even if it sleeps."""
    return any(
        " -m scripts.soak12" in line and "python" in line.split()[0].lower()
        for line in command("ps", "-Ao", "command=").splitlines()
        if line.strip()
    )


def launch(action):
    if action == "guardian":
        return guardian()
    if action == "status":
        x = health()
        online = ready()
        render = "unverified"
        if online and not sampler_active():
            try:
                probe = ["node", "render16.mjs"]
                if (
                    sys.platform == "darwin"
                    and command("sysctl", "-n", "hw.optional.arm64") == "1"
                ):
                    probe = ["/usr/bin/arch", "-arm64", *probe]
                subprocess.run(
                    probe,
                    cwd=ROOT / "frontend",
                    timeout=28,
                    check=True,
                )
                render = "verified"
            except (OSError, subprocess.SubprocessError):
                render = "failed"
        print(
            URL,
            "online" if online else "dashboard unavailable",
            x["state"] if online and render == "verified" else "DEGRADED",
            "Chrome",
            render,
            read(BASE / "guardian.json"),
        )
        print("Issues", list(x.get("issues", {})), x.get("forward", {}))
        return
    if action == "doctor":
        return check(False)
    if action == "stop":
        if sampler_active():
            raise SystemExit(
                "Observation test running. Stop and restart are deferred until it finishes."
            )
        write(CONTROL, dict(enabled=False))
        for _ in range(22):
            if not locked(LOCK) or not read(BASE / "guardian.json").get("web"):
                break
            time.sleep(1)
        if ready():
            raise SystemExit("Listener still present. No external process signaled.")
        print(
            "Dashboard stopped. Supervisor, observation workers and PostgreSQL retained."
        )
        return
    if action != "start":
        raise SystemExit("Unknown action")
    check(True)
    if not free() and not (ready() and locked(LOCK)):
        raise SystemExit("Port 8120 occupied. No process stopped.")
    write(CONTROL, dict(enabled=True))
    if not locked(LOCK):
        spawn([sys.executable, "-m", "scripts.ops12", "guardian"])
    for _ in range(45):
        if ready() and locked(LOCK):
            print("AURUM ready", URL, "· see #health for background services")
            if "--no-open" not in sys.argv:
                subprocess.run(["open", URL], check=False)
            return
        time.sleep(1)
    raise SystemExit("Startup timed out. Run ./doctor.sh")


if __name__ == "__main__":
    os.umask(0o077)
    BASE.mkdir(parents=True, exist_ok=True)
    try:
        if sys.argv[1] in ("start", "stop"):
            with (BASE / "launch.lock").open("a") as lk:
                try:
                    fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise SystemExit(
                        "Maintenance deferred during active sampling or launch."
                    )
                launch(sys.argv[1])
        else:
            launch(sys.argv[1])
    except Exception as exc:
        raise SystemExit(
            "Local operation failed: "
            + type(exc).__name__
            + ". Check Docker, .env and DATABASE_SETUP.md."
        )
