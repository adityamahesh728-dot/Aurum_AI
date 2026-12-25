from datetime import UTC, datetime, timedelta
from contextlib import nullcontext
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from backend.app import workspace


def test_fallback_observes_actual_arrival(monkeypatch):
    t = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=2)
    rows = [(t, t + timedelta(hours=1)), (t - timedelta(minutes=15), t - timedelta(seconds=2.5))]
    db = SimpleNamespace(execute=lambda query: rows)
    monkeypatch.setattr(workspace, "engine", lambda: SimpleNamespace(connect=lambda: nullcontext(db)))
    assert workspace.verified_cutoff("M15")["cutoff"] == t.timestamp() - 2
    rows.pop()
    with pytest.raises(HTTPException) as exc:
        workspace.verified_cutoff("M15")
    assert exc.value.status_code == 404


def test_lens_disabled_without_opt_in(monkeypatch):
    monkeypatch.delenv("AURUM_LOCAL_LENS", raising=False)
    assert not workspace.lens_available()["available"]
