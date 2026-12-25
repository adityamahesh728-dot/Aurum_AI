"""Frozen local development contracts. No inference, train or order interface."""

from dataclasses import dataclass
import hashlib, json
from ..patterns.base import FRAMES

VERSION = "X7.1"
LABEL = "Y7.2"
DATASET = "D7.2"
WINDOWS = (1, 3, 5, 10, 20, 50)


def digest(obj: object) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    ).hexdigest()


@dataclass(frozen=True)
class Targets:
    horizons: tuple[int, ...] = (1, 4, 8, 16)
    neutral: float = 0.0005
    horizon: int = 16
    reward: float = 2.0
    risk: float = 1.0

    def __post_init__(self):
        if (
            not self.horizons
            or len(set(self.horizons)) != len(self.horizons)
            or any(type(h) != int or h < 1 for h in (*self.horizons, self.horizon))
            or not (
                0 <= self.neutral < 1 and 0 < self.reward < 1e6 and 0 < self.risk < 1e6
            )
        ):
            raise ValueError("Invalid target configuration")
