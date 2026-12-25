"""Audit native MT5 buffers against aligned M1 bars. Never infer unavailable references."""

import csv, math, os, statistics
from datetime import datetime, UTC
from pathlib import Path
import sqlalchemy as sa
from backend.app.storage import engine, ROOT, candles
from backend.app.ingest import broker, scope
from backend.app.sessions import MIN, calendar, server_time
from backend.app.analysis.api import segment
from backend.app.analysis.indicators import calculate

FIELDS = "ema9 ema20 ema50 ema100 ema200 sma20 sma50 sma200 rsi macd signal band_mid upper lower adx plus_di minus_di atr".split()


def load(files: list[Path]) -> dict:
    refs = {}
    for path in files:
        with path.open(encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if (
                reader.fieldnames
                != "broker symbol frame server_time close".split() + FIELDS
            ):
                raise ValueError("Study header mismatch")
            for r in reader:
                if (r["broker"], r["symbol"], r["frame"]) != (broker(), "XAUUSD", "M1"):
                    raise ValueError("Profile mismatch")
                t = server_time(r["server_time"], calendar().zone) + MIN
                if t.second or t > datetime.now(UTC):
                    raise ValueError("Invalid timestamp")
                row = {k: float(r[k]) for k in ["close", *FIELDS]}
                if not all(math.isfinite(v) and abs(v) < 1e12 for v in row.values()):
                    raise ValueError("Invalid buffer")
                if t in refs and any(abs(refs[t][k] - row[k]) > 1e-7 for k in row):
                    raise ValueError(f"Conflicting reference at {t}")
                refs[t] = row
    return refs


def metrics(refs: dict, mode: str) -> tuple[list, list]:
    pairs = {k: [] for k in [*FIELDS, "signal_sma", "atr_simple"]}
    unmatched = []
    with engine().connect() as db:
        remaining = set(refs)
        while remaining:
            latest = max(remaining)
            if not db.scalar(
                sa.select(candles.c.closed_at).where(
                    scope("M1"), candles.c.closed_at == latest
                )
            ):
                unmatched.append(str(latest))
                remaining.remove(latest)
                continue
            rows, _ = segment(db, "M1", latest, calendar(), mode)
            data = calculate(rows, signal="ema")
            data["signal_sma"] = data.macd.rolling(9).mean()
            data["atr_simple"] = (
                (
                    data.high.combine(data.close.shift(), max)
                    - data.low.combine(data.close.shift(), min)
                )
                .rolling(14)
                .mean()
            )
            data["band_mid"] = data.sma20
            data = data.set_index("end")
            for t in sorted(remaining.copy()):
                if int(t.timestamp()) not in data.index:
                    continue
                b = data.loc[int(t.timestamp())]
                if float(b.close) != refs[t]["close"]:
                    raise ValueError(f"Price mismatch {t}")
                for k in pairs:
                    if math.isfinite(b[k]):
                        pairs[k].append(
                            (
                                t,
                                float(b[k]),
                                refs[t][
                                    (
                                        k.split("_")[0]
                                        if k in ("signal_sma", "atr_simple")
                                        else k
                                    )
                                ],
                            )
                        )
                remaining.remove(t)
    out = []
    for k, values in pairs.items():
        values.sort()
        tol = 1e-4 if k in ("rsi", "adx", "minus_di", "plus_di") else 0.005
        if not values:
            out.append(
                [
                    k,
                    mode,
                    "M1",
                    0,
                    None,
                    None,
                    None,
                    None,
                    tol,
                    "Unavailable",
                    "No initialized overlap",
                ]
            )
            continue
        differences = [abs(a - b) for _, a, b in values]
        t, x, y = values[-1]
        reason = (
            "EMA9 signal versus native SMA9"
            if k == "signal"
            else (
                "SMA9 of MACD"
                if k == "signal_sma"
                else (
                    "Wilder smoothing versus simple TR mean"
                    if k == "atr"
                    else (
                        "Diagnostic trailing TR mean"
                        if k == "atr_simple"
                        else (
                            "Recursive seed and available prefix"
                            if k.startswith("ema")
                            or k in ("macd", "adx", "plus_di", "minus_di", "rsi")
                            else "Rolling price window"
                        )
                    )
                )
            )
        )
        out.append(
            [
                k,
                mode,
                "M1",
                len(values),
                x,
                y,
                statistics.mean(differences),
                max(differences),
                tol,
                "Within" if max(differences) <= tol else "Review",
                reason + " · " + t.isoformat(),
            ]
        )
    return out, unmatched


def main() -> None:
    files = sorted(Path(os.environ["MT5_DIR"]).glob("studies_*.csv"))
    refs = load(files)
    if not refs:
        raise ValueError("No completed snapshots")
    dest = ROOT / "data/reports"
    dest.mkdir(exist_ok=True, parents=True)
    with (dest / "native_validation.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(
            "Indicator Mode Frame N Python MT5 MAE MaxAbs Tolerance Status Explanation".split()
        )
        for mode in ("strict", "research"):
            rows, missing = metrics(refs, mode)
            print(mode, len(refs), "unmatched", missing)
            w.writerows(rows)
    print("Sources", [p.name for p in files])


if __name__ == "__main__":
    main()
