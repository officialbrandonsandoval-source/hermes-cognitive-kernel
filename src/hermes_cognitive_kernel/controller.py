"""Main orchestration controller for the Hermes Cognitive Kernel."""

from __future__ import annotations

from typing import Any

from .goals import DynamicGoalFormation
from .models import (
    AgentStateSnapshot,
    CapabilityBoundary,
    EnvironmentObservation,
    Feedback,
    Goal,
    to_jsonable,
)
from .neuro_symbolic import NeuroSymbolicCore
from .self_improvement import RecursiveSelfImprovement
from .sharing import ConsciousnessSharing
from .state_transfer import ConsciousnessTransfer


class HermesCognitiveKernel:
    """Finite, inspectable cognitive control loop.

    ``run_once`` is the production-safe primitive. ``run`` is finite by default so
    the controller cannot accidentally create an infinite runaway loop.
    """

    def __init__(self, agent_id: str = "hermes-cognitive-kernel") -> None:
        self.agent_id = agent_id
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
            "next_safe_action": self._next_safe_action(goal),
        }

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
        environment = self.observe_environment(signals)
        neuro_symbolic = self.neuro_symbolic_core.process_observation(environment)
        all_facts = self.neuro_symbolic_core.symbolic_engine.facts
        goals = self.dynamic_goal_formation.generate_goals(environment, all_facts)
        selected_goal = self.dynamic_goal_formation.select_goal(goals)
        self.last_goals = goals
        outcome = self.execute_goal(selected_goal)
        feedback = self.gather_feedback(selected_goal, outcome)
        improvement_proposals = self.recursive_self_improvement.self_improve(feedback)
        snapshot = self.snapshot(extra_metadata={"last_outcome": outcome})
        return {
            "environment": environment,
            "patterns": neuro_symbolic["patterns"],
            "facts": all_facts,
            "goals": goals,
            "selected_goal": selected_goal,
            "outcome": outcome,
            "feedback": feedback,
            "improvement_proposals": improvement_proposals,
            "snapshot": snapshot,
            "boundaries": self.boundaries,
        }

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
