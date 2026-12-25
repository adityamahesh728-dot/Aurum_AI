"""Immutable data boundary for later simulation. No fills estimated here."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class CostInputs:
    spread: float
    slippage_per_side: float
    round_trip_fee: float


class CostModel(Protocol):
    def distance_after_costs(
        self, gross_distance: float, costs: CostInputs
    ) -> float: ...
