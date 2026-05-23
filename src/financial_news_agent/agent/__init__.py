"""Agentic research loop contracts and trace helpers."""

from financial_news_agent.agent.models import (
    AgentAction,
    AgentActionType,
    AgentObservation,
    AgentTrace,
    ResearchState,
    StopReason,
)
from financial_news_agent.agent.trace import AgentTraceBuilder, metadata_with_agent_trace

__all__ = [
    "AgentAction",
    "AgentActionType",
    "AgentObservation",
    "AgentTrace",
    "AgentTraceBuilder",
    "ResearchState",
    "StopReason",
    "metadata_with_agent_trace",
]
