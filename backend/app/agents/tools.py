"""Single-pass acquisition and allowlisted projections. No user-provided paths."""

from dataclasses import dataclass
from datetime import datetime, UTC
import json, time, hashlib
from ..assistant import source
from ..assistant.query import Context
from ..intelligence import pick, stream
from .. import workspace
from .contracts import Role as R, Call, Receipt, encode


@dataclass(frozen=True)
class Tool:
    description: str
    roles: tuple[R, ...]
    access: str
    cost: int = 1
    timeout: float = 1
    failure: str = "withhold"
    input: type = Call
    output: type = Receipt


T, S, P, G, K, M = R.TECH, R.STRUCT, R.PAT, R.STRAT, R.RISK, R.ML
TOOLS = {
    "quote": Tool("Atomic bid, ask, tick and spread", (K,), "feed"),
    "quality": Tool("Warm-up, gaps, spread reference and warnings", (K,), "market"),
    "trend": Tool("Trend, strength, moving averages and ADX", (T,), "market"),
    "momentum": Tool("RSI and MACD components", (T,), "market"),
    "volatility": Tool("ATR, Bollinger envelope and regime", (T, K), "market"),
    "scenarios": Tool("Conditional close and invalidation boundaries", (S,), "market"),
    "frames": Tool("Closed timeframe alignment", (T, S, P, K), "market"),
    "levels": Tool("Confirmed support and resistance bands", (S, G), "market"),
    "breaks": Tool("Swings and internal/external breaks", (S,), "market"),
    "liquidity": Tool("Sweeps, gaps, block candidates and range", (S,), "market"),
    "patterns": Tool("Distinct pattern lifecycle records", (P,), "market"),
    "geometry": Tool("Pattern anchors and boundaries", (P,), "market"),
    "events": Tool(
        "Historical confirmations and failures within snapshot", (P, S), "market"
    ),
    "rules": Tool("Directional rule checks", (G,), "market", 2),
    "costs": Tool(
        "Frozen net simulation and cost assumptions", (G, K, M), "history", 2, 3
    ),
    "registry": Tool("Authorized development scope and baseline", (M,), "lab", 2, 3),
    "metrics": Tool("Development scores and calibration", (M,), "lab", 2, 3),
    "importance": Tool("First-fold feature attribution", (M,), "lab", 2, 3),
    "forward": Tool("Prospective aggregate counters only", (M,), "progress", 2, 3),
}


@dataclass(frozen=True)
class Snapshot:
    id: str
    frame: str
    mode: str
    cutoff: int | None
    stamp: int
    freshness: str
    body: str


def seal(c: Context, stamp: int, status: str, body: dict) -> Snapshot:
    raw = encode(body)
    if len(raw.encode()) > 400000:
        raise ValueError("Snapshot capacity")
    key = hashlib.sha256(
        encode([c.frame, c.mode, c.cutoff, stamp, status, raw]).encode()
    ).hexdigest()
    return Snapshot(key, c.frame, c.mode, c.cutoff, stamp, status, raw)


