"""All inputs are fictional. Optional PostgreSQL tests use a unique fixture broker."""

import os
import json
from uuid import uuid4
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.native import parse_native, stage, promote, HEADER as NATIVE_HEADER
from backend.app.storage import engine, metadata
from backend.app.sessions import calendar, server_time, MIN, FRAMES, Calendar, groups
from backend.app.ingest import ingest, HEADER, broker
from backend.app.quality import health
from backend.app.worker import poll

client = TestClient(app)
DAY = datetime(2025, 2, 3, tzinfo=UTC)
T = int(DAY.timestamp())


@pytest.fixture(autouse=True)
def config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv(
        "DATABASE_URL", os.getenv("AURUM_TEST_URL", f"sqlite:///{tmp_path}/history.db")
    )
    monkeypatch.setenv("BROKER", "fixture-" + uuid4().hex)
    monkeypatch.setenv("SYMBOL_SUFFIX", ".test")
    monkeypatch.setenv("BROKER_TZ", "UTC")
    monkeypatch.setenv(
        "SESSION_JSON", json.dumps({"week": {"0": [[0, 1440]], "1": [[0, 1440]]}})
    )
    monkeypatch.delenv("FEED_VERIFIED", raising=False)
    calendar.cache_clear()
    engine.cache_clear()
    if not os.getenv("AURUM_TEST_URL"):
        metadata.create_all(engine())
    yield
    engine().dispose()
    engine.cache_clear()
    calendar.cache_clear()


def line(i: int, close: int = 100) -> str:
    return f"{broker()},XAUUSD.test,{DAY+i*MIN:%Y.%m.%d %H:%M:%S},100,102,99,{close},3,2,8,1"


def save(*lines: str) -> int:
    return ingest(
        "\n".join((HEADER + ",source", *(r + ",synthetic" for r in lines))),
        "fixture.csv",
        calendar(),
        synthetic=True,
    )


def get(route: str, **params):
    response = client.get("/api/" + route, params=dict(synthetic=True, **params))
    assert response.status_code == 200, response.text
    return response.json()


def test_persistence_and_isolation():
    assert save(line(0)) == 1
    engine().dispose()
    assert save(line(0)) == 0
    assert get("stats")["stored"] == 1
    assert client.get("/api/stats").json()["stored"] == 0
    assert get("imports")[0]["duplicates"] == 1


def test_conflicting_second_day_rolls_back_first():
    save(line(1440))
    with pytest.raises(ValueError, match="Conflicting"):
        save(line(0), line(1440, 101))
    assert get("stats")["stored"] == 1
    assert get("imports")[0]["status"] == "rejected"


@pytest.mark.parametrize(
    "bad", ["bad", ",1,100,90,2,1,1,0,1", ",100,101,99,100,3,2,8,0"]
)
def test_invalid(bad):
    with pytest.raises(ValueError):
        save(line(0), line(1).split(",100")[0] + bad)
    assert get("stats")["stored"] == 0


def test_aggregation_and_repair():
    save(line(0), line(1), line(3), line(4, 101))
    assert get("stats", frame="M5")["stored"] == 0
    q = get("quality", start=T - 86400, end=T + 300)
    assert (q["missing"], q["weekend_closed"], q["spikes"]) == (1, 1440, 4)
    save(line(2))
    b = get("candles", start=T, end=T + 300, frame="M5")["bars"][0]
    assert [
        b[k] for k in "open high low close tick_volume real_volume spread".split()
    ] == [100, 102, 99, 101, 15, 10, 8]
    assert not get("candles", start=T, end=T + 299, frame="M5")["bars"]


def test_all_frames():
    save(*(line(i) for i in range(1440)))
    for frame, n in FRAMES.items():
        assert get("stats", frame=frame)["stored"] == 1440 // n


def test_replay_no_future():
    save(line(0), line(1, 101), line(2, 102))
    assert get("replay", start=T, end=T + 180, as_of=T + 59) == {"bar": None}
    r = get("replay", start=T, end=T + 180, as_of=T + 60)
    assert r["bar"]["time"] == T and "ingestion_time" not in r["bar"]
    assert get("replay", start=T + 60, end=T + 180)["bar"]["close"] == 101
    assert get("candles", start=T, end=T + 180, limit=1)["next_start"] == T + 60


def test_dst():
    z = ZoneInfo("America/New_York")
    for stamp in ["2025.03.09 02:30:00", "2025.11.02 01:30:00"]:
        with pytest.raises(ValueError):
            server_time(stamp, z)
    assert server_time("2025.07.01 12:00:00", z).hour == 16
    assert server_time("2025.01.01 12:00:00", z).hour == 17
    cal = Calendar(z, {"6": [[0, 1440]]}, {})
    assert len(cal.minutes(datetime(2025, 3, 9).date())) == 1380
    assert len(cal.minutes(datetime(2025, 11, 2).date())) == 1500


