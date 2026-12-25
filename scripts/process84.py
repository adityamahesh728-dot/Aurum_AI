"""macOS diagnostic helper restricted to this checkout's lock files."""

import os, signal, subprocess, sys
from backend.app.ml.observation83 import locked, STREAM, MONITOR
from backend.app.ml.shadow84 import ROOT


def inspect(stop: bool = False) -> None:
    if stop and locked(MONITOR / "session.lock"):
        raise SystemExit("Stop the session supervisor with Control-C first.")
    for name, path, pattern in [
        ("collector", STREAM, " -m scripts.forward81"),
        ("observer", MONITOR / "stages.jsonl", " -m scripts.observe82"),
        ("issuer", ROOT / "issuer.lock", " -m scripts.shadow84 run"),
        ("review", ROOT / "review.lock", " -m scripts.review84"),
    ]:
        if not locked(path):
            continue
        try:
            pids = subprocess.run(
                ["/usr/sbin/lsof", "-nP", "-t", str(path)],
                capture_output=True,
                text=True,
                timeout=4,
            ).stdout.split()
            for value in set(pids):
                if not value.isdecimal():
                    continue
                info = subprocess.run(
                    ["/bin/ps", "-p", value, "-o", "etime=,command="],
                    capture_output=True,
                    text=True,
                    timeout=3,
                ).stdout.strip()
                if not info.endswith(pattern):
                    continue
                print(name, "PID", value, "elapsed", info.split()[0])
                if stop and name in ("issuer", "review"):
                    os.kill(int(value), signal.SIGTERM)
                    print("Requested shutdown of", name)
        except (OSError, subprocess.TimeoutExpired):
            print(name, "elapsed time unavailable")


if __name__ == "__main__":
    inspect(sys.argv[1:] == ["stop-shadow"])
