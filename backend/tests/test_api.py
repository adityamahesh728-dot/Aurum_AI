"""Generated test fixtures only."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import LIMIT, app

client = TestClient(app)
HEADER = "timestamp,open,high,low,close\n"
ROW = "2025-01-01T00:00:00Z,2,3,1,2.5\n"


def upload(content: str):
    return client.post("/api/import", files={"file": ("fixture.csv", content)})


def test_snapshot_isolation() -> None:
    demo = client.get("/api/demo").json()
    assert demo["source"] == "synthetic" and not demo["live"]
    assert len(demo["bars"]) == 288
    result = upload(HEADER + ROW).json()
    assert result["source"] == "unverified"
    assert result["bars"][0]["time"] == 1735689600
    assert client.get("/api/demo").json() == demo


@pytest.mark.parametrize(
    "content",
    [
        HEADER,
        ROW,
        HEADER + ROW * 2,
        HEADER + ROW + ROW.replace("2025", "2024"),
        HEADER + ROW.replace("Z", ""),
        HEADER + ROW.replace("2025", "2099"),
        HEADER + ROW.replace(",3,", ",nan,"),
        HEADER + ROW.replace(",1,", ",0,"),
        HEADER + ROW.replace(",3,", ",2,"),
        HEADER + ROW.rstrip() + ",4",
        "symbol," + HEADER + "EURUSD," + ROW,
    ],
)
def test_invalid(content: str) -> None:
    assert upload(content).status_code == 422


def test_mt5() -> None:
    content = "<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\n2025.01.01\t00:00:00\t2\t3\t1\t2"
    assert upload(content).json()["bars"][0]["close"] == 2


def test_limit() -> None:
    assert upload("a" * (LIMIT + 1)).status_code == 413


def test_demo_roundtrip(capsys: pytest.CaptureFixture[str]) -> None:
    from scripts.export_demo import main

    main()
    response = upload(capsys.readouterr().out).json()
    assert response["source"] == "synthetic_csv"
    assert response["bars"] == client.get("/api/demo").json()["bars"]
