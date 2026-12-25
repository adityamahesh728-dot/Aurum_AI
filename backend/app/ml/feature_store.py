"""Atomic, content-addressed segment checkpoints. Publish a manifest last."""

import gzip, json, os, tempfile
from pathlib import Path
from hashlib import sha256
from ..storage import ROOT
from .schema import digest

BASE = ROOT / "data" / "ml"


def atomic(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(body)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def save(path: Path, obj: object) -> None:
    atomic(
        path,
        json.dumps(
            obj, allow_nan=False, sort_keys=True, separators=(",", ":")
        ).encode(),
    )


def part(folder: Path, key: str, kind: str, rows: list) -> dict:
    path = folder / (key + "." + kind + ".jsonl.gz")
    raw = b"".join(
        json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        + b"\n"
        for row in rows
    )
    body = gzip.compress(raw, compresslevel=3, mtime=0)
    if path.exists() and path.read_bytes() != body:
        raise ValueError("Checkpoint collision")
    if not path.exists():
        atomic(path, body)
    return dict(
        file=path.name,
        sha256=sha256(body).hexdigest(),
        count=len(rows),
        bytes=len(body),
    )


def load(folder: Path, ref: dict):
    body = (folder / ref["file"]).read_bytes()
    if sha256(body).hexdigest() != ref["sha256"]:
        raise ValueError("Corrupt checkpoint")
    for line in gzip.decompress(body).splitlines():
        yield json.loads(line)


def code_version() -> str:
    root = ROOT / "backend" / "app"
    return digest(
        [
            (str(p.relative_to(root)), sha256(p.read_bytes()).hexdigest())
            for p in sorted(root.rglob("*.py"))
            if (
                p.parent.name == "ml"
                and p.stem
                in (
                    "schema",
                    "feature_registry",
                    "price_features",
                    "context",
                    "labels",
                    "datasets",
                    "eligibility",
                    "multitimeframe_features",
                    "feature_store",
                )
            )
            or p.parent.name in ("analysis", "patterns", "structure", "zones")
            or p.stem in ("ingest", "sessions", "history_policy")
        ]
    )
