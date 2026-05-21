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
class LLMResponse:
    content: str
    provider: str = "unknown"
    model: str = "unknown"
    metadata: dict[str, Any] = field(default_factory=dict)


class LLMProviderError(RuntimeError):
    """Raised when a provider fails before returning a model response."""


class LLMClient(Protocol):
    def generate_json(self, request: LLMRequest) -> LLMResponse:
        """Return a JSON response for the supplied request."""
