"""Private operations state and bounded sanitized incident records."""

import json, os, subprocess, time, uuid, logging, logging.handlers
from datetime import datetime, UTC
from ..storage import ROOT

BASE = ROOT / "data" / "ops12"
BACK = ROOT / "data" / "backups"
URL = "http://127.0.0.1:8120"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix("." + uuid.uuid4().hex)
    tmp.write_text(json.dumps(value, allow_nan=False))
    tmp.replace(path)


def read(path):
    try:
        return json.loads(path.read_bytes())
    except (ValueError, OSError):
        return {}


def command(*args):
    return subprocess.check_output(
        args, stderr=subprocess.DEVNULL, timeout=6, text=True
    ).strip()


def event(
    component: str,
    code: str,
    category: str = "",
    recovered=False,
    ms=None,
    duration=None,
):
    BASE.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("ops12")
    if not logger.handlers:
        logger.propagate = False
        logger.setLevel(logging.INFO)
        logger.addHandler(
            logging.handlers.RotatingFileHandler(
                BASE / "events.log", maxBytes=500000, backupCount=4
            )
        )
    item = dict(
        utc=datetime.now(UTC).isoformat(),
        component=component,
        event=code,
        severity="warning" if category else "info",
        category=category,
        correlation=uuid.uuid4().hex,
        recovered=recovered,
        latency_ms=ms,
        duration_s=duration,
    )
    logger.info(json.dumps(item))


def recent():
    try:
        with (BASE / "events.log").open("rb") as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size - 50000))
            return [
                json.loads(x)
                for x in f.readlines()[-80:]
                if x.startswith(b"{") and x.endswith(b"\n")
            ][::-1]
    except (OSError, ValueError):
        return []


def health():
    x = read(BASE / "health.json")
    if time.time() - x.get("at", 0) > 50:
        return dict(
            state="UNKNOWN", issue="Supervisor heartbeat unavailable. Run doctor.sh."
        )
    return dict(x, incidents=recent())
