"""Strict frozen research data and integrity-checked local registry."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from .feature_store import BASE, load, code_version
from .validation import check
from .feature_registry import registry
from .schema import digest

DATA = "89aa5b2be149dd818d87e5b7236bb287f53fa3e1e0b8f996e01ccdfe5dcb7476"
PIN = "815a16dab2b2554bb4ee804e94e9d763c55d13799c6e37f49554ae16c71da79a"
STORE = BASE / "experiments81"
TARGETS = [
    "direction_4",
    "direction_1",
    "direction_8",
    "direction_16",
    "long_16",
    "short_16",
]
GROUPS = dict(
    A="return_1 return_3 body_ratio upper_wick lower_wick position_10 return_sd body_atr".split(),
    B="ema_distance_9 ema_distance_20 rsi histogram atr adx bandwidth relative_volume".split(),
    C="support_atr resistance_atr support_score resistance_score recent_bos choch_age pattern_count pattern_quality sweep_age internal".split(),
)
GROUPS["D"] = sum(GROUPS.values(), [])


def classes(key: str) -> list:
    return (
        ["UP", "DOWN", "NEUTRAL"]
        if key.startswith("direction")
        else ["TARGET_FIRST", "STOP_FIRST", "TIMEOUT"]
    )


def read_data() -> tuple:
    folder = BASE / "strict"
    raw = (folder / (DATA + ".manifest.json")).read_bytes()
    m = json.loads(raw)
    if (
        sha256(raw).hexdigest() != PIN
        or m["settings"]["code"] != code_version()
        or not json.loads((folder / (DATA + ".report.json")).read_text())["checks"][
            "passed"
        ]
    ):
        raise ValueError("Publication failed")
    specs = registry()
    counts = defaultdict(Counter)
    core = Counter()
    datasets = defaultdict(list)
    segment = 0
    for part in m["parts"]:
        frame = part["frame"]
        segment += frame == "M15"
        features = {}
        for row in load(folder, part["features"]):
            check(row, specs, m["config"], "strict")
            t = row["prediction"]
            if row["frame"] != frame or t in features:
                raise ValueError("Feature identity")
            if row["eligible"]:
                core[frame] += 1
                x = row["values"]
                if x.get("bos_age", 1e9) <= 3600 and row["events"].get("BOS") == row[
                    "events"
                ].get("break"):
                    x["recent_bos"] = x.get("last_break")
                features[t] = {k: x[k] for k in GROUPS["D"] if k in x}
            else:
                features[t] = None
        seen = set()
        for y in load(folder, part["labels"]):
            t = y["prediction"]
            key = f"{y['target']}_{y['horizon']}"
            if (
                (key, t) in seen
                or y["config"] != m["config"]
                or y["mode"] != "strict"
                or y["frame"] != frame
                or y["version"] != "Y7.2"
            ):
                raise ValueError("Target identity")
            seen.add((key, t))
            if features[t] is None:
                continue
            counts[frame, key][y["quality"]] += 1
            if y["quality"] != "observed":
                continue
            if y["ambiguous"] or not t < y["outcome"] <= min(part["end"], m["cutoff"]):
                raise ValueError("Invalid outcome")
            if frame == "M15" and key in TARGETS:
                if y["value"] not in classes(key) or y["entry"] != t:
                    raise ValueError("Label")
                datasets[key].append(dict(y, x=features[t], segment=segment))
    if segment != 22:
        raise ValueError("Sequence count")
    waterfall = []
    for f, info in m["frames"].items():
        for key in sorted(
            {k for _, k in counts} | {"breakout_16", "support_16", "resistance_16"}
        ):
            n = counts[f, key]
            waterfall.append(
                [
                    f,
                    key,
                    info["candles"],
                    info["candles"] - core[f],
                    core[f] - sum(n.values()),
                    n["censored"],
                    n["ambiguous"],
                    n["unresolved"],
                    n["observed"],
                    len(datasets[key]) if f == "M15" else 0,
                ]
            )
    return datasets, waterfall


def read_checked(path: Path, expected: str) -> dict:
    data = json.loads(path.read_bytes())
    if digest(data) != expected:
        raise ValueError("Artifact integrity")
    return data
