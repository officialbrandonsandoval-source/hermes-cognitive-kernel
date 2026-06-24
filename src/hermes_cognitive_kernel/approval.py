"""Approval ledger for governed changes and future external actions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from .models import utc_now_iso
from .persistence import SQLitePersistence


@dataclass(frozen=True)
class ApprovalRequest:
    """Human-approval record for a governed action."""

    request_id: str
    action_type: str
    summary: str
    status: str
    risk: str
    payload: dict[str, Any]
    created_at: str
    decided_at: str | None = None
    decided_by: str | None = None
    decision_notes: str | None = None


class ApprovalLedger:
    """Durable approval workflow backed by SQLite.

    This is the safety checkpoint before connecting the kernel to real-world
    actuators. Anything destructive, external, self-modifying, or irreversible
    should create an approval request first.
    """

    def __init__(self, persistence: SQLitePersistence) -> None:
        self.persistence = persistence

    def request_approval(
        self,
        *,
        action_type: str,
        summary: str,
        payload: dict[str, Any],
        risk: str = "medium",
    ) -> ApprovalRequest:
        request_id = str(uuid4())
        created_at = utc_now_iso()
        self.persistence.create_approval_request(
            request_id=request_id,
            action_type=action_type,
            summary=summary,
            risk=risk,
            payload=payload,
            created_at=created_at,
        )
        return ApprovalRequest(
            request_id=request_id,
            action_type=action_type,
            summary=summary,
            status="pending",
            risk=risk,
            payload=payload,
            created_at=created_at,
        )

    def request_for_proposals(
        self, proposals: list[dict[str, object]], *, run_id: str
    ) -> list[ApprovalRequest]:
        requests: list[ApprovalRequest] = []
        for proposal in proposals:
            if not bool(proposal.get("requires_human_approval", True)):
                continue
            requests.append(
                self.request_approval(
                    action_type="self_improvement",
                    summary=str(proposal.get("proposal", "governed self-improvement proposal")),
                    payload={"run_id": run_id, "proposal": proposal},
                    risk="medium",
                )
            )
        return requests

    def approve(
        self, request_id: str, *, decided_by: str, decision_notes: str = ""
    ) -> ApprovalRequest:
        self.persistence.decide_approval_request(
            request_id=request_id,
            status="approved",
            decided_by=decided_by,
            decision_notes=decision_notes,
        )
        return self._from_dict(self.persistence.approval_request(request_id))

    def reject(
        self, request_id: str, *, decided_by: str, decision_notes: str = ""
    ) -> ApprovalRequest:
        self.persistence.decide_approval_request(
            request_id=request_id,
            status="rejected",
            decided_by=decided_by,
            decision_notes=decision_notes,
        )
        return self._from_dict(self.persistence.approval_request(request_id))

    def pending(self) -> list[ApprovalRequest]:
        return [self._from_dict(row) for row in self.persistence.approval_requests(status="pending")]

    def all(self) -> list[ApprovalRequest]:
        return [self._from_dict(row) for row in self.persistence.approval_requests()]

    def _from_dict(self, row: dict[str, Any]) -> ApprovalRequest:
        return ApprovalRequest(**row)
