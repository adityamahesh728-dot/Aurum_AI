"""Synthetic operations cases. No connection to MT5, production DB or protected data."""

from datetime import datetime, UTC
from types import SimpleNamespace
import socket
import pytest
from backend.app.ops import monitor, runtime, costs
from scripts import ops12, backup12


def fixture():
    rows = [
        "source MetaQuotes-Demo XAUUSD",
        "computer_gmt 2026.12.23@16:21:37",
        "server_quote 2026.12.23@18:21:37 100 100.15 0.15",
        "profit_currency USD",
    ]
    fields = "CHART_MODE DIGITS TRADE_MODE TRADE_STOPS_LEVEL SWAP_MODE SWAP_ROLLOVER3DAYS POINT TRADE_TICK_SIZE TRADE_TICK_VALUE_PROFIT TRADE_TICK_VALUE_LOSS TRADE_CONTRACT_SIZE SWAP_LONG SWAP_SHORT"
    rows += [
        "SYMBOL_" + k + " " + v
        for k, v in zip(fields.split(), "0 2 4 0 1 3 0.01 0.01 1 1 100 -1 -2".split())
    ]
    rows += ["commission unverified"] + [
        f"{kind} {day} 0 0 82800"
        for day in "MONDAY TUESDAY WEDNESDAY THURSDAY FRIDAY".split()
        for kind in ("quote", "trade")
    ]
    return "\n".join(rows).replace(" ", "\t").replace("@", " ").encode()


def test_diag(monkeypatch, tmp_path):
    monkeypatch.setenv("MT5_DIR", str(tmp_path))
    assert costs.diagnostic()["status"] == "UNKNOWN"
    (tmp_path / "costs101_1798042897.tsv").write_bytes(fixture())
    assert costs.diagnostic()["spread_points"] == 15


@pytest.mark.parametrize(
    "bad",
    [
        b"XAUUSD",
        b"MetaQuotes-Demo",
        b"100.15",
        b"SYMBOL_POINT",
        b"USD",
        b"unverified",
        b"18:21:37",
        b"82800",
    ],
)
def test_reject(bad):
    with pytest.raises(ValueError):
        costs.parse(fixture().replace(bad, b"!"), 1798042897)


def test_measure():
    r = SimpleNamespace(reference=10, reason="LATE", issued=200, recorded=None)
    d = monitor.breakdown([r], [dict(end=10, ingestion_s=150)])
    assert d["late_causes"] == {"ingestion over 120s": 1}
    assert "issued" not in d["seconds"]


def test_interruption(monkeypatch, tmp_path):
    monkeypatch.setenv("MT5_DIR", str(tmp_path))
    emitted = []
    monkeypatch.setattr(monitor, "event", lambda *a, **kw: emitted.append(a))
    x = dict(at=1, postgres="UNKNOWN", docker="UNKNOWN", disk_GB=1, backups=[])
    prior = monitor.track(x, {})
    assert {"exporter", "storage", "database", "feed"} <= prior["issues"].keys()
    (tmp_path / "quote.csv").touch()
    x = dict(x, at=1000, disk_GB=12, postgres="HEALTHY", feed={"status": "LIVE"})
    assert (
        not {"database", "storage", "exporter", "feed"}
        & monitor.track(x, prior)["issues"].keys()
    )
    assert ("monitor", "observation gap", "unknown") in emitted


def test_atomic(tmp_path, monkeypatch):
    p = tmp_path / "a"
    runtime.write(p, dict(at=5))

    def fail(*args):
        raise OSError()

    monkeypatch.setattr(type(p), "replace", fail)
    with pytest.raises(OSError):
        runtime.write(p, dict(at=6))
    assert runtime.read(p) == dict(at=5)


def test_worker_crash_backoff():
    assert [ops12.retry(i) for i in (1, 2, 3, 10, 20)] == [2, 4, 8, 300, 300]


