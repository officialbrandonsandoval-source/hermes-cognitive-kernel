from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from hermes_cognitive_kernel import (  # noqa: E402
    AgentStateSnapshot,
    CapabilityUnsupportedError,
    EnvironmentObservation,
    HermesConsciousness,
)
from hermes_cognitive_kernel.neuro_symbolic import NeuroSymbolicCore  # noqa: E402
from hermes_cognitive_kernel.sharing import CommunicationProtocol, ConsciousnessSharing  # noqa: E402
from hermes_cognitive_kernel.state_transfer import ConsciousnessTransfer  # noqa: E402


class NeuroSymbolicTests(unittest.TestCase):
    def test_error_observation_infers_triage_fact(self) -> None:
        core = NeuroSymbolicCore()
        result = core.process_observation(
            EnvironmentObservation(
                signals={"message": "worker failed with timeout", "error_count": 6},
                source="unit-test",
            )
        )
        inferred = {(fact.subject, fact.predicate, fact.object) for fact in result["inferred"]}
        self.assertIn(("system", "needs", "triage"), inferred)


class ControllerTests(unittest.TestCase):
    def test_run_once_selects_triage_for_error_spike(self) -> None:
        kernel = HermesConsciousness()
        result = kernel.run_once({"message": "new error spike", "error_count": 7})
        selected = result["selected_goal"]
        self.assertIsNotNone(selected)
        self.assertEqual(selected.name, "triage_error_signal")
        self.assertEqual(result["outcome"]["status"], "planned")
        boundary_features = {boundary.feature: boundary.status for boundary in result["boundaries"]}
        self.assertEqual(boundary_features["human_consciousness_transfer"], "unsupported")

    def test_result_is_json_serializable(self) -> None:
        kernel = HermesConsciousness()
        result = kernel.to_jsonable(kernel.run_once({"message": "safe observation"}))
        encoded = json.dumps(result, sort_keys=True)
        self.assertIn("selected_goal", encoded)


class TransferBoundaryTests(unittest.TestCase):
    def test_human_consciousness_transfer_is_hard_blocked(self) -> None:
        transfer = ConsciousnessTransfer()
        with self.assertRaises(CapabilityUnsupportedError):
            transfer.transfer_consciousness(source=object(), target=object())

    def test_agent_state_snapshot_can_be_written(self) -> None:
        transfer = ConsciousnessTransfer()
        snapshot = AgentStateSnapshot(agent_id="unit-test-agent")
        with tempfile.TemporaryDirectory() as tempdir:
            target = Path(tempdir) / "snapshot.json"
            written = transfer.transfer_agent_state(snapshot, target)
            payload = json.loads(written.read_text(encoding="utf-8"))
        self.assertEqual(payload["agent_id"], "unit-test-agent")
        self.assertEqual(payload["boundary"], "agent_state_snapshot_not_human_consciousness")


class SharingTests(unittest.TestCase):
    def test_hmac_envelope_verifies_and_rejects_tampering(self) -> None:
        protocol = CommunicationProtocol()
        envelope = protocol.sign({"value": 1}, secret="test-secret")
        self.assertTrue(protocol.verify(envelope, secret="test-secret"))
        envelope["payload"] = {"value": 2}
        self.assertFalse(protocol.verify(envelope, secret="test-secret"))

    def test_collective_merge_records_boundary(self) -> None:
        sharing = ConsciousnessSharing()
        merged = sharing.share_consciousness([AgentStateSnapshot(agent_id="a")])
        self.assertEqual(merged["agent_count"], 1)
        self.assertEqual(merged["boundary"], "merged_agent_runtime_state_not_shared_human_consciousness")
        self.assertEqual(len(sharing.shared_memory.all()), 1)


if __name__ == "__main__":
    unittest.main()
