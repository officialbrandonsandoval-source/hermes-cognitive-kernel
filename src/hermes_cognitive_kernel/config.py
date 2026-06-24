"""Configuration loading for the Hermes Cognitive Kernel."""

from __future__ import annotations

import json
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


@dataclass(frozen=True)
class KernelConfig:
    """Runtime configuration with file, pyproject, and environment overrides."""

    agent_id: str = "hermes-cognitive-kernel"
    persistence_path: str = ".runtime/kernel.sqlite"
    log_path: str = ".runtime/kernel.jsonl"
    visual_demo_dir: str = ".runtime/visuals"
    demo_mode: str = "standard"
    demo_duration: int = 30

    @classmethod
    def load(
        cls,
        config_path: str | Path | None = None,
        *,
        env: Mapping[str, str] | None = None,
        pyproject_path: str | Path | None = None,
    ) -> "KernelConfig":
        env = env if env is not None else os.environ
        data: dict[str, Any] = {}

        pyproject = Path(pyproject_path) if pyproject_path is not None else Path.cwd() / "pyproject.toml"
        if pyproject.exists():
            data.update(_load_pyproject_config(pyproject))

        resolved_config = _discover_config_path(config_path)
        if resolved_config is not None:
            data.update(_load_config_file(resolved_config))

        data = _normalize_config(data)
        data.update(_env_overrides(env))
        return cls(
            agent_id=str(data.get("agent_id", cls.agent_id)),
            persistence_path=str(data.get("persistence_path", cls.persistence_path)),
            log_path=str(data.get("log_path", cls.log_path)),
            visual_demo_dir=str(data.get("visual_demo_dir", cls.visual_demo_dir)),
            demo_mode=str(data.get("demo_mode", cls.demo_mode)),
            demo_duration=int(data.get("demo_duration", cls.demo_duration)),
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "persistence_path": self.persistence_path,
            "log_path": self.log_path,
            "visual_demo_dir": self.visual_demo_dir,
            "demo_mode": self.demo_mode,
            "demo_duration": self.demo_duration,
        }


def _discover_config_path(config_path: str | Path | None) -> Path | None:
    if config_path is not None:
        path = Path(config_path).expanduser()
        if not path.exists():
            raise FileNotFoundError(f"config file not found: {path}")
        return path
    for candidate in ("kernel.yaml", "kernel.yml", "kernel.json", "kernel.toml"):
        path = Path.cwd() / candidate
        if path.exists():
            return path
    return None


def _load_pyproject_config(path: Path) -> dict[str, Any]:
    with path.open("rb") as handle:
        pyproject = tomllib.load(handle)
    tool = pyproject.get("tool", {})
    return dict(tool.get("hermes-cognitive-kernel") or tool.get("hermes_cognitive_kernel") or {})


def _load_config_file(path: Path) -> dict[str, Any]:
    suffix = path.suffix.lower()
    text = path.read_text(encoding="utf-8")
    if suffix == ".json":
        return json.loads(text)
    if suffix == ".toml":
        with path.open("rb") as handle:
            return tomllib.load(handle)
    if suffix in {".yaml", ".yml"}:
        return _parse_simple_yaml(text)
    raise ValueError(f"unsupported config format: {path.suffix}")


def _parse_simple_yaml(text: str) -> dict[str, Any]:
    """Parse the small YAML subset this project documents.

    Supports flat keys and one nested level such as:

    runtime:
      persistence_path: .runtime/kernel.sqlite
    """
    root: dict[str, Any] = {}
    current_section: dict[str, Any] | None = None
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()
        if ":" not in stripped:
            raise ValueError(f"invalid config line: {raw_line}")
        key, raw_value = stripped.split(":", 1)
        key = key.strip()
        raw_value = raw_value.strip()
        if indent == 0:
            if raw_value == "":
                root[key] = {}
                current_section = root[key]
            else:
                root[key] = _parse_scalar(raw_value)
                current_section = None
        else:
            if current_section is None:
                raise ValueError(f"nested config key has no section: {raw_line}")
            current_section[key] = _parse_scalar(raw_value)
    return root


def _parse_scalar(value: str) -> Any:
    value = value.strip().strip('"').strip("'")
    lowered = value.lower()
    if lowered in {"true", "false"}:
        return lowered == "true"
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        return value


def _normalize_config(raw: Mapping[str, Any]) -> dict[str, Any]:
    runtime = _dict(raw.get("runtime"))
    visual = _dict(raw.get("visual"))
    normalized = {
        "agent_id": raw.get("agent_id") or _dict(raw.get("kernel")).get("agent_id"),
        "persistence_path": raw.get("persistence_path")
        or raw.get("db_path")
        or runtime.get("persistence_path")
        or runtime.get("db_path"),
        "log_path": raw.get("log_path") or runtime.get("log_path"),
        "visual_demo_dir": raw.get("visual_demo_dir")
        or raw.get("visual_output_dir")
        or visual.get("demo_dir")
        or visual.get("visual_demo_dir")
        or visual.get("output_dir"),
        "demo_mode": raw.get("demo_mode") or visual.get("demo_mode") or visual.get("mode"),
        "demo_duration": raw.get("demo_duration")
        or visual.get("demo_duration")
        or visual.get("duration"),
    }
    return {key: value for key, value in normalized.items() if value is not None}


def _env_overrides(env: Mapping[str, str]) -> dict[str, Any]:
    mapping = {
        "HCK_AGENT_ID": "agent_id",
        "HCK_DB_PATH": "persistence_path",
        "HCK_PERSISTENCE_PATH": "persistence_path",
        "HCK_LOG_PATH": "log_path",
        "HCK_VISUAL_DEMO_DIR": "visual_demo_dir",
        "HCK_VISUAL_OUTPUT_DIR": "visual_demo_dir",
        "HCK_DEMO_MODE": "demo_mode",
        "HCK_DEMO_DURATION": "demo_duration",
    }
    overrides: dict[str, Any] = {}
    for env_key, config_key in mapping.items():
        if env_key in env and env[env_key] != "":
            overrides[config_key] = _parse_scalar(env[env_key])
    return overrides


def _dict(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}
