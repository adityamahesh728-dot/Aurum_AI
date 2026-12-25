"""Read-only latency projections over the frozen feature-only protocol."""

import json, time
from collections import Counter
from pathlib import Path
import numpy as np
from .feature_store import BASE

STREAM = BASE / "forward81" / "stream.jsonl"
MONITOR = BASE / "latency82"


def read_lines(path: Path) -> list:
    if not path.exists():
        return []
    with path.open() as f:
        return [json.loads(line) for line in f if line.endswith("\n")]


def stages(r: dict, export: float | None, snapshot: float | None) -> dict:
    end = r["end"]
    return dict(
        end=end,
        export=export,
        ingested=r["ingested"],
        arrival=r["arrival"],
        available=r["available"],
        snapshot=snapshot,
        deadline=end + 120,
        export_s=None if export is None else export - end,
        worker_s=None if export is None else r["ingested"] - export,
        ingestion_s=r["ingested"] - end,
        queue_s=r["arrival"] - r["ingested"],
        feature_s=r["available"] - r["arrival"],
        total_s=r["available"] - end,
        snapshot_s=None if snapshot is None else snapshot - end,
    )


def stats(values: list) -> dict:
    return dict(
        n=len(values),
        p50=float(np.median(values)),
        p95=float(np.percentile(values, 95)) if len(values) >= 20 else None,
        max=max(values),
    )


def health() -> dict:
    rows = [r for r in read_lines(STREAM) if "end" in r]
    if not rows:
        return {}
    timed = {r["end"]: r for r in read_lines(MONITOR / "stages.jsonl")}
    records = [timed.get(r["end"]) or stages(r, None, None) for r in rows]
    latency = {}
    for key in records[0]:
        if key.endswith("_s") and (
            v := [x[key] for x in records if x.get(key) is not None]
        ):
            latency[key] = stats(v)
    pulse = MONITOR / "pulse.json"
    monitor = json.loads(pulse.read_bytes()) if pulse.exists() else {}
    now = time.time()
    recent = 0 <= now - monitor.get("at", 0) < 20
    end = records[-1]["end"]
    state = (
        "Observer unavailable"
        if not recent
        else (
            "Database unavailable"
            if not monitor.get("db_end")
            else (
                "Capture behind"
                if monitor["db_end"] > end
                else "No recent close" if now - end > 1020 else "Caught up"
            )
        )
    )
    return dict(
        state=state,
        monitor=monitor,
        observer_recent=time.time() - monitor.get("at", 0) < 20,
        latest=records[-1],
        quality=Counter(r["quality"] for r in rows),
        gaps=sum(bool(r["gap"]) for r in rows),
        latency=latency,
    )
