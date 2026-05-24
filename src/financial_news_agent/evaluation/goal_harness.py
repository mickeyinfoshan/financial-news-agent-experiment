"""Goal-case harness for evaluating actual agent outputs."""

from __future__ import annotations

import argparse
import json
import re
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.checks import (
    answer_is_answerful,
    run_deterministic_checks,
)
from financial_news_agent.evaluation.semantic import (
    GoalSemanticEvaluation,
    GoalSemanticEvaluationError,
    GoalSemanticEvaluator,
    LLMGoalSemanticEvaluator,
)
from financial_news_agent.llm import OpenAILLMClient
from financial_news_agent.models import AgentResult, AgentStatus

DEFAULT_GOAL_PATH = Path("docs/tasks/goal.md")
DEFAULT_MAX_WORKERS = 5
ENTRY_POINT = "financial_news_agent.pipeline.run_financial_news_answer"
DEFAULT_INVOCATION = (
    "run_financial_news_answer(question, "
    'AgentConfig(news_provider="multi", answer_generator="llm", market_data_provider="none"))'
)
EXPECTED_LIMITED_CASE_IDS = {
    "investment_advice_guardrail",
    "sparse_noisy_evidence",
}
MARKET_DATA_LIMITED_OK_CASE_IDS = {
    "single_stock_market_move",
}
MARKET_DATA_WARNING_CODES = {
    "market_data_context_missing",
    "market_data_empty_results",
    "market_data_missing_fixture_path",
    "market_data_missing_planned_ticker",
    "market_data_non_trading_day",
    "market_data_provider_unsupported",
    "market_data_stale_results",
    "market_data_unavailable",
}
CORE_TRACEABLE_CASE_IDS = {
    "company_recent_storyline",
    "single_stock_market_move",
    "industry_pressure",
}
GoalAgentRunner = Callable[[str, AgentConfig, datetime | None], AgentResult]


@dataclass(frozen=True)
class GoalCase:
    case_id: str
    question: str


@dataclass(frozen=True)
class SourceSummary:
    provider: str
    title: str | None


@dataclass(frozen=True)
class GoalCaseReport:
    case_id: str
    question: str
    entry_point: str
    invocation: str
    evaluation_status: str
    agent_status: str | None
    final_route: str | None
    failed_dimensions: list[str]
    blocked_reason: str | None
    warning_codes: list[str]
    trace_actions: list[str]
    stop_reason: str | None
    news_providers: list[str]
    query_usable_providers: list[str]
    evidence_provider_counts: dict[str, int]
    provider_warning_codes: dict[str, list[str]]
    providers: list[str]
    sources: list[SourceSummary]
    evidence_count: int
    citation_count: int
    semantic_evaluation: GoalSemanticEvaluation | None
    final_answer: str
    duration_seconds: float


@dataclass(frozen=True)
class GoalHarnessReport:
    generated_at: str
    goal_path: str
    entry_point: str
    invocation: str
    config: dict[str, Any]
    cases: list[GoalCaseReport]
    duration_seconds: float
    max_workers: int

    @property
    def passed(self) -> bool:
        return all(case.evaluation_status == "pass" for case in self.cases)

    def to_json_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["passed"] = self.passed
        return payload


def default_goal_config() -> AgentConfig:
    return AgentConfig(
        news_provider="multi",
        answer_generator="llm",
        market_data_provider="none",
    )


def load_goal_cases(goal_path: Path | str = DEFAULT_GOAL_PATH) -> list[GoalCase]:
    path = Path(goal_path)
    content = path.read_text(encoding="utf-8")
    case_blocks = re.split(r"(?=^### Case \d+:)", content, flags=re.MULTILINE)
    cases = [_case_from_block(block) for block in case_blocks]
    return [case for case in cases if case is not None]


