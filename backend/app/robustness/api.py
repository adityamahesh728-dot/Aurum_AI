"""Serve only the pinned, precomputed development study."""

import csv, json, io
from fastapi import APIRouter, HTTPException, Response
from .source import OUT, protocol, load

router = APIRouter(prefix="/api/robustness")


def report() -> dict:
    path = OUT / "summary"
    if not path.is_file():
        raise HTTPException(404, "Run the local R10.1 study first")
    data = load(path)
    if data["protocol"] != protocol() or data["runs"] > data["protocol"]["budget"]:
        raise HTTPException(409, "Study mismatch")
    return data


@router.get("")
def download() -> Response:
    return Response(
        json.dumps(report(), allow_nan=False, separators=(",", ":")),
        media_type="application/json",
    )


def flat(row, prefix=""):
    for k, v in row.items():
        if k in ("equity", "sequenceR"):
            continue
        if isinstance(v, dict):
            yield from flat(v, prefix + k + ".")
        elif isinstance(v, list):
            yield prefix + k, json.dumps(v)
        else:
            yield prefix + k, v


@router.get("/csv")
def export() -> Response:
    data = report()
    rows = []
    for frame, d in data["reports"].items():
        for section in (
            "rules",
            "holds",
            "holdRules",
            "exits",
            "targets",
            "filters",
            "cuts",
            "portfolio",
            "stability",
            "baseline",
            "paired",
            "block2",
        ):
            cells = (
                d[section]
                if section not in ("baseline", "paired", "block2")
                else {"all": d[section]}
            )
            for label, m in cells.items():
                rows.append(
                    dict(
                        version=data["protocol"]["version"],
                        frame=frame,
                        section=section,
                        cell=label,
                        **dict(flat(m))
                    )
                )
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf, fieldnames=list(dict.fromkeys(k for row in rows for k in row))
    )
    writer.writeheader()
    writer.writerows(rows)
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=R101.csv"},
    )
