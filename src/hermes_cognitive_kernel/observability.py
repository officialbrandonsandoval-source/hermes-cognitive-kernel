"""Structured JSONL logging for the Hermes Cognitive Kernel."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from .models import to_jsonable, utc_now_iso


class StructuredLogger:
    """Write auditable runtime events as JSON lines.

    The logger can also mirror events into ``SQLitePersistence`` when a store is
    supplied. Payloads are JSON-normalized before write.
    """

    def __init__(self, path: str | Path = ".runtime/kernel.jsonl", persistence: Any = None) -> None:
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.persistence = persistence

    def emit(
        self,
        event_type: str,
        payload: dict[str, Any] | None = None,
        *,
        level: str = "INFO",
    ) -> dict[str, Any]:
        event = {
            "event_id": str(uuid.uuid4()),
            "event_type": event_type,
            "level": level.upper(),
            "timestamp": utc_now_iso(),
            "payload": to_jsonable(payload or {}),
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n")
        if self.persistence is not None:
            self.persistence.record_event(
                event_id=event["event_id"],
                event_type=event["event_type"],
                level=event["level"],
                timestamp=event["timestamp"],
                payload=event["payload"],
            )
        return event
