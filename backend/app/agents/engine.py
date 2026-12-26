"""Per-request blackboard, DAG scheduler, verification and deterministic reporting."""

import asyncio, json, re, time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from threading import BoundedSemaphore
from fastapi import HTTPException
from ..assistant.query import Request, parse
from .contracts import (
    Role as R,
    State as St,
    Message,
    Call,
    Receipt,
    Review,
    Result,
    Finding,
)
from . import tools
from .policies import Participant, plan, POLICIES, K, M, G

POOL = ThreadPoolExecutor(max_workers=2, thread_name_prefix="analysis19")

# Keep cancelled, non-preemptible source reads charged until they actually end.
IO_LIMIT = BoundedSemaphore(4)


async def read_local(fn, *args):
    if not IO_LIMIT.acquire(False):
        raise RuntimeError("Reader capacity exhausted")
    try:
        job = POOL.submit(fn, *args)
    except Exception:
        IO_LIMIT.release()
        raise
    job.add_done_callback(lambda _: IO_LIMIT.release())
    return await asyncio.wrap_future(job)


class Critic(Participant):
    role = R.CHECK

    @staticmethod
    def invalid_clock(s, body):
        if s.cutoff and (
            s.stamp != s.cutoff
            or body.get("quote")
            or any(k in body for k in ("metrics", "registry", "forward", "costs"))
        ):
            return True
        for values in [
            body.get("frames", {}).values(),
            body.get("patterns", {}).get("records", []),
            body.get("breaks", {}).get("marks", []),
            body.get("levels", {}).get("zones", []),
            body.get("events", {}).get("history", []),
        ]:
            for v in values:
                if any(
                    (v.get(k) or 0) > s.stamp
                    for k in (
                        "last",
                        "confirmation",
                        "detected",
                        "confirmed",
                        "at",
                        "time",
                    )
                ):
                    return True
        return False

    def verify(self, b: "Orchestrator") -> Review:
        s = b.snapshot
        bad = []
        for role, x in b.findings.items():
            receipts = b.records[role]
            if (
                x.role != role
                or len(set(x.refs)) != len(x.refs)
                or tuple(receipts) != x.refs
            ):
                bad.append(role)
                continue
            for key, r in receipts.items():
                if (
                    r.snapshot != s.id
                    or r.observed > s.stamp
                    or r.mode != s.mode
                    or key != r.tool
                ):
                    return Review(
                        verdict="BLOCKED", reason="Snapshot or timestamp mismatch"
                    )
                expected = tools.invoke(
                    Call(role=role, tool=key, snapshot=s.id), s, b.trusted
                )
                if expected != r or b.cache.get(key) != expected:
                    bad.append(role)
                    continue
                if key == "quote":
                    q = r.value
                    if all(q.get(k) is not None for k in ("ask", "bid", "spread")) and (
                        q["spread"] < 0 or abs(q["ask"] - q["bid"] - q["spread"]) > 1e-6
                    ):
                        return Review(
                            verdict="BLOCKED", reason="Inconsistent quote arithmetic"
                        )
            if role == G and any(
                not 0 <= r["score"] <= 100
                for r in b.trusted.get("rules", {}).get("checks", [])
            ):
                return Review(verdict="BLOCKED", reason="Invalid alignment range")
            if x.state == St.FAIL:
                if x.summary != "Analysis unavailable." or x.refs:
                    bad.append(role)
                continue
            if role == K and self.invalid_clock(s, b.trusted):
                return Review(
                    verdict="BLOCKED",
                    reason="Invalid evidence time or replay contamination",
                )
            check = b.policy(role)
            check.attempted = set(b.attempts[role])
            if check.conclude(
                {k: r.value for k, r in receipts.items()}
            ) != x or re.search(r"\d+\s*%|guaranteed|certain profit", x.summary, re.I):
                bad.append(role)
        if bad:
            return Review(
                verdict="REVISION_REQUIRED",
                revise=tuple(dict.fromkeys(bad)),
                reason="Rebuild inconsistent statements from original receipts",
            )
        risk = b.findings.get(K)
        if risk and risk.state != St.DONE:
            return Review(
                verdict="BLOCKED", reason="Current determination withheld by risk gate"
            )
        if risk and not s.cutoff and time.time() - b.trusted["quote"]["tick"] > 10:
            return Review(verdict="BLOCKED", reason="Quote expired during analysis")
        if b.context.cutoff and b.context.topics == ["quote"]:
            return Review(
                verdict="INSUFFICIENT_EVIDENCE",
                reason="Replay has no historical tick quote",
            )
        if not b.findings or any(
            x.state in (St.ABSTAIN, St.FAIL) or x.role == M and x.missing
            for x in b.findings.values()
        ):
            return Review(
                verdict="INSUFFICIENT_EVIDENCE",
                reason="Only partial observations verified",
            )
        return Review(
            verdict="ACCEPTED", reason="Verified against scoped source records"
        )