def test_session():
    cal = Calendar(ZoneInfo("UTC"), {"0": [[0, 120], [180, 240]]}, {}, 90)
    (bucket,) = groups(cal, DAY.date(), "H4")
    assert len(bucket) == 180 and bucket[0] == DAY + 90 * MIN


def test_health():
    cal = calendar()
    row = dict(tick_time=DAY, heartbeat=DAY, connected=True)
    assert health(row, DAY, cal)["status"] == "UNVERIFIED"
    assert health(row, DAY + timedelta(seconds=12), cal)["status"] == "DELAYED"
    assert health(row, DAY + MIN, cal)["status"] == "DISCONNECTED"
    assert health(None, DAY - MIN, cal)["status"] == "MARKET CLOSED"


def test_worker_rejects_wrong_symbol(tmp_path):
    name = "bars_invalid.csv"
    (tmp_path / name).write_text(HEADER + "\n" + line(0).replace("XAUUSD", "EURUSD"))
    poll(tmp_path)
    assert list((tmp_path / "rejected").iterdir())
    assert client.get("/api/imports").json()[0]["status"] == "rejected"


def test_worker_restart_and_provenance(tmp_path):
    payload = HEADER + ",source\n" + line(0) + ",synthetic"
    name = tmp_path / "bars_1.csv"
    for _ in range(2):
        name.write_text(payload)
        poll(tmp_path, synthetic=True)
    assert get("stats")["stored"] == 1
    assert get("imports")[0]["duplicates"] == 1
    name.write_text(payload)
    poll(tmp_path)
    assert client.get("/api/stats").json()["stored"] == 0
    assert len(list((tmp_path / "archive").iterdir())) == 2
    assert (tmp_path / "rejected").exists()


def test_quote_and_disconnect(tmp_path):
    header = "broker,symbol,server_time,bid,ask,spread,heartbeat_utc,connected\n"
    row = f"{broker()},XAUUSD.test,2025.02.03 00:00:00,100.00,100.25,0.25,"
    path = tmp_path / "quote.csv"
    path.write_text(header + row + f"{T},1")
    poll(tmp_path)
    state = client.get("/api/price").json()
    assert state["spread"] == 0.25 and state["stale"] and not state["connected"]
    path.write_text(header + row + f"{T+3},0")
    poll(tmp_path)
    assert client.get("/api/feed").json()["bid"] is None


def test_quality_audit():
    save(line(0))
    save(line(0))
    with pytest.raises(ValueError):
        save(line(1).replace("00:01:00", "00:01:02"))
    with pytest.raises(ValueError):
        save(line(2), line(2))
    q = get("quality", start=T, end=T + 300)
    assert q["duplicates"] == 1 and sum(q["rejections"].values()) == 2
    assert q["gaps"] == [{"start": "2025-02-03T00:01:00Z", "minutes": 4}]


def test_read_only_exporter():
    source = Path("mt5/AurumExport.mq5").read_text()
    assert "CopyRates" in source and "ACCOUNT_TRADE_MODE_DEMO" in source
    for token in (
        "OrderSend",
        "CTrade",
        "MqlTradeRequest",
        "PositionClose",
        "WebRequest",
    ):
        assert token not in source


def fixture_export(count: int = 6) -> str:
    lines = ["\t".join(NATIVE_HEADER)]
    for i in range(count):
        lines.append(
            f"2025.02.03\t00:{i:02}:00\t100.12\t102.00\t99.00\t101.10\t12\t0\t27"
        )
    return "\r\n".join(lines)


def native_args() -> dict:
    return dict(server=broker(), symbol="XAUUSD", frame="M1")


def test_native_format():
    for encoding in ("utf-8-sig", "utf-16"):
        r = parse_native(fixture_export().encode(encoding), **native_args())[0]
        assert r["broker_time"].tzinfo is None and r["broker_time"].hour == 0
        assert str(r["open"]) == "100.12" and [
            r[k] for k in ["tick_volume", "real_volume", "spread"]
        ] == [12, 0, 27]


@pytest.mark.parametrize(
    "old,new",
    [
        ("00:01:00", "00:00:00"),
        ("00:01:00", "00:01:01"),
        ("2025.02.03", "2025.02.30"),
        ("102.00", "99"),
        ("27", "-1"),
        ("<VOL>", "<BAD>"),
    ],
)
def test_native_invalid(old, new):
    with pytest.raises(ValueError):
        parse_native(fixture_export().replace(old, new).encode(), **native_args())


def test_native_metadata():
    for key in ("frame", "server", "symbol"):
        with pytest.raises(ValueError):
            parse_native(fixture_export().encode(), **(native_args() | {key: "wrong"}))


