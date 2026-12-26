"""Bounded evidence policies. No prompt-derived executable operations."""

from dataclasses import dataclass, field
import re
from ..assistant.query import Context
from .contracts import Role as R, State as St, Finding, Task
from .tools import Snapshot, T, S, P, G, K, M, TOOLS

GOALS = {
    R.PLAN: "Route permitted objectives",
    T: "Assess indicator agreement",
    S: "Locate structural boundaries",
    P: "Verify pattern lifecycle",
    G: "Compare rule requirements",
    K: "Gate market claims",
    M: "Separate research and deployment evidence",
    R.CHECK: "Verify provenance and statements",
    R.WRITE: "Explain reviewed observations",
}


class Participant:
    role: R

    def assignment(self, dependencies: tuple[R, ...]) -> Task:
        return assignment(self.role, dependencies)


def assignment(role: R, deps: tuple[R, ...]) -> Task:
    capabilities = tuple(k for k, v in TOOLS.items() if role in v.roles)
    return Task(
        role=role,
        objective=GOALS[role],
        depends=deps,
        capabilities=capabilities or (GOALS[role],),
        budget={R.PLAN: 48, R.CHECK: 3, R.WRITE: 1}.get(role, 6),
    )


def plan(c: Context) -> list[Task]:
    topics = set(c.topics)
    roles = []
    for role, keys in [
        (T, "trend indicator"),
        (S, "level structure change scenario"),
        (P, "pattern"),
        (G, "strategy"),
        (M, "ml history"),
    ]:
        if topics.intersection(keys.split()) or "brief" in topics and role != M:
            roles.append(role)
    if any(x != M for x in roles) or "quote" in topics:
        roles.append(K)
    tasks = [assignment(R.PLAN, ())]
    for r in roles:
        deps = [x for x in roles if (r == K and x != K) or (r == G and x in (T, S, P))]
        tasks.append(assignment(r, tuple(deps or [R.PLAN])))
    tasks.extend(
        [assignment(R.CHECK, tuple(roles or [R.PLAN])), assignment(R.WRITE, (R.CHECK,))]
    )
    return tasks


def sign(text: str | None) -> int:
    v = (text or "").lower()
    return int("bull" in v or "positive" in v) - int("bear" in v or "negative" in v)


def opposed(d: dict) -> bool:
    return (
        sign(d.get("trend", {}).get("trend"))
        * sign(d.get("momentum", {}).get("momentum"))
        < 0
    )


@dataclass
class Specialist(Participant):
    role: R
    c: Context
    s: Snapshot
    text: str
    prior: tuple[Finding, ...]
    attempted: set[str] = field(default_factory=set)

    def select(self, memory: dict) -> str | None:
        return next(
            (k for k in dict.fromkeys(self.actions(memory)) if k not in self.attempted),
            None,
        )

    @property
    def retrospective(self) -> bool:
        return not self.c.cutoff and self.c.mode == "strict"

    def conclude(self, memory: dict) -> Finding:
        missing = sorted(self.attempted - memory.keys())
        conflicts = []
        summary = self.assess(memory, conflicts, missing)
        status = St.DONE if summary else St.ABSTAIN
        if self.role == K and (not summary or summary.startswith("Blocked")):
            status = St.BLOCK
        return Finding(
            role=self.role,
            state=status,
            refs=tuple(memory),
            summary=summary or "Insufficient qualifying evidence.",
            conflicts=tuple(dict.fromkeys(conflicts)),
            missing=tuple(dict.fromkeys(missing)),
        )


