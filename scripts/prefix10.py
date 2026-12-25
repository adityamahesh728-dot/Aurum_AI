from backend.app.backtesting.replay import (
    BASE,
    LIMIT,
    archive,
    save,
    extract,
    fingerprint,
)
import json
from time import perf_counter


def main():
    ref = json.loads((BASE / "audit.json").read_bytes())
    assert ref["pin"] == fingerprint()
    for frame, start, end in [
        ("M5", 1797936600, 1797963600),
        ("M15", 1795392000, LIMIT),
        ("M5", 1795392000, LIMIT),
        ("M1", 1797894000, LIMIT),
    ]:
        t = perf_counter()
        a = archive(end, "strict")
        print("archive", frame, sum(map(len, a["groups"][frame])), flush=True)
        save(BASE / ("archive" + str(end)), a)
        out = extract(a, frame, start, oracle=ref["oracle"] if frame == "M5" else None)
        print(
            frame,
            len(out["bars"]),
            len(out["signals"]),
            out["warm"],
            out["matched"],
            perf_counter() - t,
            flush=True,
        )
        save(BASE / (frame + str(end)), out)


if __name__ == "__main__":
    main()