def test_native_isolation(tmp_path, monkeypatch):
    path = tmp_path / "native.csv"
    path.write_text(fixture_export())
    assert stage(path, **native_args())["added"] == 6
    engine().dispose()
    assert stage(path, **native_args())["repeated"] == 6
    path.write_text(fixture_export(7).replace("100.12", "100.15"))
    with pytest.raises(ValueError, match="Conflicting"):
        stage(path, **native_args())
    assert client.get("/api/stats").json()["stored"] == 0
    assert get("stats")["stored"] == 0
    monkeypatch.delenv("BROKER_TZ")
    calendar.cache_clear()
    view = client.get("/api/native").json()
    assert view["staged"] == 6 and not view["live"] and not view["tail_verified"]
    assert "time" not in view["bars"][0]
    assert view["bars"][0]["brokerTime"] == "2025-02-03 00:00:00"


def test_native_verified_window(tmp_path, monkeypatch):
    monkeypatch.setenv("BROKER_TZ", "Asia/Kolkata")
    path = tmp_path / "native.csv"
    path.write_text(fixture_export())
    result = stage(path, **native_args())
    proof = dict(
        server=broker(),
        zone="Asia/Kolkata",
        sessions=json.loads(os.environ["SESSION_JSON"]),
        sha256=result["sha256"],
        closed_before="2025.02.03 00:05:00",
        timezone_reference="fixture",
        session_reference="fixture",
        closure_reference="fixture",
    )
    proof["from"] = "2025.02.03 00:00:00"
    with pytest.raises(ValueError):
        promote(proof | {"timezone_reference": ""})
    assert promote(proof) == 5 and promote(proof) == 0
    assert client.get("/api/stats?frame=M5").json()["stored"] == 1
    assert client.get("/api/stats").json()["stored"] == 5
    assert client.get("/api/stats").json()["first"] == "2025-02-02T18:30:00Z"
    view = client.get("/api/native").json()
    assert view["verified"] == 5 and view["staged"] == 1 and not view["tail_verified"]


def test_no_implicit_utc():
    response = client.post(
        "/api/import", files={"file": ("test.csv", fixture_export())}
    )
    assert response.status_code == 422 and "metadata" in response.json()["detail"]


def test_gap_evidence(tmp_path):
    text = fixture_export().replace("00:05:00", "02:05:00")
    path = tmp_path / "native.csv"
    path.write_text(text)
    stage(path, **native_args())
    view = client.get("/api/native").json()
    assert view["gaps"][0]["classification"] == "Unverified gap"
    assert view["missing_wall_minutes"] == 120 and view["session_coverage"] is None


def test_diagnostic_replacement(tmp_path):
    from backend.app.diagnostics import consensus
    from backend.app.native import preview_native, archive

    path = tmp_path / "native.csv"
    path.write_text(fixture_export())
    original = parse_native(path.read_bytes(), **native_args())
    batch = stage(path, **native_args())
    updated = dict(original[-1], tick_volume=24, close=original[-1]["high"])
    samples = [
        dict(
            gmt=DAY + i * MIN, offset=7200, tail=updated, previous=dict(broker_time=DAY)
        )
        for i in range(4)
    ]
    with pytest.raises(ValueError):
        consensus(samples[:3], original[-1])
    with pytest.raises(ValueError):
        consensus(samples[:3] + [dict(samples[3], offset=0)], original[-1])
    proof = dict(
        server=broker(),
        zone="UTC",
        sessions=json.loads(os.environ["SESSION_JSON"]),
        sha256=batch["sha256"],
        closed_before="2025.02.03 00:06:00",
        timezone_reference="fixture",
        session_reference="fixture",
        closure_reference="fixture",
        diagnostic_review=True,
    )
    proof["from"] = "2025.02.03 00:00:00"
    assert promote(proof, diagnostics=samples, original=original) == 6
    assert promote(proof, diagnostics=samples, original=original) == 0
    assert archive()[-1]["tick_volume"] == 12
    assert preview_native()["correction"]["ticks"] == 24
    assert preview_native()["bars"][-1]["close"] == 102
    assert client.get("/api/stats?frame=M5").json()["stored"] == 1


def test_mixed_break_evidence():
    from backend.app.native import review_gaps

    gaps = [dict(previous="2026-11-27 21:44:00", minutes=3075)]
    q = review_gaps(gaps, 100)
    assert (q["scheduled"], q["weekend"], q["unresolved"]) == (60, 2880, 135)
    assert "possible holiday" in gaps[0]["classification"]


