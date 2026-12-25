"""Observe actual exporter sample files without touching the MT5 terminal."""

import os
import csv
import time
import sys
from pathlib import Path
from backend.app.storage import ROOT


def watch(seconds: int) -> None:
    src = Path(os.environ["MT5_DIR"]) / "quote.csv"
    stop = time.monotonic() + seconds
    prior = None
    dst = ROOT / "data" / "monitor"
    dst.mkdir(exist_ok=True, parents=True)
    with (dst / f"quotes_{time.time_ns()}.csv").open("x") as out:
        writer = csv.writer(out)
        while time.monotonic() < stop:
            try:
                with src.open(encoding="utf-8-sig") as inp:
                    reader = csv.reader(inp)
                    fields = next(reader)
                    (row,) = reader
                if len(fields) == len(row) == 8 and row != prior:
                    if prior is None:
                        writer.writerow(["seen", *fields])
                    writer.writerow([time.time(), *row])
                    out.flush()
                    prior = row
            except (OSError, ValueError, StopIteration, csv.Error):
                pass
            time.sleep(0.25)


if __name__ == "__main__":
    watch(int(sys.argv[1]))
