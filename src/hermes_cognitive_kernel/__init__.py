"""Hermes Cognitive Kernel.

Truth-bounded modular scaffold for neuro-symbolic reasoning, dynamic goals,
governed self-improvement, and explicit agent-state sharing boundaries.
"""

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

__all__ = [
    "AgentStateSnapshot",
    "CapabilityBoundary",
    "CapabilityUnsupportedError",
    "EnvironmentObservation",
    "Feedback",
    "Goal",
    "HermesCognitiveKernel",
    "HermesConsciousness",
    "Hypothesis",
    "LearningAdjustment",
    "SymbolicFact",
]
