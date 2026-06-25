import contextlib
import io
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from hermes_cognitive_kernel.approval import ApprovalLedger
from hermes_cognitive_kernel.cli import main
from hermes_cognitive_kernel.config import KernelConfig
from hermes_cognitive_kernel.model_adapters import ModelAdapterConfig, ModelRuntime
from hermes_cognitive_kernel.persistence import SQLitePersistence


class OpenAICompatibleHandler(BaseHTTPRequestHandler):
    received_requests: list[dict[str, object]] = []

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        payload = json.loads(body.decode("utf-8"))
        self.__class__.received_requests.append(
            {
                "path": self.path,
                "headers": dict(self.headers),
                "payload": payload,
            }
        )
        response = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "hello from adapter",
                    }
                }
            ],
            "model": payload.get("model"),
            "usage": {"prompt_tokens": 3, "completion_tokens": 3},
        }
        encoded = json.dumps(response).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 - http.server API
        return


@contextlib.contextmanager
def openai_compatible_server():
    OpenAICompatibleHandler.received_requests = []
    server = HTTPServer(("127.0.0.1", 0), OpenAICompatibleHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        yield f"http://{host}:{port}/v1/chat/completions", OpenAICompatibleHandler.received_requests
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


class ModelAdapterRuntimeTests(unittest.TestCase):
    def test_dry_run_model_adapter_returns_bounded_response_without_approval(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            store = SQLitePersistence(Path(tempdir) / "kernel.sqlite")
            ledger = ApprovalLedger(store)
            runtime = ModelRuntime(
                ModelAdapterConfig(provider="dry_run", model_name="dry-run"),
                ledger,
            )

            result = runtime.generate("Summarize the latest kernel observation.")

        self.assertEqual(result["status"], "dry_run")
        self.assertFalse(result["network_call_attempted"])
        self.assertEqual(result["provider"], "dry_run")
        self.assertIn("No external model call was made", result["text"])
        self.assertEqual(result["approval_request_id"], None)
        self.assertEqual(result["boundary"], "truth_bounded_dry_run")

    def test_cloud_model_call_is_blocked_and_records_approval_before_network(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            store = SQLitePersistence(Path(tempdir) / "kernel.sqlite")
            ledger = ApprovalLedger(store)
            runtime = ModelRuntime(
                ModelAdapterConfig(
                    provider="openai_compatible",
                    model_name="gpt-test",
                    endpoint="https://api.example.invalid/v1/chat/completions",
                    api_key_env="HCK_TEST_MODEL_KEY",
                ),
                ledger,
            )

            result = runtime.generate("Classify this private text without leaking it.")
            request = store.approval_request(result["request_id"])

        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "approval_required")
        self.assertFalse(result["network_call_attempted"])
        self.assertEqual(request["action_type"], "external_action:model_call:openai_compatible")
        self.assertEqual(request["payload"]["provider"], "openai_compatible")
        self.assertEqual(request["payload"]["model_name"], "gpt-test")
        self.assertIn("prompt_sha256", request["payload"])
        self.assertNotIn("Classify this private text", json.dumps(request["payload"]))

    def test_approved_openai_compatible_adapter_executes_against_configured_endpoint(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir, openai_compatible_server() as (
            endpoint,
            received,
        ), patch.dict(os.environ, {"HCK_TEST_MODEL_KEY": "test-key"}, clear=False):
            store = SQLitePersistence(Path(tempdir) / "kernel.sqlite")
            ledger = ApprovalLedger(store)
            runtime = ModelRuntime(
                ModelAdapterConfig(
                    provider="openai_compatible",
                    model_name="gpt-test",
                    endpoint=endpoint,
                    api_key_env="HCK_TEST_MODEL_KEY",
                    timeout_seconds=5,
                ),
                ledger,
            )
            blocked = runtime.generate("Say hello through the adapter.")
            ledger.approve(blocked["request_id"], decided_by="unit-test")

            result = runtime.generate(
                "Say hello through the adapter.",
                approval_request_id=blocked["request_id"],
            )

        self.assertEqual(result["status"], "executed")
        self.assertEqual(result["text"], "hello from adapter")
        self.assertEqual(result["provider"], "openai_compatible")
        self.assertEqual(result["model"], "gpt-test")
        self.assertEqual(result["approval_request_id"], blocked["request_id"])
        self.assertEqual(len(received), 1)
        self.assertEqual(received[0]["headers"]["Authorization"], "Bearer test-key")
        self.assertEqual(received[0]["payload"]["model"], "gpt-test")

    def test_approved_model_call_rejects_prompt_or_endpoint_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir, openai_compatible_server() as (
            endpoint,
            received,
        ), patch.dict(os.environ, {"HCK_TEST_MODEL_KEY": "test-key"}, clear=False):
            store = SQLitePersistence(Path(tempdir) / "kernel.sqlite")
            ledger = ApprovalLedger(store)
            runtime = ModelRuntime(
                ModelAdapterConfig(
                    provider="openai_compatible",
                    model_name="gpt-test",
                    endpoint=endpoint,
                    api_key_env="HCK_TEST_MODEL_KEY",
                ),
                ledger,
            )
            blocked = runtime.generate("Approved prompt")
            ledger.approve(blocked["request_id"], decided_by="unit-test")

            result = runtime.generate("Different prompt", approval_request_id=blocked["request_id"])

        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "approval_payload_mismatch")
        self.assertFalse(result["network_call_attempted"])
        self.assertEqual(received, [])

    def test_config_loads_model_section_and_environment_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            config_path = Path(tempdir) / "kernel.yaml"
            config_path.write_text(
                "\n".join(
                    [
                        "model:",
                        "  provider: ollama",
                        "  name: llama3.1",
                        "  endpoint: http://127.0.0.1:11434/api/generate",
                        "  timeout_seconds: 11",
                    ]
                ),
                encoding="utf-8",
            )
            config = KernelConfig.load(
                config_path,
                env={"HCK_MODEL_PROVIDER": "openai_compatible", "HCK_MODEL_TIMEOUT_SECONDS": "9"},
                pyproject_path=Path(tempdir) / "missing-pyproject.toml",
            )

        self.assertEqual(config.model_provider, "openai_compatible")
        self.assertEqual(config.model_name, "llama3.1")
        self.assertEqual(config.model_endpoint, "http://127.0.0.1:11434/api/generate")
        self.assertEqual(config.model_timeout_seconds, 9)

    def test_cli_can_run_dry_run_model_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            output_path = Path(tempdir) / "result.json"
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                exit_code = main(
                    [
                        "--demo",
                        "--model-prompt",
                        "Explain the selected goal in one sentence.",
                        "--model-provider",
                        "dry_run",
                        "--db-path",
                        str(Path(tempdir) / "kernel.sqlite"),
                        "--log-path",
                        str(Path(tempdir) / "kernel.jsonl"),
                        "--output-json",
                        str(output_path),
                    ]
                )
            data = json.loads(output_path.read_text(encoding="utf-8"))

        self.assertEqual(exit_code, 0)
        self.assertEqual(data["model_call"]["status"], "dry_run")
        self.assertFalse(data["model_call"]["network_call_attempted"])
        self.assertEqual(data["model_call"]["provider"], "dry_run")
