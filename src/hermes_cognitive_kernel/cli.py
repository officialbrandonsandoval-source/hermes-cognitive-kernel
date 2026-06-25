"""Command-line entrypoint for Hermes Cognitive Kernel."""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from .config import KernelConfig
from .controller import HermesConsciousness
from .models import to_jsonable
from .model_adapters import ModelAdapterConfig, ModelRuntime
from .perception import PerceptionRuntime
from .visual_demo import VisualDemoRenderer


def parse_signal(values: list[str]) -> dict[str, Any]:
    signals: dict[str, Any] = {}
    for raw in values:
        if "=" not in raw:
            signals[raw] = True
            continue
        key, value = raw.split("=", 1)
        signals[key] = coerce_value(value)
    return signals


def coerce_value(value: str) -> Any:
    lowered = value.lower()
    if lowered in {"true", "false"}:
        return lowered == "true"
    try:
        if "." in value:
            return float(value)
        return int(value)
    except ValueError:
        return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the Hermes Cognitive Kernel once.")
    parser.add_argument("--config", help="Optional kernel config file: .yaml, .json, or .toml.")
    parser.add_argument("--demo", action="store_true", help="Run a built-in demo observation.")
    parser.add_argument(
        "--signal",
        action="append",
        default=[],
        help="Observation signal as key=value. May be provided multiple times.",
    )
    parser.add_argument("--db-path", help="SQLite runtime database path.")
    parser.add_argument("--log-path", help="Structured JSONL runtime log path.")
    parser.add_argument(
        "--persistence-summary",
        action="store_true",
        help="Include table counts after the run.",
    )
    parser.add_argument("--visual-demo", action="store_true", help="Generate an animated HTML visual demo.")
    parser.add_argument("--demo-mode", choices=["standard", "advanced"], help="Visual demo mode.")
    parser.add_argument("--demo-duration", type=int, help="Visual demo duration in seconds.")
    parser.add_argument("--visual-output-dir", help="Directory for generated visual demo HTML.")
    parser.add_argument("--model-prompt", help="Prompt to send through the configured model adapter boundary.")
    parser.add_argument(
        "--model-provider",
        choices=["dry_run", "ollama", "openai_compatible"],
        help="Model adapter provider. Default is dry_run.",
    )
    parser.add_argument("--model-name", help="Model name for the adapter.")
    parser.add_argument("--model-endpoint", help="HTTP endpoint for ollama or OpenAI-compatible adapters.")
    parser.add_argument("--model-api-key-env", help="Environment variable name containing the model API key.")
    parser.add_argument("--model-timeout", type=int, help="Model HTTP timeout in seconds.")
    parser.add_argument(
        "--model-approval-request-id",
        help="Approved request ID required before governed remote/cloud model calls execute.",
    )
    parser.add_argument(
        "--visual-recognition",
        action="store_true",
        help="Record a governed request for visual recognition; does not start camera capture.",
    )
    parser.add_argument(
        "--facial-recognition",
        action="store_true",
        help="Record a governed biometric request; does not identify faces or start capture.",
    )
    parser.add_argument(
        "--eye-tracking",
        action="store_true",
        help="Record a governed eye-tracking request; does not start gaze capture.",
    )
    parser.add_argument(
        "--emotional-tracking",
        action="store_true",
        help="Record an unsupported sensitive-inference request; does not infer emotions.",
    )
    parser.add_argument("--show-config", action="store_true", help="Include effective config in JSON output.")
    parser.add_argument("--output-json", help="Also write the JSON command result to this file.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    loaded = KernelConfig.load(config_path=args.config)
    effective = replace(
        loaded,
        persistence_path=args.db_path or loaded.persistence_path,
        log_path=args.log_path or loaded.log_path,
        visual_demo_dir=args.visual_output_dir or loaded.visual_demo_dir,
        demo_mode=args.demo_mode or loaded.demo_mode,
        demo_duration=args.demo_duration if args.demo_duration is not None else loaded.demo_duration,
        model_provider=args.model_provider or loaded.model_provider,
        model_name=args.model_name or loaded.model_name,
        model_endpoint=args.model_endpoint or loaded.model_endpoint,
        model_api_key_env=args.model_api_key_env or loaded.model_api_key_env,
        model_timeout_seconds=args.model_timeout
        if args.model_timeout is not None
        else loaded.model_timeout_seconds,
    )

    signals = parse_signal(args.signal)
    if args.demo or not signals:
        signals |= {
            "source": "demo",
            "message": "new error spike in worker logs from a customer request",
            "error_count": 7,
        }

    kernel = HermesConsciousness(config=effective)
    result = kernel.run_once(signals)
    perception_request = {
        "visual_recognition": args.visual_recognition,
        "facial_recognition": args.facial_recognition,
        "eye_tracking": args.eye_tracking,
        "emotional_tracking": args.emotional_tracking,
    }
    if any(perception_request.values()):
        result["perception"] = PerceptionRuntime(
            kernel.approval_ledger,
            kernel.structured_logger,
        ).prepare(perception_request)
    if args.model_prompt:
        result["model_call"] = ModelRuntime(
            ModelAdapterConfig.from_kernel_config(effective),
            kernel.approval_ledger,
            kernel.structured_logger,
        ).generate(
            args.model_prompt,
            approval_request_id=args.model_approval_request_id,
        )
    if args.persistence_summary:
        result["persistence_summary"] = kernel.persistence_summary()
    if args.visual_demo:
        result["visual_demo"] = VisualDemoRenderer(effective.visual_demo_dir).render(
            result,
            mode=effective.demo_mode,
            duration_seconds=effective.demo_duration,
        )
    if args.show_config:
        result["config"] = effective.as_dict()

    payload = json.dumps(to_jsonable(result), indent=2, sort_keys=True)
    if args.output_json:
        output_path = Path(args.output_json).expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