class Technical(Specialist):
    def actions(self, d: dict) -> list[str]:
        keys = ["trend", "momentum"]
        if (
            "brief" in self.c.topics
            or re.search("volatil|atr|bollinger|technical|regime", self.text)
            or d.get("trend", {}).get("strength") == "Weak"
        ):
            keys.append("volatility")
        if (
            opposed(d)
            or "trend" in self.c.topics
            or "trend" in self.attempted
            and not d.get("trend", {}).get("trend")
        ):
            keys.append("frames")
        return keys

    def assess(self, d: dict, conflicts: list[str], missing: list[str]) -> str:
        a = d.get("trend", {})
        b = d.get("momentum", {})
        if opposed(d):
            conflicts.append("Momentum opposes trend.")
        frames = {
            f: x["trend"]
            for f, x in d.get("frames", {}).items()
            if not x.get("late") and x.get("trend")
        }
        if {sign(x) for x in frames.values()} >= {-1, 1}:
            conflicts.append("Timeframes disagree.")
        for f in re.findall(r"\b(?:m1|m5|m15|h1|h4)\b", self.text):
            if f.upper() not in frames:
                missing.append(f.upper() + " timely trend")
        for obj in (a, b, d.get("volatility", {})):
            missing.extend(k for k, v in obj.items() if v is None)
        details = [
            f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}"
            for k, v in {**a, **b, **d.get("volatility", {})}.items()
            if v is not None
            and k not in ("reason", "close")
            and (
                k in ("trend", "strength", "momentum", "regime", "volatility")
                or k in self.text
                or k.rstrip("0123456789") in self.text
            )
        ]
        if frames:
            details.append(
                "Timely frames: " + ", ".join(f + " " + x for f, x in frames.items())
            )
        if (
            not any(
                v is not None
                for v in [
                    a.get("trend"),
                    b.get("momentum"),
                    a.get("adx"),
                    b.get("rsi"),
                    d.get("volatility", {}).get("atr"),
                ]
            )
            and not frames
        ):
            return ""
        return " · ".join(details) or "Partial indicators only."


class Structure(Specialist):
    def actions(self, d: dict) -> list[str]:
        keys = ["levels"] if "level" in self.c.topics else ["breaks"]
        if set(self.c.topics) & {
            "brief",
            "structure",
            "scenario",
            "change",
        } or not d.get("levels", {}).get("zones"):
            keys += ["breaks", "levels", "liquidity"]
        if "scenario" in self.c.topics:
            keys.append("scenarios")
        if "change" in self.c.topics:
            keys.append("events")
        if d.get("breaks", {}).get("direction") != d.get("breaks", {}).get("external"):
            keys.append("frames")
        return keys

    def assess(self, d: dict, conflicts: list[str], missing: list[str]) -> str:
        b = d.get("breaks", {})
        if (b.get("direction") or 0) * (b.get("external") or 0) < 0:
            conflicts.append("Internal and external structures oppose.")
        details = []
        for role in ("support", "resistance"):
            zones = [
                z for z in d.get("levels", {}).get("zones", []) if z["role"] == role
            ]
            if zones:
                z = min(zones, key=lambda z: z["distance"])
                details.append(f"{z['frame']} {role} {z['lower']:.2f}–{z['upper']:.2f}")
        if not details:
            missing.append("eligible boundaries")
        for layer in ("internal", "external"):
            events = [x for x in b.get("marks", []) if x.get("layer") == layer]
            if events:
                details.append(layer + " " + events[-1]["kind"])
        liq = d.get("liquidity", {})
        if liq.get("sweeps"):
            details.append("Sweep recorded")
        if b.get("position") is not None:
            pos = b["position"]
            details.append(
                "Outside range"
                if not 0 <= pos <= 1
                else (
                    "Premium"
                    if pos > 0.5
                    else "Discount" if pos < 0.5 else "Equilibrium"
                )
            )
        if liq.get("areas"):
            details.append("Candidate regions in evidence")
        recent = d.get("events", {}).get("history", [])
        conditions = d.get("scenarios", {}).get("conditions", [])
        if conditions:
            details.append(
                "Conditional only: "
                + conditions[0]["condition"]
                + " · "
                + conditions[0]["invalidation"]
            )
        if recent:
            details.append("Latest recorded change: " + recent[0]["kind"])
        return (
            " · ".join(details) + ". Price action only, no order-flow inference."
            if details
            else ""
        )


