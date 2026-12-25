"""Local read-only historical data preview."""

import csv
from fastapi import FastAPI, HTTPException, Request, UploadFile

from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from .api import router
from .assistant.api import router as assistant_router
from .workspace import router as workspace_router
from .backtesting.api import router as backtest_router
from .robustness.api import router as robustness_router
from .ml.api import router as lab_router
from .intelligence import router as intelligence_router
from .strategies.api import router as strategies_router
from .analysis.api import router as technical_router
from .structure.api import router as structure_router
from .patterns.api import router as patterns_router
from .zones.api import router as zone_router
from .stream import router as stream_router
from .native import router as native_router, HEADER as NATIVE_HEADER
from .market import Bar, parse_csv, synthetic

app = FastAPI(title="AURUM AI", version="0.2.0")
app.include_router(router)
app.include_router(assistant_router)
app.include_router(workspace_router)
app.include_router(backtest_router)
app.include_router(robustness_router)
app.include_router(lab_router)
app.include_router(intelligence_router)
app.include_router(strategies_router)
app.include_router(technical_router)
app.include_router(zone_router)
app.include_router(patterns_router)
app.include_router(structure_router)
app.include_router(native_router)
app.include_router(stream_router)


@app.exception_handler(SQLAlchemyError)
async def unavailable(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={"detail": "Storage unavailable. Check PostgreSQL and migrations."},
    )


LIMIT = 5 * 1024 * 1024


@app.get("/api/demo")
def demo() -> dict[str, object]:
    return snapshot("synthetic", synthetic())


def snapshot(source: str, bars: list[Bar]) -> dict[str, object]:
    return {"symbol": "XAUUSD", "source": source, "live": False, "bars": bars}


@app.post("/api/import")
def preview(file: UploadFile) -> dict[str, object]:
    raw = file.file.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise HTTPException(413, "Maximum file size is 5 MiB.")
    try:
        if (
            raw.decode("utf-8-sig").partition("\n")[0].rstrip("\r").split("\t")
            == NATIVE_HEADER
        ):
            raise ValueError(
                "Native broker timestamps need explicit metadata. Use MT5 archive or convert to ISO UTC first."
            )
        bars, labelled = parse_csv(raw)
        return snapshot("synthetic_csv" if labelled else "unverified", bars)
    except (ValueError, csv.Error) as error:
        raise HTTPException(422, str(error)) from None
