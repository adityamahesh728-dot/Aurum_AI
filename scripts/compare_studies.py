"""Compare one explicit native closed M1 indicator snapshot with the matching cutoff."""

import csv, sys, math
from pathlib import Path
from backend.app.sessions import calendar, server_time, MIN
from backend.app.ingest import broker
from backend.app.analysis.api import technical


def compare(path: Path) -> dict:
    with path.open(encoding="utf-8-sig") as f:
        (row,) = csv.DictReader(f)
    if (row.pop("broker"), row.pop("symbol"), row.pop("frame")) != (
        broker(),
        "XAUUSD",
        "M1",
    ):
        raise ValueError("Wrong reference profile")
    end = int((server_time(row.pop("server_time"), calendar().zone) + MIN).timestamp())
    values = technical(section="values", frame="M1", as_of=end)["values"]
    if not values or values["end"] != end or values["close"] != float(row.pop("close")):
        raise ValueError("No matching closed minute and price")
    result = {}
    for key, value in row.items():
        if not math.isfinite(float(value)):
            raise ValueError("Nonfinite reference")
        actual = values["sma20" if key == "band_mid" else key]
        result[key] = None if actual is None else actual - float(value)
    return result


if __name__ == "__main__":
    print(compare(Path(sys.argv[1])))
