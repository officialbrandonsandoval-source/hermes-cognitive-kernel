"""Neuro-symbolic processing layer.

The neural side is intentionally implemented as a dependency-free adapter so the
system runs everywhere. A real CNN/RNN/transformer model can replace
``NeuralPatternCore.predict`` without changing the symbolic API.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .models import EnvironmentObservation, SymbolicFact


class NeuralPatternCore:
    """Lightweight pattern recognizer standing in front of pluggable deep models."""

    ERROR_TERMS = ("error", "failed", "failure", "traceback", "exception", "timeout")
    OPPORTUNITY_TERMS = ("new", "lead", "opportunity", "request", "customer", "revenue")
    RISK_TERMS = ("secret", "credential", "unsafe", "attack", "leak", "unauthorized")

    def predict(self, observation: EnvironmentObservation) -> list[dict[str, Any]]:
        """Return pattern labels and confidence scores from an observation."""
        text = self._flatten_values(observation.signals).lower()
        patterns: list[dict[str, Any]] = [
            {
                "label": "environment_observed",
                "confidence": 0.55,
                "evidence": [f"{len(observation.signals)} signal(s) captured"],
            }
        ]

        if any(term in text for term in self.ERROR_TERMS):
            patterns.append(
                {
                    "label": "error_signal",
                    "confidence": 0.88,
                    "evidence": ["error language detected"],
                }
            )
        if any(term in text for term in self.OPPORTUNITY_TERMS):
            patterns.append(
                {
                    "label": "opportunity_signal",
                    "confidence": 0.72,
                    "evidence": ["opportunity language detected"],
                }
            )
        if any(term in text for term in self.RISK_TERMS):
            patterns.append(
                {
                    "label": "risk_signal",
                    "confidence": 0.82,
                    "evidence": ["risk language detected"],
                }
            )

        numeric_values = [value for value in observation.signals.values() if isinstance(value, int | float)]
        if numeric_values and max(numeric_values) >= 5:
            patterns.append(
                {
                    "label": "spike_signal",
                    "confidence": min(0.95, 0.55 + max(numeric_values) / 20),
                    "evidence": [f"numeric spike max={max(numeric_values)}"],
                }
            )
        return patterns

    def _flatten_values(self, values: Iterable[Any]) -> str:
        chunks: list[str] = []
        for value in values:
            if isinstance(value, dict):
                chunks.append(self._flatten_values(value.values()))
            elif isinstance(value, list | tuple | set):
                chunks.append(self._flatten_values(value))
            else:
                chunks.append(str(value))
        return " ".join(chunks)


class IntegrationLayer:
    """Translate pattern outputs into symbolic facts."""

    def convert_to_symbolic(
        self, nn_output: list[dict[str, Any]], source: str = "neural_pattern_core"
    ) -> list[SymbolicFact]:
        facts: list[SymbolicFact] = []
        for pattern in nn_output:
            label = str(pattern["label"])
            confidence = float(pattern.get("confidence", 0.5))
            facts.append(
                SymbolicFact(
                    subject=source,
                    predicate="detected_pattern",
                    object=label,
                    confidence=confidence,
                    source=source,
                )
            )
            if confidence >= 0.8:
                facts.append(
                    SymbolicFact(
                        subject=label,
                        predicate="has_confidence_band",
                        object="high",
                        confidence=confidence,
                        source=source,
                    )
                )
        return facts


class SymbolicReasoningEngine:
    """Fact store plus deterministic inference rules."""

    def __init__(self) -> None:
        self._facts: dict[tuple[str, str, str], SymbolicFact] = {}

    @property
    def facts(self) -> list[SymbolicFact]:
        return list(self._facts.values())

    def add_fact(self, fact: SymbolicFact) -> None:
        existing = self._facts.get(fact.key())
        if existing is None or fact.confidence >= existing.confidence:
            self._facts[fact.key()] = fact

    def add_facts(self, facts: Iterable[SymbolicFact]) -> None:
        for fact in facts:
            self.add_fact(fact)

    def query(
        self,
        *,
        subject: str | None = None,
        predicate: str | None = None,
        object: str | None = None,
    ) -> list[SymbolicFact]:
        return [
            fact
            for fact in self.facts
            if (subject is None or fact.subject == subject)
            and (predicate is None or fact.predicate == predicate)
            and (object is None or fact.object == object)
        ]

    def infer(self) -> list[SymbolicFact]:
        """Apply small, auditable inference rules."""
        inferred: list[SymbolicFact] = []
        patterns = self.query(predicate="detected_pattern")
        detected = {fact.object: fact for fact in patterns}

        if "error_signal" in detected:
            inferred.append(
                SymbolicFact(
                    subject="system",
                    predicate="needs",
                    object="triage",
                    confidence=detected["error_signal"].confidence,
                    source="symbolic_rule:error_signal_requires_triage",
                )
            )
        if "risk_signal" in detected:
            inferred.append(
                SymbolicFact(
                    subject="system",
                    predicate="requires",
                    object="safety_review",
                    confidence=detected["risk_signal"].confidence,
                    source="symbolic_rule:risk_signal_requires_review",
                )
            )
        if "opportunity_signal" in detected and "risk_signal" not in detected:
            inferred.append(
                SymbolicFact(
                    subject="system",
                    predicate="may_pursue",
                    object="opportunity_exploration",
                    confidence=detected["opportunity_signal"].confidence,
                    source="symbolic_rule:opportunity_without_risk",
                )
            )
        self.add_facts(inferred)
        return inferred


class NeuroSymbolicCore:
    """Coordinates pattern recognition, symbolic conversion, and inference."""

    def __init__(
        self,
        nn_model: NeuralPatternCore | None = None,
        symbolic_engine: SymbolicReasoningEngine | None = None,
        integration_layer: IntegrationLayer | None = None,
    ) -> None:
        self.nn_model = nn_model or NeuralPatternCore()
        self.symbolic_engine = symbolic_engine or SymbolicReasoningEngine()
        self.integration_layer = integration_layer or IntegrationLayer()

    def train_nn(self, data: Iterable[Any]) -> dict[str, Any]:
        """Placeholder training contract for future real neural backends."""
        items = list(data)
        return {
            "status": "accepted_for_adapter_training",
            "items_seen": len(items),
            "note": "Default NeuralPatternCore is rule-backed; plug in a real model for gradient training.",
        }

    def query_symbolic(self, **query: str) -> list[SymbolicFact]:
        return self.symbolic_engine.query(**query)

    def integrate(self, nn_output: list[dict[str, Any]]) -> list[SymbolicFact]:
        return self.integration_layer.convert_to_symbolic(nn_output)

    def process_observation(self, observation: EnvironmentObservation) -> dict[str, list[Any]]:
        patterns = self.nn_model.predict(observation)
        facts = self.integration_layer.convert_to_symbolic(patterns, source=observation.source)
        self.symbolic_engine.add_facts(facts)
        inferred = self.symbolic_engine.infer()
        return {"patterns": patterns, "facts": facts, "inferred": inferred}
