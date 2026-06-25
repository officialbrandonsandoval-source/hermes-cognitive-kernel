"""Truth-bounded model adapter runtime.

This module is the boundary between the cognitive kernel and real model calls.
Default behavior is a dry run. Cloud or remote model calls are approval-gated
and never execute just because a provider name was configured.
"""

from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.parse import urlparse

from .approval import ApprovalLedger, ApprovalRequest
from .models import to_jsonable
from .observability import StructuredLogger


SUPPORTED_MODEL_PROVIDERS = {"dry_run", "ollama", "openai_compatible"}
DEFAULT_OLLAMA_ENDPOINT = "http://127.0.0.1:11434/api/generate"


@dataclass(frozen=True)
class ModelAdapterConfig:
    """Safe public configuration for a model adapter."""

    provider: str = "dry_run"
    model_name: str = "kernel-dry-run"
    endpoint: str = ""
    api_key_env: str = ""
    timeout_seconds: int = 30

    @classmethod
    def from_kernel_config(cls, config: Any) -> "ModelAdapterConfig":
        return cls(
            provider=str(getattr(config, "model_provider", cls.provider)),
            model_name=str(getattr(config, "model_name", cls.model_name)),
            endpoint=str(getattr(config, "model_endpoint", cls.endpoint)),
            api_key_env=str(getattr(config, "model_api_key_env", cls.api_key_env)),
            timeout_seconds=int(getattr(config, "model_timeout_seconds", cls.timeout_seconds)),
        ).normalized()

    def normalized(self) -> "ModelAdapterConfig":
        provider = self.provider.strip().lower().replace("-", "_")
        if provider not in SUPPORTED_MODEL_PROVIDERS:
            raise ValueError(
                f"unsupported model provider: {self.provider}. "
                f"Supported providers: {', '.join(sorted(SUPPORTED_MODEL_PROVIDERS))}"
            )
        endpoint = self.endpoint.strip()
        if provider == "ollama" and endpoint == "":
            endpoint = DEFAULT_OLLAMA_ENDPOINT
        return ModelAdapterConfig(
            provider=provider,
            model_name=self.model_name.strip() or "kernel-dry-run",
            endpoint=endpoint,
            api_key_env=self.api_key_env.strip(),
            timeout_seconds=max(1, int(self.timeout_seconds)),
        )

    def public_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model_name": self.model_name,
            "endpoint": self.endpoint,
            "api_key_env": self.api_key_env or None,
            "timeout_seconds": self.timeout_seconds,
        }