class Reporter(Participant):
    role = R.WRITE

    def __init__(self, q, c):
        text = q.question.lower()
        self.style = (
            "Quantitative"
            if q.advanced
            else (
                "Beginner"
                if re.search("simple|beginner", text)
                else (
                    "Evidence"
                    if "evidence" in text
                    else (
                        "Briefing"
                        if "brief" in c.topics
                        else (
                            "Research"
                            if set(c.topics) & {"history", "ml"}
                            else (
                                "Strategy comparison"
                                if "strategy" in c.topics
                                else "Technical" if "indicator" in c.topics else "Quick"
                            )
                        )
                    )
                )
            )
        )

    def render(self, findings: list[Finding], review: Review) -> str:
        if review.reason == "Replay has no historical tick quote":
            return "Replay contains closed bars only. No historical bid, ask or spread is verified."
        if review.verdict == "BLOCKED":
            return (
                "NO TRADE · "
                + review.reason
                + ". "
                + (
                    " ".join(
                        x.summary + " [" + ", ".join(x.refs) + "]" for x in findings
                    )
                    or "No current conclusion."
                )
            )
        lines = []
        for x in findings:
            if x.state != St.DONE:
                continue
            lines.append(x.summary + " [" + ", ".join(x.refs) + "]")
        conflicts = list(dict.fromkeys(v for x in findings for v in x.conflicts))
        if conflicts:
            lines.append("Disagreement · " + " ".join(conflicts))
        if any(x.missing for x in findings):
            lines.append("Some inputs are missing. See source details.")
        if self.style == "Briefing":
            lines.insert(0, "Closed-bar observations · rules remain research only.")
        if self.style == "Strategy comparison":
            lines.insert(0, "Compare directional hypotheses under the same conditions.")
        if self.style == "Beginner":
            lines.append(
                "Indicators describe past bars. They cannot guarantee the next move."
            )
        if self.style in ("Quantitative", "Evidence"):
            lines.extend(
                x.role + " needs " + ", ".join(x.missing) for x in findings if x.missing
            )
        return (
            " ".join(lines)
            if any(x.state == St.DONE for x in findings)
            else "Insufficient verified observations."
        )


