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
from hermes_cognitive_kernel.config import KernelConfig  # noqa: E402
from hermes_cognitive_kernel.visual_demo import VisualDemoRenderer  # noqa: E402


class ConfigPolicyVisualTests(unittest.TestCase):
    def test_config_file_and_env_override_runtime_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            config_path = Path(tempdir) / "kernel.yaml"
            config_path.write_text(
                "\n".join(
                    [
                        "agent_id: configured-agent",
                        "runtime:",
                        "  persistence_path: configured.sqlite",
                        "  log_path: configured.jsonl",
                        "visual:",
                        "  demo_dir: configured-visuals",
                        "  demo_mode: advanced",
                        "  demo_duration: 45",
                    ]
                ),
                encoding="utf-8",
            )
            config = KernelConfig.load(
                config_path=config_path,
                env={"HCK_DB_PATH": "env.sqlite", "HCK_DEMO_DURATION": "12"},
                pyproject_path=Path(tempdir) / "missing.toml",
            )

        self.assertEqual(config.agent_id, "configured-agent")
        self.assertEqual(config.persistence_path, "env.sqlite")
        self.assertEqual(config.log_path, "configured.jsonl")
        self.assertEqual(config.visual_demo_dir, "configured-visuals")
        self.assertEqual(config.demo_mode, "advanced")
        self.assertEqual(config.demo_duration, 12)

    def test_external_action_is_blocked_until_approval_then_executes(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            kernel = HermesConsciousness(
                persistence_path=Path(tempdir) / "kernel.sqlite",
                log_path=Path(tempdir) / "kernel.jsonl",
            )
            request = kernel.request_external_action(
                action_name="send_webhook",
                summary="Send test webhook",
                payload={"url": "https://example.invalid/webhook"},
                risk="high",
            )
            calls: list[dict[str, object]] = []
            blocked = kernel.execute_external_action(
                request.request_id,
                executor=lambda payload: calls.append(payload) or {"sent": True},
            )
            approved_request = kernel.approval_ledger.approve(
                request.request_id,
                decided_by="unit-test",
                decision_notes="safe dry-run executor",
            )
            executed = kernel.execute_external_action(
                approved_request.request_id,
                executor=lambda payload: calls.append(payload) or {"sent": True},
            )

        self.assertEqual(blocked["status"], "blocked")
        self.assertEqual(calls, [{"url": "https://example.invalid/webhook"}])
        self.assertEqual(executed["status"], "executed")
        self.assertEqual(executed["result"], {"sent": True})

    def test_visual_demo_renderer_writes_self_contained_html(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            kernel = HermesConsciousness(
                persistence_path=Path(tempdir) / "kernel.sqlite",
                log_path=Path(tempdir) / "kernel.jsonl",
            )
            result = kernel.run_once({"message": "new error spike", "error_count": 7})
            artifact = VisualDemoRenderer(Path(tempdir) / "visuals").render(
                result,
                mode="advanced",
                duration_seconds=3,
            )
            html = Path(artifact["path"]).read_text(encoding="utf-8")

        self.assertEqual(artifact["mode"], "advanced")
        self.assertEqual(artifact["duration_seconds"], 3)
        self.assertIn("Hermes Cognitive Kernel", html)
        self.assertIn("triage_error_signal", html)
        self.assertIn("requestAnimationFrame", html)

    def test_cli_visual_demo_outputs_artifact_metadata(self) -> None:
        from hermes_cognitive_kernel.cli import main  # noqa: E402

        with tempfile.TemporaryDirectory() as tempdir:
            output_path = Path(tempdir) / "cli-output.json"
            # CLI writes to stdout in production; this helper proves parsing options by invoking
            # main through an output file only if the command supports the visual-demo path.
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
            self.assertEqual(payload["visual_demo"]["mode"], "advanced")
            self.assertEqual(payload["visual_demo"]["duration_seconds"], 2)
            self.assertTrue(Path(payload["visual_demo"]["path"]).exists())


if __name__ == "__main__":
    unittest.main()
