"""Recover original detection ages using the frozen analytical prefix."""

from backend.app.robustness.source import OUT, protocol, archive, study, ages
from backend.app.backtesting.replay import save

if __name__ == "__main__":
    p = protocol()
    a = archive(p)
    for f in p["evidence"]:
        x, _, _ = study(p, f)
        v = ages(a, f, x)
        save(OUT / (f + ".age"), v)
        print(f, len(v), flush=True)
