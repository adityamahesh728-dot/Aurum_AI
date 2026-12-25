"""Offline strict single-frame M15 extension cache. No labels, fitting or forecasts."""

import json, time
from hashlib import sha256
from backend.app.ml.feature_store import BASE, code_version, save, load
from backend.app.ml.schema import digest
from backend.app.ml.research81 import DATA, PIN, read_checked
from backend.app.ml.context import extract
from backend.app.ml.eligibility import sequences, guard, RIGHT_TS
from backend.app.history_policy import SERVER
from backend.app.storage import candles, engine
from backend.app.ingest import scope
from datetime import datetime, UTC
import sqlalchemy as sa


def extend(rows: list, folder, code: str) -> tuple:
    result = []
    reused = 0
    for segment in sequences(rows):
        key = digest([code, "M15", "strict", SERVER, 0.01, segment])
        pointer = folder / (key + ".index")
        if pointer.exists():
            checksum = pointer.read_text().strip('"')
            if len(checksum) != 64 or any(
                c not in "0123456789abcdef" for c in checksum
            ):
                raise ValueError("Index")
            cached = read_checked(folder / (checksum + ".json"), checksum)
            if cached["key"] != key:
                raise ValueError("Segment")
            values = cached["values"]
            reused += len(values)
        else:
            capture = extract(segment, "M15", "strict", SERVER, 0.01)
            values = capture.outputs
            cached = dict(key=key, values=values)
            checksum = digest(cached)
            save(folder / (checksum + ".json"), cached)
            save(pointer, checksum)
        result.extend(values)
    return result, reused


def main() -> None:
    base = BASE / "strict"
    raw = (base / (DATA + ".manifest.json")).read_bytes()
    m = json.loads(raw)
    code = code_version()
    if sha256(raw).hexdigest() != PIN or m["settings"]["code"] != code:
        raise ValueError("Publication")
    parts = [p for p in m["parts"] if p["frame"] == "M15"][:18]
    if parts[0]["start"] < RIGHT_TS:
        raise ValueError("Boundary")
    c = candles.c

    def utc(t):
        return datetime.fromtimestamp(t, UTC)

    q = (
        sa.select(candles)
        .where(
            scope("M15"),
            c.timestamp_utc >= utc(parts[0]["start"]),
            c.closed_at <= utc(parts[-1]["end"]),
        )
        .order_by(c.timestamp_utc)
    )
    rows = []
    with engine().connect() as db:
        for row in db.execute(q).mappings():
            bar = dict(
                time=int(row.timestamp_utc.timestamp()),
                end=int(row.closed_at.timestamp()),
                spread=row.spread,
                tick_volume=row.tick_volume,
                **{k: float(row[k]) for k in ("open", "high", "low", "close")}
            )
            guard({**row, **bar})
            rows.append(bar)
    for group, p in zip(sequences(rows), parts, strict=True):
        if digest(group) != p["source_hash"]:
            raise ValueError("Source drift")
    folder = BASE / "extension82"
    for window in (rows[:-1], rows):
        start = time.perf_counter()
        values, reused = extend(window, folder, code)
        print(len(values), reused, time.perf_counter() - start, flush=True)
    expected = [r["values"] for p in parts for r in load(base, p["features"])]
    for val, original in zip(values, expected, strict=True):
        single = {
            k: v
            for k, v in original.items()
            if not k.startswith(("M1_", "M5_", "H1_", "H4_"))
            and k not in ("agreement", "disagreement")
        }
        if single != val:
            raise ValueError("Projection mismatch")
    print("Exact published single-frame parity")


if __name__ == "__main__":
    main()
