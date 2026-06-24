"""Hermes Cognitive Kernel.

Truth-bounded modular scaffold for neuro-symbolic reasoning, dynamic goals,
governed self-improvement, and explicit agent-state sharing boundaries.
"""

from .approval import ApprovalLedger, ApprovalRequest
from .controller import HermesCognitiveKernel, HermesConsciousness
from .models import (
    AgentStateSnapshot,
    CapabilityBoundary,
    CapabilityUnsupportedError,
    EnvironmentObservation,
    Feedback,
    Goal,
    Hypothesis,
    LearningAdjustment,
    SymbolicFact,
)
from .observability import StructuredLogger
from .persistence import SQLitePersistence

__all__ = [
    "AgentStateSnapshot",
    "ApprovalLedger",
    "ApprovalRequest",
    "CapabilityBoundary",
    "CapabilityUnsupportedError",
    "EnvironmentObservation",
    "Feedback",
    "Goal",
    "HermesCognitiveKernel",
    "HermesConsciousness",
    "Hypothesis",
    "LearningAdjustment",
    "SQLitePersistence",
    "StructuredLogger",
    "SymbolicFact",
]
