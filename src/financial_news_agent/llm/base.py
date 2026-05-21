"""LLM client contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class LLMRequest:
    question: str
    prompt: str
    evidence_ids: tuple[str, ...]
    max_answer_chars: int
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TokenUsage:
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


@dataclass(frozen=True)
class LLMResponse:
    content: str
    provider: str = "unknown"
    model: str = "unknown"
    token_usage: TokenUsage = field(default_factory=TokenUsage)
    metadata: dict[str, Any] = field(default_factory=dict)


class LLMProviderError(RuntimeError):
    """Raised when a provider fails before returning a model response."""

    def __init__(
        self,
        message: str,
        *,
        provider: str | None = None,
        model: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.provider = provider
        self.model = model
        self.metadata = metadata or {}


class LLMClient(Protocol):
    def generate_json(self, request: LLMRequest) -> LLMResponse:
        """Return a JSON response for the supplied request."""
