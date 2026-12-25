"""Fictional timestamps and values. No access to the real holdout."""
from datetime import datetime
import pytest
import sqlalchemy as sa
from backend.app.history_policy import SERVER, LEFT, RIGHT, candidate, gap, research
from backend.app.ingest import persist, scope
from backend.app.sessions import Calendar, MIN
from backend.app.history_policy import ZONE
from backend.app.storage import candles, backfill


@pytest.mark.parametrize("day,hour", [(datetime(2026, 3, 29), 2), (datetime(2026, 10, 25), 3)])
def test_clock_policy(day, hour):
    assert candidate(day.replace(hour=2)).hour == (2-hour) % 24
    with pytest.raises(ValueError):
        candidate(day.replace(hour=3, minute=30))
    assert candidate(day.replace(hour=4)).hour == 4-(5-hour)


def test_gap_partition():
    a = datetime(2026, 5, 8, 22, 59)
    assert gap(a, datetime(2026, 5, 11, 1))["category"].startswith("Observed")
    assert gap(a, datetime(2026, 5, 12, 1))["category"].startswith("Unresolved")
    assert gap(a-5*MIN, a)["minutes"] == 4
    assert gap(a-5*MIN, a)["category"].startswith("Unexpected")


def test_holdout_sql_and_atomic_recovery(monkeypatch):
    monkeypatch.setenv("BROKER", SERVER)
    store = sa.create_engine("sqlite://")
    candles.create(store)
    backfill.create(store)
    cal = Calendar(ZONE, {str(i): [[0, 1440]] for i in range(7)}, {})
    def row(t):
        return dict(broker=SERVER, symbol="XAUUSD", timeframe="M1", timestamp_utc=t,
                    closed_at=t+MIN, ingestion_time=RIGHT+MIN, data_source="mt5",
                    is_synthetic=False, is_closed=True, open=1, high=2, low=1,
                    close=1, spread=2, tick_volume=3, real_volume=0)
    with pytest.raises(ValueError, match="Protected"):
        with store.begin() as db:
            persist(db, [row(LEFT-MIN)], cal, RIGHT+MIN, False)
            persist(db, [row(LEFT)], cal, RIGHT+MIN, False)
    with store.begin() as db:
        assert not db.scalar(sa.select(sa.func.count()).select_from(candles))
        assert persist(db, [row(LEFT-MIN)], cal, RIGHT+MIN, False) == 1
        assert persist(db, [row(LEFT-MIN)], cal, RIGHT+MIN, False) == 0
        db.execute(candles.insert(), [row(LEFT), row(RIGHT-MIN), row(RIGHT)])
        assert db.scalar(sa.select(sa.func.count()).where(scope("M1"))) == 2
        for t in (LEFT-MIN, LEFT, RIGHT-MIN, RIGHT):
            db.execute(backfill.insert().values(broker=SERVER, symbol="XAUUSD",
                broker_time=t.astimezone(ZONE).replace(tzinfo=None), payload={}, source_hash="fixture"))
        assert db.scalar(sa.select(sa.func.count()).where(research(backfill.c))) == 2