class ModelRuntime:
    """Approval-aware model call runtime."""

    def __init__(
        self,
        config: ModelAdapterConfig,
        approval_ledger: ApprovalLedger,
        logger: StructuredLogger | None = None,
        *,
        env: Mapping[str, str] | None = None,
    ) -> None:
        self.config = config.normalized()
        self.approval_ledger = approval_ledger
        self.logger = logger
        self.env = env if env is not None else os.environ

    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str = "",
        approval_request_id: str | None = None,
    ) -> dict[str, Any]:
        prompt = str(prompt)
        system_prompt = str(system_prompt)
        if self.config.provider == "dry_run":
            result = DryRunModelAdapter(self.config).generate(prompt, system_prompt=system_prompt)
            self._emit("model_call_dry_run", result)
            return result

        if self._requires_approval() and approval_request_id is None:
            request = self.request_model_call(prompt, system_prompt=system_prompt)
            result = {
                "status": "blocked",
                "reason": "approval_required",
                "request_id": request.request_id,
                "approval_request_id": request.request_id,
                "provider": self.config.provider,
                "model": self.config.model_name,
                "network_call_attempted": False,
                "boundary": "approval_required_before_model_call",
            }
            self._emit("model_call_blocked", result, level="WARNING")
            return result

        if approval_request_id is not None:
            approval_check = self._validate_approval(
                approval_request_id,
                prompt=prompt,
                system_prompt=system_prompt,
            )
            if approval_check["status"] != "approved":
                result = {
                    "status": "blocked",
                    "reason": approval_check["reason"],
                    "request_id": approval_request_id,
                    "approval_request_id": approval_request_id,
                    "provider": self.config.provider,
                    "model": self.config.model_name,
                    "network_call_attempted": False,
                    "boundary": "approval_validation_failed",
                }
                self._emit("model_call_blocked", result, level="WARNING")
                return result

        result = self._adapter().generate(prompt, system_prompt=system_prompt, env=self.env)
        result["approval_request_id"] = approval_request_id
        self._emit("model_call_executed", result, level="ERROR" if result["status"] == "error" else "INFO")
        return result

    def request_model_call(self, prompt: str, *, system_prompt: str = "") -> ApprovalRequest:
        payload = self._approval_payload(prompt, system_prompt=system_prompt)
        return self.approval_ledger.request_approval(
            action_type=f"external_action:model_call:{self.config.provider}",
            summary=f"Approve {self.config.provider} model call to {self.config.model_name}",
            payload=payload,
            risk="high" if self.config.provider == "openai_compatible" else "medium",
        )

    def _requires_approval(self) -> bool:
        if self.config.provider == "openai_compatible":
            return True
        if self.config.provider == "ollama":
            return not is_loopback_endpoint(self.config.endpoint)
        return False

    def _approval_payload(self, prompt: str, *, system_prompt: str = "") -> dict[str, Any]:
        return {
            "provider": self.config.provider,
            "model_name": self.config.model_name,
            "endpoint": self.config.endpoint,
            "api_key_env": self.config.api_key_env or None,
            "prompt_sha256": sha256_text(prompt),
            "prompt_length": len(prompt),
            "system_prompt_sha256": sha256_text(system_prompt) if system_prompt else None,
            "system_prompt_length": len(system_prompt),
            "stores_prompt_text": False,
        }

    def _validate_approval(
        self,
        request_id: str,
        *,
        prompt: str,
        system_prompt: str = "",
    ) -> dict[str, str]:
        try:
            request = self.approval_ledger.persistence.approval_request(request_id)
        except KeyError:
            return {"status": "blocked", "reason": "approval_request_not_found"}
        if request["status"] != "approved":
            return {"status": "blocked", "reason": "approval_required"}
        expected_action = f"external_action:model_call:{self.config.provider}"
        if request["action_type"] != expected_action:
            return {"status": "blocked", "reason": "approval_action_mismatch"}
        expected_payload = self._approval_payload(prompt, system_prompt=system_prompt)
        stored_payload = request["payload"]
        comparable_keys = (
            "provider",
            "model_name",
            "endpoint",
            "api_key_env",
            "prompt_sha256",
            "system_prompt_sha256",
        )
        for key in comparable_keys:
            if stored_payload.get(key) != expected_payload.get(key):
                return {"status": "blocked", "reason": "approval_payload_mismatch"}
        return {"status": "approved", "reason": "approved"}

    def _adapter(self) -> "BaseModelAdapter":
        if self.config.provider == "ollama":
            return OllamaAdapter(self.config)
        if self.config.provider == "openai_compatible":
            return OpenAICompatibleAdapter(self.config)
        return DryRunModelAdapter(self.config)

    def _emit(self, event_type: str, payload: dict[str, Any], *, level: str = "INFO") -> None:
        if self.logger is not None:
            self.logger.emit(event_type, to_jsonable(payload), level=level)


class BaseModelAdapter:
    def __init__(self, config: ModelAdapterConfig) -> None:
        self.config = config

    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str = "",
        env: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        raise NotImplementedError

    def _base_result(self, *, status: str, network_call_attempted: bool) -> dict[str, Any]:
        return {
            "status": status,
            "provider": self.config.provider,
            "model": self.config.model_name,
            "endpoint": self.config.endpoint or None,
            "network_call_attempted": network_call_attempted,
        }


class DryRunModelAdapter(BaseModelAdapter):
    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str = "",
        env: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        result = self._base_result(status="dry_run", network_call_attempted=False)
        result.update(
            {
                "text": (
                    "No external model call was made. "
                    "This dry-run adapter records the requested prompt boundary only."
                ),
                "prompt_sha256": sha256_text(prompt),
                "system_prompt_sha256": sha256_text(system_prompt) if system_prompt else None,
                "approval_request_id": None,
                "boundary": "truth_bounded_dry_run",
            }
        )
        return result