def test_diagnostic_clock_and_session(tmp_path):
    from backend.app.diagnostics import diagnostic, DAYS

    anchor = DAY + timedelta(hours=10)
    file = tmp_path / f"diagnostic_{int(anchor.timestamp())}.tsv"
    values = [
        "server MetaQuotes-Demo",
        "symbol XAUUSD",
        "digits 2",
        "point 0.01",
        "offset_estimate_seconds 7200",
        "bid 101.00",
        "ask 101.15",
    ]
    lines = [s.replace(" ", "\t") for s in values]
    lines += ["description\tGold vs US Dollar", "gmt_computer\t2025.02.03 10:00:00"]
    lines += [
        f"{k}\t2025.02.03 12:00:00"
        for k in ("server_estimate", "server_last_quote", "tick_server_time")
    ]
    lines += [f"session_seconds_from_midnight\t{day}\t0\t0\t82800" for day in DAYS[:5]]
    lines += [
        "session_seconds_from_midnight\tSATURDAY\t0\t0\t0",
        "no_session_returned\tSUNDAY",
        "M1\tserver_time\topen\thigh\tlow\tclose\ttick_volume\treal_volume\tspread_points",
        "previous\t2025.02.03 11:59:00\t101\t102\t100\t101\t20\t0\t15",
        "export_tail\t2025.02.03 09:21:00\t101\t102\t100\t101\t20\t0\t15",
    ]
    good = "\n".join(lines)
    file.write_text(good)
    assert diagnostic(file)["offset"] == 7200
    for before, after in [
        ("7200", "3600"),
        ("82800", "86400"),
        ("11:59:00", "12:00:00"),
    ]:
        file.write_text(good.replace(before, after))
        with pytest.raises(ValueError):
            diagnostic(file)


def test_incomplete_opening_bucket():
    from backend.app.sessions import aggregate
    from backend.app.diagnostics import PROFILE

    cal = Calendar(ZoneInfo("Europe/Helsinki"), PROFILE["week"], {})
    first = groups(cal, DAY.date(), "H4")[0]
    assert len(first) == 240
    assert (
        aggregate({t: {} for t in first[60:]}, first, "H4", DAY + timedelta(days=1))
        is None
    )
    assert len(groups(cal, DAY.date(), "D1")[0]) == 1380


def test_forming_separate_and_stale(tmp_path, monkeypatch):
    from backend.app.stream import snapshot
    from backend.app.worker import quote
    from backend.app.ingest import ingest
    from backend.app.storage import quotes
    import sqlalchemy as sa

    now = datetime.now(UTC).replace(second=0, microsecond=0)
    monkeypatch.setenv(
        "SESSION_JSON", json.dumps({"week": {str(now.weekday()): [[0, 1440]]}})
    )
    path = tmp_path / "forming.csv"
    path.write_text(
        f"{broker()},XAUUSD.test,{now:%Y.%m.%d %H:%M:%S},100,102,99,101,25,0,12,0"
    )
    data = (
        "broker,symbol,server_time,bid,ask,spread,heartbeat_utc,connected\n"
        + f"{broker()},XAUUSD.test,{now:%Y.%m.%d %H:%M:%S},101,101.12,0.12,{int(now.timestamp())},1"
    )
    quote(data, path)
    state = snapshot("M1", now)
    assert state["forming"]["source"] == "MT5 M1" and not state["forming"]["is_closed"]
    assert state["latest"] is None and state["spread"] == 0.12
    assert state["status"] == "UNVERIFIED"
    with pytest.raises(ValueError):
        ingest(
            HEADER + "\n" + path.read_text(), "open.csv", calendar(), synthetic=False
        )
    assert client.get("/api/stats").json()["stored"] == 0
    assert not snapshot("M1", now + timedelta(seconds=16))["forming"]
    with pytest.raises(ValueError):
        quote(data.replace(",0.12,", ",0.10,"))
    with engine().connect() as db:
        assert (
            float(db.scalar(sa.select(quotes.c.bid).where(quotes.c.broker == broker())))
            == 101
        )


def test_sampled_candle_rolls_without_promoting():
    from backend.app.worker import provisional
    from decimal import Decimal

    a = provisional(DAY, Decimal("10"), None, None)
    b = provisional(DAY, Decimal("12"), a, None)
    c = provisional(DAY + MIN, Decimal("9"), b, None)
    assert b["source"] == "Sampled bids" and b["open"] == 10 and b["high"] == 12
    assert c["open"] == c["high"] == 9 and not c["is_closed"]


def test_stream_higher_frame_requires_prefix():
    from backend.app.stream import current_bucket
    from backend.app.ingest import ingest

    part = dict(time=T + 120, open=101, high=101, low=100, close=101, is_closed=False)
    ingest(HEADER + "\n" + line(1), "fixture.csv", calendar(), synthetic=False)
    with engine().connect() as db:
        assert current_bucket(db, "M5", part, DAY + 2 * MIN) is None
    ingest(HEADER + "\n" + line(0), "fixture.csv", calendar(), synthetic=False)
    with engine().connect() as db:
        merged = current_bucket(db, "M5", part, DAY + 2 * MIN)
        assert merged["time"] == T and merged["high"] == 102 and merged["close"] == 101


