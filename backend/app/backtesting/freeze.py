from pathlib import Path
from ..storage import ROOT
from ..strategies.api import definitions
from ..strategies.lifecycle import digest
import os

BASE = ROOT / "data" / "backtests"


def fingerprint() -> str:
    files = {
        str(p.relative_to(ROOT)): p.read_text()
        for p in sorted((ROOT / "backend/app").rglob("*.py"))
        if p.parent.name in ("strategies", "analysis", "zones", "patterns", "structure")
        or p.name
        in ("intelligence.py", "sessions.py", "history_policy.py", "ingest.py")
    }
    return digest(
        [
            definitions(),
            files,
            {
                k: os.getenv(k)
                for k in (
                    "SESSION_JSON",
                    "BROKER_TZ",
                    "AURUM_VERIFIED_SESSION_DAYS",
                    "ANALYSIS_RULES",
                )
            },
        ]
    )
