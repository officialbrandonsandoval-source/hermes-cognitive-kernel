from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from hermes_cognitive_kernel import HermesConsciousness  # noqa: E402


if __name__ == "__main__":
    kernel = HermesConsciousness()
    result = kernel.run_once(
        {
            "source": "example",
            "message": "new customer request caused timeout error",
            "error_count": 9,
        }
    )
    print(kernel.to_jsonable(result)["selected_goal"])
