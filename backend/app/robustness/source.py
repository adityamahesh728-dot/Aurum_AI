"""Read-only pinned development inputs. Reject mixed modes and drift."""

import json, hashlib
from ..backtesting.jobs import (
    ROOT,
    BASE,
    RUNS,
    START,
    LIMIT,
    build_id,
    load,
    fingerprint,
    guard,
    digest,
)
from ..backtesting.replay import (
    contexts,
    FRAMES,
    observe,
    advance,
    evaluate,
    REGISTRY,
    OK,
)

PIN = "5b91ee941552b226c09353e32cb38cd8e98da86f4665ac4ba415144a5ba35b6b"
OUT = BASE / "robustness" / PIN


def protocol() -> dict:
    raw = (ROOT / "ROBUSTNESS_PROTOCOL.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Manifest drift")
    p = json.loads(raw)
    guard(p["start"], p["end"])
    if p["mode"] != "strict" or build_id() != p["code"] or fingerprint() != p["pin"]:
        raise ValueError("Frozen source mismatch")
    return p


def archive(p: dict) -> dict:
    a = load(BASE / ("archive" + str(LIMIT)))
    if (
        a["mode"] != "strict"
        or a["pin"] != p["pin"]
        or digest(["strict", a["groups"], a["gaps"]]) != p["dataset"]
    ):
        raise ValueError("Unapproved archive")
    return a


def study(p: dict, frame: str) -> tuple[dict, dict, dict]:
    key, sha = p["evidence"][frame]
    folder = RUNS / key
    r = load(folder / "report")
    if any(r[k] != p[k] for k in ("code", "dataset", "pin")) or any(
        r["request"][k] != p[k] for k in ("mode", "start", "end")
    ):
        raise ValueError("Unexpected study")
    x = load(folder / "evidence")
    if digest(x) != sha or any(
        not START <= b["time"] < b["end"] <= LIMIT for b in x["bars"]
    ):
        raise ValueError("Invalid evidence")
    return x, r, load(folder / "matrix")


def ages(a: dict, frame: str, x: dict) -> list[int]:
    previous = {}
    seq = None
    out = []
    for b, d, e, g in contexts(a, frame, START + 1, lambda: None):
        if g != seq:
            previous.clear()
            seq = g
        for side in (1, -1):
            ctx = observe(d, e, side)
            for rule in REGISTRY:
                k = (rule.id, side)
                row = evaluate(rule, ctx)
                v = advance(previous.get(k), row, b["end"], FRAMES[frame] * 60)
                previous[k] = v
                if v["status"] == OK and v["confirmed"] == b["end"]:
                    s = x["signals"][len(out)]
                    if s["at"] != b["end"] or (s["row"]["id"], s["row"]["side"]) != k:
                        raise ValueError("Confirmation drift")
                    out.append((b["end"] - v["first"]) // (60 * FRAMES[frame]))
    if len(out) != len(x["signals"]):
        raise ValueError("Missing confirmations")
    return out
