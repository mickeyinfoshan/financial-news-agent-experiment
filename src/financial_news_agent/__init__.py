"""Financial news agent proof-slice package."""

from financial_news_agent.config import AgentConfig
from financial_news_agent.models import (
    AgentResult,
    AnswerClaim,
    Citation,
    EvidenceItem,
    RunWarning,
    SourceItem,
)
from financial_news_agent.pipeline import run_financial_news_answer

__all__ = [
    "AgentConfig",
    "AgentResult",
    "AnswerClaim",
    "Citation",
    "EvidenceItem",
    "run_financial_news_answer",
    "RunWarning",
    "SourceItem",
]
