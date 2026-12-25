"""Independent arithmetic audit of published A reference observations."""

from math import isclose
from backend.app.robustness.source import protocol, study


def audit(x: dict, r: dict) -> dict:
    bars = x["bars"]
    keys = set()
    active = set()
    last = {}
    results = []
    for v in r["ledger"]:
        i = v["index"]
        k = (v["strategy"], v["side"])
        assert (i, k) not in keys
        keys.add((i, k))
        if "entry" not in v:
            continue
        assert last.get(k, -1) <= i
        last[k] = v["last"]
        b = bars[i + 1]
        s = v["side"]
        assert v["available"] <= b["time"] == bars[i]["end"] == v["entryTime"]
        assert all(
            bars[j]["seq"] == bars[i]["seq"] and bars[j]["time"] == bars[j - 1]["end"]
            for j in range(i + 1, v["last"] + 1)
        )
        active.update(range(i + 1, v["last"] + 1))
        ask = v["spread"] if s == 1 else 0.0
        assert isclose(v["entry"], b["open"] + ask + s * 0.02, abs_tol=1e-7)
        risk = s * (v["entry"] - v["stop"])
        assert risk > 0 and isclose(risk, v["risk"])
        if "R" not in v:
            continue
        assert isclose(v["target"], v["entry"] + s * 2 * risk)
        net = (v["exitPrice"] - v["entry"]) * s - 0.08
        assert isclose(net, v["net"], abs_tol=1e-7)
        assert isclose(net + v["spread"] + 0.04 + 0.08, v["gross"], abs_tol=1e-7)
        assert isclose(net / risk, v["R"], abs_tol=1e-7)
        results.append((v["exitTime"], v["R"]))
    peak = dd = balance = 0
    for _, value in sorted(results, key=lambda p: p[0]):
        balance += value
        peak = max(peak, balance)
        dd = max(dd, peak - balance)
    m = r["summary"]
    assert isclose(balance, m["total"]) and isclose(dd, m["drawdown"])
    assert isclose(len(active) / len(bars), m["exposure"])
    return dict(
        keys=len(keys),
        settlements=len(results),
        total=balance,
        dd=dd,
        exposure=m["exposure"],
    )


if __name__ == "__main__":
    p = protocol()
    for frame in p["evidence"]:
        x, r, _ = study(p, frame)
        print(frame, audit(x, r))