class Pattern(Specialist):
    def actions(self, d: dict) -> list[str]:
        if not d:
            return ["patterns", "frames", "events"]
        records = d.get("patterns", {}).get("records", [])
        return ["patterns"] + (["geometry"] if records else []) + ["frames", "events"]

    def assess(self, d: dict, conflicts: list[str], missing: list[str]) -> str:
        rows = d.get("patterns", {}).get("records", [])
        if not rows:
            missing.append("active matching pattern")
            return ""
        if len({x["direction"] for x in rows if x["direction"]}) > 1:
            conflicts.append("Competing pattern directions.")
        p = max(rows, key=lambda x: (bool(x.get("confirmation")), x["detected"]))
        if p["id"] not in d.get("geometry", {}):
            missing.append("geometry")
            return ""
        if p.get("confirmation", 0) and p["confirmation"] > self.s.stamp:
            return ""
        if re.search("expired|invalid|failed", p["state"], re.I):
            return ""
        other = [
            k
            for k, x in d.get("frames", {}).items()
            if k != self.c.frame
            and not x.get("late")
            and (x.get("pattern") or {}).get("name") == p["name"]
        ]
        if not p.get("confirmation"):
            missing.append("confirmation")
        return (
            p["name"]
            + " · "
            + p["state"]
            + ". "
            + ("Also observed on " + ", ".join(other) + ". " if other else "")
            + "Related detections are not independent confirmations."
        )


class Strategy(Specialist):
    def actions(self, d: dict) -> list[str]:
        keys = ["rules"]
        rows = d.get("rules", {}).get("checks", [])
        if any(x["missing"] for x in rows):
            keys.append("levels")
        if rows and self.retrospective:
            keys.append("costs")
        return keys

    def assess(self, d: dict, conflicts: list[str], missing: list[str]) -> str:
        rows = d.get("rules", {}).get("checks", [])
        if not rows:
            return ""
        if any(x.state != St.DONE for x in self.prior):
            missing.append("supporting context")
        matches = [x for x in rows if x["status"] == "Conditions satisfied"]
        if len({x["side"] for x in matches}) > 1:
            conflicts.append("Opposite hypotheses meet rules.")
        top = max(matches or rows, key=lambda x: x["score"])
        h = d.get("costs", {}).get("rules", {}).get(top["id"])
        desc = f"{top['name']} ({'bullish' if top['side']==1 else 'bearish'}) · {top['status']} · alignment {top['score']}, not probability."
        if len(rows) > 1:
            other = next(
                (x for x in rows if x["id"] == top["id"] and x["side"] != top["side"]),
                None,
            )
            if other:
                desc += f" Opposite hypothesis: {other['status']}."
        if h:
            desc += f" Simulation: {h['category']}. Costs can change net returns."
        else:
            missing.append("historical cost evidence")
        return desc


class Research(Specialist):
    def actions(self, d: dict) -> list[str]:
        keys = []
        if "ml" in self.c.topics:
            if not re.search("forward|prospective|shadow", self.text):
                keys += ["registry", "metrics"]
            if re.search("feature|importance|shap", self.text):
                keys.append("importance")
            if (
                re.search("forward|prospective|shadow|reliab|deploy", self.text)
                or "registry" in self.attempted
                and "registry" not in d
            ):
                keys.append("forward")
        if "history" in self.c.topics:
            keys.append("costs")
        return keys

    def assess(self, d: dict, conflicts: list[str], missing: list[str]) -> str:
        result = []
        if d.get("registry"):
            value = d["registry"]["baseline"].get("accuracy")
            result.append(
                "Development frequency baseline"
                + (f" accuracy {value:.4f}." if value is not None else " unavailable.")
            )
        f = d.get("forward", {})
        if f.get("issued") is not None:
            result.append(
                f"Prospective monitoring: {f['issued']} origins. Counts alone cannot validate predictive skill."
            )
        if d.get("metrics"):
            result.append(
                "Development accuracy and calibration are reported separately per registered model."
            )
        if d.get("importance"):
            result.append(
                "First-fold SHAP magnitudes describe contributions, not causal effects."
            )
        if d.get("costs"):
            result.append(
                "Historical simulation only. Inspect net results, cost and intervals per strategy."
            )
        return " ".join(result) + " Deployment blocked." if result else ""


