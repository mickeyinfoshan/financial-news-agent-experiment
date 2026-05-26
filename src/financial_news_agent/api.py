"""FastAPI surface for the live financial news agent."""

from __future__ import annotations

import logging
import os
from datetime import datetime
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, field_validator

from financial_news_agent.answering import LLMAnswerGenerator, PromptBuilderConfig
from financial_news_agent.config import AgentConfig
from financial_news_agent.llm import OpenAILLMClient
from financial_news_agent.models import AgentResult
from financial_news_agent.pipeline import run_financial_news_answer_async
from financial_news_agent.planning import LLMQuestionPlanner

LOGGER = logging.getLogger(__name__)

DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)


def _cors_origins() -> list[str]:
    configured_origins = os.getenv("FINANCIAL_API_CORS_ORIGINS", "")
    origins = [origin.strip() for origin in configured_origins.split(",") if origin.strip()]
    return origins or list(DEFAULT_CORS_ORIGINS)


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    service: str


class AnswerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1)

    @field_validator("question")
    @classmethod
    def strip_question(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("question must not be blank")
        return stripped


class AnswerResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    question: str
    status: str
    route: str | None = None
    final_answer: str
    evidence: list[dict[str, Any]]
    claims: list[dict[str, Any]]
    warnings: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    trace: dict[str, Any] | None = None
    metadata: dict[str, Any]
    created_at: datetime
    completed_at: datetime | None = None

    @classmethod
    def from_agent_result(cls, result: AgentResult) -> AnswerResponse:
        metadata = result.model_dump(mode="json")["metadata"]
        route = metadata.get("limited_route")
        if route is None and result.status.value == "completed":
            route = "completed"

        return cls(
            run_id=result.run_id,
            question=result.question,
            status=result.status.value,
            route=route,
            final_answer=result.final_answer,
            evidence=[item.model_dump(mode="json") for item in result.evidence],
            claims=[claim.model_dump(mode="json") for claim in result.claims],
            warnings=[warning.model_dump(mode="json") for warning in result.warnings],
            citations=[citation.model_dump(mode="json") for citation in result.citations],
            trace=metadata.get("agent_trace"),
            metadata=metadata,
            created_at=result.created_at,
            completed_at=result.completed_at,
        )


app = FastAPI(title="Financial News Agent API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", service="financial-news-agent")


@app.post("/api/answers", response_model=AnswerResponse)
async def answer(request: AnswerRequest) -> AnswerResponse:
    try:
        result = await run_live_answer(request.question)
    except Exception as error:
        LOGGER.exception("Unhandled financial news API failure")
        raise HTTPException(
            status_code=500,
            detail="Financial news answer failed.",
        ) from error

    return AnswerResponse.from_agent_result(result)


async def run_live_answer(question: str) -> AgentResult:
    """Run the agent through live providers without answer-generator degradation."""

    config = AgentConfig(
        news_provider="multi",
        answer_generator="llm",
        market_data_provider="none",
    )
    llm_config = config.llm_config

    return await run_financial_news_answer_async(
        question,
        config,
        planner=LLMQuestionPlanner(OpenAILLMClient(llm_config)),
        answer_generator=LLMAnswerGenerator(
            OpenAILLMClient(llm_config),
            prompt_config=PromptBuilderConfig(
                prompt_version=llm_config.prompt_version,
                max_excerpt_chars=llm_config.max_excerpt_chars,
                max_evidence_chars=llm_config.max_evidence_chars,
            ),
        ),
    )
