"""Typed request-local protocol. Evidence values are immutable canonical JSON."""

from enum import StrEnum
from typing import Literal, Protocol
from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator
import json


class Role(StrEnum):
    PLAN = "orchestrator"
    TECH = "technical"
    STRUCT = "structure"
    PAT = "pattern"
    STRAT = "strategy"
    RISK = "risk"
    ML = "research"
    CHECK = "critic"
    WRITE = "report"


class State(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    WAIT = "WAITING_FOR_EVIDENCE"
    DONE = "COMPLETED"
    ABSTAIN = "ABSTAINED"
    BLOCK = "BLOCKED"
    FAIL = "FAILED"


class Contract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)


class Task(Contract):
    role: Role
    objective: str
    depends: tuple[Role, ...] = ()
    budget: int = 6
    capabilities: tuple[str, ...] = ()


class Call(Contract):
    role: Role
    tool: str
    snapshot: str


class Receipt(Contract):
    id: str
    snapshot: str
    tool: str
    frame: str
    observed: int
    mode: str
    data: str = Field(max_length=24000)
    source: str

    @model_validator(mode="after")
    def object_payload(self):
        value = json.loads(self.data)
        if not isinstance(value, dict) or not value or encode(value) != self.data:
            raise ValueError("Invalid evidence encoding")
        return self

    @property
    def value(self) -> dict:
        return json.loads(self.data)


class Finding(Contract):
    role: Role
    state: State
    refs: tuple[str, ...]
    summary: str
    conflicts: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()


class Message(Contract):
    request_id: str
    snapshot: str
    sender: Role
    recipient: Role
    timestamp: float
    kind: Literal[
        "assignment",
        "request",
        "response",
        "finding",
        "disagreement",
        "revision",
        "completion",
        "failure",
        "abstention",
        "transition",
    ]
    status: State
    payload: str = Field(max_length=1200)
    refs: tuple[str, ...] = ()

    @model_validator(mode="after")
    def hub(self):
        if Role.PLAN not in (self.sender, self.recipient):
            raise ValueError("Only mediated communication")
        return self


class Review(Contract):
    verdict: Literal[
        "ACCEPTED", "REVISION_REQUIRED", "INSUFFICIENT_EVIDENCE", "BLOCKED"
    ]
    revise: tuple[Role, ...] = ()
    reason: str


class Result(Contract):
    request_id: str
    snapshot: str
    frame: str
    mode: str
    cutoff: int | None
    as_of: int
    freshness: str
    topics: tuple[str, ...]
    plan: list[Task]
    states: dict[Role, State]
    events: list[Message]
    evidence: list[Receipt]
    findings: list[Finding]
    reviews: list[Review]
    style: str
    answer: str
    elapsed_ms: float


class Agent(Protocol):
    """Common lifecycle for specialist, orchestration, critic and rendering roles."""

    role: Role

    def assignment(self, dependencies: tuple[Role, ...]) -> Task: ...


class AnalyticalAgent(Agent, Protocol):
    def select(self, memory: dict[str, dict]) -> str | None: ...
    def conclude(self, memory: dict[str, dict]) -> Finding: ...


class Narrator(Protocol):
    """Optional renderer boundary. Only verified findings cross it."""

    def render(self, findings: list[Finding], review: Review) -> str: ...


def encode(value: JsonValue) -> str:
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))
