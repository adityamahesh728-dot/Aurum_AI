"""Market-clock reconstruction. All price reads go through verified scope."""

from collections import Counter, defaultdict
from datetime import datetime, UTC
from bisect import bisect_right
from statistics import median
from types import SimpleNamespace
import gzip, json, os, tempfile
import sqlalchemy as sa
from ..storage import candles, engine
from ..ingest import broker, scope
from ..history_policy import SERVER, LEFT, RIGHT, ZONE
from ..sessions import calendar, FRAMES
from ..analysis.api import gap, explain_gap
from ..patterns.lifecycle import DEAD, edges
from ..structure.engine import process, Rules, SWINGS
from ..intelligence import ladder
from ..strategies.context import observe
from ..strategies.registry import REGISTRY, FRAMES as ACTIVE
from ..strategies.scoring import evaluate, OK
from ..strategies.lifecycle import advance, digest
from .freeze import BASE, fingerprint

LIMIT = int(datetime(2026, 12, 22, 21, tzinfo=UTC).timestamp())


def dt(t: int) -> datetime:
    return datetime.fromtimestamp(t, UTC)


def guard(start: int, end: int) -> None:
    if not int(RIGHT.timestamp()) <= start < end <= LIMIT:
        raise ValueError(
            "Use post-protection development dates through 22 Dec 2026 21:00 UTC"
        )


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(
            gzip.compress(
                json.dumps(data, allow_nan=False, separators=(",", ":")).encode(),
                compresslevel=1,
            )
        )
    os.replace(f.name, path)


