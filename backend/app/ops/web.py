"""Same-origin production entry point, separate from legacy preview servers."""

from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from ..main import app
from .runtime import ROOT, health
from .frontend import built
from . import observation
from fastapi import Request, HTTPException
from typing import Literal

DIST = ROOT / "frontend" / "dist"

app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.middleware("http")
async def local(req, call_next):
    # External links may open only the document. Keep APIs and embeds isolated.
    navigation = (
        req.method == "GET"
        and req.url.path == "/"
        and req.headers.get("sec-fetch-mode") == "navigate"
        and req.headers.get("sec-fetch-dest") == "document"
    )
    origin = req.headers.get("origin")
    if not navigation and (
        (origin is not None and origin != f"{req.url.scheme}://{req.url.netloc}")
        or req.headers.get("sec-fetch-site") == "cross-site"
    ):
        return JSONResponse(
            {"detail": "Cross-site request blocked"},
            403,
            headers={"Cache-Control": "no-store"},
        )
    r = await call_next(req)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Content-Security-Policy"] = (
        "default-src 'self'; connect-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'"
    )
    if req.url.path == "/" or req.url.path.startswith("/api/ops"):
        r.headers["Cache-Control"] = "no-store"
    return r


@app.get("/api/ops")
def report() -> dict:
    result = health()
    result["frontend"] = "READY" if built(DIST) else "BROKEN"
    if result["frontend"] == "BROKEN":
        result["state"] = "DEGRADED"
    return result


@app.get("/api/ready12")
def ready():
    if not built(DIST):
        return JSONResponse({"detail": "Frontend build incomplete"}, 503)
    return {"application": "aurum12"}


@app.get("/api/observation")
def session_state():
    return observation.status()


@app.post("/api/observation/{action}")
def session_control(action: Literal["start", "stop"], request: Request):
    if (
        request.headers.get("origin") != str(request.base_url).rstrip("/")
        or request.headers.get("x-aurum-action") != "observation"
        or request.url.port != 8120
    ):
        raise HTTPException(403, "Use the local dashboard")
    if action == "start":
        observation.start()
    else:
        observation.stop()
    return observation.status()


app.mount("/", StaticFiles(directory=DIST, html=True))
