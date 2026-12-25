"""Sequential offline materialization, one replay per changed contiguous segment."""

import json, time, resource, sys
from dataclasses import asdict
from ..history_policy import SERVER, VERSION as POLICY
from ..patterns.base import DEFAULT as PATTERN
from ..zones.detection import DEFAULT as ZONE
from ..structure.core import Rules
from .context import extract
from .labels import generate
from .schema import VERSION, DATASET, WINDOWS, Targets, digest
from .feature_registry import registry
from .feature_store import BASE, part, save, load, code_version
from .eligibility import eligible, sequences, read
from .multitimeframe_features import FIELDS, join, session_features


def build(
    cutoff: int,
    mode: str = "strict",
    config: Targets = Targets(),
    windows: tuple = WINDOWS,
    verified_sessions: tuple = (),
) -> dict:
    if mode not in ("strict", "research"):
        raise ValueError("Mode")
    if 1 not in windows:
        raise ValueError("One-bar return is required by Q7.1")
    if any(
        w.get("broker") != SERVER
        or w.get("verified") is not True
        or not w.get("evidence")
        or w["end"] <= w["start"]
        for w in verified_sessions
    ):
        raise ValueError("Require dated broker evidence")
    started = time.perf_counter()
    raw = read(cutoff)
    settings = dict(
        mode=mode,
        code=code_version(),
        version=DATASET,
        features=VERSION,
        policy=POLICY,
        quality="Q7.1",
        windows=windows,
        targets=asdict(config),
        pattern=PATTERN.model_dump(),
        zone=ZONE.model_dump(),
        structure=Rules().model_dump(),
        point=0.01,
        registry=digest(registry(windows)),
        sessions=digest(verified_sessions),
    )
    cfg = digest(settings)
    folder = BASE / mode
    index = {}
    minutes = {r["time"]: r for r in raw["M1"]}
    starts = {
        r["end"]: segment[0]["time"]
        for segment in sequences(raw["M1"])
        for r in segment
    }
    frames = {}
    summaries = []
    sources = {}
    processed = 0
    count = 0
    total = sum(map(len, raw.values()))
    for frame in ("M1", "M5", "H1", "H4", "M15"):
        seq = sequences(raw[frame])
        times = []
        values = []
        for segment in seq:
            lo, hi = segment[0]["time"], segment[-1]["end"]
            minute_hash = (
                digest([minutes.get(t) for t in range(lo, hi, 60)])
                if frame != "M1"
                else None
            )
            inputs = digest(segment)
            key = digest(
                (
                    cfg,
                    frame,
                    inputs,
                    minute_hash,
                    (
                        [
                            p["key"]
                            for p in summaries
                            if p["frame"] != "M15" and p["end"] > lo and p["start"] < hi
                        ]
                        if frame == "M15"
                        else None
                    ),
                )
            )
            meta = folder / (key + ".json")
            if meta.exists():
                item = json.loads(meta.read_text())
                features = list(load(folder, item["features"]))
            else:
                capture = extract(segment, frame, mode, SERVER, 0.01, windows)
                features = []
                labels = []
                for i, (r, x) in enumerate(zip(segment, capture.outputs, strict=True)):
                    t = r["end"]
                    x.update(session_features(t, verified_sessions))
                    if frame == "M15" and t in starts:
                        support = join(x, t, index, starts[t])
                    else:
                        support = {}
                    if any(v > t for v in capture.times[i].values()):
                        raise ValueError("Future event")
                    features.append(
                        dict(
                            frame=frame,
                            prediction=t,
                            available=t,
                            open_time=r["time"],
                            first=lo,
                            events=capture.times[i],
                            support=support,
                            values=x,
                            eligible=eligible(x),
                            mode=mode,
                            source="mt5",
                            symbol="XAUUSD",
                            broker=SERVER,
                            quality="Q7.1",
                            schema=VERSION,
                            config=cfg,
                        )
                    )
                    labels.extend(
                        generate(
                            segment,
                            i,
                            x.get("atr"),
                            capture.references[i],
                            minutes,
                            config,
                        )
                    )
                for y in labels:
                    y.update(frame=frame, mode=mode, config=cfg)
                item = dict(
                    key=key,
                    frame=frame,
                    start=lo,
                    end=hi,
                    source_hash=inputs,
                    features=part(folder, key, "features", features),
                    labels=part(folder, key, "labels", labels),
                )
                save(meta, item)
                processed += len(features)
                del capture, labels
            count += len(features)
            if frame != "M15":
                for row in features:
                    times.append(row["prediction"])
                    values.append(
                        {k: row["values"][k] for k in FIELDS if k in row["values"]}
                    )
            summaries.append(item)
            save(
                folder / "progress.json",
                dict(
                    cutoff=cutoff,
                    completed=count,
                    total=total,
                    status="Generating",
                    mode=mode,
                ),
            )
        sources[frame] = [x["source_hash"] for x in summaries if x["frame"] == frame]
        index[frame] = times, values
        frames[frame] = dict(
            candles=len(raw[frame]),
            sequences=len(seq),
            usable_sequences=sum(len(x) >= 15 for x in seq),
            start=seq[0][0]["time"] if seq else None,
            end=seq[-1][-1]["end"] if seq else None,
        )
        print(frame, frames[frame], round(time.perf_counter() - started, 2), flush=True)
    run = digest((cfg, cutoff, sources))
    manifest = dict(
        id=run,
        settings=settings,
        config=cfg,
        cutoff=cutoff,
        frames=frames,
        parts=summaries,
    )
    save(folder / (run + ".manifest.json"), manifest)
    perf = dict(
        seconds=time.perf_counter() - started,
        generated=processed,
        reused=count - processed,
        bytes=sum(s[k]["bytes"] for s in summaries for k in ("features", "labels")),
        peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        / (1024**2 if sys.platform == "darwin" else 1024),
    )
    print(perf, flush=True)
    if processed:
        save(folder / (run + ".profile.json"), perf)
    save(
        folder / "progress.json",
        dict(
            cutoff=cutoff,
            completed=count,
            total=total,
            status="Materialized",
            mode=mode,
            id=run,
        ),
    )
    return manifest