def capture(c: Context, roles: set[R], only_quote: bool) -> Snapshot:
    out = {}
    status = "OFFLINE STUDY"
    stamp = c.cutoff or int(time.time())
    if K in roles:
        if only_quote:
            q = stream("M1", datetime.now(UTC))
            stamp = q["server_time"]
            status = q["status"]
            out["quote"] = pick(q, "tick bid ask spread connected age status")
        else:
            d, e = workspace.snapshot(c.frame, c.mode, c.cutoff, 240)
            stamp, status = d["as_of"], d["status"]
            m = workspace.selected(d)
            if c.cutoff and (
                stamp != c.cutoff or d.get("quote") or status != "HISTORICAL"
            ):
                raise ValueError("Replay boundary")
            if d["frame"] != c.frame or d["mode"] != c.mode:
                raise ValueError("Scope mismatch")
            if any((x.get("last") or 0) > stamp for x in d["matrix"]):
                raise ValueError("Future frame")
            v = e["rows"][-1] if e["rows"] else {}
            a = m["technical"]
            patterns = {
                p["id"]: p
                for p in e["patterns"]
                if p["active"]
                and p["detected"] <= stamp
                and (not c.pattern or c.pattern in p["name"].lower())
            }
            relevant = list(patterns.values())[-8:]
            marks = d["marks"]
            out.update(
                quote=d.get("quote") or {},
                quality=dict(
                    last=m["last"],
                    late=m["late"],
                    bars=m["bars"],
                    warnings=d["warnings"],
                    median=d.get("spread_median"),
                    conflicts=d["brief"].get("conflicts") or [],
                    missing=[
                        k for k in ("adx", "atr", "rsi", "ema200") if v.get(k) is None
                    ],
                ),
                trend={
                    **pick(a, "trend strength"),
                    **pick(v, "ema20 ema50 ema200 adx close"),
                },
                momentum={
                    **pick(a, "momentum"),
                    **pick(v, "rsi histogram macd signal"),
                },
                volatility={
                    **pick(a, "regime reason"),
                    **pick(v, "atr atr_pct upper lower"),
                    "volatility": m.get("volatility"),
                },
                scenarios={
                    "conditions": [
                        pick(x, "name condition invalidation missing")
                        for x in d["scenarios"]
                    ]
                },
                frames={
                    x["frame"]: {
                        **pick(x, "last late direction"),
                        **pick(x["technical"], "trend momentum regime"),
                        "pattern": pick(x.get("pattern") or {}, "name state"),
                    }
                    for x in d["matrix"]
                },
                levels={
                    "zones": [
                        z
                        for z in d["levels"]
                        if (not c.reference or c.reference == z["id"])
                        and (not c.role or z["role"] == c.role)
                    ]
                },
                breaks={
                    **pick(m, "external direction position sequence"),
                    "marks": [x for x in marks if x["kind"] != "Sweep"][-16:],
                },
                liquidity={
                    "sweeps": [x for x in marks if x["kind"] == "Sweep"][-5:],
                    "areas": [pick(x, "kind low high origin") for x in d["areas"][-8:]],
                    "range": d.get("fibonacci"),
                },
                patterns={
                    "records": [
                        pick(
                            p,
                            "id name state confirmation detected invalidation expires_after direction",
                        )
                        for p in relevant
                    ]
                },
                geometry={
                    p["id"]: pick(p, "anchors levels formation") for p in relevant
                },
                events={
                    "history": [
                        pick(x, "frame kind at level")
                        for x in d["timeline"]
                        if x["at"] <= stamp
                    ][:12]
                },
            )
            if G in roles:
                rows = workspace.rules(d, e)
                out["rules"] = {
                    "checks": [
                        pick(r, "id name side score status passed missing risks")
                        for r in rows
                        if not c.strategy or r["id"] == c.strategy
                    ]
                }
    return seal(c, stamp, status, out)


def research(group: str, frame: str) -> dict:
    if group not in ("lab", "progress", "history"):
        raise PermissionError()
    if group == "progress":
        return {
            "forward": pick(
                source.progress(),
                "version issuer review opportunities issued forecasts outcomes coverage",
            )
        }
    if group == "history":
        h = source.study()
        rows = h["reports"].get(frame, {}).get("rules", {})
        return (
            {
                "costs": {
                    "rules": {
                        k: pick(
                            v, "category closed expectancy meanCostR total grossR ci"
                        )
                        for k, v in rows.items()
                    },
                    "protocol": pick(h["protocol"], "version end costs"),
                }
            }
            if rows
            else {}
        )
    lab = source.lab()
    if not lab:
        return {}
    scores, importance = {}, {}
    for name, x in list(lab["models"].items())[:7]:
        scores[name] = {
            k: pick(v, "accuracy brier ece") for k, v in x["scores"].items()
        }
        if x["shap"]:
            f = x["shap"][0]["features"]
            importance[name] = {
                k: f[k]["magnitude"]
                for k in sorted(f, key=lambda k: -f[k]["magnitude"])[:4]
            }
    return {
        "registry": {
            "scope": pick(lab["meta"], "target deployment status frame"),
            "end": lab["clocks"][-1],
            "baseline": pick(lab["frequency"], "accuracy brier ece"),
        },
        "metrics": scores,
        "importance": importance,
    }


def invoke(call: Call, s: Snapshot, body: dict) -> Receipt:
    spec = TOOLS.get(call.tool)
    if not spec or call.role not in spec.roles or call.snapshot != s.id:
        raise PermissionError()
    if spec.access in {"history", "lab", "progress"} and (
        s.cutoff or s.mode != "strict"
    ):
        raise PermissionError()
    if s.cutoff and call.tool == "quote":
        raise PermissionError()
    data = body[call.tool]
    if not isinstance(data, dict) or not data:
        raise ValueError()
    frame = (
        "M15"
        if spec.access in {"lab", "progress"}
        else (
            "tick"
            if call.tool == "quote"
            else "multi" if call.tool in {"frames", "events"} else s.frame
        )
    )
    at = (
        data.get("tick")
        if call.tool == "quote"
        else (
            body.get("registry", {}).get("end")
            if spec.access == "lab"
            else (
                data["protocol"]["end"]
                if call.tool == "costs"
                else (
                    body.get("quality", {}).get("last") if frame == s.frame else s.stamp
                )
            )
        )
    ) or s.stamp
    if at > s.stamp:
        raise ValueError()
    return Receipt(
        id=call.tool,
        source={
            "market": "XAUUSD closed-bar workspace",
            "feed": "XAUUSD quote at capture",
            "lab": "Development reliability registry",
            "progress": "Prospective aggregate health",
            "history": "Frozen simulation report",
        }[spec.access],
        snapshot=s.id,
        tool=call.tool,
        frame=frame,
        mode=s.mode,
        observed=at,
        data=encode(data),
    )
