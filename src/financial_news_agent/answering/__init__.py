"""Answer generation package."""

from financial_news_agent.answering.base import AnswerGenerationContext, AnswerGenerator
from financial_news_agent.answering.llm import (
    DEFAULT_MAX_ANSWER_CHARS,
    LLMAnswerDraft,
    LLMAnswerGenerator,
    LLMSupportedClaimDraft,
)
from financial_news_agent.answering.template import (
    TEMPLATE_ONLY_PHRASES,
    TemplateAnswerGenerator,
    TimelineEvent,
    build_cited_answer,
    build_limited_answer,
    build_timeline,
    contains_template_only_phrase,
)

__all__ = [
    "AnswerGenerationContext",
    "AnswerGenerator",
    "DEFAULT_MAX_ANSWER_CHARS",
    "LLMAnswerDraft",
    "LLMAnswerGenerator",
    "LLMSupportedClaimDraft",
    "TEMPLATE_ONLY_PHRASES",
    "TemplateAnswerGenerator",
    "TimelineEvent",
    "build_cited_answer",
    "build_limited_answer",
    "build_timeline",
    "contains_template_only_phrase",
]
