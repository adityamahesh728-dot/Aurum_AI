"""Exercise production registration without mounting the SPA in other API tests."""

import subprocess
import sys
import pytest
from backend.app.ops.frontend import built, entries


def test_entry_and_boundaries():
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
from backend.app.ops.web import app, DIST
from backend.app.ops.frontend import entries
from fastapi.testclient import TestClient
client = TestClient(app, base_url="http://127.0.0.1:8120")
external = {"sec-fetch-site":"cross-site","sec-fetch-mode":"navigate","sec-fetch-dest":"document"}
for headers in ({}, external):
    r = client.get("/",headers=headers)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert r.headers["cache-control"] == "no-store"
    assert b'id="root"' in r.content and b'type="module"' in r.content
    assert r.content == (DIST/"index.html").read_bytes()
    for path, kind in entries(r.content).items():
        asset=client.get(path)
        assert asset.status_code==200 and asset.content
        assert ("javascript" if kind=="js" else "text/css") in asset.headers["content-type"]
assert client.get("/api/ready12").json()["application"]=="aurum12"
assert client.get("/api/ops",headers=external).status_code==403
assert client.post("/",headers=external).status_code==403
assert client.get("/",headers={**external,"sec-fetch-dest":"iframe"}).status_code==403
assert client.get("/",headers={"origin":"https://example.invalid"}).status_code==403
assert client.get("/api/nonexistent").status_code==404
""",
        ],
        check=True,
    )


def test_broken_build(tmp_path):
    (tmp_path / "index.html").write_text(
        '<div id="root"></div><script type="module" src="/assets/app.js"></script><link rel="stylesheet" href="/assets/app.css">'
    )
    assert not built(tmp_path)
    with pytest.raises(ValueError):
        entries(b"{}")


def test_readiness_catches_bad_browser_navigation(monkeypatch):
    from scripts import ops12
    from email.message import Message
    from io import BytesIO

    class Client:
        def __init__(self, *args, **kwargs):
            pass

        def request(self, method, path, headers):
            self.path, self.headers = path, headers

        def getresponse(self):
            if self.path == "/api/ready12":
                body, mime = b'{"application":"aurum12"}', "application/json"
            elif self.headers.get("Sec-Fetch-Site") == "cross-site":
                body, mime = b"{}", "application/json"
            else:
                body = (ops12.ROOT / "frontend/dist/index.html").read_bytes()
                mime = "text/html"
            r = BytesIO(body)
            r.status = 200
            r.headers = Message()
            r.headers["Content-Type"] = mime
            return r

        def close(self):
            pass

    monkeypatch.setattr(ops12.http.client, "HTTPConnection", Client)
    assert not ops12.ready()