class Orchestrator(Participant):
    role = R.PLAN

    def __init__(self, q: Request):
        self.start = time.perf_counter()
        self.request = uuid4().hex
        self.q = q
        self.context = c = parse(q)
        if (
            c.cutoff
            and (c.cutoff < 1 or set(c.topics) & {"history", "ml"})
            or c.mode != "strict"
            and set(c.topics) & {"history", "ml"}
        ):
            raise HTTPException(
                422,
                "Registered research requires a separate strict, non-replay request.",
            )
        if "this timestamp" in q.question.lower() and not c.cutoff:
            raise HTTPException(422, "Select a historical UTC cutoff.")
        self.tasks = {t.role: t for t in plan(c)}
        if len(self.tasks) == 3:
            raise HTTPException(422, "Select a supported market or research question.")
        self.states = {r: St.QUEUED for r in self.tasks}
        self.records = {}
        self.findings = {}
        self.events = []
        self.attempts = {}
        self.cache = {}
        self.reviews = []
        self.locks = {}
        self.remaining = self.tasks[R.PLAN].budget
        self.parallel = asyncio.Semaphore(2)

    def emit(self, role, status, payload, kind="transition", refs=(), incoming=False):
        if len(self.events) >= 180:
            raise HTTPException(503, "Event capacity exceeded")
        self.states[role] = status
        a, b = (R.PLAN, role) if incoming else (role, R.PLAN)
        self.events.append(
            Message(
                sender=a,
                recipient=b,
                request_id=self.request,
                snapshot=self.snapshot.id,
                timestamp=time.time(),
                kind=kind,
                payload=payload,
                status=status,
                refs=refs,
            )
        )

    def policy(self, role):
        return POLICIES[role](
            role,
            self.context,
            self.snapshot,
            self.q.question.lower(),
            tuple(
                self.findings[x] for x in self.tasks[role].depends if x in self.findings
            ),
        )

    async def acquire(self, call: Call) -> Receipt:
        spec = tools.TOOLS.get(call.tool)
        if not spec or call.role not in spec.roles or call.snapshot != self.snapshot.id:
            raise PermissionError()
        if self.remaining < spec.cost:
            raise ValueError()
        self.remaining -= spec.cost
        if spec.access in {"lab", "history", "progress"}:
            if self.snapshot.cutoff or self.snapshot.mode != "strict":
                raise PermissionError()
            async with self.locks.setdefault(spec.access, asyncio.Lock()):
                if spec.access not in self.loaded:
                    self.loaded.add(spec.access)
                    obj = await read_local(
                        tools.research, spec.access, self.context.frame
                    )
                    raw = tools.encode(obj)
                    if len(raw.encode()) > 120000:
                        raise ValueError("Study capacity")
                    allowed = {
                        k for k, v in tools.TOOLS.items() if v.access == spec.access
                    }
                    if set(obj) - allowed:
                        raise PermissionError()
                    self.trusted.update(json.loads(raw))
        if call.tool not in self.cache:
            self.cache[call.tool] = tools.invoke(call, self.snapshot, self.trusted)
        return self.cache[call.tool]

    async def execute(self, role: R) -> None:
        async with self.parallel:
            self.emit(role, St.RUNNING, "Assess available evidence")
            p = self.policy(role)
            self.records[role] = receipts = {}
            self.attempts[role] = p.attempted
            memory = {}
            for _ in range(self.tasks[role].budget):
                key = p.select(memory)
                if key is None:
                    break
                if key not in p.assignment(self.tasks[role].depends).capabilities:
                    raise PermissionError()
                p.attempted.add(key)
                self.emit(role, St.WAIT, key, "request")
                try:
                    r = await asyncio.wait_for(
                        self.acquire(
                            Call(role=role, tool=key, snapshot=self.snapshot.id)
                        ),
                        tools.TOOLS[key].timeout,
                    )
                except Exception as exc:
                    label = (
                        " rejected by provenance guard"
                        if isinstance(exc, ValueError)
                        and str(exc) == "Frozen source mismatch"
                        else " unavailable"
                    )
                    self.emit(role, St.RUNNING, key + label, "failure", incoming=True)
                    continue
                receipts[key] = r
                memory[key] = r.value
                self.emit(role, St.RUNNING, key, "response", (key,), True)
            x = p.conclude(memory)
            self.findings[role] = x
            self.emit(role, St.RUNNING, "Evidence assessed", "finding", x.refs)
            if x.conflicts:
                self.emit(
                    role, St.RUNNING, "Conflicting evidence", "disagreement", x.refs
                )
            self.emit(
                role,
                x.state,
                role.value,
                "abstention" if x.state == St.ABSTAIN else "completion",
                x.refs,
            )

    async def safe(self, r: R) -> None:
        try:
            await self.execute(r)
        except Exception:
            self.records[r] = {}
            self.findings[r] = Finding(
                role=r, state=St.FAIL, refs=(), summary="Analysis unavailable."
            )
            self.emit(r, St.FAIL, "Policy could not complete", "failure")

    async def run(self) -> Result:
        roles = set(self.tasks) & set(POLICIES)
        c = self.context
        self.loaded = set()
        try:
            self.snapshot = await read_local(
                tools.capture, c, roles, c.topics == ["quote"] and not c.cutoff
            )
        except HTTPException as e:
            if e.status_code == 422:
                raise
            self.snapshot = tools.seal(
                c, c.cutoff or int(time.time()), "UNAVAILABLE", {}
            )
        except Exception:
            self.snapshot = tools.seal(
                c, c.cutoff or int(time.time()), "UNAVAILABLE", {}
            )
        s = self.snapshot
        self.trusted = json.loads(s.body)
        if s.frame != c.frame or s.mode != c.mode or s.cutoff != c.cutoff:
            raise HTTPException(409, "Context changed")
        self.emit(R.PLAN, St.RUNNING, "Interpret objectives")
        for r, t in self.tasks.items():
            if r != R.PLAN:
                self.emit(r, St.QUEUED, t.objective, "assignment", incoming=True)
        self.emit(R.PLAN, St.RUNNING, "Plan ready")
        while roles:
            ready = [
                r
                for r in self.tasks
                if r in roles and not roles.intersection(self.tasks[r].depends)
            ]
            if not ready:
                raise ValueError("Cycle")
            await asyncio.gather(*(self.safe(r) for r in ready))
            roles.difference_update(ready)
        for iteration in range(self.tasks[R.CHECK].budget):
            self.emit(R.CHECK, St.RUNNING, "Check receipts and claims")
            review = Critic().verify(self)
            self.reviews.append(review)
            if review.verdict != "REVISION_REQUIRED":
                break
            self.emit(R.CHECK, St.WAIT, review.reason, "revision")
            if iteration == 2:
                review = Review(verdict="BLOCKED", reason="Revision limit reached")
                self.reviews.append(review)
                break
            redo = set(review.revise)
            for r, t in self.tasks.items():
                if r in POLICIES and (r in redo or redo.intersection(t.depends)):
                    for key in self.records[r]:
                        self.cache.pop(key, None)
                    redo.add(r)
                    self.emit(
                        r,
                        St.QUEUED,
                        "Recheck against frozen inputs",
                        "assignment",
                        incoming=True,
                    )
                    await self.safe(r)
        blocked = review.verdict == "BLOCKED"
        self.emit(
            R.CHECK, St.BLOCK if blocked else St.DONE, review.verdict, "completion"
        )
        self.emit(R.WRITE, St.RUNNING, "Compose reviewed report")
        findings = [self.findings[r] for r in self.tasks if r in self.findings]
        if blocked:
            findings = [
                x
                for x in findings
                if x.role == K
                and x.state == St.BLOCK
                and review.reason.startswith("Current determination")
            ]
        refs = list(dict.fromkeys(k for x in findings for k in x.refs))
        report = Reporter(self.q, c)
        answer = report.render(findings, review)
        self.emit(
            R.WRITE,
            St.BLOCK if blocked else St.DONE,
            "Report ready",
            "completion",
            tuple(refs),
        )
        self.emit(R.PLAN, St.DONE, "Request complete", "completion", tuple(refs))
        result = Result(
            request_id=self.request,
            snapshot=s.id,
            as_of=s.stamp,
            cutoff=c.cutoff,
            mode=c.mode,
            frame=c.frame,
            freshness=s.freshness,
            topics=tuple(c.topics),
            plan=list(self.tasks.values()),
            states=self.states,
            events=self.events,
            evidence=[self.cache[k] for k in refs],
            findings=findings,
            reviews=self.reviews,
            style=report.style,
            answer=answer,
            elapsed_ms=round((time.perf_counter() - self.start) * 1000, 2),
        )
        if len(result.model_dump_json().encode()) > 200000:
            raise HTTPException(503, "Select a narrower objective.")
        return result
