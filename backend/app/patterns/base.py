"""Pure detectors receive only the prefix ending at the detection close."""

from typing import Protocol
from pydantic import BaseModel, ConfigDict, Field
import os

VERSION = "P5.1"
FRAMES = ("M1", "M5", "M15", "H1", "H4")


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)
    point: float = Field(0.01, gt=0)
    tolerance: float = Field(0.45, gt=0, le=1)
    flat: float = Field(0.035, gt=0)
    symmetry: float = Field(0.35, gt=0, le=1)
    impulse: float = Field(3, gt=0)
    retrace: float = Field(0.65, gt=0, le=1)
    curve_fit: float = Field(0.82, gt=0, le=1)
    curve_bars: int = Field(24, ge=16, le=60)
    duration: int = Field(80, ge=12, le=120)
    wait: int = Field(15, ge=1, le=40)
    retest: int = Field(8, ge=1, le=20)
    buffer: float = Field(0.15, ge=0, le=1)
    weights: tuple[float, float, float, float, float, float, float, float] = (
        25,
        15,
        15,
        10,
        10,
        10,
        5,
        10,
    )


DEFAULT = Settings.model_validate_json(os.getenv("PATTERN_SETTINGS", "{}"))
if min(DEFAULT.weights) < 0 or sum(DEFAULT.weights) != 100 or DEFAULT.weights[2] <= 0:
    raise ValueError("Invalid pattern weights")


class Detector(Protocol):
    def __call__(
        self, bars: list[dict], pivots: list[dict], cfg: Settings
    ) -> list[dict]: ...


def shape(
    name: str,
    family: str,
    bias: int,
    start: int,
    upper: float,
    lower: float,
    evidence: dict,
    anchors=(),
    slopes=(0.0, 0.0),
    one_way=False,
) -> dict:
    return dict(
        name=name,
        family=family,
        bias=bias,
        start=start,
        upper=upper,
        lower=lower,
        evidence=evidence,
        anchors=list(anchors),
        slopes=slopes,
        one_way=one_way,
    )
