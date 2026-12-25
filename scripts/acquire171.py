"""Validate H17 manifests and rehearse the pre-archive M1 extension offline."""

import argparse
import csv
import hashlib
import os
import re
import sqlite3
import tempfile
from datetime import datetime, timedelta, UTC
from pathlib import Path

from backend.app.storage import ROOT
from backend.app.history_policy import FIRST, SERVER, END, SPLIT
from backend.app.sessions import FRAMES
from scripts.stage17 import EPOCH, bounds, stage

HEADER = "gmt broker symbol frame status begin stop count maxbars server_first terminal_first series_first active_excluded error".split()
START = datetime(2025, 6, 11, 1)
MIN = timedelta(minutes=1)


def wall(value: str) -> datetime:
    if value.isdecimal():
        return EPOCH + timedelta(seconds=int(value))
    return datetime.strptime(value, "%Y.%m.%d %H:%M:%S")


def manifest(path: Path) -> tuple[dict, dict, int | None]:
    name = re.fullmatch(r"manifest_(\d{10})_\d+\.tsv", path.name)
    if not name or path.is_symlink() or path.stat().st_size > 256000:
        raise ValueError("manifest identity")
    created = wall(name[1])
    now = datetime.now(UTC).replace(tzinfo=None)
    frames = {}
    saved = {}
    ticks = None
    profile = None
    previous = created
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src, delimiter="\t")
        if reader.fieldnames != HEADER:
            raise ValueError("manifest header")
        for r in reader:
            if (
                None in r
                or not all(r.values())
                or (r["broker"], r["symbol"]) != (SERVER, "XAUUSD")
            ):
                raise ValueError("manifest source")
            at = wall(r["gmt"])
            if (
                not previous <= at <= now + timedelta(seconds=60)
                or not frames
                and at - created > MIN
            ):
                raise ValueError("manifest clock")
            previous = at
            n = int(r["count"])
            if r["status"] == "unconfirmed" or (
                r["frame"] == "TICK" and int(r["error"])
            ):
                print(
                    "Excluded failed probe or export",
                    path.name,
                    r["frame"],
                    r["begin"],
                    r["stop"],
                    r["error"],
                )
                continue
            if int(r["error"]):
                raise ValueError(
                    f"failed observation {r['frame']} {r['status']} error {r['error']}"
                )
            if r["frame"] == "TICK":
                if (
                    r["status"] != "recent sample"
                    or ticks is not None
                    or not 0 <= n <= 32
                ):
                    raise ValueError("tick sample")
                ticks = n
                continue
            f = r["frame"].removeprefix("PERIOD_")
            if f not in FRAMES or r["frame"] != "PERIOD_" + f:
                raise ValueError("frame")
            lo, hi = wall(r["begin"]), wall(r["stop"])
            cap = int(r["maxbars"])
            if lo >= hi or lo < END and hi > SPLIT or n <= 0 or cap <= 0:
                raise ValueError("range")
            active = wall(r["active_excluded"])
            if active > at + timedelta(hours=3):
                raise ValueError("future active")
            if r["status"] == "metadata":
                if f in frames or profile and profile != (lo, hi, cap):
                    raise ValueError("profile mismatch")
                profile = lo, hi, cap
                first = wall(r["series_first"])
                unit = timedelta(minutes=FRAMES[f])
                if (
                    not EPOCH
                    < wall(r["server_first"])
                    <= wall(r["terminal_first"])
                    <= first
                    <= active
                    or n > (active - first) // unit + 1
                    or (first - EPOCH) % unit
                    or (active - EPOCH) % unit
                ):
                    raise ValueError("series dates or count")
                frames[f] = (first, active, n, cap)
            elif r["status"] == "saved":
                if (
                    not profile
                    or not profile[0] <= lo < hi <= min(active, profile[1])
                    or cap != profile[2]
                    or wall(r["series_first"]) > lo
                    or hi - lo > timedelta(days=7)
                ):
                    raise ValueError("unconfirmed export")
                saved[f, lo, hi] = n
            else:
                raise ValueError("unexpected status")
    if frames.keys() != FRAMES.keys():
        raise ValueError("incomplete frame set")
    return frames, saved, ticks


def reconcile(folder: Path, store: Path, apply: bool, limit: int) -> None:
    expected = {}
    for p in sorted(folder.glob("manifest_*.tsv")):
        frames, saved, ticks = manifest(p)
        print(p.name, hashlib.sha256(p.read_bytes()).hexdigest(), "recent ticks", ticks)
        for f, values in frames.items():
            print(f, *values)
        for key, n in saved.items():
            if expected.setdefault(key, n) != n:
                raise ValueError("manifest count conflict")
    # Process only the requested pre-archive interval. No archive files read.
    paths = []
    present = set()
    for p in sorted(folder.glob("MQ17_M1_*.tsv"), reverse=True):
        key = bounds(p.name)
        if not START <= key[1] < key[2] <= FIRST:
            raise ValueError("outside extension")
        if key not in expected:
            raise ValueError("missing saved receipt")
        present.add(key)
        paths.append((key, p))
    for key in expected:
        if key[0] == "M1" and START <= key[1] < key[2] <= FIRST and key not in present:
            raise ValueError("manifest batch absent")
    if not paths:
        print("No M1 extension files")
        return
    if not 1 <= limit <= 32:
        raise ValueError("batch limit")
    with tempfile.TemporaryDirectory() as tmp:
        db = sqlite3.connect(store if apply else Path(tmp) / "preview.sqlite")
        try:
            if not apply and store.exists():
                source = sqlite3.connect(store.as_uri() + "?mode=ro", uri=True)
                try:
                    source.backup(db)
                finally:
                    source.close()
            done = 0
            for key, p in paths:
                if p.is_symlink() or p.stat().st_size > 3000000:
                    raise ValueError("unsafe batch")
                # Freeze bytes for the manifest count and parser together.
                copy = Path(tmp) / p.name
                raw = p.read_bytes()
                if len(raw.splitlines()) - 1 != expected[key]:
                    raise ValueError("manifest count mismatch")
                copy.write_bytes(raw)
                result = stage(db, copy, apply=True)
                if "checkpoint" not in result:
                    done += 1
                    print(p.name, result)
                if done >= limit:
                    break
            count, first, last = db.execute(
                "select count(*),min(wall),max(wall) from native where frame='M1' and wall>=? and wall<?",
                (START.isoformat(), FIRST.isoformat()),
            ).fetchone()
            print("staged" if apply else "preview", count, first, last)
            previous = FIRST
            for (_, lo, hi), p in paths:
                if hi < previous:
                    print("unexported interval", hi, previous)
                previous = min(lo, previous)
            if previous > START:
                print("earlier coverage pending", START, previous)
            print(
                "archive edge adjacent",
                bool(last and datetime.fromisoformat(last) + MIN == FIRST),
            )
        finally:
            db.close()


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser()
    cli.add_argument("--stage", action="store_true")
    cli.add_argument("--limit", type=int, default=12)
    args = cli.parse_args()
    reconcile(
        Path(os.environ["MT5_DIR"]).expanduser() / "history17",
        ROOT / "data/history17.sqlite",
        args.stage,
        args.limit,
    )
