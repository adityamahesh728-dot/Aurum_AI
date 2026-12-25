"""Content identity for the common market projection, excluding pagination."""

from hashlib import sha256
import json


def identity(d: dict) -> str:
    keys = "schema frame mode as_of status latest matrix levels quote warnings scenarios alignment".split()
    body = json.dumps(
        {k: d.get(k) for k in keys},
        sort_keys=True,
        allow_nan=False,
        separators=(",", ":"),
    )
    return "XAUUSD.15." + sha256(body.encode()).hexdigest()[:24]
