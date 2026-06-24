"""Dynamic goal formation: curiosity, hypotheses, and prioritization."""

from __future__ import annotations

import json
from typing import Any

from .models import EnvironmentObservation, Goal, Hypothesis, SymbolicFact


class CuriosityModule:
    """Scores novelty based on new signal keys and unseen observation signatures."""

    def __init__(self) -> None:
        self._seen_signatures: set[str] = set()
        self._seen_keys: set[str] = set()

    def assess_novelty(self, environment: EnvironmentObservation) -> float:
        signature = json.dumps(environment.signals, sort_keys=True, default=str)
        keys = set(environment.signals.keys())
        new_key_ratio = len(keys - self._seen_keys) / max(1, len(keys))
        unseen_signature_bonus = 0.45 if signature not in self._seen_signatures else 0.0
        novelty = min(1.0, unseen_signature_bonus + 0.55 * new_key_ratio)
        self._seen_signatures.add(signature)
        self._seen_keys.update(keys)
        return novelty


class HypothesisGenerator:
    """Creates testable hypotheses from symbolic facts."""

    def generate(self, facts: list[SymbolicFact]) -> list[Hypothesis]:
        hypotheses: list[Hypothesis] = []
        fact_objects = {fact.object for fact in facts}
        fact_pairs = {(fact.predicate, fact.object) for fact in facts}

        if ("needs", "triage") in fact_pairs or "error_signal" in fact_objects:
            hypotheses.append(
                Hypothesis(
                    statement="A recent error or spike is degrading system reliability.",
                    confidence=0.78,
                    evidence=["error/triage symbolic fact present"],
                    tests=[
                        "Inspect latest logs around the observed timestamp",
                        "Compare error rate before and after the observation",
                    ],
                )
            )
        if ("requires", "safety_review") in fact_pairs:
            hypotheses.append(
                Hypothesis(
                    statement="The selected action may expose safety, security, or credential risk.",
                    confidence=0.82,
                    evidence=["risk symbolic fact present"],
                    tests=[
                        "Run secret scan over proposed payloads",
                        "Require human approval before external side effects",
                    ],
                )
            )
        if ("may_pursue", "opportunity_exploration") in fact_pairs:
            hypotheses.append(
                Hypothesis(
                    statement="There is a potentially valuable opportunity with no current risk flag.",
                    confidence=0.68,
                    evidence=["opportunity fact present without risk fact"],
                    tests=[
                        "Estimate expected value",
                        "Identify the smallest reversible action",
                    ],
                )
            )
        return hypotheses


class GoalManager:
    """Scores and selects goals using value, urgency, novelty, and risk."""

    def score(self, goal: Goal) -> float:
        return round(
            0.42 * goal.expected_value
            + 0.25 * goal.urgency
            + 0.23 * goal.novelty
            - 0.18 * goal.risk,
            4,
        )

    def select(self, goals: list[Goal]) -> Goal | None:
        if not goals:
            return None
        for goal in goals:
            goal.priority = self.score(goal)
        return max(goals, key=lambda item: item.priority)


class DynamicGoalFormation:
    """Generate, refine, and select goals from observations and facts."""

    def __init__(self) -> None:
        self.curiosity_module = CuriosityModule()
        self.hypothesis_generator = HypothesisGenerator()
        self.goal_manager = GoalManager()

    def generate_goals(
        self,
        environment: EnvironmentObservation,
        facts: list[SymbolicFact] | None = None,
    ) -> list[Goal]:
        facts = facts or []
        novelty = self.curiosity_module.assess_novelty(environment)
        hypotheses = self.hypothesis_generator.generate(facts)
        fact_pairs = {(fact.predicate, fact.object) for fact in facts}
        goals: list[Goal] = []

        if novelty >= 0.4:
            goals.append(
                Goal(
                    name="investigate_novel_observation",
                    description="Inspect the new environment pattern and decide whether it matters.",
                    expected_value=0.58,
                    risk=0.18,
                    novelty=novelty,
                    urgency=0.45,
                    evidence=[f"novelty={novelty:.2f}"],
                )
            )
        if ("needs", "triage") in fact_pairs:
            goals.append(
                Goal(
                    name="triage_error_signal",
                    description="Find the source of the error/spike and define the smallest safe fix.",
                    expected_value=0.9,
                    risk=0.28,
                    novelty=novelty,
                    urgency=0.88,
                    evidence=["system needs triage"],
                )
            )
        if ("requires", "safety_review") in fact_pairs:
            goals.append(
                Goal(
                    name="perform_safety_review",
                    description="Review safety/security implications before any side effects.",
                    expected_value=0.86,
                    risk=0.12,
                    novelty=novelty,
                    urgency=0.82,
                    evidence=["system requires safety review"],
                )
            )
        if ("may_pursue", "opportunity_exploration") in fact_pairs:
            goals.append(
                Goal(
                    name="evaluate_opportunity",
                    description="Estimate value and choose a reversible next step.",
                    expected_value=0.74,
                    risk=0.22,
                    novelty=novelty,
                    urgency=0.5,
                    evidence=["opportunity exploration allowed"],
                )
            )
        for hypothesis in hypotheses:
            goals.append(
                Goal(
                    name="test_hypothesis",
                    description=hypothesis.statement,
                    expected_value=hypothesis.confidence,
                    risk=0.2,
                    novelty=novelty,
                    urgency=0.55,
                    evidence=hypothesis.evidence + hypothesis.tests,
                )
            )

        if not goals:
            goals.append(
                Goal(
                    name="maintain_operational_awareness",
                    description="Record observation and wait for a stronger signal.",
                    expected_value=0.35,
                    risk=0.05,
                    novelty=novelty,
                    urgency=0.2,
                    evidence=["no high-signal facts generated"],
                )
            )
        return goals

    def select_goal(self, goals: list[Goal]) -> Goal | None:
        return self.goal_manager.select(goals)