def test_no_daily_market_aggregation(monkeypatch):
    from backend.app.ingest import ingest

    monkeypatch.setenv("SESSION_JSON", json.dumps({"week": {"0": [[0, 5]]}}))
    ingest(
        "\n".join([HEADER] + [line(i) for i in range(5)]),
        "fixture.csv",
        calendar(),
        synthetic=False,
    )
    assert client.get("/api/stats?frame=D1").json()["stored"] == 0
    assert client.get("/api/stream?frame=D1").status_code == 422
    assert client.get("/api/stats?frame=M5").json()["stored"] == 1


def test_stream_recovery_after_database_error(monkeypatch):
    from backend.app import stream
    import asyncio
    from sqlalchemy.exc import SQLAlchemyError

    calls = iter([None, {"status": "UNVERIFIED", "latest": None}])

    def fake(*args):
        state = next(calls)
        if state is None:
            raise SQLAlchemyError()
        return state

    monkeypatch.setattr(stream, "shared", fake)

    async def run():
        feed = stream.messages("M1")
        assert "DISCONNECTED" in await anext(feed)
        assert '"bars":[]' in await anext(feed)
        await feed.aclose()

    asyncio.run(run())


def test_h4_native_minimum_spread():
    from backend.app.sessions import aggregate

    bars = {
        DAY
        + i
        * MIN: dict(
            broker="MetaQuotes-Demo",
            is_synthetic=False,
            open=1,
            high=2,
            low=1,
            close=1,
            spread=s,
            tick_volume=3,
            real_volume=0,
        )
        for i, s in enumerate([22, 11, 18])
    }
    assert aggregate(bars, list(bars), "H4", DAY + 3 * MIN)["spread"] == 11
    assert aggregate(bars, list(bars), "M5", DAY + 3 * MIN)["spread"] == 11


def test_reliability_ignores_synthetic():
    save(line(0))
    save(line(0))
    r = client.get("/api/reliability").json()
    assert r["frames"] == dict.fromkeys(["M1", "M5", "M15", "H1", "H4"], 0)
    assert r["stored_duplicates"] == 0
    assert r["duplicates"] == 0 and r["last_import"] is None and not r["native"]


def test_session_watch_without_heartbeat(tmp_path):
    from backend.app.monitor import record

    record(DAY - MIN, tmp_path)
    record(DAY, tmp_path)
    closed, opened = map(
        json.loads, next(tmp_path.glob("sessions*.jsonl")).read_text().splitlines()
    )
    assert not closed["scheduled_open"] and opened["scheduled_open"]
    assert not opened["tick_fresh"] and opened["last_close"] is None


def test_reopening_evidence_distinguishes_schedule_from_prices():
    from scripts.review_sessions import review

    def sample(n, active, fresh, close=None):
        t = (DAY + n * MIN).isoformat()
        return dict(
            broker=broker(),
            observed=t,
            scheduled_open=active,
            terminal_connected=True,
            heartbeat=t,
            tick=t if fresh else None,
            tick_fresh=fresh,
            last_close=close,
        )

    rows = [sample(-1, False, False), sample(0, True, False), sample(2, True, True)]
    a = review(rows)
    assert a["unobserved_minutes"] == 1
    boundary = a["boundaries"][0]
    assert not boundary["continuous"] and "observed_close_after_tick" not in boundary
    end = (DAY + 3 * MIN).isoformat()
    rows.append(sample(3, True, True, end))
    assert review(rows)["boundaries"][0]["observed_close_after_tick"] == end


def test_closed_technical_cutoffs_and_gaps():
    path = "/api/technical"
    save(*[line(i) for i in range(30)])
    assert client.get(path, params=dict(as_of=T + 1800)).json()["values"] is None

    def insert(*minutes):
        ingest(
            "\n".join([HEADER, *[line(i) for i in minutes]]),
            "test.csv",
            calendar(),
            synthetic=False,
        )

    insert(*range(31))

    def snapshot(minutes):
        return client.get(path, params=dict(as_of=T + minutes * 60)).json()

    assert snapshot(14)["values"] is None
    a = snapshot(15)
    assert a["values"]["end"] == T + 900
    assert a["status"] == "HISTORICAL" and a["samples"] == 1
    assert snapshot(30)["samples"] == 2
    assert client.get(path).json()["interpretation"] is None
    assert client.get(path, params={"frame": "D1"}).status_code == 422
    insert(*range(32, 60))
    assert snapshot(15) == a
    assert snapshot(60)["samples"] == 1 and snapshot(60)["reset"]
    insert(31)
    assert snapshot(60)["samples"] == 4
    for section in [
        "values",
        "series",
        "events",
        "trend",
        "regime",
        "matrix",
        "fibonacci",
        "interpretation",
    ]:
        result = client.get(path + "/" + section, params=dict(as_of=T + 900))
        assert result.status_code == 200 and result.json()[section] == a[section]