class OllamaAdapter(BaseModelAdapter):
    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str = "",
        env: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        body = {
            "model": self.config.model_name,
            "prompt": _join_prompt(system_prompt, prompt),
            "stream": False,
        }
        response = _post_json(self.config.endpoint, body, timeout_seconds=self.config.timeout_seconds)
        if response["status"] == "error":
            response.update(self._base_result(status="error", network_call_attempted=response["network_call_attempted"]))
            return response
        text = str(response["json"].get("response", ""))
        result = self._base_result(status="executed", network_call_attempted=True)
        result.update(
            {
                "text": text,
                "usage": response["json"].get("usage"),
                "boundary": "local_model_adapter",
            }
        )
        return result


class OpenAICompatibleAdapter(BaseModelAdapter):
    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str = "",
        env: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        env = env if env is not None else os.environ
        headers = {"Content-Type": "application/json"}
        if self.config.api_key_env:
            api_key = env.get(self.config.api_key_env, "")
            if not api_key:
                result = self._base_result(status="error", network_call_attempted=False)
                result.update(
                    {
                        "reason": "missing_api_key_env",
                        "api_key_env": self.config.api_key_env,
                        "text": "",
                        "boundary": "credential_required_before_model_call",
                    }
                )
                return result
            headers["Authorization"] = f"Bearer {api_key}"
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        body = {
            "model": self.config.model_name,
            "messages": messages,
            "temperature": 0,
        }
        response = _post_json(
            self.config.endpoint,
            body,
            headers=headers,
            timeout_seconds=self.config.timeout_seconds,
        )
        if response["status"] == "error":
            response.update(self._base_result(status="error", network_call_attempted=response["network_call_attempted"]))
            return response
        text = _extract_openai_compatible_text(response["json"])
        result = self._base_result(status="executed", network_call_attempted=True)
        result.update(
            {
                "text": text,
                "usage": response["json"].get("usage"),
                "boundary": "approval_gated_model_adapter",
            }
        )
        return result


def _post_json(
    endpoint: str,
    body: dict[str, Any],
    *,
    headers: dict[str, str] | None = None,
    timeout_seconds: int = 30,
) -> dict[str, Any]:
    if not endpoint:
        return {
            "status": "error",
            "reason": "missing_endpoint",
            "network_call_attempted": False,
            "text": "",
        }
    encoded = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=encoded,
        method="POST",
        headers=headers or {"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:  # noqa: S310 - configured adapter boundary
            response_body = response.read().decode("utf-8")
            return {
                "status": "ok",
                "json": json.loads(response_body) if response_body else {},
                "network_call_attempted": True,
            }
    except urllib.error.HTTPError as exc:
        body_text = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        return {
            "status": "error",
            "reason": "http_error",
            "http_status": exc.code,
            "error": body_text[:500],
            "network_call_attempted": True,
            "text": "",
        }
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {
            "status": "error",
            "reason": exc.__class__.__name__,
            "error": str(exc)[:500],
            "network_call_attempted": True,
            "text": "",
        }


def _extract_openai_compatible_text(payload: dict[str, Any]) -> str:
    choices = payload.get("choices") or []
    if not choices:
        return ""
    first = choices[0]
    if isinstance(first, Mapping):
        message = first.get("message")
        if isinstance(message, Mapping):
            return str(message.get("content", ""))
        return str(first.get("text", ""))
    return ""


def _join_prompt(system_prompt: str, prompt: str) -> str:
    if system_prompt:
        return f"System:\n{system_prompt}\n\nUser:\n{prompt}"
    return prompt


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def is_loopback_endpoint(endpoint: str) -> bool:
    parsed = urlparse(endpoint)
    host = (parsed.hostname or "").lower()
    if host == "localhost" or host == "::1":
        return True
    if host.startswith("127."):
        return True
    return False
