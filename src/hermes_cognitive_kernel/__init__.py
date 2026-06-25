"""Hermes Cognitive Kernel.

Truth-bounded modular scaffold for neuro-symbolic reasoning, dynamic goals,
governed self-improvement, and explicit agent-state sharing boundaries.
"""

from .approval import ApprovalLedger, ApprovalRequest
from .config import KernelConfig
from .controller import HermesCognitiveKernel, HermesConsciousness
from .model_adapters import ModelAdapterConfig, ModelRuntime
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
from .perception import PerceptionRuntime
from .persistence import SQLitePersistence
from .policy import PolicyGate
from .visual_demo import VisualDemoRenderer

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
    "KernelConfig",
    "LearningAdjustment",
    "ModelAdapterConfig",
    "ModelRuntime",
    "PerceptionRuntime",
    "PolicyGate",
    "SQLitePersistence",
    "StructuredLogger",
    "SymbolicFact",
    "VisualDemoRenderer",
]
