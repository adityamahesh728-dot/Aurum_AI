"""Read-only summary projections. Training and materialization are not HTTP actions."""

import json, re
from fastapi import APIRouter, HTTPException
from ..analysis.api import Frame, Mode
from ..ingest import broker
from ..history_policy import SERVER
from .feature_store import BASE, code_version
from .feature_registry import registry

router = APIRouter(prefix="/api/ml")


@router.get("/lab")
def lab(frame: Frame = "M15", mode: Mode = "strict") -> dict:
    folder = BASE / mode
    out = dict(mode=mode, frame=frame, registry=registry(), progress=None, report=None)
    if broker() != SERVER:
        return out
    progress = folder / "progress.json"
    if progress.exists():
        out["progress"] = json.loads(progress.read_text())
    pointer = folder / "published.json"
    if not pointer.exists():
        return out
    key = json.loads(pointer.read_text())["id"]
    if not re.fullmatch("[a-f0-9]{64}", key):
        raise HTTPException(409, "Invalid dataset index")
    report = json.loads((folder / (key + ".report.json")).read_text())
    if (
        report["mode"] != mode
        or report["id"] != key
        or report["code"] != code_version()
    ):
        raise HTTPException(409, "Rebuild the dataset for this code version")
    frames = report.pop("frames")
    report["overview"] = {
        f: {
            k: v
            for k, v in row.items()
            if k
            in (
                "candles",
                "eligible",
                "labeled",
                "training",
                "sequences",
                "usable_sequences",
                "start",
                "end",
            )
        }
        for f, row in frames.items()
    }
    report["selected"] = frames[frame]
    out.update(
        report=report,
        registry=json.loads((folder / (key + ".registry.json")).read_text()),
    )
    return out


@router.get("/experiments")
def experiments() -> dict:
    """Only descriptive results, never parameters or individual forecasts."""
    from .research81 import STORE, DATA, read_checked

    pointer = STORE / "current.json"
    if broker() != SERVER or not pointer.exists():
        return {}
    key = json.loads(pointer.read_text())["id"]
    if not re.fullmatch("[a-f0-9]{64}", key):
        raise HTTPException(409, "Invalid registry key")
    try:
        result = read_checked(STORE / (key + ".json"), key)
    except (ValueError, OSError) as exc:
        raise HTTPException(409, "Check local registry integrity") from exc
    if result["meta"]["dataset"] != DATA:
        raise HTTPException(409, "Unexpected publication")
    for run in result["runs"]:
        for fold in run["folds"]:
            fold["importance"] = {
                k: v["importance"] for k, v in fold.pop("models").items()
            }
    return result


@router.get("/comparison")
def comparison() -> dict:
    """Aggregate projections only. Never open serialized estimators in the API."""
    from .research81 import DATA, PIN, read_checked

    folder = BASE / "experiments82"
    pointer = folder / "current.json"
    if broker() != SERVER or not pointer.exists():
        return {}
    try:
        key = json.loads(pointer.read_bytes())["id"]
        if not re.fullmatch("[a-f0-9]{64}", key):
            raise ValueError
        obj = read_checked(folder / (key + ".json"), key)
        meta = obj["meta"]
        if (
            meta["dataset"] != DATA
            or meta["manifest"] != PIN
            or meta["deployment"] is not False
        ):
            raise ValueError
        for run in obj["runs"]:
            for f in run["folds"]:
                f["models"] = {
                    name: {k: m[k] for k in ("scores", "regimes")}
                    for name, m in f["models"].items()
                }
        return dict(dataset=DATA, runs=obj["runs"], id=key)
    except (KeyError, ValueError, TypeError, OSError) as exc:
        raise HTTPException(409, "Invalid experimental report") from exc


@router.get("/collector")
def collector() -> dict:
    from .reliability82 import health

    return health() if broker() == SERVER else {}


def research_report():
    from .research81 import DATA, PIN, read_checked

    folder = BASE / "research83"
    if broker() != SERVER or not (folder / "current.json").exists():
        return {}
    try:
        key = json.loads((folder / "current.json").read_bytes())["id"]
        if not re.fullmatch("[0-9a-f]{64}", key):
            raise ValueError
        result = read_checked(folder / (key + ".json"), key)
        meta = result["meta"]
        if (
            meta["dataset"] != DATA
            or meta["manifest"] != PIN
            or meta["deployment"] is not False
        ):
            raise ValueError
        return result
    except (KeyError, ValueError, OSError, TypeError) as exc:
        raise HTTPException(409, "Invalid reliability registry") from exc


@router.get("/reliability")
def reliability() -> dict:
    return research_report()


@router.get("/attribution")
def attribution(model: str, fold: int, timestamp: int) -> dict:
    from .research81 import read_checked

    report = research_report()
    if (
        not report
        or model not in report["models"]
        or fold not in range(3)
        or timestamp not in report["clocks"][210 * fold : 210 * (fold + 1)]
    ):
        raise HTTPException(404, "Outside development sample")
    key = report["meta"]["attributions"]["index"][f"{model}-{fold}"]
    if not re.fullmatch("[0-9a-f]{64}", key):
        raise HTTPException(409, "Invalid attribution index")
    try:
        blob = read_checked(BASE / "explanations83" / (key + ".json"), key)
        if blob["model"] != model or blob["fold"] != fold:
            raise ValueError
        row = next(r for r in blob["records"] if r["time"] == timestamp)
        path = BASE / "explanations83" / (key + ".projection.json")
        if path.exists():
            from .schema import digest

            obj = json.loads(path.read_bytes())
            if digest(obj["data"]) != obj["checksum"]:
                raise ValueError
            row["combined"] = obj["data"][str(timestamp)]
        return row
    except (ValueError, OSError, StopIteration) as exc:
        raise HTTPException(409, "Invalid explanation") from exc


@router.get("/opportunities")
def opportunities() -> dict:
    import time
    from .observation83 import snapshot

    return snapshot(int(time.time() // 30)) if broker() == SERVER else {}


@router.get("/forward")
def forward() -> dict:
    from .forward84 import dashboard

    return dashboard()


@router.get("/forward/{timestamp}")
def historical_forecast(timestamp: int) -> dict:
    from .forward84 import historical

    return historical(timestamp)