class Risk(Specialist):
    def actions(self, d: dict) -> list[str]:
        keys = [] if self.c.cutoff else ["quote"]
        if self.c.topics != ["quote"] or self.c.cutoff:
            keys += ["quality", "frames"]
            if d.get("quality", {}).get("warnings"):
                keys.append("volatility")
            if self.retrospective and any(x.role == G for x in self.prior):
                keys.append("costs")
        return keys

    def assess(self, d: dict, conflicts: list[str], missing: list[str]) -> str:
        q = d.get("quote", {})
        quality = d.get("quality", {})
        reasons = []
        if not self.c.cutoff:
            if (
                self.s.freshness != "LIVE"
                or q.get("status") != "LIVE"
                or not q.get("connected")
                or q.get("age") is None
                or not 0 <= q["age"] <= 10
                or not q.get("tick")
                or self.s.stamp - q["tick"] > 10
            ):
                reasons.append("stale or unverified quote")
            if any(q.get(k) is None for k in ("spread", "bid", "ask")):
                reasons.append("incomplete quote")
            baseline = quality.get("median")
            if baseline and (q.get("spread") or 0) > 2 * baseline:
                reasons.append("wide spread")
            if not baseline:
                missing.append("spread reference")
        if self.c.cutoff and (
            self.s.freshness != "HISTORICAL" or self.s.stamp != self.c.cutoff
        ):
            reasons.append("invalid replay")
        if "quality" in self.attempted:
            if quality.get("late", True) or not quality.get("last"):
                reasons.append("no timely closed candle")
            missing.extend(quality.get("missing", []))
            if any(name in self.text for name in quality.get("missing", [])):
                reasons.append("requested indicator unavailable")
            if "frames" not in d:
                reasons.append("missing frame checks")
            if self.c.frame not in d.get("frames", {}):
                reasons.append("requested timeframe unavailable")
            conflicts.extend(quality.get("conflicts", []))
            missing.extend(
                f + " unavailable"
                for f, x in d.get("frames", {}).items()
                if x.get("late") or not x.get("last")
            )
            for w in quality.get("warnings", []):
                if re.search("gap|session|volatility|incomplete", w, re.I):
                    reasons.append(w)
            if self.c.mode != "strict":
                reasons.append("research continuity")
        if any(x.role == G and x.missing for x in self.prior):
            missing.append("verified strategy history")
        if any(x.state == St.FAIL for x in self.prior):
            reasons.append("incomplete evidence")
        for previous in self.prior:
            conflicts.extend(previous.conflicts)
        if "costs" in d and any(
            x.get("meanCostR") for x in d["costs"]["rules"].values()
        ):
            missing.append("actual execution costs")
        if reasons:
            stale = (
                f" Last recorded spread {q['spread']:.2f} USD."
                if q.get("spread") is not None and q.get("tick")
                else ""
            )
            return (
                "Blocked · "
                + ", ".join(reasons)
                + ". NO TRADE. Dated observations only."
                + stale
            )
        if self.c.cutoff:
            return "Historical bars only. No live quotation."
        return (
            f"Quoted spread {q['spread']:.2f} USD at capture. No execution inference."
        )


POLICIES = {T: Technical, S: Structure, P: Pattern, G: Strategy, K: Risk, M: Research}
