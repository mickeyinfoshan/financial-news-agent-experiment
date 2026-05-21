"""OpenAI SDK-backed LLM client."""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from typing import Any

from openai import APIConnectionError, APIError, APIStatusError, APITimeoutError, OpenAI

from financial_news_agent.config import LLMConfig
from financial_news_agent.llm.base import LLMProviderError, LLMRequest, LLMResponse, TokenUsage

JSON_RESPONSE_FORMAT = {"type": "json_object"}


class OpenAILLMClient:
    """Synchronous `LLMClient` implementation using the official OpenAI SDK."""

    def __init__(
        self,
        config: LLMConfig,
        *,
        sdk_client: Any | None = None,
        client_factory: Callable[..., Any] = OpenAI,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.config = config
        self.sdk_client = sdk_client
        self.client_factory = client_factory
        self.clock = clock

    def generate_json(self, request: LLMRequest) -> LLMResponse:
        if self.config.provider != "openai":
            raise self._provider_error(
                f"unsupported LLM provider: {self.config.provider}",
                metadata={"provider": self.config.provider},
            )

        started_at = self.clock()
        try:
            completion = self._client().chat.completions.create(
                model=self.config.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Return only valid JSON matching the requested schema.",
                    },
                    {"role": "user", "content": request.prompt},
                ],
                temperature=0,
                response_format=JSON_RESPONSE_FORMAT,
            )
        except (APIConnectionError, APITimeoutError, APIStatusError, APIError) as error:
            raise self._provider_error(
                f"OpenAI SDK request failed: {error}",
                metadata=_error_metadata(
                    request=request,
                    error=error,
                    latency_seconds=self.clock() - started_at,
                    max_retries=self.config.max_retries,
                ),
            ) from error

        latency_seconds = self.clock() - started_at
        try:
            content = _message_content(completion)
        except LLMProviderError as error:
            raise self._provider_error(
                str(error),
                metadata={
                    "run_id": request.metadata.get("run_id"),
                    "latency_seconds": round(latency_seconds, 4),
                    "sdk_max_retries": self.config.max_retries,
                    "request_id": _request_id(completion),
                    "completion_id": getattr(completion, "id", None),
                },
            ) from error
        return LLMResponse(
            content=content,
            provider=self.config.provider,
            model=_completion_model(completion, self.config.model),
            token_usage=_token_usage(getattr(completion, "usage", None)),
            metadata={
                "latency_seconds": round(latency_seconds, 4),
                "latency_target_seconds": self.config.latency_target_seconds,
                "latency_target_exceeded": latency_seconds
                > self.config.latency_target_seconds,
                "retry_count": None,
                "sdk_max_retries": self.config.max_retries,
                "request_id": _request_id(completion),
                "completion_id": getattr(completion, "id", None),
            },
        )

    def _client(self) -> Any:
        if self.sdk_client is not None:
            return self.sdk_client

        api_key = os.getenv(self.config.api_key_env_var)
        if not api_key:
            raise self._provider_error(
                f"{self.config.api_key_env_var} is not set",
                metadata={"api_key_env_var": self.config.api_key_env_var},
            )

        self.sdk_client = self.client_factory(
            api_key=api_key,
            base_url=self.config.base_url,
            timeout=self.config.timeout_seconds,
            max_retries=self.config.max_retries,
        )
        return self.sdk_client

    def _provider_error(
        self,
        message: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> LLMProviderError:
        return LLMProviderError(
            message,
            provider=self.config.provider,
            model=self.config.model,
            metadata=metadata,
        )


def _message_content(completion: Any) -> str:
    try:
        content = completion.choices[0].message.content
    except (AttributeError, IndexError, TypeError) as error:
        raise LLMProviderError(
            "OpenAI SDK response did not include choices[0].message.content"
        ) from error
    if not isinstance(content, str) or not content.strip():
        raise LLMProviderError("OpenAI SDK response content was empty")
    return content


def _completion_model(completion: Any, fallback: str) -> str:
    model = getattr(completion, "model", None)
    if isinstance(model, str):
        return model
    return fallback


def _token_usage(usage: Any) -> TokenUsage:
    if usage is None:
        return TokenUsage()
    return TokenUsage(
        prompt_tokens=_optional_int(getattr(usage, "prompt_tokens", None)),
        completion_tokens=_optional_int(getattr(usage, "completion_tokens", None)),
        total_tokens=_optional_int(getattr(usage, "total_tokens", None)),
    )


def _optional_int(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    return None


def _request_id(completion: Any) -> str | None:
    request_id = getattr(completion, "_request_id", None)
    if isinstance(request_id, str):
        return request_id
    return None


def _error_metadata(
    *,
    request: LLMRequest,
    error: APIError,
    latency_seconds: float,
    max_retries: int,
) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "run_id": request.metadata.get("run_id"),
        "latency_seconds": round(latency_seconds, 4),
        "sdk_max_retries": max_retries,
        "error_type": type(error).__name__,
    }
    status_code = getattr(error, "status_code", None)
    if isinstance(status_code, int):
        metadata["http_status"] = status_code
    request_id = getattr(error, "request_id", None)
    if isinstance(request_id, str):
        metadata["request_id"] = request_id
    return metadata
