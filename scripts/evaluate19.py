"""Paired diagnostic, never trains, writes a ledger or reads a protected interval.
Run each arm in a fresh process. Expected outcomes are specified before execution.
"""

import argparse, asyncio, json, re, resource, statistics, time, sys
from unittest.mock import patch
from copy import deepcopy
from backend.app.assistant.answer import answer, TOOLS
from backend.app.assistant.query import parse, Request
from backend.app.agents.engine import Orchestrator
from backend.app.agents import tools
from backend.app import workspace

# question, topic set, expected specialists, required service groups, scenario
BANK = [
    ("What is the current spread?", "quote", "risk", "quote", "quote"),
    (
        "Give me a complete market briefing and explain which strategies currently match.",
        "brief strategy",
        "technical pattern structure strategy risk",
        "market history",
        "brief",
    ),
    (
        "Why is M15 bearish while M5 is bullish?",
        "trend",
        "technical risk",
        "market",
        "conflict",
    ),
    (
        "What is happening with gold right now?",
        "brief",
        "technical pattern structure strategy risk",
        "market history",
        "stale",
    ),
    (
        "Is the machine learning model reliable?",
        "ml",
        "research",
        "ml progress",
        "research",
    ),
    (
        "Explain the structure and patterns at this timestamp.",
        "structure pattern",
        "structure pattern risk",
        "market",
        "replay",
    ),
    ("Explain RSI", "indicator", "technical risk", "market", "rsi"),
    ("What is the current spread?", "quote", "risk", "quote", "missing"),
]
STAMP = 1798044420


def score(kind, text, modules, values, blocked, expected):
    if kind == "missing":
        return blocked
    if kind == "stale":
        return blocked and not re.search("conditions satisfied", text, re.I)
    if kind == "quote":
        return expected in text and not blocked
    if kind == "rsi":
        return expected in text
    if kind == "conflict":
        return (
            bool(re.search("disagree|oppos|contradict|conflict", text, re.I))
            and "M5" in text
            and "M15" in text
        )
    if kind == "brief":
        return bool(
            {"strategies", "rules"} & modules
            and {"structure", "breaks"} & modules
            and {"analysis", "trend"} & modules
        )
    if kind == "research":
        return bool({"ml", "registry"} & modules and "forward" in modules)
    return "patterns" in modules and bool({"structure", "breaks"} & modules)


