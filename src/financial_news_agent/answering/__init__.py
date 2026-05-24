"""Answer generation package."""

from financial_news_agent.answering.base import AnswerGenerationContext, AnswerGenerator
from financial_news_agent.answering.degradation import (
    DEGRADED_WARNING_CODE,
    DegradingAnswerGenerator,
    ProviderFailureState,
)
from financial_news_agent.answering.llm import (
    LLMAnswerDraft,
    LLMAnswerGenerator,
    LLMSupportedClaimDraft,
)
from financial_news_agent.answering.prompts import (
    DEFAULT_MAX_EVIDENCE_CHARS,
    DEFAULT_MAX_EXCERPT_CHARS,
    DEFAULT_PROMPT_VERSION,
    EvidenceScore,
    PromptBuilderConfig,
    PromptBuildResult,
    build_llm_prompt,
    capped_excerpt,
    rank_evidence,
)
from financial_news_agent.answering.template import (
    TEMPLATE_ONLY_PHRASES,
    TemplateAnswerGenerator,
    TimelineEvent,
    build_cited_answer,
    build_limited_answer,
    build_partial_limited_answer,
    build_safe_investment_context_answer,
    build_timeline,
    contains_template_only_phrase,
)

__all__ = [
    "AnswerGenerationContext",
    "AnswerGenerator",
    "DEFAULT_MAX_EVIDENCE_CHARS",
    "DEFAULT_MAX_EXCERPT_CHARS",
    "DEFAULT_PROMPT_VERSION",
    "DEGRADED_WARNING_CODE",
    "DegradingAnswerGenerator",
    "EvidenceScore",
    "LLMAnswerDraft",
    "LLMAnswerGenerator",
    "LLMSupportedClaimDraft",
    "ProviderFailureState",
    "PromptBuilderConfig",
    "PromptBuildResult",
    "TEMPLATE_ONLY_PHRASES",
    "TemplateAnswerGenerator",
    "TimelineEvent",
    "build_cited_answer",
    "build_limited_answer",
    "build_partial_limited_answer",
    "build_safe_investment_context_answer",
    "build_llm_prompt",
    "build_timeline",
    "capped_excerpt",
    "contains_template_only_phrase",
    "rank_evidence",
]
