"""Exercise the file worker with isolated, fictional rows. No quotes generated."""

from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date
import os
from backend.app.sessions import calendar
from backend.app.ingest import HEADER, broker
from backend.app.worker import poll
from backend.app.market import synthetic


def main() -> None:
    cal = calendar()
    times = cal.minutes(date(2025, 2, 3))
    if not times:
        raise ValueError("No session for fixture date")
    lines = [HEADER + ",source"]
    for t, bar in zip(times, synthetic()):
        values = [
            broker(),
            "XAUUSD" + os.getenv("SYMBOL_SUFFIX", ""),
            t.astimezone(cal.zone).strftime("%Y.%m.%d %H:%M:%S"),
            bar["open"],
            bar["high"],
            bar["low"],
            bar["close"],
            1,
            0,
            0,
            1,
            "synthetic",
        ]
        lines.append(",".join(map(str, values)))
    with TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "bars_synthetic.csv").write_text("\n".join(lines))
        poll(root, synthetic=True)
        if (root / "rejected").exists():
            raise ValueError("Fixture rejected")
    print(
        "Synthetic only. Select Synthetic fixtures for",
        times[0].date(),
        "through",
        times[min(len(times), 288) - 1].date(),
        "UTC.",
    )


if __name__ == "__main__":
    main()
