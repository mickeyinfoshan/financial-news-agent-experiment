"""Repository contracts for persisting final run bundles."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

from financial_news_agent.models import AgentResult


@dataclass(frozen=True)
class RunBundleMetadata:
    as_of_datetime: datetime
    config: dict[str, Any] = field(default_factory=dict)
    evaluation: dict[str, Any] = field(default_factory=dict)
    artifact: dict[str, Any] | None = None


class RunRepository(Protocol):
    def initialize_schema(self) -> None:
        """Create the minimal schema from scratch when needed."""

    def save_run_bundle(self, result: AgentResult, metadata: RunBundleMetadata) -> Path | None:
        """Persist a completed or limited result and optional debug artifact."""

    def load_run_bundle(self, run_id: str) -> AgentResult:
        """Load a previously saved result with evidence, claims, citations, and warnings."""
