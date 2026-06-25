"""Truth-bounded perception capability handling.

The CLI may accept perception-related flags so demos do not fail on unknown
arguments, but this module does not access cameras, microphones, identity
systems, gaze devices, or emotion classifiers. It records the requested
capabilities, classifies what is unsupported or blocked, and creates approval
requests before any future adapter could capture sensitive data.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from .approval import ApprovalLedger, ApprovalRequest
from .observability import StructuredLogger


@dataclass(frozen=True)
class PerceptionCapability:
    feature: str
    status: str
    reason: str
    approval_required: bool = True


REQUESTED_FEATURES = (
    "visual_recognition",
    "facial_recognition",
    "eye_tracking",
    "emotional_tracking",
)

CAPABILITY_CATALOG: dict[str, PerceptionCapability] = {
    "visual_recognition": PerceptionCapability(
        feature="visual_recognition",
        status="adapter_missing",
        reason=(
            "No camera or computer-vision adapter is configured. The kernel can record the "
            "request, but it does not start capture or infer scene content."
        ),
    ),
    "facial_recognition": PerceptionCapability(
        feature="facial_recognition",
        status="blocked_biometric",
        reason=(
            "Facial recognition is biometric identity processing. It requires explicit consent, "
            "a configured local adapter, privacy/security review, and approval before execution."
        ),
    ),
    "eye_tracking": PerceptionCapability(
        feature="eye_tracking",
        status="blocked_biometric",
        reason=(
            "Eye tracking is sensitive biometric/behavioral capture. It requires supported "
            "hardware, explicit consent, privacy/security review, and approval before execution."
        ),
    ),
    "emotional_tracking": PerceptionCapability(
        feature="emotional_tracking",
        status="unsupported_sensitive_inference",
        reason=(
            "Emotion inference from face, eyes, or voice is not treated as verified truth. The "
            "safe path is consent-based self-reporting or a clearly labeled experimental adapter."
        ),
    ),
}


class PerceptionRuntime:
    """Classify requested perception features without starting capture."""

    def __init__(self, approval_ledger: ApprovalLedger, logger: StructuredLogger | None = None) -> None:
        self.approval_ledger = approval_ledger
        self.logger = logger

    def prepare(self, requested: Mapping[str, bool]) -> dict[str, Any]:
        requested_names = [name for name in REQUESTED_FEATURES if bool(requested.get(name))]
        if not requested_names:
            return {
                "status": "not_requested",
                "capture_started": False,
                "requested": [],
                "capabilities": [],
                "approval_requests": [],
            }

        capabilities = [CAPABILITY_CATALOG[name] for name in requested_names]
        approvals = [self._request_approval(capability) for capability in capabilities]
        result = {
            "status": "blocked",
            "capture_started": False,
            "requested": requested_names,
            "capabilities": [
                {
                    "feature": capability.feature,
                    "status": capability.status,
                    "reason": capability.reason,
                    "approval_required": capability.approval_required,
                }
                for capability in capabilities
            ],
            "approval_requests": [
                {
                    "request_id": request.request_id,
                    "action_type": request.action_type,
                    "status": request.status,
                    "risk": request.risk,
                    "summary": request.summary,
                }
                for request in approvals
            ],
            "notice": (
                "No camera, microphone, biometric, gaze, or emotion capture was started. "
                "These flags are recorded as governed requests only."
            ),
        }
        self._emit("perception_request_blocked", result, level="WARNING")
        return result

    def _request_approval(self, capability: PerceptionCapability) -> ApprovalRequest:
        return self.approval_ledger.request_approval(
            action_type=f"perception:{capability.feature}",
            summary=f"Review request for {capability.feature}",
            payload={
                "feature": capability.feature,
                "requested_status": capability.status,
                "reason": capability.reason,
                "capture_started": False,
            },
            risk="high",
        )

    def _emit(self, event_type: str, payload: dict[str, Any], *, level: str = "INFO") -> None:
        if self.logger is not None:
            self.logger.emit(event_type, payload, level=level)