def test_session_types_and_real_missing(monkeypatch):
    from backend.app.analysis.continuity import explain_gap

    cal = Calendar(
        ZoneInfo("UTC"), {str(i): [[0, 1380]] for i in range(5)}, {"2025-02-04": []}
    )
    with engine().connect() as db:

        def gap(a, b):
            return explain_gap(db, cal, a, b, "M1")

        assert gap(DAY - MIN, DAY)["closures"] == ["weekend"]
        assert gap(DAY + 23 * 60 * MIN, DAY + 1440 * MIN)["closures"] == [
            "scheduled closure"
        ]
        holiday = gap(DAY + 1440 * MIN, DAY + 2880 * MIN)
        assert holiday["kind"] == "scheduled" and holiday["closures"] == [
            "verified calendar exception"
        ]
        assert gap(DAY + 100 * MIN, DAY + 101 * MIN)["kind"] == "unexpected missing M1"
        assert gap(DAY, DAY + 60 * MIN)["kind"] == "unexpected missing M1"
        monkeypatch.setenv("BROKER", "MetaQuotes-Demo")
        assert gap(DAY, DAY + 60 * MIN)["kind"] == "unverified midnight"
        assert gap(DAY, DAY + 61 * MIN)["kind"] == "unexpected missing M1"


def test_mode_and_signal_isolation(monkeypatch):
    # Use a unique broker for storage and scope the known pattern to this fixture.
    import backend.app.analysis.continuity as continuity

    monkeypatch.setattr(continuity, "broker", lambda: "MetaQuotes-Demo")

    def add(items):
        ingest(
            "\n".join([HEADER, *[line(i, 99 + (i % 4)) for i in items]]),
            "test.csv",
            calendar(),
            synthetic=False,
        )

    add([*range(1300, 1440), *range(1500, 1600)])

    def report(mode="strict", signal="ema", n=1600):
        return client.get(
            "/api/technical",
            params=dict(frame="M1", as_of=T + n * 60, mode=mode, signal=signal),
        ).json()

    a = report()
    b = report("research")
    assert a["samples"] == 100 and b["samples"] == 240 and b["bridged"] == 1
    assert a["values"]["ema200"] is None and b["values"]["ema200"] is not None
    assert a["availability"]["ema200"]["additional"] == 100
    assert report("research", "sma")["values"]["signal"] == pytest.approx(
        sum(v["macd"] for v in b["series"][-9:]) / 9
    )
    assert report() == a
    add(range(1601, 1611))
    assert report("research", n=1611)["samples"] == 10
    assert report("research") == b
    assert client.get("/api/technical?mode=ignore").status_code == 422
    assert client.get("/api/technical?signal=other").status_code == 422


def test_backfill_atomic_checkpoint(tmp_path, monkeypatch):
    from scripts.backfill import stage as stage_batch
    from backend.app.storage import backfill
    import sqlalchemy as sa

    # Always isolate the fixed profile in a disposable local database.
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/batch.db")
    engine.cache_clear()
    metadata.create_all(engine())
    monkeypatch.setenv("BROKER", "MetaQuotes-Demo")
    p = tmp_path / f"MetaQuotes-Demo_XAUUSD_M1_{T}_{T+120}.tsv"
    content = (
        "\t".join(NATIVE_HEADER) + "\n2025.02.03\t00:00:00\t10\t11\t9\t10\t3\t0\t12\n"
    )
    p.write_text(content)
    assert stage_batch(p) == 1 and stage_batch(p) == 0
    p.write_text(content.replace("10\t11", "11\t11"))
    with pytest.raises(ValueError, match="Conflicting"):
        stage_batch(p)
    with engine().connect() as db:
        assert db.scalar(sa.select(sa.func.count()).select_from(backfill)) == 1


def test_study_validation_multiple(tmp_path):
    from scripts.validate_studies import load, metrics, FIELDS
    import csv

    ingest(
        "\n".join([HEADER, *[line(i, 99 + i % 4) for i in range(60)]]),
        "sample.csv",
        calendar(),
        synthetic=False,
    )
    file = tmp_path / "reference.csv"
    with file.open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["broker", "symbol", "frame", "server_time", "close", *FIELDS])
        for i in (57, 58, 59):
            writer.writerow(
                [
                    broker(),
                    "XAUUSD",
                    "M1",
                    f"{DAY+i*MIN:%Y.%m.%d %H:%M:%S}",
                    99 + i % 4,
                    *[100.5 for _ in FIELDS],
                ]
            )
    refs = load([file, file])
    rows, missing = metrics(refs, "strict")
    assert not missing and len(refs) == 3
    result = {r[0]: r for r in rows}
    assert result["sma20"][3] == 3 and result["sma20"][6] == 0
    assert result["rsi"][9] == "Review" and result["ema200"][9] == "Unavailable"


