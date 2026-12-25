"""Descriptive development summaries. No learned thresholds or column pruning."""

from collections import Counter, defaultdict
import json, math
import pandas as pd
from ..storage import ROOT
from ..sessions import FRAMES
from ..history_policy import SERVER, VERSION as POLICY
from .feature_registry import registry
from .schema import VERSION, LABEL, digest
from .eligibility import LEFT_TS, RIGHT_TS, eligible
from .feature_store import BASE, load, save, code_version
from .splits import walk


def check(row: dict, specs: dict, cfg: str, mode: str) -> None:
    t = row["prediction"]
    x = row["values"]
    if (
        row["broker"] != SERVER
        or row["source"] != "mt5"
        or row["symbol"] != "XAUUSD"
        or row["schema"] != VERSION
        or row["config"] != cfg
        or row["mode"] != mode
        or row["eligible"] != eligible(x)
    ):
        raise ValueError("Lineage mismatch")
    if row["first"] < RIGHT_TS and t > LEFT_TS:
        raise ValueError("Protected history")
    if (
        row["available"] != t
        or not row["first"] <= row["open_time"] < t
        or any(not row["first"] <= v <= t for v in row["events"].values())
    ):
        raise ValueError("Event or availability leak")
    if x.keys() - specs.keys():
        raise ValueError("Unknown input or target leak")
    for f, stamp in row["support"].items():
        if (
            row["frame"] != "M15"
            or f in ("M15", "D1")
            or not 0 <= t - stamp < 60 * FRAMES[f]
            or x[f + "_age"] != t - stamp
        ):
            raise ValueError("As-of leak")
    for k, v in x.items():
        spec = specs[k]
        if (
            spec["source"] == "asof"
            and k not in ("agreement", "disagreement")
            and k.split("_")[0] not in row["support"]
        ):
            raise ValueError("Missing support clock")
        if spec["dtype"] == "category":
            if not isinstance(v, str):
                raise ValueError(k)
        else:
            lo, hi = spec["range"]
            if (
                not math.isfinite(v)
                or lo is not None
                and v < lo - 1e-8
                or hi is not None
                and v > hi + 1e-8
            ):
                raise ValueError(f"Nonfinite or invalid {k}={v}")


def analyze(records: list, specs: dict) -> dict:
    d = pd.DataFrame.from_records(records, columns=list(specs))
    n = len(d)
    fields = {}
    dups = []
    seen = {}
    for key in d:
        s = d[key]
        v = s.dropna()
        k = len(v)
        unique = v.nunique()
        mode = int(v.value_counts().iloc[0]) if k else 0
        stats = dict(
            observed=k,
            missing=round(100 * (1 - k / n), 3) if n else None,
            constant=unique == 1,
            near_constant=bool(k and mode / k >= 0.99),
            outliers=None,
        )
        if k and specs[key]["dtype"] == "float":
            q1, q3 = v.quantile([0.25, 0.75])
            width = 3 * (q3 - q1)
            stats["outliers"] = int(((v < q1 - width) | (v > q3 + width)).sum())
        fields[key] = stats
        if k:
            h = pd.util.hash_pandas_object(s, index=False).values.tobytes()
            if h in seen and s.equals(d[seen[h]]):
                dups.append([seen[h], key])
            else:
                seen[h] = key
    cols = [
        k
        for k in d
        if specs[k]["dtype"] == "float"
        and fields[k]["observed"] >= 30
        and not fields[k]["constant"]
    ]
    corr = d[cols].astype(float).corr(min_periods=30)
    pairs = [
        (a, b, round(float(corr.loc[a, b]), 5))
        for i, a in enumerate(cols)
        for b in cols[:i]
        if abs(corr.loc[a, b]) >= 0.95
    ]
    subset = [
        k
        for k in (
            "return_1",
            "rsi",
            "histogram",
            "adx",
            "atr",
            "tick_volume",
            "internal",
            "body_ratio",
        )
        if k in cols
    ]
    return dict(
        fields=fields,
        infinite=0,
        invalid=0,
        duplicates=dups,
        high_pairs=pairs,
        heatmap=json.loads(corr.loc[subset, subset].round(3).to_json()),
        usable=len(
            [k for k in d if fields[k]["observed"] and not fields[k]["constant"]]
        ),
        nonempty=sum(v["observed"] > 0 for v in fields.values()),
        missing=(
            round(100 * d.isna().sum().sum() / (n * len(d.columns)), 3) if n else None
        ),
    )


