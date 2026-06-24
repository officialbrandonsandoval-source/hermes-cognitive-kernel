from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from hermes_cognitive_kernel import HermesConsciousness  # noqa: E402
from hermes_cognitive_kernel.approval import ApprovalLedger  # noqa: E402
from hermes_cognitive_kernel.persistence import SQLitePersistence  # noqa: E402
from hermes_cognitive_kernel.observability import StructuredLogger  # noqa: E402


class Phase2RuntimeTests(unittest.TestCase):
    def test_kernel_persists_run_artifacts_to_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            db_path = Path(tempdir) / "kernel.sqlite"
            kernel = HermesConsciousness(persistence_path=db_path)
            result = kernel.run_once({"message": "new error spike", "error_count": 8})
            counts = kernel.persistence.counts()

        self.assertEqual(result["selected_goal"].name, "triage_error_signal")
        self.assertEqual(counts["observations"], 1)
        self.assertGreaterEqual(counts["facts"], 1)
        self.assertGreaterEqual(counts["goals"], 1)
        self.assertEqual(counts["feedback"], 1)
        self.assertGreaterEqual(counts["improvement_proposals"], 1)

    def test_structured_logger_writes_jsonl_events(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            log_path = Path(tempdir) / "kernel.jsonl"
            logger = StructuredLogger(log_path)
            event = logger.emit("unit_event", {"value": 7})
            payload = json.loads(log_path.read_text(encoding="utf-8").strip())

        self.assertEqual(event["event_type"], "unit_event")
        self.assertEqual(payload["event_type"], "unit_event")
        self.assertEqual(payload["payload"]["value"], 7)

    def test_approval_ledger_records_and_decides_requests(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            store = SQLitePersistence(Path(tempdir) / "kernel.sqlite")
            ledger = ApprovalLedger(store)
            request = ledger.request_approval(
                action_type="self_improvement",
                summary="Tune goal scorer",
                payload={"change": "increase evidence threshold"},
                risk="medium",
            )
            approved = ledger.approve(request.request_id, decided_by="unit-test")
            pending = ledger.pending()

        self.assertEqual(request.status, "pending")
        self.assertEqual(approved.status, "approved")
        self.assertEqual(pending, [])

    def test_kernel_creates_approval_requests_for_governed_proposals(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            db_path = Path(tempdir) / "kernel.sqlite"
            kernel = HermesConsciousness(persistence_path=db_path)
            result = kernel.run_once({})
            requests = kernel.approval_ledger.pending()

        self.assertGreaterEqual(len(requests), 1)
        self.assertEqual(result["approval_requests"][0].status, "pending")
        self.assertEqual(requests[0].action_type, "self_improvement")


if __name__ == "__main__":
    unittest.main()