def test_zone_history_cutoff_snapshot_and_feed(monkeypatch):
    path = "/api/zones"
    save(*[line(i) for i in range(100)])
    assert client.get(path).json()["bars"] == []

    def add(start, end):
        data = [
            line(i, 99 + (i % 4)).replace(",100,102,99,", f",100,{103+i%4},{96+i%4},")
            for i in range(start, end)
        ]
        ingest("\n".join([HEADER, *data]), "sample.csv", calendar(), synthetic=False)

    add(0, 95)
    args = {"as_of": T + 95 * 60, "frame": "M1", "prominence": 0}
    a = client.get(path, params=args).json()
    assert a["mode"] == "strict" and len(a["bars"]) == 95
    assert (
        client.get(path, params=dict(args, mode="research")).json()["mode"]
        == "research"
    )
    version = client.post(path + "/archive", params=args).json()["version"]
    add(95, 115)
    assert client.get(path, params=args).json() == a
    assert client.get(path + "/archive/" + version).json()["snapshot"] == a
    assert client.get(path, params={"frame": "M1"}).json()["interpretation"] is None
    assert client.get(path, params={"frame": "D1"}).status_code == 422
    assert client.get(path, params=dict(args, frame="H1")).json()["end"] == T + 3600
    add(116, 121)
    assert (
        client.get(path, params=dict(args, as_of=T + 121 * 60)).json()["samples"] == 5
    )


def test_pattern_prefix_endpoints_and_reset(monkeypatch, tmp_path):
    monkeypatch.setattr("backend.app.storage.ROOT", tmp_path)
    import backend.app.analysis.continuity as continuity

    monkeypatch.setattr(continuity, "broker", lambda: "MetaQuotes-Demo")

    def insert(minutes):
        ingest(
            "\n".join([HEADER, *[line(i, 100 if i % 2 else 102) for i in minutes]]),
            "fictional.csv",
            calendar(),
            synthetic=False,
        )

    path = "/api/patterns"
    args = dict(frame="M1", as_of=T + 1561 * 60)
    insert([*range(1340, 1440), *range(1500, 1561)])
    snap = client.get(path, params=args).json()
    assert snap["patterns"] and snap["observations"] == 61
    assert all(
        x["last"] is None
        or datetime.fromisoformat(x["last"].replace("Z", "+00:00")).timestamp()
        <= args["as_of"]
        for x in snap["scanner"]
    )
    research = client.get(path, params=dict(args, mode="research")).json()
    assert research["observations"] == 161
    assert not {p["id"] for p in snap["patterns"]} & {
        p["id"] for p in research["patterns"]
    }
    archive = client.post(path + "/archive", params=args).json()["version"]
    assert client.post(path + "/archive", params=args).json()["version"] == archive
    insert(range(1561, 1570))
    assert client.get(path + "/archive/" + archive).json()["snapshot"] == snap
    assert client.get(path, params=args).json() == snap
    pid = snap["patterns"][0]["id"]
    for section in (
        "details",
        "drawing",
        "quality",
        "events",
        "scanner",
        "forming",
        "confirmed",
        "active",
        "candlesticks",
        "evaluation",
        "interpretation",
        "diagnostics",
    ):
        assert (
            client.get(
                f"{path}/{section}", params=dict(args, pattern_id=pid)
            ).status_code
            == 200
        )
    insert(range(1571, 1581))
    cutoff = T + 1581 * 60
    for mode in ("research", "strict"):
        got = client.get(path, params=dict(args, as_of=cutoff, mode=mode)).json()
        assert got["observations"] == 10 and got["patterns"] == []
    for key, v in (
        ("frame", "D1"),
        ("mode", "mixed"),
        ("horizon", 1),
        ("as_of", 4102444800),
    ):
        assert client.get(path, params={key: v}).status_code == 422
    assert all(
        p["explanation"] is None
        for p in client.get(path, params={"frame": "M1"}).json()["patterns"]
    )


def test_structure_history_guard_and_pagination(monkeypatch, tmp_path):
    monkeypatch.setattr("backend.app.structure.api.ROOT", tmp_path)
    path = "/api/structure"
    args = dict(frame="M1", as_of=T + 80 * 60, limit=4)

    def insert(indices):
        ingest(
            "\n".join([HEADER, *[line(i, 99 + i % 4) for i in indices]]),
            "fictional.csv",
            calendar(),
            synthetic=False,
        )

    insert(range(80))
    a = client.get(path, params=args).json()
    assert len(a["events"]) == 4 and a["total"] > 4
    assert len(client.get(path, params=args).content) < 250000
    assert client.get(path, params=dict(args, closes=0)).status_code == 422
    assert all(e["at"] <= args["as_of"] for e in a["events"])
    assert all(not m["last"] or m["last"] <= args["as_of"] for m in a["matrix"])
    version = client.post(path + "/archive", params=args).json()["version"]
    insert(range(81, 95))
    assert client.get(path, params=args).json() == a
    assert client.get(path + "/archive/" + version).json()["snapshot"] == a
    assert not client.get(path, params=dict(args, as_of=T + 95 * 60)).json()["events"]
    b = client.get(path + "/events", params=dict(args, offset=4)).json()
    assert not {e["id"] for e in a["events"]} & {e["id"] for e in b["events"]}
    assert (
        client.get(
            path + "/details", params=dict(args, event_id=a["events"][0]["id"])
        ).json()["event"]
        == a["events"][0]
    )
    assert client.get(path, params=dict(frame="D1")).status_code == 422
    assert (
        client.get(path, params=dict(frame="M1"))
        .json()["summary"]
        .startswith("Interpretation withheld")
    )
    for section in ("features", "drawing", "matrix", "evaluation", "interpretation"):
        assert client.get(path + "/" + section, params=args).status_code == 200
    assert (
        client.get(path, params=dict(args, mode="research")).json()["events"][0]["id"]
        != a["events"][0]["id"]
    )
    p = client.get("/api/patterns", params=dict(args, families="Candlestick")).json()
    assert len(p["patterns"]) == 4 and p["total"] >= 4
    assert client.get("/api/patterns", params=dict(args, limit=101)).status_code == 422