def load(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def archive(end: int, mode: str) -> dict:
    guard(int(RIGHT.timestamp()), end)
    if (
        broker() != SERVER
        or calendar().zone != ZONE
        or mode not in ("strict", "research")
    ):
        raise ValueError("Unsupported source")
    groups = {}
    c = candles.c
    gaps = defaultdict(list)
    with engine().connect() as db:
        if db.dialect.name == "postgresql":
            db.execution_options(
                isolation_level="REPEATABLE READ", postgresql_readonly=True
            )
        for frame in ACTIVE:
            batches = []
            prev = None
            for r in db.execute(
                sa.select(candles)
                .where(
                    scope(frame),
                    c.timestamp_utc >= RIGHT,
                    c.closed_at <= dt(end),
                    c.data_source == "mt5",
                )
                .order_by(c.timestamp_utc)
            ).mappings():
                split = prev is None
                if prev and prev != r.timestamp_utc:
                    if prev > r.timestamp_utc:
                        raise ValueError("Overlap")
                    g = explain_gap(db, calendar(), prev, r.timestamp_utc, frame)
                    gaps[frame].append(g)
                    split = g["kind"] != "scheduled" and not (
                        mode == "research" and g["kind"] == "unverified midnight"
                    )
                if split:
                    batches.append([])
                prev = r.closed_at
                batches[-1].append(
                    dict(
                        time=int(r.timestamp_utc.timestamp()),
                        end=int(prev.timestamp()),
                        tick_volume=r.tick_volume,
                        spread=r.spread,
                        **{k: float(r[k]) for k in ("open", "high", "low", "close")}
                    )
                )
            groups[frame] = batches
    return dict(
        groups=groups,
        gaps=gaps,
        source=digest([mode, groups, gaps]),
        pin=fingerprint(),
        mode=mode,
    )


class Observer:
    """Persist only the state known at each historical close."""

    def __init__(self):
        self.zones = []
        self.out = []
        self.changes = defaultdict(list)
        self.active = {}
        self.swing = False
        self.cursor = 0

    def bands(self, i, b, active):
        self.zones.append(
            [
                {
                    k: (list(v) if isinstance(v, list) else v)
                    for k, v in z.items()
                    if k != "events"
                }
                for z in active
            ]
        )

    def prepare(self, rows, patterns):
        for p in patterns:
            if "Triangle" not in p["name"] and not p["name"].startswith("Double "):
                continue
            if any(a["confirmed"] > p["detected"] for a in p["anchors"]):
                raise ValueError("Early pattern")
            for e in p["events"]:
                self.changes[e["at"]].append((p, e))

    def close(self, i, b, state):
        for p, e in self.changes[b["end"]]:
            k = p["id"]
            if e["state"] == "Candidate":
                self.active[k] = (
                    p,
                    i,
                    dict(
                        id=k,
                        name=p["name"],
                        direction=0,
                        detected=p["detected"],
                        confirmation=None,
                    ),
                )
            if e["state"] == "Confirmed":
                side = 1 if e["close"] > e["levels"][0] else -1
                self.active[k][2].update(
                    direction=side,
                    confirmation=e["at"],
                    break_level=e["levels"][0 if side == 1 else 1],
                )
            if e["state"] in DEAD:
                self.active.pop(k, None)
        current = state.events[self.cursor :]
        self.cursor = len(state.events)
        self.swing |= any(
            v["kind"] in SWINGS and v["layer"] == "internal" for v in current
        )
        layer = state.layers[0]
        self.out.append(
            dict(
                end=b["end"],
                atr=b["atr"],
                bands=self.zones[i],
                direction=layer.trend if len(layer.last) >= 2 else None,
                transition=bool(layer.shift),
                sequence=self.swing,
                areas=[dict(v) for v in state.zones],
                events=[
                    v
                    for v in current
                    if v["kind"] in ("Sweep", "Sweep displacement", "CHoCH", "BOS")
                ],
                patterns=[
                    dict(q, levels=edges(p, i - n)) for p, n, q in self.active.values()
                ],
            )
        )


def materialize(raw, frame, mode, pin):
    key = digest(["prefix-1", frame, mode, pin, raw])
    path = BASE / "prefix" / mode / key
    if path.exists():
        return load(path)
    obs = Observer()
    rows = [{k: v for k, v in b.items() if k != "spread"} for b in raw]
    state = process(rows, frame, mode, SERVER, Rules(), observer=obs)
    for v, b in zip(obs.out, state.studies, strict=True):
        v["bar"] = b
    save(path, obs.out)
    return obs.out


def stream(a, frame, start):
    for raw in a["groups"][frame]:
        if raw[-1]["end"] < start:
            continue
        yield from enumerate(materialize(raw, frame, a["mode"], a["pin"]))


def contexts(a: dict, frame: str, start: int, check):
    """Merge five clocks. A later snapshot cannot replace the current prefix."""
    groups = a["groups"]
    ticks = [b for g in groups["M1"] for b in g]
    times = [b["end"] for b in ticks]
    streams = {f: stream(a, f, start - 7 * 86400) for f in ACTIVE if f != frame}
    pending = {f: next(it, None) for f, it in streams.items()}
    latest = {}
    for raw in groups[frame]:
        if raw[-1]["end"] < start:
            continue
        check()
        batch = materialize(raw, frame, a["mode"], a["pin"])
        rows = []
        events = []
        for i, x in enumerate(batch):
            rows.append(x["bar"])
            events.extend(x["events"])
            end = x["end"]
            if end < start:
                continue
            check()
            latest[frame] = (i, x)
            for f, it in streams.items():
                while pending[f] and pending[f][1]["end"] <= end:
                    latest[f] = pending[f]
                    pending[f] = next(it, None)
            states = {}
            matrix = []
            for f in ACTIVE:
                if f not in latest:
                    continue
                j, v = latest[f]
                late = v["end"] + FRAMES[f] * 60 <= end and gap(
                    dt(v["end"]), dt(end), calendar()
                )
                states[f] = (
                    SimpleNamespace(bands=v["bands"], studies=[v["bar"]] * (j + 1)),
                    None,
                )
                matrix.append(
                    dict(
                        frame=f,
                        late=late,
                        direction=None if late else v["direction"],
                        transition=v["transition"],
                        sequence=v["sequence"],
                    )
                )
            b = x["bar"]
            levels = ladder(states, matrix, b["close"], b["atr"])
            pos = bisect_right(times, end)
            spreads = [r["spread"] for r in reversed(ticks[max(0, pos - 60) : pos])]
            d = dict(
                frame=frame,
                as_of=end,
                status="HISTORICAL",
                matrix=matrix,
                levels=levels,
                broker_zone=ZONE.key,
                spread_median=median(spreads) * 0.01 if len(spreads) == 60 else None,
            )
            e = dict(
                rows=rows[-240:],
                events=events[-500:],
                patterns=x["patterns"],
                areas=x["areas"],
                total=i + 1,
                spreads=spreads,
            )
            yield b, d, e, raw[0]["time"]


def extract(
    a: dict, frame: str, start: int, progress=lambda n: None, oracle=None
) -> dict:
    counts = defaultdict(Counter)
    previous = {}
    signals = []
    bars = []
    warm = Counter()
    matched = 0
    seq = None

    def check():
        progress(len(bars))

    for b, d, e, group in contexts(a, frame, start, check):
        if seq != group:
            previous.clear()
            seq = group
        t = b["end"]
        bars.append(
            dict(
                **{
                    k: b[k]
                    for k in (
                        "time",
                        "end",
                        "open",
                        "high",
                        "low",
                        "close",
                        "atr",
                        "atr_pct",
                    )
                },
                seq=seq
            )
        )
        for k in (
            "atr",
            "rsi",
            "adx",
            "relative_volume",
            "histogram",
            "slope20",
            "ema50",
        ):
            if b.get(k) is None:
                warm[k] += 1
        if e["total"] < 22:
            warm["under22"] += 1
        if (
            d["matrix"][[m["frame"] for m in d["matrix"]].index(frame)]["direction"]
            is None
        ):
            warm["structure"] += 1
        for side in (1, -1):
            x = observe(d, e, side)
            if side == 1:
                bars[-1].update(regime=x["regime"], ready=not x["risks"])
                if not x["checks"]:
                    warm["core"] += 1
            for rule in REGISTRY:
                row = evaluate(rule, x)
                k = rule.id + str(side)
                if oracle and str(t) in oracle:
                    actual = [
                        row[j]
                        for j in (
                            "status",
                            "score",
                            "boundary",
                            "invalidation",
                            "missing",
                            "risks",
                        )
                    ]
                    if actual != oracle[str(t)][k]:
                        raise ValueError((t, k, actual, oracle[str(t)][k]))
                    matched += 1
                counts[k].update(
                    [
                        row["status"],
                        *row["risks"],
                        *row["contradictions"],
                        *row["missing"],
                    ]
                )
                v = advance(previous.get(k), row, t, FRAMES[frame] * 60)
                previous[k] = v
                if v["status"] == OK and v["confirmed"] == t:
                    counts[k]["first"] += 1
                    signals.append(
                        dict(
                            i=len(bars) - 1,
                            at=t,
                            available=t,
                            row=row,
                            regime=x["regime"],
                            levels=d["levels"],
                            values=x["values"],
                        )
                    )
    return dict(bars=bars, signals=signals, counts=counts, warm=warm, matched=matched)
