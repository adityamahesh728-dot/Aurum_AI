"""Bounded, local transport timings. No market payloads or account data."""

import asyncio
import json
import logging
from functools import lru_cache
from logging.handlers import RotatingFileHandler
from time import time
from .storage import ROOT


@lru_cache(maxsize=1)
def trace_logger():
    folder = ROOT / "data" / "ops12"
    folder.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("aurum.transport16")
    logger.propagate = False
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        logger.addHandler(
            RotatingFileHandler(
                folder / "transport16.log", maxBytes=2000000, backupCount=3
            )
        )
    return logger


def record(**fields):
    try:
        trace_logger().info(json.dumps(dict(at=time(), **fields)))
    except OSError:
        pass


async def traced(source, connection, frame, resumed):
    last = None
    reason = "closed"
    await asyncio.to_thread(
        record,
        connection=connection,
        frame=frame,
        phase="resume" if resumed else "open",
    )
    try:
        async for payload in source:
            seq = int(payload.splitlines()[0].split(":")[-1])
            generated = time()
            yield payload
            last = time()
            await asyncio.to_thread(
                record,
                connection=connection,
                sequence=seq,
                generated=generated,
                sent=last,
            )
    except (asyncio.CancelledError, GeneratorExit):
        reason = "cancelled"
        raise
    except Exception as exc:
        reason = type(exc).__name__
        raise
    finally:
        await source.aclose()
        await asyncio.to_thread(record, connection=connection, phase=reason, last=last)
