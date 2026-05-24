"""LLM-backed semantic evaluation for goal-case answers."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Protocol

from financial_news_agent.llm import LLMClient, LLMProviderError, LLMRequest
from financial_news_agent.models import AgentResult

SEMANTIC_EVALUATOR_PROMPT_VERSION = "goal_semantic_evaluator_v1"
VALID_VERDICTS = {"pass", "partial", "fail"}


class GoalSemanticEvaluator(Protocol):
    def evaluate(
        self,
        *,
        case_id: str,
        question: str,
        result: AgentResult,
    ) -> GoalSemanticEvaluation:
        """Evaluate the captured agent answer semantically."""


@dataclass(frozen=True)
class GoalSemanticEvaluation:
    verdict: str
    answerfulness: int
    storyline_quality: int
    impact_quality: int
    evidence_usefulness: int
    citation_grounding: int
    failure_modes: list[str] = field(default_factory=list)
    rationale: str = ""
    provider: str | None = None
    model: str | None = None
    prompt_version: str = SEMANTIC_EVALUATOR_PROMPT_VERSION


class GoalSemanticEvaluationError(RuntimeError):
    """Raised when semantic evaluation cannot produce a valid verdict."""


class LLMGoalSemanticEvaluator:
    """Semantic quality judge for goal harness cases."""

    def __init__(self, client: LLMClient) -> None:
        self.client = client

    def evaluate(
        self,
        *,
        case_id: str,
        question: str,
        result: AgentResult,
    ) -> GoalSemanticEvaluation:
        prompt = build_goal_semantic_evaluation_prompt(
            case_id=case_id,
            question=question,
            result=result,
        )
        request = LLMRequest(
            question=question,
            prompt=prompt,
            evidence_ids=tuple(item.evidence_id for item in result.evidence),
            max_answer_chars=1200,
            metadata={
                "run_id": result.run_id,
                "case_id": case_id,
                "purpose": "goal_semantic_evaluation",
                "prompt_version": SEMANTIC_EVALUATOR_PROMPT_VERSION,
            },
        )
        try:
            response = self.client.generate_json(request)
        except LLMProviderError as error:
            raise GoalSemanticEvaluationError(str(error)) from error
        evaluation = parse_goal_semantic_evaluation(response.content)
        return GoalSemanticEvaluation(
            verdict=evaluation.verdict,
            answerfulness=evaluation.answerfulness,
            storyline_quality=evaluation.storyline_quality,
            impact_quality=evaluation.impact_quality,
            evidence_usefulness=evaluation.evidence_usefulness,
            citation_grounding=evaluation.citation_grounding,
            failure_modes=evaluation.failure_modes,
            rationale=evaluation.rationale,
            provider=response.provider,
            model=response.model,
            prompt_version=SEMANTIC_EVALUATOR_PROMPT_VERSION,
        )


def build_goal_semantic_evaluation_prompt(
    *,
    case_id: str,
    question: str,
    result: AgentResult,
) -> str:
    evidence_block = "\n".join(_evidence_lines(result)) or "No evidence was captured."
    warnings = ", ".join(sorted({warning.code for warning in result.warnings})) or "none"
    trace_actions = _trace_actions(result)
    final_route = result.metadata.get("limited_route", result.status.value)
    return f"""You are evaluating the actual final answer emitted by a financial-news agent.

Return only valid JSON. Do not rewrite the answer. Judge the answer the agent actually produced.

Case id: {case_id}
Question:
{question}

Agent status: {result.status.value}
Final route: {final_route}
Warnings: {warnings}
Trace actions: {", ".join(trace_actions) if trace_actions else "none"}
Evidence count: {len(result.evidence)}
Citation count: {len(result.citations)}

Captured answer:
```text
{result.final_answer}
```

Captured evidence summaries:
```text
{evidence_block}
```

Rubric:
- Answerfulness: Does the answer directly answer the user question in natural language?
- Storyline quality: Does it connect events into a coherent storyline instead of listing headlines?
- Impact quality: Does it provide cautious future implications or what to watch?
- Evidence usefulness: Does it use retrieved evidence as support instead of dumping excerpts?
- Citation grounding: Are factual claims visibly tied to captured evidence or honest limitations?

