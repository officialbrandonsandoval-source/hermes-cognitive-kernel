"""Shared data models for the Hermes Cognitive Kernel."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import UTC, datetime
from typing import Any


def utc_now_iso() -> str:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(UTC).isoformat()


class CapabilityUnsupportedError(RuntimeError):
    """Raised when a requested feature is outside the system's verified capability."""


@dataclass(frozen=True)
class SymbolicFact:
    """A predicate-logic style fact with source and confidence metadata."""

    subject: str
    predicate: str
    object: str
    confidence: float = 1.0
    source: str = "system"
    timestamp: str = field(default_factory=utc_now_iso)

    def key(self) -> tuple[str, str, str]:
        return (self.subject, self.predicate, self.object)


@dataclass
class EnvironmentObservation:
    """A normalized observation from logs, sensors, user input, APIs, or agents."""

    signals: dict[str, Any]
    source: str = "runtime"
    timestamp: str = field(default_factory=utc_now_iso)


@dataclass
class Hypothesis:
    """A testable explanation generated from facts or observations."""

    statement: str
    confidence: float
    evidence: list[str] = field(default_factory=list)
    tests: list[str] = field(default_factory=list)


@dataclass
class Goal:
    """A prioritized objective selected by the goal-management layer."""

    name: str
    description: str
    expected_value: float
    risk: float
    novelty: float
    urgency: float
    evidence: list[str] = field(default_factory=list)
    priority: float = 0.0


@dataclass
class Feedback:
    """Outcome signal returned after attempting or simulating a goal."""

    goal_name: str
    success: bool
    metrics: dict[str, float] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=utc_now_iso)


@dataclass
class LearningAdjustment:
    """A governed self-improvement proposal."""

    name: str
    reason: str
    proposed_change: str
    expected_effect: str
    confidence: float
    requires_human_approval: bool = True


@dataclass
class CapabilityBoundary:
    """Explicit capability boundary to prevent fake claims."""

    feature: str
    status: str
    reason: str


@dataclass
class AgentStateSnapshot:
    """Serializable state for transferring an AI agent runtime, not a human mind."""

    agent_id: str
    facts: list[SymbolicFact] = field(default_factory=list)
    goals: list[Goal] = field(default_factory=list)
    memory: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utc_now_iso)


def to_jsonable(value: Any) -> Any:
    """Convert dataclasses and common Python containers to JSON-safe values."""
    if is_dataclass(value):
        return {key: to_jsonable(item) for key, item in asdict(value).items()}
    if isinstance(value, dict):
        return {str(key): to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(item) for item in value]
    if isinstance(value, set):
        return sorted(to_jsonable(item) for item in value)
    return value
