"""Structured operational events. Never include raw file contents or connection strings."""

import json
import logging
from datetime import datetime, UTC


def event(name: str, level: int = logging.INFO, **fields: object) -> None:
    logging.getLogger("aurum").log(
        level, json.dumps(dict(at=datetime.now(UTC).isoformat(), event=name, **fields))
    )
