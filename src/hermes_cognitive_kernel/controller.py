"""Main orchestration controller for the Hermes Cognitive Kernel."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any
from uuid import uuid4

from .approval import ApprovalLedger
from .config import KernelConfig
from .goals import DynamicGoalFormation
from .models import (
    AgentStateSnapshot,
    CapabilityBoundary,
    EnvironmentObservation,
    Feedback,
    Goal,
    to_jsonable,
    utc_now_iso,
)
from .neuro_symbolic import NeuroSymbolicCore
from .observability import StructuredLogger
from .persistence import SQLitePersistence
from .policy import PolicyGate
from .self_improvement import RecursiveSelfImprovement
from .sharing import ConsciousnessSharing
from .state_transfer import ConsciousnessTransfer


class HermesCognitiveKernel:
    """Finite, inspectable cognitive control loop.

    ``run_once`` is the production-safe primitive. ``run`` is finite by default so
    the controller cannot accidentally create an infinite runaway loop.
    """

    def __init__(
        self,
        agent_id: str | None = None,
        *,
        config: KernelConfig | None = None,
        persistence_path: str | Path | None = None,
        log_path: str | Path | None = None,
    ) -> None:
        self.config = config or KernelConfig()
        self.agent_id = agent_id or self.config.agent_id
        self.persistence = SQLitePersistence(persistence_path or self.config.persistence_path)
        self.structured_logger = StructuredLogger(log_path or self.config.log_path, persistence=self.persistence)
        self.approval_ledger = ApprovalLedger(self.persistence)
        self.policy_gate = PolicyGate(self.approval_ledger, self.structured_logger)
        self.neuro_symbolic_core = NeuroSymbolicCore()
        self.dynamic_goal_formation = DynamicGoalFormation()
        self.recursive_self_improvement = RecursiveSelfImprovement()
        self.consciousness_transfer = ConsciousnessTransfer()
        self.consciousness_sharing = ConsciousnessSharing()
        self.last_goals: list[Goal] = []
        self.boundaries = [
            CapabilityBoundary(
                feature="human_consciousness_transfer",
                status="unsupported",
                reason="No verified scientific or operational pathway is implemented.",
            ),
            CapabilityBoundary(
                feature="bci_ingestion",
                status="adapter_stub_only",
                reason="Requires real hardware SDKs, consent, security review, and validation.",
            ),
            CapabilityBoundary(
                feature="agent_state_transfer",
                status="supported",
                reason="Serializable AgentStateSnapshot records can be written and loaded.",
            ),
            CapabilityBoundary(
                feature="self_improvement",
                status="governed_dry_run",
                reason="The system proposes changes; it does not self-modify without approval.",
            ),
            CapabilityBoundary(
                feature="external_side_effects",
                status="blocked_without_approval_ledger",
                reason="External or irreversible actions must be represented as approval requests first.",
            ),
            CapabilityBoundary(
                feature="runtime_config",
                status="supported",
                reason="Config can load from pyproject, config files, CLI flags, and environment overrides.",
            ),
        ]

    def observe_environment(self, signals: dict[str, Any] | None = None) -> EnvironmentObservation:
        return EnvironmentObservation(signals=signals or {}, source=self.agent_id)

    def execute_goal(self, goal: Goal | None) -> dict[str, Any]:
        if goal is None:
            return {"status": "no_goal", "side_effects": []}
        # This controller returns an execution plan instead of doing arbitrary side effects.
        return {
            "status": "planned",
            "goal": goal.name,
            "description": goal.description,
            "side_effects": [],
            "approval_required_before_side_effects": True,
            "next_safe_action": self._next_safe_action(goal),
        }

    def request_external_action(
        self,
        *,
        action_name: str,
        summary: str,
        payload: dict[str, Any],
        risk: str = "high",
        irreversible: bool = False,
    ):
        return self.policy_gate.request_external_action(
            action_name=action_name,
            summary=summary,
            payload=payload,
            risk=risk,
            irreversible=irreversible,
        )

    def execute_external_action(
        self,
        request_id: str,
        executor: Callable[[dict[str, Any]], Any],
    ) -> dict[str, Any]:
        return self.policy_gate.execute_external_action(request_id, executor)

    def gather_feedback(self, goal: Goal | None, outcome: dict[str, Any]) -> Feedback:
        confidence = goal.priority if goal else 0.0
        return Feedback(
            goal_name=goal.name if goal else "none",
            success=outcome.get("status") in {"planned", "completed"},
            metrics={
                "success_rate": 1.0 if outcome.get("status") == "planned" else 0.0,
                "latency_seconds": 0.0,
                "confidence": confidence,
            },
            notes=["Controller generated a safe execution plan; no external side effects performed."],
        )

    def run_once(self, signals: dict[str, Any] | None = None) -> dict[str, Any]:
        run_id = str(uuid4())
        started_at = utc_now_iso()
        self.structured_logger.emit(
            "run_started",
            {"run_id": run_id, "agent_id": self.agent_id, "signals": signals or {}},
        )

        environment = self.observe_environment(signals)
        self.persistence.record_observation(run_id, environment)

        neuro_symbolic = self.neuro_symbolic_core.process_observation(environment)
        all_facts = self.neuro_symbolic_core.symbolic_engine.facts
        self.persistence.record_facts(run_id, all_facts)

        goals = self.dynamic_goal_formation.generate_goals(environment, all_facts)
        selected_goal = self.dynamic_goal_formation.select_goal(goals)
        self.last_goals = goals
        self.persistence.record_goals(run_id, goals)

        outcome = self.execute_goal(selected_goal)
        feedback = self.gather_feedback(selected_goal, outcome)
        self.persistence.record_feedback(run_id, feedback)

        improvement_proposals = self.recursive_self_improvement.self_improve(feedback)
        self.persistence.record_improvement_proposals(run_id, improvement_proposals)
        approval_requests = self.approval_ledger.request_for_proposals(
            improvement_proposals,
            run_id=run_id,
        )
        if approval_requests:
            self.structured_logger.emit(
                "approval_requests_created",
                {
                    "run_id": run_id,
                    "request_ids": [request.request_id for request in approval_requests],
                },
            )

        snapshot = self.snapshot(extra_metadata={"last_outcome": outcome, "run_id": run_id})
        result = {
            "run_id": run_id,
            "environment": environment,
            "patterns": neuro_symbolic["patterns"],
            "facts": all_facts,
            "goals": goals,
            "selected_goal": selected_goal,
            "outcome": outcome,
            "feedback": feedback,
            "improvement_proposals": improvement_proposals,
            "approval_requests": approval_requests,
            "snapshot": snapshot,
            "boundaries": self.boundaries,
        }
        self.persistence.record_run(
            run_id=run_id,
            agent_id=self.agent_id,
            selected_goal=selected_goal.name if selected_goal else None,
            status=str(outcome.get("status", "unknown")),
            result=result,
            started_at=started_at,
        )
        self.structured_logger.emit(
            "run_completed",
            {
                "run_id": run_id,
                "selected_goal": selected_goal.name if selected_goal else None,
                "status": outcome.get("status", "unknown"),
                "approval_request_count": len(approval_requests),
            },
        )
        return result

    def run(self, iterations: int = 1, signals: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        if iterations < 1:
            raise ValueError("iterations must be >= 1")
        return [self.run_once(signals) for _ in range(iterations)]

    def snapshot(self, extra_metadata: dict[str, Any] | None = None) -> AgentStateSnapshot:
        return AgentStateSnapshot(
            agent_id=self.agent_id,
            facts=self.neuro_symbolic_core.symbolic_engine.facts,
            goals=self.last_goals,
            memory={"shared_records": self.consciousness_sharing.shared_memory.all()},
            metadata=extra_metadata or {},
        )

    def persistence_summary(self) -> dict[str, int]:
        return self.persistence.counts()

    def to_jsonable(self, result: dict[str, Any]) -> dict[str, Any]:
        return to_jsonable(result)

    def _next_safe_action(self, goal: Goal) -> str:
        if goal.name == "triage_error_signal":
            return "Inspect logs and reproduce the failure before editing code."
        if goal.name == "perform_safety_review":
            return "Run a security/secret review and require approval before side effects."
        if goal.name == "evaluate_opportunity":
            return "Estimate expected value and choose the smallest reversible test."
        if goal.name == "investigate_novel_observation":
            return "Collect one more source of evidence and classify the signal."
        if goal.name == "test_hypothesis":
            return "Execute the listed hypothesis tests and downgrade unsupported claims."
        return "Record observation and keep monitoring."


class HermesConsciousness(HermesCognitiveKernel):
    """Compatibility facade for the requested class name.

    The class is a cognitive-kernel controller, not proof of machine consciousness.
    Capability boundaries are exposed in every run result.
    """
