"""Answer generation package."""

from financial_news_agent.answering.base import AnswerGenerationContext, AnswerGenerator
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
    "TEMPLATE_ONLY_PHRASES",
    "TemplateAnswerGenerator",
    "TimelineEvent",
    "build_cited_answer",
    "build_limited_answer",
    "build_timeline",
    "contains_template_only_phrase",
]
