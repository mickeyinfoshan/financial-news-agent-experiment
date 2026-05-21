"""OpenAI-compatible LLM client with bounded retry handling."""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

from financial_news_agent.config import LLMConfig
from financial_news_agent.llm.base import LLMProviderError, LLMRequest, LLMResponse, TokenUsage

TRANSIENT_HTTP_STATUSES = {408, 429, 500, 502, 503, 504}
JSON_RESPONSE_FORMAT = {"type": "json_object"}


@dataclass(frozen=True)
class ProviderAttempt:
    index: int
    status_code: int | None = None
    transient: bool = False


class OpenAICompatibleLLMClient:
    """Synchronous `LLMClient` implementation for OpenAI-compatible chat APIs."""

    def __init__(
        self,
        config: LLMConfig,
        *,
        http_client: httpx.Client | None = None,
        sleeper: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.config = config
        self.http_client = http_client
        self.sleeper = sleeper
        self.clock = clock

    def generate_json(self, request: LLMRequest) -> LLMResponse:
        if self.config.provider != "openai_compatible":
            raise self._provider_error(
                f"unsupported LLM provider: {self.config.provider}",
                metadata={"provider": self.config.provider},
            )

        api_key = os.getenv(self.config.api_key_env_var)
        if not api_key:
            raise self._provider_error(
                f"{self.config.api_key_env_var} is not set",
                metadata={"api_key_env_var": self.config.api_key_env_var},
            )

        attempts: list[ProviderAttempt] = []
        started_at = self.clock()
        last_error: LLMProviderError | None = None
        for attempt_index in range(1, self.config.max_retries + 2):
            try:
                response = self._post_chat_completion(request, api_key=api_key)
                attempts.append(
                    ProviderAttempt(
                        index=attempt_index,
                        status_code=response.status_code,
                        transient=response.status_code in TRANSIENT_HTTP_STATUSES,
                    )
                )
                if response.status_code < 400:
                    return self._response_from_payload(
                        response,
                        request=request,
                        started_at=started_at,
                        retry_count=attempt_index - 1,
                        attempts=attempts,
                    )
                if not _is_transient_status(response.status_code):
                    raise self._provider_error(
                        f"LLM provider returned HTTP {response.status_code}",
                        metadata=_failure_metadata(
                            request=request,
                            retry_count=attempt_index - 1,
                            attempts=attempts,
                            latency_seconds=self.clock() - started_at,
                            status_code=response.status_code,
                        ),
                    )
                last_error = self._provider_error(
                    f"LLM provider returned transient HTTP {response.status_code}",
                    metadata=_failure_metadata(
                        request=request,
                        retry_count=attempt_index - 1,
                        attempts=attempts,
                        latency_seconds=self.clock() - started_at,
                        status_code=response.status_code,
                    ),
                )
                if attempt_index > self.config.max_retries:
                    raise last_error
                self.sleeper(_retry_delay(attempt_index, response, self.config))
            except httpx.RequestError as error:
                transient = _is_transient_request_error(error)
                attempts.append(ProviderAttempt(index=attempt_index, transient=transient))
                last_error = self._provider_error(
                    f"LLM provider request failed: {error}",
                    metadata=_failure_metadata(
                        request=request,
                        retry_count=attempt_index - 1,
                        attempts=attempts,
                        latency_seconds=self.clock() - started_at,
                        error_type=type(error).__name__,
                    ),
                )
                if not transient or attempt_index > self.config.max_retries:
                    raise last_error from error
                self.sleeper(_backoff_delay(attempt_index))

        raise last_error or self._provider_error("LLM provider failed unexpectedly")

    def _post_chat_completion(
        self,
        request: LLMRequest,
        *,
        api_key: str,
    ) -> httpx.Response:
        if self.http_client is not None:
            return self.http_client.post(
                _chat_completions_url(self.config),
                headers=_headers(api_key),
                json=_request_payload(request, model=self.config.model),
            )
        with httpx.Client(timeout=self.config.timeout_seconds) as client:
            return client.post(
                _chat_completions_url(self.config),
                headers=_headers(api_key),
                json=_request_payload(request, model=self.config.model),
            )

    def _response_from_payload(
        self,
        response: httpx.Response,
        *,
        request: LLMRequest,
        started_at: float,
        retry_count: int,
        attempts: list[ProviderAttempt],
    ) -> LLMResponse:
        latency_seconds = self.clock() - started_at
        try:
            payload = response.json()
        except ValueError as error:
            raise self._provider_error(
                "LLM provider returned a non-JSON response",
                metadata=_failure_metadata(
                    request=request,
                    retry_count=retry_count,
                    attempts=attempts,
                    latency_seconds=latency_seconds,
                    status_code=response.status_code,
                    error_type=type(error).__name__,
                ),
            ) from error

        if isinstance(payload, dict) and "error" in payload:
            raise self._provider_error(
                "LLM provider returned an error payload",
                metadata=_failure_metadata(
                    request=request,
                    retry_count=retry_count,
                    attempts=attempts,
                    latency_seconds=latency_seconds,
                    status_code=response.status_code,
                    provider_error=payload["error"],
                ),
            )

        try:
            content = _message_content(payload)
        except LLMProviderError as error:
            raise self._provider_error(
                str(error),
                metadata=_failure_metadata(
                    request=request,
                    retry_count=retry_count,
                    attempts=attempts,
                    latency_seconds=latency_seconds,
                    status_code=response.status_code,
                ),
            ) from error
        usage = _token_usage(payload.get("usage") if isinstance(payload, dict) else None)
        metadata = {
            "latency_seconds": round(latency_seconds, 4),
            "latency_target_seconds": self.config.latency_target_seconds,
            "latency_target_exceeded": latency_seconds > self.config.latency_target_seconds,
            "retry_count": retry_count,
            "attempts": [_attempt_metadata(attempt) for attempt in attempts],
            "http_status": response.status_code,
        }
        return LLMResponse(
            content=content,
            provider=self.config.provider,
            model=_payload_model(payload, self.config.model),
            token_usage=usage,
            metadata=metadata,
        )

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


def _request_payload(request: LLMRequest, *, model: str) -> dict[str, Any]:
    return {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "Return only valid JSON matching the requested schema.",
            },
            {"role": "user", "content": request.prompt},
        ],
        "temperature": 0,
        "response_format": JSON_RESPONSE_FORMAT,
    }


