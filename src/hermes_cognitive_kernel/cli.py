"""Command-line entrypoint for Hermes Cognitive Kernel."""

from __future__ import annotations

import argparse
import json
from typing import Any

from .controller import HermesConsciousness
from .models import to_jsonable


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Hermes Cognitive Kernel once.")
    parser.add_argument("--demo", action="store_true", help="Run a built-in demo observation.")
    parser.add_argument(
        "--signal",
        action="append",
        default=[],
        help="Observation signal as key=value. May be provided multiple times.",
    )
    args = parser.parse_args(argv)

    signals = parse_signal(args.signal)
    if args.demo or not signals:
        signals |= {
            "source": "demo",
            "message": "new error spike in worker logs from a customer request",
            "error_count": 7,
        }

    kernel = HermesConsciousness()
    result = kernel.run_once(signals)
    print(json.dumps(to_jsonable(result), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
