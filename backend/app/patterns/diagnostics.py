"""Compact gate evidence, scoped to one detector call within a scan."""

from contextvars import ContextVar

_current: ContextVar[dict | None] = ContextVar("pattern_checks", default=None)


def record(**values) -> None:
    target = _current.get()
    if target is not None:
        target.update(values)


def inspect(fn, bars, pivots, cfg) -> tuple:
    trace = {}
    token = _current.set(trace)
    try:
        matches = fn(bars, pivots, cfg)
        return matches, trace
    finally:
        _current.reset(token)
