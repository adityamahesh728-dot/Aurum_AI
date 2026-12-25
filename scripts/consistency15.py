"""Compare independent local HTTP projections at one post-protection replay clock."""

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.history_policy import RIGHT
from backend.app.ingest import broker
from backend.app.history_policy import SERVER


def run():
    assert broker() == SERVER
    t = 1798044420
    assert t > RIGHT.timestamp()
    params = dict(frame="M15", mode="strict", as_of=t)
    with TestClient(app) as c:

        def read(area):
            r = c.get("/api/" + area, params=params)
            r.raise_for_status()
            return r.json()

        w = read("workspace")
        m = next(x for x in w["matrix"] if x["frame"] == "M15")
        a = (
            c.post(
                "/api/assistant",
                json={"question": "M15 market briefing", "context": {"cutoff": t}},
            )
            .raise_for_status()
            .json()
        )
        tech, pat, structure, strat = map(
            read, ["technical", "patterns", "structure", "strategies"]
        )
        print("aligned", w["snapshot_id"] == a["snapshot_id"], w["snapshot_id"])
        print(
            "scope",
            all(
                all(x.get(k) == v for k, v in params.items())
                for x in [w, tech, pat, structure]
            ),
        )
        print(
            "closes",
            [
                (x["bars"][-1]["end"], x["bars"][-1]["close"] == w["latest"]["close"])
                for x in [a, pat, structure]
            ],
            tech["values"]["close"] == w["latest"]["close"],
        )
        print(
            "trend",
            tech["trend"] == m["technical"]["trend"],
            "atr",
            tech["values"]["atr"] == m["values"].get("atr"),
        )
        print(
            "pattern",
            [
                (x["id"] == m["pattern"]["id"], x["state"] == m["pattern"]["state"])
                for x in pat["patterns"]
                if m["pattern"] and x["id"] == m["pattern"]["id"]
            ],
        )
        print(
            "structure",
            [
                (r["trend"] == m["trend"], r["sequence"] == m["sequence"])
                for r in structure.get("matrix", [])
                if r["frame"] == "M15"
            ],
        )

        def statuses(x):
            return {(v["id"], v["side"]): v["status"] for v in x}

        print(
            "rules",
            len(strat["rows"]),
            statuses(strat["rows"]) == statuses(w["comparison"]),
            strat["quality"] == w["status"],
        )
        ev = a["evidence"]
        assert a["snapshot_id"] == w["snapshot_id"]
        assert statuses(strat["rows"]) == statuses(w["comparison"])
        assert all(
            x["bars"][-1]["close"] == w["latest"]["close"] for x in [a, pat, structure]
        )
        assert tech["values"]["close"] == w["latest"]["close"]
        assert tech["trend"] == m["technical"]["trend"]
        assert tech["values"]["atr"] == m["values"]["atr"]
        assert any(
            r["frame"] == "M15"
            and r["trend"] == m["trend"]
            and r["sequence"] == m["sequence"]
            for r in structure["matrix"]
        )
        assert any(
            x["id"] == m["pattern"]["id"] and x["state"] == m["pattern"]["state"]
            for x in pat["patterns"]
        )
        for role in ("support", "resistance"):
            nearest = min(
                (z for z in w["levels"] if z["role"] == role),
                key=lambda z: z["distance"],
            )
            assert any(x["module"] == "zones" and x["value"] == nearest for x in ev)
        assert [x["value"] for x in ev if x["record"].startswith("scenarios.")] == w[
            "scenarios"
        ]
        assert any(
            x["value"].get("conflicts") == w["brief"].get("conflicts", []) for x in ev
        )
        print("zones, scenarios, conflicts matched")
        assert all(b["end"] <= t for d in [w, a, pat, structure] for b in d["bars"])


if __name__ == "__main__":
    run()