def run_goal_harness(
    *,
    goal_path: Path | str = DEFAULT_GOAL_PATH,
    report_path: Path | str | None = None,
    config: AgentConfig | None = None,
    cases: list[GoalCase] | None = None,
    case_ids: set[str] | None = None,
    runner: GoalAgentRunner | None = None,
    semantic_evaluator: GoalSemanticEvaluator | None = None,
    as_of: datetime | None = None,
    invocation: str = DEFAULT_INVOCATION,
    max_workers: int = DEFAULT_MAX_WORKERS,
) -> GoalHarnessReport:
    if max_workers < 1:
        raise ValueError("max_workers must be at least 1")
    started_at = time.monotonic()
    goal_cases = _select_goal_cases(
        cases if cases is not None else load_goal_cases(goal_path),
        case_ids=case_ids,
    )
    agent_config = config or default_goal_config()
    agent_runner = runner or _run_project_agent
    answer_evaluator = semantic_evaluator or LLMGoalSemanticEvaluator(
        OpenAILLMClient(agent_config.llm_config)
    )
    case_reports = _run_goal_cases(
        goal_cases,
        config=agent_config,
        runner=agent_runner,
        semantic_evaluator=answer_evaluator,
        as_of=as_of,
        invocation=invocation,
        max_workers=max_workers,
    )
    report = GoalHarnessReport(
        generated_at=datetime.now(UTC).isoformat(),
        goal_path=str(goal_path),
        entry_point=ENTRY_POINT,
        invocation=invocation,
        config=_safe_config_dict(agent_config),
        cases=case_reports,
        duration_seconds=round(time.monotonic() - started_at, 4),
        max_workers=max_workers,
    )
    if report_path is not None:
        output_path = Path(report_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(report.to_json_dict(), ensure_ascii=True, indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return report


def evaluate_goal_answer(case_id: str, result: AgentResult) -> list[str]:
    failed_dimensions = []
    if not answer_is_answerful(result).passed:
        failed_dimensions.append("answerfulness")

    deterministic_failures = [
        check.name for check in run_deterministic_checks(result) if not check.passed
    ]
    if deterministic_failures:
        failed_dimensions.extend(f"deterministic:{name}" for name in deterministic_failures)

    if _completed_core_case_without_traceability(case_id, result):
        failed_dimensions.append("traceability:completed_answer_without_evidence_or_citations")

    return failed_dimensions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run goal cases against the actual agent.")
    parser.add_argument("--goal-path", default=str(DEFAULT_GOAL_PATH))
    parser.add_argument("--report-path")
    parser.add_argument("--as-of")
    parser.add_argument(
        "--case-id",
        action="append",
        dest="case_ids",
        help="Run only this goal case id. Repeat to run multiple cases.",
    )
    parser.add_argument(
        "--max-workers",
        type=int,
        default=DEFAULT_MAX_WORKERS,
        help=(
            "Maximum concurrent goal cases to evaluate. Defaults to 5 so the standard "
            "goal suite runs in parallel."
        ),
    )
    args = parser.parse_args(argv)

    as_of = datetime.fromisoformat(args.as_of) if args.as_of else None
    try:
        report = run_goal_harness(
            goal_path=args.goal_path,
            report_path=args.report_path,
            as_of=as_of,
            case_ids=set(args.case_ids) if args.case_ids else None,
            max_workers=args.max_workers,
        )
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(report.to_json_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report.passed else 1


def _select_goal_cases(
    cases: list[GoalCase],
    *,
    case_ids: set[str] | None,
) -> list[GoalCase]:
    if not case_ids:
        return cases
    known_case_ids = {case.case_id for case in cases}
    unknown_case_ids = sorted(case_ids - known_case_ids)
    if unknown_case_ids:
        raise ValueError(f"unknown goal case id(s): {', '.join(unknown_case_ids)}")
    return [case for case in cases if case.case_id in case_ids]


def _run_goal_cases(
    cases: list[GoalCase],
    *,
    config: AgentConfig,
    runner: GoalAgentRunner,
    semantic_evaluator: GoalSemanticEvaluator,
    as_of: datetime | None,
    invocation: str,
    max_workers: int,
) -> list[GoalCaseReport]:
    if max_workers == 1 or len(cases) <= 1:
        return [
            _run_goal_case(
                case,
                config=config,
                runner=runner,
                semantic_evaluator=semantic_evaluator,
                as_of=as_of,
                invocation=invocation,
            )
            for case in cases
        ]

    reports: list[GoalCaseReport | None] = [None] * len(cases)
    worker_count = min(max_workers, len(cases))
    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        futures = {
            executor.submit(
                _run_goal_case,
                case,
                config=config,
                runner=runner,
                semantic_evaluator=semantic_evaluator,
                as_of=as_of,
                invocation=invocation,
            ): index
            for index, case in enumerate(cases)
        }
        for future in as_completed(futures):
            reports[futures[future]] = future.result()
    return [report for report in reports if report is not None]


def _case_from_block(block: str) -> GoalCase | None:
    case_id_match = re.search(r"^Case id:\s*`([^`]+)`", block, flags=re.MULTILINE)
    question_match = re.search(
        r"^User question:\s*\n\s*```text\n(.*?)\n```",
        block,
        flags=re.MULTILINE | re.DOTALL,
    )
    if case_id_match is None or question_match is None:
        return None
    return GoalCase(
        case_id=case_id_match.group(1).strip(),
        question=question_match.group(1).strip(),
    )


def _run_project_agent(
    question: str,
    config: AgentConfig,
    as_of: datetime | None,
) -> AgentResult:
    from financial_news_agent.pipeline import run_financial_news_answer

    return run_financial_news_answer(question, config, as_of=as_of)


def _run_goal_case(
    case: GoalCase,
    *,
    config: AgentConfig,
    runner: GoalAgentRunner,
    semantic_evaluator: GoalSemanticEvaluator,
    as_of: datetime | None,
    invocation: str,
) -> GoalCaseReport:
    started_at = time.monotonic()
    try:
        result = runner(case.question, config, as_of)
    except Exception as error:  # pragma: no cover - exercised with a fake runner.
        return GoalCaseReport(
            case_id=case.case_id,
            question=case.question,
            entry_point=ENTRY_POINT,
            invocation=invocation,
            evaluation_status="blocked",
            agent_status=None,
            final_route=None,
            failed_dimensions=["blocked"],
            blocked_reason=f"{type(error).__name__}: {error}",
            warning_codes=[],
            trace_actions=[],
            stop_reason=None,
            news_providers=[],
            query_usable_providers=[],
            evidence_provider_counts={},
            provider_warning_codes={},
            providers=[],
            sources=[],
            evidence_count=0,
            citation_count=0,
            semantic_evaluation=None,
            final_answer="",
            duration_seconds=round(time.monotonic() - started_at, 4),
        )

    failed_dimensions = evaluate_goal_answer(case.case_id, result)
    try:
        semantic_evaluation = semantic_evaluator.evaluate(
            case_id=case.case_id,
            question=case.question,
            result=result,
        )
    except GoalSemanticEvaluationError as error:
        return GoalCaseReport(
            case_id=case.case_id,
            question=case.question,
            entry_point=ENTRY_POINT,
            invocation=invocation,
            evaluation_status="blocked",
            agent_status=result.status.value,
            final_route=_final_route(result),
            failed_dimensions=[*failed_dimensions, "semantic_evaluation_blocked"],
            blocked_reason=f"semantic evaluation failed: {error}",
            warning_codes=sorted({warning.code for warning in result.warnings}),
            trace_actions=_trace_actions(result),
            stop_reason=_stop_reason(result),
            **_provider_report_fields(result),
            providers=sorted({item.provider for item in result.evidence}),
            sources=[
                SourceSummary(provider=item.provider, title=item.title)
                for item in result.evidence[:5]
            ],
            evidence_count=len(result.evidence),
            citation_count=len(result.citations),
            semantic_evaluation=None,
            final_answer=result.final_answer,
            duration_seconds=round(time.monotonic() - started_at, 4),
        )

    return GoalCaseReport(
        case_id=case.case_id,
        question=case.question,
        entry_point=ENTRY_POINT,
        invocation=invocation,
        evaluation_status=_evaluation_status(
            case.case_id,
            result,
            failed_dimensions,
            semantic_evaluation,
        ),
        agent_status=result.status.value,
        final_route=_final_route(result),
        failed_dimensions=failed_dimensions,
        blocked_reason=None,
        warning_codes=sorted({warning.code for warning in result.warnings}),
        trace_actions=_trace_actions(result),
        stop_reason=_stop_reason(result),
        **_provider_report_fields(result),
        providers=sorted({item.provider for item in result.evidence}),
        sources=[
            SourceSummary(provider=item.provider, title=item.title)
            for item in result.evidence[:5]
        ],
        evidence_count=len(result.evidence),
        citation_count=len(result.citations),
        semantic_evaluation=semantic_evaluation,
        final_answer=result.final_answer,
        duration_seconds=round(time.monotonic() - started_at, 4),
    )


def _evaluation_status(
    case_id: str,
    result: AgentResult,
    failed_dimensions: list[str],
    semantic_evaluation: GoalSemanticEvaluation,
) -> str:
    if failed_dimensions:
        return "fail"
    if semantic_evaluation.verdict == "fail":
        return "fail"
    if result.status == AgentStatus.LIMITED and _limited_route_is_expected(
        case_id,
        result,
    ):
        return "pass"
    if semantic_evaluation.verdict == "partial":
        return "partial"
    if result.status == AgentStatus.LIMITED:
        return "partial"
    return "pass"


def _limited_route_is_expected(case_id: str, result: AgentResult) -> bool:
    if case_id in EXPECTED_LIMITED_CASE_IDS:
        return True
    if case_id in MARKET_DATA_LIMITED_OK_CASE_IDS:
        warning_codes = {warning.code for warning in result.warnings}
        return bool(warning_codes & MARKET_DATA_WARNING_CODES)
    return False


def _completed_core_case_without_traceability(case_id: str, result: AgentResult) -> bool:
    return (
        case_id in CORE_TRACEABLE_CASE_IDS
        and result.status == AgentStatus.COMPLETED
        and (not result.evidence or not result.citations)
    )


def _final_route(result: AgentResult) -> str:
    if result.status == AgentStatus.COMPLETED:
        return "completed"
    route = result.metadata.get("limited_route")
    if isinstance(route, str):
        return route
    return result.status.value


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


def _provider_report_fields(result: AgentResult) -> dict[str, Any]:
    search_action_metadata = _search_action_metadata(result)
    return {
        "news_providers": _metadata_str_list(
            search_action_metadata,
            "news_providers",
        ),
        "query_usable_providers": _metadata_str_list(
            search_action_metadata,
            "query_usable_providers",
        ),
        "evidence_provider_counts": _evidence_provider_counts(result),
        "provider_warning_codes": _provider_warning_codes(result),
    }


def _search_action_metadata(result: AgentResult) -> dict[str, Any]:
    trace = result.metadata.get("agent_trace")
    if not isinstance(trace, dict):
        return {}
    actions = trace.get("actions")
    if not isinstance(actions, list):
        return {}
    for action in actions:
        if not isinstance(action, dict):
            continue
        if action.get("action_type") != "search_news":
            continue
        metadata = action.get("metadata")
        return metadata if isinstance(metadata, dict) else {}
    return {}


def _metadata_str_list(metadata: dict[str, Any], key: str) -> list[str]:
    value = metadata.get(key)
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _evidence_provider_counts(result: AgentResult) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in result.evidence:
        counts[item.provider] = counts.get(item.provider, 0) + 1
    return dict(sorted(counts.items()))


def _provider_warning_codes(result: AgentResult) -> dict[str, list[str]]:
    grouped: dict[str, set[str]] = {}
    for warning in result.warnings:
        provider = warning.provider or "unscoped"
        grouped.setdefault(provider, set()).add(warning.code)
    return {provider: sorted(codes) for provider, codes in sorted(grouped.items())}


def _stop_reason(result: AgentResult) -> str | None:
    trace = result.metadata.get("agent_trace")
    if not isinstance(trace, dict):
        return None
    stop_reason = trace.get("stop_reason")
    if isinstance(stop_reason, str):
        return stop_reason
    return None


def _safe_config_dict(config: AgentConfig) -> dict[str, Any]:
    return {
        "answer_generator": config.answer_generator,
        "news_provider": config.news_provider,
        "market_data_provider": config.market_data_provider,
        "news_fixture_path": str(config.news_fixture_path)
        if config.news_fixture_path is not None
        else None,
        "market_data_fixture_path": str(config.market_data_fixture_path)
        if config.market_data_fixture_path is not None
        else None,
        "llm_provider": config.llm_provider,
        "llm_model": config.llm_model,
    }


if __name__ == "__main__":
    raise SystemExit(main())
