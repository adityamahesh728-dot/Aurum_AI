"""Only fictional development bars and isolated, disposable storage."""

from datetime import datetime, timedelta, UTC
import sqlite3
import pandas as pd
import pytest
from scripts.stage17 import EPOCH, FIELDS, stage, bounds
from scripts.health17 import classify
from scripts.inventory17 import missing
from scripts.sufficiency17 import independent, quality
from backend.app.history_policy import candidate, END, SPLIT
from backend.app.sessions import aggregate
from backend.app.ml.shadow84 import outcome, DEADLINE, VERSION
from backend.app.ml.eligibility import eligible


def filename(t):
    start = int((t - EPOCH).total_seconds())
    return f"MQ17_M1_{start}_{start+120}.tsv"


def sample(path, price="1"):
    header = "\t".join(FIELDS)
    row = f"MetaQuotes-Demo\tXAUUSD\tM1\t2024.01.01 00:00:00\t1\t3\t1\t{price}\t1\t0\t2\t1"
    path.write_text(header + "\n" + row + "\n")


def test_checkpoint(tmp_path):
    db = sqlite3.connect(":memory:")
    path = tmp_path / filename(datetime(2024, 1, 1))
    sample(path)
    assert stage(db, path)["new"] == 1
    assert stage(db, path, apply=True)["new"] == 1
    assert stage(db, path, apply=True) == {"checkpoint": 1}
    sample(path, "2")
    with pytest.raises(ValueError):
        stage(db, path, apply=True)
    assert db.execute("select count(*) from native").fetchone() == (1,)


@pytest.mark.parametrize("bad", ["NaN", "inf", "-1", "4", "0", "1e400"])
def test_invalid(tmp_path, bad):
    path = tmp_path / filename(datetime(2024, 1, 1))
    sample(path, bad)
    with pytest.raises(ValueError):
        stage(sqlite3.connect(":memory:"), path)


def test_holdout():
    for t in [SPLIT, SPLIT - timedelta(minutes=1), END - timedelta(minutes=1)]:
        with pytest.raises(ValueError):
            bounds(filename(t))
    assert bounds(filename(END))[1] == END


@pytest.mark.parametrize("day", [datetime(2026, 3, 29, 3), datetime(2026, 10, 25, 3)])
def test_dst(day):
    with pytest.raises(ValueError):
        candidate(day)


def test_session():
    t = datetime.now(UTC)
    feed = dict(
        connected=True,
        heartbeat=t.isoformat(),
        tick_time=(t - timedelta(hours=1)).isoformat(),
    )
    assert classify(feed, t)["session"] == "SESSION_UNVERIFIED"
    assert (
        classify(feed, t, [(t, t + timedelta(minutes=1), "fixture")])["state"]
        == "VERIFIED_MARKET_CLOSED"
    )
    assert classify(feed, t + timedelta(minutes=2))["state"] == "DISCONNECTED"


def test_intervals():
    assert independent([(1, 5), (2, 4), (4, 6)]) == 2
    assert quality(pd.Series([1, 1, None])) == (1, 1, 1)
    assert not eligible({"return_1": 1, "rsi": 50, "atr": 0})


def test_frozen_missing():
    assert VERSION == "S8.4.1" and DEADLINE == 120
    assert missing(0, [900, 1800]) == [3, 4]
    assert outcome(0, 1, [], 3719) is None
    assert outcome(0, 1, [], 3720) == {"status": "MISSING"}


def test_complete_only():
    t = datetime(2024, 1, 1, tzinfo=UTC)
    g = [t + timedelta(minutes=i) for i in range(5)]
    data = {
        a: dict(
            open=1,
            close=2,
            high=3,
            low=1,
            spread=5 - i,
            tick_volume=1,
            real_volume=0,
            broker="MetaQuotes-Demo",
        )
        for i, a in enumerate(g)
    }
    assert aggregate(data, g, "M5", t + timedelta(minutes=5))["spread"] == 1
    del data[g[1]]
    assert aggregate(data, g, "M5", t + timedelta(minutes=5)) is None


def test_segment_windows():
    from scripts.segments17 import windows
    from backend.app.history_policy import FIRST, STOP

    chunks = list(windows(FIRST, STOP))
    assert all(
        (b <= SPLIT or a >= END) and b - a <= timedelta(days=7) for a, b in chunks
    )
    assert sum((b - a for a, b in chunks), timedelta()) == STOP - FIRST - (END - SPLIT)


def test_conflicting_overlap(tmp_path):
    db = sqlite3.connect(":memory:")
    start = datetime(2024, 1, 1)
    path = tmp_path / filename(start)
    sample(path)
    stage(db, path, apply=True)
    overlap = tmp_path / filename(start - timedelta(minutes=1))
    sample(overlap, "1.00")
    assert stage(db, overlap)["duplicates"] == 1
    sample(overlap, "2")
    with pytest.raises(ValueError, match="conflict"):
        stage(db, overlap, apply=True)
    assert db.execute("select count(*) from receipts").fetchone() == (1,)


def test_fingerprint_if_installed():
    from backend.app.ml.shadow84 import ROOT

    if not (ROOT / "fit.json").is_file():
        pytest.skip("No private prospective artifacts")
    from scripts.shadow84 import digest, protocol

    assert (
        digest(protocol())
        == "cce9a31e4363199ecd2581da49f6973c5071c8677a5e0105395eda4c72d76c48"
    )
