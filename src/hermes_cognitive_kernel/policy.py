"""Approval-backed policy gate for future external actions."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .approval import ApprovalLedger, ApprovalRequest
from .models import to_jsonable
from .observability import StructuredLogger


class PolicyGate:
    """Refuse external execution unless a matching approval request is approved."""

    def __init__(self, approval_ledger: ApprovalLedger, logger: StructuredLogger | None = None) -> None:
        self.approval_ledger = approval_ledger
        self.logger = logger

    def request_external_action(
        self,
        *,
        action_name: str,
        summary: str,
        payload: dict[str, Any],
        risk: str = "high",
        irreversible: bool = False,
    ) -> ApprovalRequest:
        request = self.approval_ledger.request_approval(
            action_type=f"external_action:{action_name}",
            summary=summary,
            payload={"action_name": action_name, "payload": payload, "irreversible": irreversible},
            risk=risk,
        )
        self._emit(
            "external_action_requested",
            {
                "request_id": request.request_id,
                "action_name": action_name,
                "risk": risk,
                "irreversible": irreversible,
            },
        )
        return request

    def execute_external_action(
        self,
        request_id: str,
        executor: Callable[[dict[str, Any]], Any],
    ) -> dict[str, Any]:
        request = self.approval_ledger.persistence.approval_request(request_id)
        if request["status"] != "approved":
            result = {
                "status": "blocked",
                "request_id": request_id,
                "reason": "approval_required",
                "current_approval_status": request["status"],
            }
            self._emit("external_action_blocked", result, level="WARNING")
            return result

        payload = dict(request["payload"].get("payload", {}))
        action_result = to_jsonable(executor(payload))
        result = {
            "status": "executed",
            "request_id": request_id,
            "action_type": request["action_type"],
            "result": action_result,
        }
        self._emit("external_action_executed", result)
        return result

    def _emit(self, event_type: str, payload: dict[str, Any], *, level: str = "INFO") -> None:
        if self.logger is not None:
            self.logger.emit(event_type, payload, level=level)