def audit(manifest: dict) -> dict:
    settings = manifest["settings"]
    mode = settings["mode"]
    folder = BASE / mode
    specs = registry(settings["windows"])
    if (
        digest(settings) != manifest["config"]
        or digest(specs) != settings["registry"]
        or settings["code"] != code_version()
    ):
        raise ValueError("Stale configuration")
    save(folder / (manifest["id"] + ".registry.json"), specs)
    if mode not in ("strict", "research"):
        raise ValueError("Unknown partition")
    results = {}
    clocks = 0
    label_count = 0
    known = {}
    for f in ("M1", "M5", "H1", "H4", "M15"):
        info = manifest["frames"][f]
        records = []
        cohort = []
        seen = set()
        counts = defaultdict(Counter)
        quality = Counter()
        regimes = Counter()
        times = set()
        all_rows = 0
        for part in sorted(
            (p for p in manifest["parts"] if p["frame"] == f), key=lambda p: p["start"]
        ):
            lookup = {}
            previous = part["start"]
            for row in load(folder, part["features"]):
                check(row, specs, manifest["config"], mode)
                t = row["prediction"]
                if (
                    row["frame"] != f
                    or t in times
                    or t > manifest["cutoff"]
                    or row["first"] != part["start"]
                ):
                    raise ValueError("Duplicate, future or mixed records")
                if row["open_time"] != previous or t > part["end"]:
                    raise ValueError("Discontinuous feature lineage")
                previous = t
                if any(
                    ts not in known.get(other, set())
                    for other, ts in row["support"].items()
                ):
                    raise ValueError("Missing as-of source")
                times.add(t)
                lookup[t] = row
                all_rows += 1
                clocks += len(row["values"])
                if row["eligible"]:
                    records.append(row["values"])
                    regimes[row["values"].get("regime", "Unavailable")] += 1
            if previous != part["end"] or len(lookup) != part["features"]["count"]:
                raise ValueError("Partial feature checkpoint")
            count = 0
            for y in load(folder, part["labels"]):
                count += 1
                t = y["prediction"]
                k = y["target"] + "_" + str(y["horizon"])
                label_count += 1
                if (
                    y["frame"] != f
                    or y["mode"] != mode
                    or y["config"] != manifest["config"]
                    or (t, k) in seen
                    or y["version"] != LABEL
                    or y["window_start"] != t
                    or y["ambiguous"] != (y["value"] == "AMBIGUOUS")
                    or not t <= y["outcome"] <= min(part["end"], y["horizon_end"])
                    or y["entry"] not in (None, t)
                    or (
                        y["quality"] == "observed"
                        and (y["entry"] != t or y["outcome"] <= t)
                    )
                ):
                    raise ValueError("Label clock, duplicate or gap violation")
                seen.add((t, k))
                if not lookup[t]["eligible"]:
                    continue
                quality[y["quality"]] += 1
                v = y["value"]
                counts[k][v if isinstance(v, str) else "continuous"] += 1
                if k == "direction_1" and y["quality"] == "observed":
                    cohort.append(y)
            if count != part["labels"]["count"]:
                raise ValueError("Partial label checkpoint")
        if all_rows != info["candles"]:
            raise ValueError("Incomplete materialization")
        known[f] = times
        folds = []
        if len(cohort) >= 20:
            for tr, va, purged in walk(
                cohort, len(cohort) // 2, max(1, len(cohort) // 6), 60 * FRAMES[f]
            ):
                end = max(y["outcome"] for y in tr)
                if end + 60 * FRAMES[f] >= va[0]["prediction"]:
                    raise ValueError("Overlap")
                folds.append(
                    dict(
                        history=len(tr),
                        purged=purged,
                        validation=len(va),
                        last_outcome=end,
                        first_validation=va[0]["prediction"],
                    )
                )
        applicable = {
            k: v
            for k, v in specs.items()
            if (f == "M15" or v["source"] != "asof")
            and (f == "M1" or not k.startswith("spread_"))
        }
        results[f] = dict(
            **info,
            quality=analyze(records, applicable),
            eligible=len(records),
            labeled=len(cohort),
            training=0,
            regimes=regimes,
            labels=counts,
            outcomes=quality,
            folds=folds,
            imbalance={
                k: round(max(c.values()) / sum(c.values()), 4)
                for k, c0 in counts.items()
                if (
                    c := Counter(
                        {
                            a: n
                            for a, n in c0.items()
                            if a
                            not in ("CENSORED", "UNRESOLVED", "AMBIGUOUS", "continuous")
                        }
                    )
                )
            },
        )
    frozen = json.loads((ROOT / "data/reports/readiness.json").read_text())
    if frozen["policy"] != POLICY:
        raise ValueError("Stale acquisition metadata")
    run = manifest["id"]
    profile = folder / (run + ".profile.json")
    report = dict(
        id=run,
        cutoff=manifest["cutoff"],
        config=manifest["config"],
        mode=mode,
        schema=VERSION,
        code=settings["code"],
        acquisition={
            k: frozen[k]
            for k in (
                "acquired",
                "verified",
                "research",
                "protected",
                "quarantined",
                "first",
                "last",
            )
        },
        frames=results,
        checks=dict(available=clocks, labels=label_count, passed=True),
        targets=settings["targets"],
        gates=dict(
            policy="Q7.1",
            development_only=True,
            training_authorized=False,
            prospective_test_frozen=False,
            training_protocol_approved=False,
        ),
        profile=json.loads(profile.read_text()) if profile.exists() else None,
    )
    save(folder / (run + ".report.json"), report)
    save(folder / "published.json", dict(id=run))
    return report