INTEL = "/api/intelligence/snapshot"


def test_intelligence_no_data_and_guardrails(monkeypatch):
    empty = client.get(INTEL, params={"as_of": T}).json()
    assert empty["latest"] is empty["prediction"] is empty["quote"] is None
    assert not empty["bars"] and not empty["levels"] and not empty["scenarios"]
    assert all(m["direction"] is None for m in empty["matrix"])
    for params in (
        {"minutes": 7},
        {"frame": "D1"},
        {"mode": "combine"},
        {"as_of": 4102444800},
        {"limit": 101},
    ):
        assert client.get(INTEL, params=params).status_code == 422
    monkeypatch.setenv("BROKER", "MetaQuotes-Demo")
    assert (
        client.get(
            INTEL, params={"as_of": int(datetime(2026, 8, 1, tzinfo=UTC).timestamp())}
        ).status_code
        == 422
    )


def test_snapshot_causality_and_clock_isolation():
    from backend.app.market import synthetic

    rows = synthetic()

    def add(start, end):
        records = [
            f"{broker()},XAUUSD.test,{DAY+i*MIN:%Y.%m.%d %H:%M:%S},{r['open']},{r['high']},{r['low']},{r['close']},3,2,8,1"
            for i, r in enumerate(rows[start:end], start)
        ]
        ingest("\n".join([HEADER, *records]), "test.csv", calendar(), synthetic=False)

    add(0, 100)
    params = dict(as_of=T + 6000, frame="M1", limit=3)
    first = client.get(INTEL, params=params)
    d = first.json()
    assert first.status_code == 200 and len(first.content) < 180000
    assert d["mode"] == "strict" and d["quote"] is None and d["status"] == "HISTORICAL"
    assert d["latest"]["end"] == d["as_of"]
    assert all(not m["last"] or m["last"] <= d["as_of"] for m in d["matrix"])
    assert all(x["at"] <= d["as_of"] for x in d["priority"] + d["timeline"])
    assert len(d["timeline"]) <= 3
    assert d["levels"] and len(d["levels"]) <= 6
    for z in d["levels"]:
        assert z["distance"] == max(
            0, z["lower"] - d["latest"]["close"], d["latest"]["close"] - z["upper"]
        )
    add(100, 130)
    assert (
        client.get(INTEL, params=dict(params, mode="research")).json()["mode"]
        == "research"
    )
    assert client.get(INTEL, params=params).json() == d


def test_snapshot_no_live_upgrade(monkeypatch):
    monkeypatch.setattr(
        "backend.app.intelligence.stream", lambda *_: dict(status="DELAYED", age=42)
    )
    d = client.get(INTEL).json()
    assert d["status"] == "DELAYED" and "Quote · DELAYED" in d["warnings"]
    assert client.get(INTEL, params={"as_of": T}).json()["quote"] is None


def test_structure_beyond_512():
    from backend.app.structure.engine import process, _cache
    from backend.app.structure.core import Rules
    from backend.app.analysis.api import segment

    ingest(
        "\n".join([HEADER, *[line(i, 99 + i % 4) for i in range(550)]]),
        "long.csv",
        calendar(),
        synthetic=False,
    )
    args = dict(frame="M1", as_of=T + 510 * 60)
    client.get(INTEL, params=args).raise_for_status()
    args["as_of"] = T + 550 * 60
    d = client.get(INTEL, params=args).json()
    assert d["matrix"][0]["bars"] == 550 and len(d["bars"]) == 240
    with engine().connect() as db:
        raw, _ = segment(db, "M1", DAY + 550 * MIN, calendar())
    params = ("M1", "strict", broker(), Rules())
    incremental = process(raw, *params)
    _cache.clear()
    ref = process(raw, *params)
    assert incremental.events == ref.events and incremental.layers == ref.layers
    assert d["matrix"][0]["events"] == len(ref.events)
