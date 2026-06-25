from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from hermes_cognitive_kernel import HermesConsciousness  # noqa: E402
from hermes_cognitive_kernel.perception import PerceptionRuntime  # noqa: E402
from hermes_cognitive_kernel.persistence import SQLitePersistence  # noqa: E402


class PerceptionAndMigrationTests(unittest.TestCase):
    def test_perception_flags_are_truth_bounded_and_create_approval_requests(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            kernel = HermesConsciousness(
                persistence_path=Path(tempdir) / "kernel.sqlite",
                log_path=Path(tempdir) / "kernel.jsonl",
            )
            runtime = PerceptionRuntime(kernel.approval_ledger, kernel.structured_logger)
            result = runtime.prepare(
                {
                    "visual_recognition": True,
                    "facial_recognition": True,
                    "eye_tracking": True,
                    "emotional_tracking": True,
                }
            )

        status_by_feature = {item["feature"]: item["status"] for item in result["capabilities"]}
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["capture_started"], False)
        self.assertEqual(status_by_feature["visual_recognition"], "adapter_missing")
        self.assertEqual(status_by_feature["facial_recognition"], "blocked_biometric")
        self.assertEqual(status_by_feature["eye_tracking"], "blocked_biometric")
        self.assertEqual(status_by_feature["emotional_tracking"], "unsupported_sensitive_inference")
        self.assertEqual(len(result["approval_requests"]), 4)

    def test_cli_accepts_requested_perception_flags_without_starting_capture(self) -> None:
        from hermes_cognitive_kernel.cli import main  # noqa: E402

        with tempfile.TemporaryDirectory() as tempdir:
            output_path = Path(tempdir) / "perception-output.json"
            with contextlib.redirect_stdout(io.StringIO()):
                exit_code = main(
                    [
                        "--demo",
                        "--persistence-summary",
                        "--visual-demo",
                        "--demo-mode",
                        "advanced",
                        "--demo-duration",
                        "2",
                        "--visual-recognition",
                        "--facial-recognition",
                        "--eye-tracking",
                        "--emotional-tracking",
                        "--db-path",
                        str(Path(tempdir) / "kernel.sqlite"),
                        "--log-path",
                        str(Path(tempdir) / "kernel.jsonl"),
                        "--visual-output-dir",
                        str(Path(tempdir) / "visuals"),
                        "--output-json",
                        str(output_path),
                    ]
                )
            payload = json.loads(output_path.read_text(encoding="utf-8"))

            self.assertEqual(exit_code, 0)
            self.assertEqual(payload["perception"]["status"], "blocked")
            self.assertEqual(payload["perception"]["capture_started"], False)
            self.assertTrue(Path(payload["visual_demo"]["path"]).exists())
            self.assertGreaterEqual(payload["persistence_summary"]["approval_requests"], 4)

    def test_sqlite_store_records_schema_migration_version(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            store = SQLitePersistence(Path(tempdir) / "kernel.sqlite")
            versions = store.migration_versions()
            schema_version = store.schema_version()
            counts = store.counts()

        self.assertEqual(versions, [1])
        self.assertEqual(schema_version, 1)
        self.assertEqual(counts["schema_migrations"], 1)


if __name__ == "__main__":
    unittest.main()