def _headers(api_key: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


def _chat_completions_url(config: LLMConfig) -> str:
    base_url = (config.base_url or "https://api.openai.com/v1").rstrip("/")
    return f"{base_url}/chat/completions"


def _message_content(payload: Any) -> str:
    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise LLMProviderError(
            "LLM provider response did not include choices[0].message.content"
        ) from error
    if not isinstance(content, str) or not content.strip():
        raise LLMProviderError("LLM provider response content was empty")
    return content


def _payload_model(payload: Any, fallback: str) -> str:
    if isinstance(payload, dict) and isinstance(payload.get("model"), str):
        return payload["model"]
    return fallback


def _token_usage(value: Any) -> TokenUsage:
    if not isinstance(value, dict):
        return TokenUsage()
    return TokenUsage(
        prompt_tokens=_optional_int(value.get("prompt_tokens")),
        completion_tokens=_optional_int(value.get("completion_tokens")),
        total_tokens=_optional_int(value.get("total_tokens")),
    )


def _optional_int(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    return None


def _is_transient_status(status_code: int) -> bool:
    return status_code in TRANSIENT_HTTP_STATUSES


def _is_transient_request_error(error: httpx.RequestError) -> bool:
    return isinstance(
        error,
        (
            httpx.ConnectError,
            httpx.ConnectTimeout,
            httpx.NetworkError,
            httpx.PoolTimeout,
            httpx.ReadError,
            httpx.ReadTimeout,
        ),
    )


def _retry_delay(attempt_index: int, response: httpx.Response, config: LLMConfig) -> float:
    retry_after = _retry_after_seconds(response)
    if response.status_code == 429 and retry_after is not None:
        if retry_after < config.timeout_seconds:
            return retry_after
    return _backoff_delay(attempt_index)


def _retry_after_seconds(response: httpx.Response) -> float | None:
    value = response.headers.get("Retry-After")
    if value is None:
        return None
    try:
        seconds = float(value)
    except ValueError:
        return None
    if seconds < 0:
        return None
    return seconds


def _backoff_delay(attempt_index: int) -> float:
    return min(0.5 * 2 ** (attempt_index - 1), 4.0)


def _failure_metadata(
    *,
    request: LLMRequest,
    retry_count: int,
    attempts: list[ProviderAttempt],
    latency_seconds: float,
    status_code: int | None = None,
    error_type: str | None = None,
    provider_error: Any = None,
) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "run_id": request.metadata.get("run_id"),
        "retry_count": retry_count,
        "attempts": [_attempt_metadata(attempt) for attempt in attempts],
        "latency_seconds": round(latency_seconds, 4),
    }
    if status_code is not None:
        metadata["http_status"] = status_code
    if error_type is not None:
        metadata["error_type"] = error_type
    if provider_error is not None:
        metadata["provider_error"] = provider_error
    return metadata


def _attempt_metadata(attempt: ProviderAttempt) -> dict[str, Any]:
    return {
        "index": attempt.index,
        "status_code": attempt.status_code,
        "transient": attempt.transient,
    }
