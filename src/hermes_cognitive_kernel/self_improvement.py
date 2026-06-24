"""Governed recursive self-improvement.

This module proposes improvements from feedback. It does not rewrite its own code
or mutate production settings without an explicit approval layer.
"""

from __future__ import annotations

from .models import Feedback, LearningAdjustment


class MetaLearningController:
    """Turns feedback into learning adjustments."""

    def learn_to_learn(self, feedback: Feedback) -> list[LearningAdjustment]:
        adjustments: list[LearningAdjustment] = []
        success_rate = feedback.metrics.get("success_rate", 1.0 if feedback.success else 0.0)
        latency = feedback.metrics.get("latency_seconds", 0.0)
        confidence = feedback.metrics.get("confidence", 0.65)

        if success_rate < 0.5:
            adjustments.append(
                LearningAdjustment(
                    name="lower_goal_complexity",
                    reason="Recent feedback indicates low success rate.",
                    proposed_change="Prefer smaller, reversible goals until success rate recovers.",
                    expected_effect="Reduce failed executions and improve observability.",
                    confidence=0.78,
                )
            )
        if latency > 5.0:
            adjustments.append(
                LearningAdjustment(
                    name="optimize_observation_pipeline",
                    reason="Feedback latency exceeded threshold.",
                    proposed_change="Cache repeated symbolic queries and reduce redundant observation transforms.",
                    expected_effect="Lower control-loop latency.",
                    confidence=0.66,
                )
            )
        if confidence < 0.55:
            adjustments.append(
                LearningAdjustment(
                    name="request_more_evidence",
                    reason="Execution confidence was too low.",
                    proposed_change="Require stronger source evidence before goal execution.",
                    expected_effect="Reduce unsupported actions.",
                    confidence=0.8,
                )
            )
        if not adjustments:
            adjustments.append(
                LearningAdjustment(
                    name="preserve_current_policy",
                    reason="Feedback did not justify an architecture change.",
                    proposed_change="Keep current scoring and inference settings.",
                    expected_effect="Avoid churn and preserve stable behavior.",
                    confidence=0.7,
                    requires_human_approval=False,
                )
            )
        return adjustments


class OptimizationEngine:
    """Converts adjustments into dry-run proposals."""

    def run(self, adjustments: list[LearningAdjustment] | None = None) -> list[dict[str, object]]:
        adjustments = adjustments or []
        return [
            {
                "proposal": adjustment.name,
                "change": adjustment.proposed_change,
                "expected_effect": adjustment.expected_effect,
                "confidence": adjustment.confidence,
                "requires_human_approval": adjustment.requires_human_approval,
                "status": "dry_run_only" if adjustment.requires_human_approval else "auto_recorded",
            }
            for adjustment in adjustments
        ]


class RecursiveSelfImprovement:
    """Feedback loop that creates governed improvement proposals."""

    def __init__(self) -> None:
        self.meta_learning_controller = MetaLearningController()
        self.optimization_engine = OptimizationEngine()
        self.last_proposals: list[dict[str, object]] = []

    def self_improve(self, feedback: Feedback) -> list[dict[str, object]]:
        adjustments = self.meta_learning_controller.learn_to_learn(feedback)
        self.last_proposals = self.optimization_engine.run(adjustments)
        return self.last_proposals

    def optimize_architecture(self) -> list[dict[str, object]]:
        return self.optimization_engine.run()
