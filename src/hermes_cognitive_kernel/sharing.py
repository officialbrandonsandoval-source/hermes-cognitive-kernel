"""Agent memory sharing and collective intelligence utilities."""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
from typing import Any

from .models import AgentStateSnapshot, Goal, SymbolicFact, to_jsonable


class SharedMemory:
    """Append-only shared runtime records."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path).expanduser().resolve() if path else None
        self.records: list[dict[str, Any]] = []
        if self.path and self.path.exists():
            self.records = json.loads(self.path.read_text(encoding="utf-8"))

    def update_memory(self, data: dict[str, Any]) -> dict[str, Any]:
        record = to_jsonable(data)
        self.records.append(record)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.records, indent=2, sort_keys=True), encoding="utf-8")
        return record

    def all(self) -> list[dict[str, Any]]:
        return list(self.records)


class CollectiveIntelligenceEngine:
    """Merge facts and goals from multiple explicit agent snapshots."""

    def merge(self, agents: list[AgentStateSnapshot]) -> dict[str, Any]:
        fact_map: dict[tuple[str, str, str], SymbolicFact] = {}
        goals: list[Goal] = []
        for agent in agents:
            for fact in agent.facts:
                existing = fact_map.get(fact.key())
                if existing is None or fact.confidence > existing.confidence:
                    fact_map[fact.key()] = fact
            goals.extend(agent.goals)

        ranked_goals = sorted(goals, key=lambda goal: goal.priority, reverse=True)
        return {
            "agent_count": len(agents),
            "facts": list(fact_map.values()),
            "goals": ranked_goals,
            "boundary": "merged_agent_runtime_state_not_shared_human_consciousness",
        }


class CommunicationProtocol:
    """Create and verify HMAC-signed JSON payload envelopes."""

    def sign(self, payload: dict[str, Any], secret: str) -> dict[str, Any]:
        canonical = json.dumps(to_jsonable(payload), sort_keys=True, separators=(",", ":"))
        signature = hmac.new(secret.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256)
        return {"payload": payload, "signature": signature.hexdigest(), "algorithm": "HMAC-SHA256"}

    def verify(self, envelope: dict[str, Any], secret: str) -> bool:
        expected = self.sign(envelope["payload"], secret)["signature"]
        return hmac.compare_digest(str(envelope.get("signature", "")), str(expected))


class ConsciousnessSharing:
    """Share explicit AI runtime records across agents; not human consciousness."""

    def __init__(self, shared_memory_path: str | Path | None = None) -> None:
        self.shared_memory = SharedMemory(shared_memory_path)
        self.intelligence_engine = CollectiveIntelligenceEngine()
        self.comm_protocol = CommunicationProtocol()

    def share_consciousness(self, agents: list[AgentStateSnapshot]) -> dict[str, Any]:
        merged = self.merge_intelligence(agents)
        self.shared_memory.update_memory({"type": "agent_state_merge", "value": merged})
        return merged

    def merge_intelligence(self, agents: list[AgentStateSnapshot]) -> dict[str, Any]:
        return self.intelligence_engine.merge(agents)