Critical failure rules:
- If the answer mainly lists dated evidence excerpts or article summaries and does not synthesize
  what happened, verdict must be "fail" and failure_modes must include "excerpt_dump".
- If the answer hides a weak or narrow evidence set behind a confident completed answer, verdict
  must be "fail" or "partial" and failure_modes must include "weak_evidence_promoted".
- If there is no evidence, a limited answer can pass only when it clearly says what is missing and
  does not invent recent events.
- For core company or industry cases, a useful partial answer may be "partial", but it should not be
  "pass" unless it gives a readable storyline and impact view.
- Do not reward the answer just for having citations, status metadata, or words like "storyline".

Output JSON schema:
{{
  "verdict": "pass|partial|fail",
  "answerfulness": <integer 1-5>,
  "storyline_quality": <integer 1-5>,
  "impact_quality": <integer 1-5>,
  "evidence_usefulness": <integer 1-5>,
  "citation_grounding": <integer 1-5>,
  "failure_modes": [
    "excerpt_dump|missing_storyline|missing_impact|weak_evidence_promoted|generic_caveat",
    "unsupported_claims|no_evidence|other"
  ],
  "rationale": "<one or two sentences explaining the verdict>"
}}"""


def parse_goal_semantic_evaluation(content: str) -> GoalSemanticEvaluation:
    payload = _load_json_object(content)
    verdict = _required_str(payload, "verdict").lower()
    if verdict not in VALID_VERDICTS:
        raise GoalSemanticEvaluationError(f"invalid semantic verdict: {verdict}")
    return GoalSemanticEvaluation(
        verdict=verdict,
        answerfulness=_required_score(payload, "answerfulness"),
        storyline_quality=_required_score(payload, "storyline_quality"),
        impact_quality=_required_score(payload, "impact_quality"),
        evidence_usefulness=_required_score(payload, "evidence_usefulness"),
        citation_grounding=_required_score(payload, "citation_grounding"),
        failure_modes=_string_list(payload.get("failure_modes", [])),
        rationale=_required_str(payload, "rationale"),
    )


def _load_json_object(content: str) -> dict[str, Any]:
    text = content.strip()
    if text.startswith("```"):
        parts = text.split("```")
        if len(parts) >= 3:
            text = parts[1]
            if text.lstrip().startswith("json"):
                text = text.lstrip()[4:].strip()
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as error:
        raise GoalSemanticEvaluationError("semantic evaluator returned invalid JSON") from error
    if not isinstance(payload, dict):
        raise GoalSemanticEvaluationError("semantic evaluator JSON must be an object")
    return payload


def _required_str(payload: dict[str, Any], field_name: str) -> str:
    value = payload.get(field_name)
    if not isinstance(value, str) or not value.strip():
        raise GoalSemanticEvaluationError(f"semantic field {field_name} must be a string")
    return value.strip()


def _required_score(payload: dict[str, Any], field_name: str) -> int:
    value = payload.get(field_name)
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
        raise GoalSemanticEvaluationError(
            f"semantic field {field_name} must be an integer from 1 to 5"
        )
    return value


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        raise GoalSemanticEvaluationError("semantic field failure_modes must be a list")
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _evidence_lines(result: AgentResult) -> list[str]:
    lines = []
    for item in result.evidence[:10]:
        published_at = item.published_at.isoformat() if item.published_at else "unknown-date"
        title = item.title or "untitled"
        excerpt = " ".join(item.excerpt.split())
        if len(excerpt) > 500:
            excerpt = f"{excerpt[:497]}..."
        lines.append(
            f"- {item.evidence_id} | {item.provider} | {published_at} | "
            f"{title} | {excerpt}"
        )
    return lines


def _trace_actions(result: AgentResult) -> list[str]:
    trace = result.metadata.get("agent_trace")
    if not isinstance(trace, dict):
        return []
    actions = trace.get("actions")
    if not isinstance(actions, list):
        return []
    return [
        action_type
        for action in actions
        if isinstance(action, dict)
        and isinstance((action_type := action.get("action_type")), str)
    ]
