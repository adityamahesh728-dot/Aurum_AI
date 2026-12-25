"""Offline single-writer generation with manifest-last publication."""

import argparse, json, time
from backend.app.ml.datasets import build
from backend.app.ml.validation import audit
from backend.app.ml.feature_store import BASE
from backend.app.ml.schema import Targets


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["strict", "research"], default="strict")
    p.add_argument("--cutoff", type=int)
    p.add_argument("--audit-only", action="store_true")
    p.add_argument("--neutral", type=float, default=0.0005)
    args = p.parse_args()
    folder = BASE / args.mode
    if args.audit_only:
        status = json.loads((folder / "progress.json").read_text())
        manifest = json.loads((folder / (status["id"] + ".manifest.json")).read_text())
    else:
        manifest = build(
            args.cutoff or int(time.time()), args.mode, Targets(neutral=args.neutral)
        )
    report = audit(manifest)
    for f, d in report["frames"].items():
        print(
            f,
            d["eligible"],
            d["labeled"],
            d["quality"]["usable"],
            d["quality"]["missing"],
            d["labels"].get("direction_1"),
        )
    print(report["checks"])


if __name__ == "__main__":
    main()
