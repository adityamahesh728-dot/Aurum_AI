"""Create an ignored per-study report at one UTC minute in both continuity modes."""

import csv
from datetime import UTC, datetime
import json
from backend.app.analysis.api import technical
from backend.app.storage import ROOT


def main() -> None:
    cutoff = int(datetime.now(UTC).timestamp()) // 60 * 60
    dest = ROOT / "data/reports"
    dest.mkdir(exist_ok=True, parents=True)
    with (dest / "availability.csv").open("w") as out:
        w = csv.writer(out)
        w.writerow(
            [
                "cutoff_utc",
                "mode",
                "frame",
                "last_close_utc",
                "overdue",
                "indicator",
                "warmup",
                "available",
                "initialized",
                "reason",
                "additional",
                "last_gap",
                "bridged_gaps",
            ]
        )
        for mode in ("strict", "research"):
            response = technical(section="availability", mode=mode, as_of=cutoff)
            for r in response["matrix"]:
                close = (
                    datetime.fromtimestamp(r["values"]["end"], UTC)
                    if r["values"]
                    else None
                )
                print(mode, r["frame"], r["samples"], r["bridged"], close)
                for k, v in r["availability"].items():
                    w.writerow(
                        [
                            datetime.fromtimestamp(cutoff, UTC),
                            mode,
                            r["frame"],
                            close,
                            r["late"],
                            k,
                            v["required"],
                            v["available"],
                            v["initialized"],
                            v["reason"],
                            v["additional"],
                            json.dumps(r["last_gap"]),
                            r["bridged"],
                        ]
                    )


if __name__ == "__main__":
    main()
