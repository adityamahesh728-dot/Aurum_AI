"""Write a labelled synthetic CSV to stdout for manual import testing."""

import csv
import sys
from datetime import UTC, datetime

from backend.app.market import synthetic


def main() -> None:
    writer = csv.writer(sys.stdout)
    writer.writerow(["timestamp", "open", "high", "low", "close", "source"])
    for bar in synthetic():
        writer.writerow(
            [
                datetime.fromtimestamp(bar["time"], UTC).isoformat(),
                bar["open"],
                bar["high"],
                bar["low"],
                bar["close"],
                "synthetic",
            ]
        )


if __name__ == "__main__":
    main()
