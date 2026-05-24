"""LLM-backed minimal question planner."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from financial_news_agent.llm import LLMClient, LLMProviderError, LLMRequest
from financial_news_agent.models import RunWarning
from financial_news_agent.planning.models import QuestionPlan
from financial_news_agent.planning.prompts import (
    PLANNER_PROMPT_VERSION,
    build_question_planning_prompt,
)

MIN_PLAN_DAYS = 1
MAX_PLAN_DAYS = 365
MAX_MINIMUM_EVIDENCE_COUNT = 20

CJK_QUERY_NOISE_TERMS = (
    "最近一个月",
    "过去一个月",
    "近一个月",
    "一个月",
    "最近",
    "发生了什么",
    "发生什么",
    "为什么",
    "怎么看",
    "如何",
    "什么",
    "发生",
)
CJK_FINANCIAL_SUFFIXES = ("板块", "行业", "公司", "股票", "个股")
CJK_MARKET_PREFIXES = ("港股", "美股", "沪深", "中国")


class QuestionPlanningError(RuntimeError):
    """Raised when the LLM planner cannot produce an executable plan."""

    def __init__(
        self,
        message: str,
        *,
        warning: RunWarning,
    ) -> None:
        super().__init__(message)
        self.warning = warning


class PlannerDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    entity_name: str = Field(min_length=1)
    tickers: list[str] = Field(default_factory=list)
    search_query: str = Field(min_length=1)
    days: int = Field(ge=MIN_PLAN_DAYS, le=MAX_PLAN_DAYS)
    minimum_evidence_count: int = Field(ge=1, le=MAX_MINIMUM_EVIDENCE_COUNT)
    needs_market_data: bool
    requires_investment_advice_guard: bool
    alternate_search_terms: list[str] = Field(default_factory=list)
    representative_entities: list[str] = Field(default_factory=list)
    representative_tickers: list[str] = Field(default_factory=list)

    @field_validator("entity_name", "search_query")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped

    @field_validator("tickers")
    @classmethod
    def normalize_tickers(cls, value: list[str]) -> list[str]:
        normalized = [ticker.strip().upper() for ticker in value if ticker.strip()]
        if len(set(normalized)) != len(normalized):
            raise ValueError("tickers must be unique")
        return normalized

    @field_validator("alternate_search_terms", "representative_entities")
    @classmethod
    def normalize_unique_text_list(cls, value: list[str]) -> list[str]:
        normalized = [item.strip() for item in value if item.strip()]
        if len(set(normalized)) != len(normalized):
            raise ValueError("values must be unique")
        return normalized

    @field_validator("representative_tickers")
    @classmethod
    def normalize_representative_tickers(cls, value: list[str]) -> list[str]:
        normalized = [ticker.strip().upper() for ticker in value if ticker.strip()]
        if len(set(normalized)) != len(normalized):
            raise ValueError("representative_tickers must be unique")
        return normalized

    @classmethod
    def from_json(cls, content: str) -> Self:
        payload = json.loads(content)
        if isinstance(payload, dict) and "error" in payload:
            raise LLMProviderError(str(payload["error"]))
        return cls.model_validate(payload)

    def to_plan(self) -> QuestionPlan:
        planning_warnings = []
        needs_market_data = self.needs_market_data
        if needs_market_data and not self.tickers:
            needs_market_data = False
            planning_warnings.append(
                RunWarning(
                    code="planning_market_data_without_ticker_downgraded",
                    message=(
                        "The LLM question plan requested market data without a "
                        "planned ticker or supported instrument; market-data retrieval "
                        "was skipped."
                    ),
                    retryable=False,
                    metadata={
                        "entity_name": self.entity_name,
                        "search_query": self.search_query,
                    },
                )
            )
        return QuestionPlan(
            entity_name=self.entity_name,
            tickers=list(self.tickers),
            search_query=self.search_query,
            days=self.days,
            minimum_evidence_count=self.minimum_evidence_count,
            needs_market_data=needs_market_data,
            requires_investment_advice_guard=self.requires_investment_advice_guard,
            planning_warnings=planning_warnings,
            alternate_search_terms=list(self.alternate_search_terms),
            representative_entities=list(self.representative_entities),
            representative_tickers=list(self.representative_tickers),
        )


class LLMQuestionPlanner:
    """Plan a question through a strict minimal JSON contract."""

    def __init__(self, client: LLMClient) -> None:
        self.client = client

    async def plan(self, question: str, *, as_of: datetime) -> QuestionPlan:
        stripped_question = question.strip()
        if not stripped_question:
            raise ValueError("question must not be blank")

        request = LLMRequest(
            question=stripped_question,
            prompt=build_question_planning_prompt(stripped_question, as_of=as_of),
            evidence_ids=(),
            metadata={
                "prompt_version": PLANNER_PROMPT_VERSION,
                "as_of": as_of.isoformat(),
                "task": "question_planning",
            },
        )
        try:
            response = self.client.generate_json(request)
            draft = PlannerDraft.from_json(response.content)
        except LLMProviderError as error:
            warning_code = (
                "planning_missing_credentials"
                if "api_key_env_var" in error.metadata
                else "planning_provider_error"
            )
            raise QuestionPlanningError(
                f"LLM question planner provider failed: {error}",
                warning=RunWarning(
                    code=warning_code,
                    message=f"LLM question planner provider failed: {error}",
                    provider=error.provider,
                    retryable=warning_code != "planning_missing_credentials",
                    metadata={"model": error.model, **error.metadata},
                ),
            ) from error
        except (json.JSONDecodeError, ValidationError) as error:
            raise QuestionPlanningError(
                f"LLM question planner output was invalid: {error}",
                warning=RunWarning(
                    code="planning_output_invalid",
                    message=f"LLM question planner output was invalid: {error}",
                    retryable=False,
                    metadata={"prompt_version": PLANNER_PROMPT_VERSION},
                ),
            ) from error

        return _plan_with_original_language_terms(
            draft.to_plan(),
            question=stripped_question,
        )


def _plan_with_original_language_terms(plan: QuestionPlan, *, question: str) -> QuestionPlan:
    if not _should_preserve_original_language_terms(question):
        return plan

    terms = _unique_text(
        [
            *plan.alternate_search_terms,
            *_original_language_search_terms(question),
        ]
    )
    if terms == plan.alternate_search_terms:
        return plan

    return replace(plan, alternate_search_terms=terms)


def _should_preserve_original_language_terms(question: str) -> bool:
    return any(ord(char) > 127 and char.isalpha() for char in question)


def _original_language_search_terms(question: str) -> list[str]:
    terms = [question]
    terms.extend(_cjk_search_terms(question))
    return terms


def _cjk_search_terms(question: str) -> list[str]:
    terms: list[str] = []
    for raw_term in re.findall(r"[\u4e00-\u9fff]+", question):
        term = raw_term
        for noise in CJK_QUERY_NOISE_TERMS:
            term = term.replace(noise, " ")
        for phrase in term.split():
            if len(phrase) < 2:
                continue
            terms.extend(_cjk_phrase_variants(phrase))
    return terms


def _cjk_phrase_variants(phrase: str) -> list[str]:
    variants = [phrase]
    for suffix in CJK_FINANCIAL_SUFFIXES:
        if phrase.endswith(suffix) and len(phrase) > len(suffix) + 1:
            variants.append(phrase[: -len(suffix)])
    for prefix in CJK_MARKET_PREFIXES:
        for variant in list(variants):
            if variant.startswith(prefix) and len(variant) > len(prefix) + 1:
                variants.append(variant[len(prefix) :])
    return variants


def _unique_text(values: list[str]) -> list[str]:
    unique: list[str] = []
    seen: set[str] = set()
    for value in values:
        stripped = value.strip()
        normalized = " ".join(stripped.lower().split())
        if not normalized or normalized in seen:
            continue
        unique.append(stripped)
        seen.add(normalized)
    return unique