def test_owned_only():
    events = []
    ops12.finish(
        SimpleNamespace(
            poll=lambda: None,
            terminate=lambda: events.append(1),
            wait=lambda timeout: None,
        )
    )
    ops12.finish(SimpleNamespace(poll=lambda: 0))
    assert events == [1]


def test_conflict(monkeypatch):
    class Busy:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def setsockopt(self, *a):
            pass

        def bind(self, *a):
            raise OSError()

    monkeypatch.setattr(socket, "socket", Busy)
    assert not ops12.free()


def test_backup_checksum(tmp_path):
    p = tmp_path / "private"
    p.write_bytes(b"fixture")
    a = backup12.digest(p)
    p.write_bytes(b"partial")
    assert a != backup12.digest(p)


def test_config(tmp_path, monkeypatch):
    monkeypatch.setattr(ops12, "ROOT", tmp_path)
    with pytest.raises(SystemExit):
        ops12.check(False)


def test_resource_projection(monkeypatch):
    monkeypatch.setattr(
        monitor,
        "command",
        lambda *a: "10 1.3 2048 01:00 python -m scripts.forward81 private",
    )
    d = monitor.resources()
    assert d[0]["rss_MB"] == 2 and "private" not in str(d)


def test_lock(tmp_path):
    import fcntl

    with (tmp_path / "service").open("w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        assert ops12.locked(tmp_path / "service")
    assert not ops12.locked(tmp_path / "service")


@pytest.mark.parametrize("fail", [False, True])
def test_restore_isolation(tmp_path, monkeypatch, fail):
    calls = []

    def pg(*args, **kwargs):
        calls.append(args)
        if args[0] == "pg_dump":
            kwargs["stdout"].write(b"fixture")
        if args[0] == "pg_restore" and "-d" in args:
            assert args[-1].startswith("verify_")
            if fail:
                raise OSError()

    monkeypatch.setattr(backup12, "pg", pg)
    monkeypatch.setattr(backup12, "schema", lambda name: b"fixture")
    monkeypatch.setattr(backup12, "BACK", tmp_path)
    monkeypatch.setattr(backup12, "event", lambda *a: None)
    monkeypatch.setattr(backup12.os, "umask", lambda _: None)
    if fail:
        with pytest.raises(SystemExit):
            backup12.backup(True)
    else:
        backup12.backup(True)
    assert calls[-1][0] == "dropdb" and calls[-1][-1] == calls[-2][-1]
    assert runtime.read(next(tmp_path.glob("*.json")))["status"] == (
        "FAILED" if fail else "VERIFIED"
    )


def test_launch_twice(tmp_path, monkeypatch):
    children = []
    monkeypatch.setattr(ops12, "CONTROL", tmp_path / "web.json")
    monkeypatch.setattr(ops12, "check", lambda start: None)
    monkeypatch.setattr(ops12, "locked", lambda _: bool(children))
    monkeypatch.setattr(ops12, "ready", lambda: bool(children))
    monkeypatch.setattr(ops12, "free", lambda: not children)
    monkeypatch.setattr(ops12, "spawn", children.append)
    monkeypatch.setattr(ops12.sys, "argv", ["ops12", "start", "--no-open"])
    ops12.launch("start")
    ops12.launch("start")
    assert len(children) == 1


def test_stale_supervisor(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime, "BASE", tmp_path)
    runtime.write(tmp_path / "health.json", dict(state="HEALTHY", at=1))
    assert runtime.health()["state"] == "UNKNOWN"


def test_database_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(monitor, "BASE", tmp_path)
    monkeypatch.setattr(monitor, "BACK", tmp_path)
    monkeypatch.setattr(monitor, "command", lambda *a: "")
    monkeypatch.setattr(monitor, "diagnostic", lambda: {})

    def offline():
        raise ConnectionError("sensitive")

    monkeypatch.setattr(monitor, "database", offline)
    x = monitor.sample({})
    assert x["postgres"] == "UNKNOWN" and "sensitive" not in str(x)
