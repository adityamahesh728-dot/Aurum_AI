"""Descriptive-only audit of pinned development artifacts, no estimator imports."""

from collections import Counter, defaultdict
from datetime import datetime, UTC
from hashlib import sha256
from pathlib import Path
import json, math, time, resource
import pandas as pd
from backend.app.history_policy import RIGHT
from backend.app.ml.research81 import BASE, DATA, PIN, TARGETS, classes
from backend.app.ml.feature_store import load, code_version
from backend.app.ml.feature_registry import registry
from backend.app.ml.validation import check


def independent(intervals):
    end = n = 0
    for a, b in sorted(intervals, key=lambda x: x[1]):
        if b <= a:
            raise ValueError("invalid target")
        if a >= end:
            n += 1
            end = b
    return n


def quality(s):
    observed = s.dropna()
    return (
        len(s) - len(observed),
        observed.nunique(),
        observed.value_counts(normalize=True).max() if len(observed) else 0,
    )


def audit():
    begin = time.perf_counter()
    folder = BASE / "strict"
    raw = (folder / (DATA + ".manifest.json")).read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("untrusted publication")
    m = json.loads(raw)
    if m["settings"]["code"] != code_version():
        raise ValueError("code drift")
    specs = registry()
    counts = defaultdict(Counter)
    env = defaultdict(Counter)
    months = defaultdict(Counter)
    intervals = defaultdict(list)
    seq = defaultdict(set)
    core = Counter()
    dev = []
    segment = 0
    for part in m["parts"]:
        if part["start"] < RIGHT.timestamp():
            raise ValueError("protected part")
        f = part["frame"]
        segment += f == "M15"
        features = {}
        for r in load(folder, part["features"]):
            check(r, specs, m["config"], "strict")
            if not r["eligible"]:
                continue
            x = r["values"]
            core[f] += 1
            t = r["prediction"]
            features[t] = (x.get("regime", "unknown"), x.get("natr"))
        seen = set()
        for y in load(folder, part["labels"]):
            k = f"{y['target']}_{y['horizon']}"
            t = y["prediction"]
            if t not in features or k not in TARGETS:
                continue
            if (
                (k, t) in seen
                or y["config"] != m["config"]
                or y["frame"] != f
                or y["mode"] != "strict"
                or y["version"] != "Y7.2"
            ):
                raise ValueError("target identity")
            seen.add((k, t))
            idx = (f, k)
            if y["quality"] != "observed":
                counts[idx][y["quality"]] += 1
                continue
            if not t < y["outcome"] <= min(part["end"], m["cutoff"]) or y[
                "value"
            ] not in classes(k):
                raise ValueError("outcome")
            counts[idx][y["value"]] += 1
            intervals[idx].append((t, y["outcome"]))
            seq[idx].add(part["key"])
            months[idx][datetime.fromtimestamp(t, UTC).strftime("%Y-%m")] += 1
            regime, v = features[t]
            env[idx][str(regime)] += 1
            env[idx][
                "ATR% " + ("unknown" if v is None else "<0.1" if v < 0.1 else ">=0.1")
            ] += 1
        if f == "M15" and segment <= 9:
            valid = {a for a, b in intervals[f, "direction_4"]}
            dev.extend(
                r["values"]
                for r in load(folder, part["features"])
                if r["prediction"] in valid
            )
    lines = [
        "# Strict publication sufficiency",
        "",
        f"Pinned {DATA}. Counts use existing observed labels only. Core loss includes warm-up and eligibility failures. Direction order UP/DOWN/NEUTRAL. Barrier order TARGET_FIRST/STOP_FIRST/TIMEOUT. Other exclusions combine ambiguous and unresolved. Only M15 is authorized for the existing experimental folds. D1 has zero examples. Non-overlap selects earliest ending disjoint realized paths, allowing a shared endpoint. Excess counts observations excluded by this selection. The disjoint count is an overlap-only effective size proxy assuming independent blocks. Shared features and regime persistence can reduce effective information further.",
        "",
        "|Frame|Target|Core loss|Censored|Other|Eligible|Classes|Sequences|Disjoint|Excess|UTC months|Regimes and volatility|",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for f, info in m["frames"].items():
        for k in TARGETS:
            idx = f, k
            n = len(intervals[idx])
            c = counts[idx]
            dis = independent(intervals[idx])
            lines.append(
                "|"
                + "|".join(
                    map(
                        str,
                        [
                            f,
                            k,
                            info["candles"] - core[f],
                            c["censored"],
                            core[f] - n - c["censored"],
                            n,
                            "/".join(str(c[a]) for a in classes(k)),
                            len(seq[idx]),
                            dis,
                            n - dis,
                            dict(months[idx]),
                            dict(env[idx]),
                        ],
                    )
                )
                + "|"
            )
    lines += [
        "",
        "For another contiguous sequence of L bars with w unavailable initial features, a fixed horizon h yields at most max(0,L−w−h) complete labels and roughly one disjoint observation per h bars. Barrier paths may terminate early. These estimates cannot count future eligibility in advance. See PREDICTIVE_RESEARCH_PROTOCOL.md for power assumptions.",
    ]
    Path("ML_DATA_SUFFICIENCY.md").write_text("\n".join(lines) + "\n")
    df = pd.DataFrame(dev).reindex(columns=list(specs))
    numeric = df.select_dtypes("number")
    corr = numeric.corr(min_periods=30)
    pairs = [
        (a, b, round(float(corr.loc[a, b]), 4))
        for i, a in enumerate(corr)
        for b in corr.columns[:i]
        if abs(corr.loc[a, b]) >= 0.98
    ]
    dup = [
        (a, b)
        for i, a in enumerate(df)
        for b in df.columns[:i]
        if df[a].nunique() > 1 and df[a].equals(df[b])
    ]
    rows = [
        "# Development feature diagnostics",
        "",
        f"Strict M15 direction 4, first nine training sequences, {len(df)} eligible rows. No prospective outcomes. Registry, event timestamps, lineage and as-of constraints validated with validation.check. Missing inputs can indicate unavailable evidence. No imputation. Largest share ≥99% flags near constants among observed values. Half drift is second minus first chronological half mean in pooled standard deviations. Undefined for categorical, constant or insufficient columns. Descriptive only.",
        "",
        f"Exact varying duplicates {dup}. Pairwise absolute Pearson ≥0.98 with at least 30 paired observations {pairs}.",
        "",
        "|Feature|Source|Missing|Distinct|Largest share|SD|Half drift|",
        "|---|---|---|---|---|---|---|",
    ]
    for k in df:
        s = df[k]
        missing, unique, share = quality(s)
        sd = s.std() if k in numeric else math.nan
        half = len(s) // 2
        drift = (
            (s.iloc[half:].mean() - s.iloc[:half].mean()) / sd if sd > 0 else math.nan
        )
        rows.append(
            f"|{k}|{specs[k]['source']}|{missing}|{unique}|{share:.3f}|{sd:.4g}|{drift:.3g}|"
        )
    rows += [
        "",
        "F17 proposal only. Keep relative price action, technical distances, structure ages, pattern state, zone distance, normalized volatility and momentum in distinct families. Treat session context as unknown without verified boundaries. Exclude strategy conditions until separately timestamped and audited for target leakage. Fit scaling, missing indicators and any redundancy filtering only on training folds. Preserve frozen inputs. Event-time checks cannot establish actual delivery latency. Use forward feature availability telemetry separately.",
    ]
    Path("FEATURE_QUALITY_AUDIT.md").write_text("\n".join(rows) + "\n")
    print(
        len(df),
        len(specs),
        len(pairs),
        len(dup),
        time.perf_counter() - begin,
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )


if __name__ == "__main__":
    audit()
