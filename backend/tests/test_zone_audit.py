"""Synthetic fixtures for isolated staged comparisons."""
from datetime import datetime, timedelta
import pytest
from scripts.zone_audit import segments, paired, select, compare


def test_segments_reset_and_truncate():
    start = datetime(2026, 10, 26)
    payload = dict(open="2", high="3", low="1", close="2", tick_volume="4")
    rows = [(start + timedelta(minutes=i), payload) for i in range(19) if i != 7]
    runs = segments(rows)
    assert [len(r) for r in runs] == [1, 1]
    assert runs[1][0]["time"] == 0 and runs[1][0]["tick_volume"] == 20
    assert compare(runs) == {}
    with pytest.raises(ValueError):
        segments(rows + rows)


def test_matching_requires_shared_role_time_and_band():
    t = dict(zone="a", index=1, role="support", lower=1, upper=2)
    a = select([t, dict(t, index=11), dict(t, index=12)])
    assert len(a) == 2
    assert paired(a, select([dict(t, lower=1.5)])) == {(1, "support")}
    for change in (dict(index=2), dict(role="resistance"), dict(lower=3, upper=4)):
        assert not paired(a, select([{**t, **change}]))


def test_holdout_boundaries_and_seal(tmp_path):
    import sqlalchemy as sa
    from scripts.expanded_audit import START, SPLIT, END, window, seal
    from backend.app.storage import backfill

    db = sa.create_engine("sqlite://")
    backfill.create(db)
    with db.begin() as conn:
        for stamp in (START, SPLIT, END):
            conn.execute(backfill.insert().values(
                symbol="XAUUSD", broker="MetaQuotes-Demo", broker_time=stamp,
                source_hash="fixture", payload={}))
        assert conn.scalars(window(START, SPLIT)).all() == [START]
        assert conn.scalars(window(SPLIT, END)).all() == [SPLIT]
    path = tmp_path / "sealed.jsonl"
    original = seal(path, [(SPLIT, {})])
    assert original == seal(path, [(SPLIT, {})])
    with pytest.raises(ValueError):
        seal(path, [(SPLIT, {"changed": True})])
    assert original == seal(path, [(SPLIT, {})])
