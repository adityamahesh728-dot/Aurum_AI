"""Stage a native file, optionally promote an evidenced subset and write a local report."""

import argparse
import json
from pathlib import Path
from backend.app.native import archive, stage, reconciliation, promote


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("file", type=Path)
    for name in ("server", "symbol", "frame"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--evidence", type=Path)
    args = p.parse_args()
    batch = stage(args.file, server=args.server, symbol=args.symbol, frame=args.frame)
    if args.evidence:
        evidence = json.loads(args.evidence.read_text())
        if evidence["sha256"] != batch["sha256"]:
            raise ValueError("Evidence must refer to the supplied file")
        print("New canonical M1", promote(evidence))
    report = reconciliation(archive())
    target = Path("data/reports")
    target.mkdir(parents=True, exist_ok=True)
    out = target / "native_reconciliation.md"
    lines = [
        "# Native MT5 reconciliation",
        "",
        f"{report['server']} · XAUUSD M1 · broker wall time only",
        f"\nBatch {batch['file']} · SHA-256 {batch['sha256']}",
        f"\nValidated {batch['records']:,} records. Added {batch['added']:,}, identical repeats {batch['repeated']:,}. Zero invalid rows or duplicate timestamps in this file.",
        f"\nArchive {report['first']} through {report['last']}. High {report['high']}, low {report['low']}.",
        f"\n{report['records']:,} retained, {report['staged']:,} pending, {report['verified']:,} verified. Last row verified: {report['tail_verified']}.",
        f"\n{report['wall_minutes']:,} inclusive local minutes, {report['missing_wall_minutes']:,} absent ({report['wall_density']}% observed). Session coverage unassessed. No interpolation.",
        "\nSee diagnostic_reconciliation.md if available for clock sources, profile assumptions and final-bar revisions. Observed gaps alone cannot establish lost data.",
        "\n|#|Previous bar|Next bar|Absent minutes|Pattern|Classification|",
        "|---|---|---|---:|---|---|",
    ]
    lines.extend(
        f"|{i}|{g['previous']}|{g['following']}|{g['minutes']}|{g['pattern']}|{g['classification']}|"
        for i, g in enumerate(report["gaps"], 1)
    )
    out.write_text("\n".join(lines) + "\n")
    print(out, batch)


if __name__ == "__main__":
    main()
