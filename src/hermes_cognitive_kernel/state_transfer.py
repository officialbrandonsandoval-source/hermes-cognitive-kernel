"""Agent state transfer with explicit consciousness-transfer boundaries."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import AgentStateSnapshot, CapabilityUnsupportedError, to_jsonable


class BCIIntf:
    """Brain-computer-interface adapter boundary.

    This class intentionally does not fake BCI access. A real implementation would
    require hardware SDKs, consent, security review, medical/legal review, and
    validation of what the data can actually prove.
    """

    def read_neural_data(self) -> bytes:
        raise CapabilityUnsupportedError(
            "BCI neural data ingestion is not implemented. Real BCI access requires verified "
            "hardware, consent, legal/clinical review, and scientific validation."
        )


class MemoryMapper:
    """Maps agent runtime state into JSON-safe memory structures."""

    def map_snapshot(self, snapshot: AgentStateSnapshot) -> dict[str, Any]:
        payload = to_jsonable(snapshot)
        payload["boundary"] = "agent_state_snapshot_not_human_consciousness"
        return payload


class ConsciousnessUploader:
    """Persists agent state snapshots.

    Name preserved for compatibility with the requested architecture. It uploads
    agent runtime state only; it does not upload or transfer human consciousness.
    """

    def upload_snapshot(self, mapped_snapshot: dict[str, Any], target_path: str | Path) -> Path:
        path = Path(target_path).expanduser().resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(mapped_snapshot, indent=2, sort_keys=True), encoding="utf-8")
        return path


class ConsciousnessTransfer:
    """Safe transfer facade with hard truth boundaries."""

    def __init__(self) -> None:
        self.bci_interface = BCIIntf()
        self.consciousness_uploader = ConsciousnessUploader()
        self.memory_mapper = MemoryMapper()

    def transfer_consciousness(self, source: object, target: object) -> None:
        raise CapabilityUnsupportedError(
            "Human consciousness transfer is unsupported and unverified. "
            "Use transfer_agent_state() for explicit AI runtime snapshots."
        )

    def transfer_agent_state(self, snapshot: AgentStateSnapshot, target_path: str | Path) -> Path:
        mapped = self.memory_mapper.map_snapshot(snapshot)
        return self.consciousness_uploader.upload_snapshot(mapped, target_path)
