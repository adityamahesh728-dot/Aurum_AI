"""Local operational summary with no forecasts, account metadata or secrets."""

from urllib.request import urlopen
import subprocess
from backend.app.ml.forward84 import dashboard


def main():
    from scripts.process84 import inspect

    inspect()
    for k, url in [
        ("API", "http://127.0.0.1:8000/openapi.json"),
        ("Lab", "http://127.0.0.1:5173/"),
    ]:
        try:
            with urlopen(url, timeout=2) as response:
                print(k, response.status)
        except OSError:
            print(k, "offline")
    try:
        p = subprocess.run(
            ["docker", "compose", "ps", "--format", "{{.Service}} {{.State}}"],
            timeout=6,
            capture_output=True,
            text=True,
        )
        print("Docker", p.stdout.strip() or "unavailable")
    except (OSError, subprocess.TimeoutExpired):
        print("Docker unavailable")
    try:
        x = dashboard()
        print("Database reachable")
        if not x:
            print("No activated protocol")
            return
        for key in (
            "version",
            "activated",
            "session",
            "feed",
            "issuer",
            "review",
            "collector",
            "opportunities",
            "forecasts",
            "reasons",
            "outcomes",
            "latency",
        ):
            print(key, x[key])
    except Exception as e:
        print("Status unavailable", type(e).__name__)


if __name__ == "__main__":
    main()