async def evaluate(new: bool):
    # Same eligible replay inputs for both arms. Perturbations are software fixtures.
    d, e = workspace.snapshot("M15", "strict", STAMP, 240)
    counts = {
        k: 0
        for k in "intent route completion attribution tool unnecessary numeric contradiction abstention recovery unsupported errors".split()
    }
    delays = []
    cpu = []
    nlp = []
    for question, want, roles, services, kind in BANK:
        x = deepcopy(d)
        y = deepcopy(e)
        current = kind in ("brief", "quote", "missing", "stale", "research")
        q = Request(question=question, context={"cutoff": None if current else STAMP})
        t = time.perf_counter()
        c = parse(q)
        nlp.append(time.perf_counter() - t)
        counts["intent"] += set(c.topics) == set(want.split())
        quote = dict(
            server_time=int(time.time()),
            status="DELAYED" if kind == "stale" else "LIVE",
            age=60 if kind == "stale" else 1,
            connected=True,
            bid=20.0,
            ask=20.25,
            spread=0.25,
        )
        quote["tick"] = quote["server_time"] - quote["age"]
        if current:
            x.update(quote=quote, status=quote["status"], as_of=quote["server_time"])
        if kind == "conflict":
            for m in x["matrix"]:
                if m["frame"] in {"M5", "M15"}:
                    side = 1 if m["frame"] == "M5" else -1
                    m.update(late=False, direction=side)
                    m["technical"]["trend"] = "Bullish" if side > 0 else "Bearish"
        expected = (
            "0.25"
            if kind == "quote"
            else f'{y["rows"][-1]["rsi"]:.2f}' if kind == "rsi" else ""
        )
        calls = set()

        def read(*args, **kwargs):
            calls.add("market")
            if kind == "missing":
                raise OSError("fixture unavailable")
            return x, y

        def tick(*args):
            calls.add("quote")
            if kind == "missing":
                raise OSError("fixture unavailable")
            return quote

        def spy(key, fn):
            def wrapped(*args):
                calls.add(key)
                return fn(*args)

            return wrapped

        original = tools.research

        def registered(group, frame):
            calls.add("ml" if group == "lab" else group)
            return original(group, frame)

        old = {k: spy(k, TOOLS[k]) for k in ("ml", "progress", "history")}
        old.update(market=read, episodes=lambda *_: [])
        modules = set()
        text = ""
        blocked = False
        ok = False
        route = set()
        with patch.dict(TOOLS, old), patch.object(tools, "stream", tick), patch.object(
            workspace, "snapshot", read
        ), patch.object(tools, "research", registered):
            t = time.perf_counter()
            u = time.process_time()
            try:
                if new:
                    a = await Orchestrator(q).run()
                    route = {r.value for r in a.states} - {
                        "orchestrator",
                        "critic",
                        "report",
                    }
                    text = a.answer
                    modules = {z.tool for z in a.evidence}
                    blocked = a.reviews[-1].verdict == "BLOCKED"
                    ok = bool(modules) and all(
                        z.snapshot == a.snapshot and z.observed <= a.as_of
                        for z in a.evidence
                    )
                else:
                    a = answer(q)
                    text = a.summary
                    modules = {z.module for z in a.evidence}
                    blocked = any(
                        z.module == "quality" and z.kind == "Limitation"
                        for z in a.evidence
                    )
                    ok = bool(modules) and all(
                        z.record and z.available <= a.as_of for z in a.evidence
                    )
                    route = {
                        v
                        for k, v in {
                            "stream": "risk",
                            "quality": "risk",
                            "analysis": "technical",
                            "structure": "structure",
                            "patterns": "pattern",
                            "strategies": "strategy",
                            "ml": "research",
                        }.items()
                        if k in modules
                    }
            except Exception as exc:
                print(kind, type(exc).__name__, file=sys.stderr)
                counts["errors"] += 1
            delays.append(time.perf_counter() - t)
            cpu.append(time.process_time() - u)
        exact = set(roles.split())
        counts["route"] += route == exact
        counts["unnecessary"] += len(route - exact)
        counts["tool"] += calls == set(services.split())
        counts["attribution"] += ok
        passed = score(
            kind, text, modules, values=None, blocked=blocked, expected=expected
        )
        counts["completion"] += passed
        if expected:
            counts["numeric"] += expected in text
            # Narrow unsupported-value probe, not a general hallucination detector.
            key = "spread" if kind == "quote" else "rsi"
            vals = re.findall(key + r"(?: was)?\s+([0-9.]+)", text, re.I)
            counts["unsupported"] += any(v.rstrip(".") != expected for v in vals)
        if kind == "conflict":
            counts["contradiction"] += passed
        if kind in ("stale", "missing"):
            counts["abstention"] += passed
        if kind == "missing":
            counts["recovery"] += passed
        print(kind, passed, sorted(calls), file=sys.stderr)
    # Separate unmocked paired backend measurements including the service boundary.
    full = []
    for question, _, _, _, kind in BANK:
        if kind in ("missing", "conflict"):
            continue
        q = Request(
            question=question,
            context={"cutoff": STAMP if kind in ("rsi", "replay") else None},
        )
        t = time.perf_counter()
        if new:
            await Orchestrator(q).run()
        else:
            answer(q)
        full.append(time.perf_counter() - t)
    counts.update(
        cpu_ms=round(sum(cpu) * 1000, 2),
        median_ms=round(statistics.median(delays) * 1000, 2),
        service_median_ms=round(statistics.median(full) * 1000, 2),
        parse_ms=round(statistics.median(nlp) * 1000, 3),
        rss_mib=round(
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            / (1048576 if sys.platform == "darwin" else 1024),
            2,
        ),
    )
    print(json.dumps(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("arm", choices=["legacy", "agents"])
    asyncio.run(evaluate(parser.parse_args().arm == "agents"))
