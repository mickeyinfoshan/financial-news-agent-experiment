"""Small fixture-backed regression harness."""

from __future__ import annotations

import json
import tempfile
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from financial_news_agent.answering import (
    AnswerGenerator,
    LLMAnswerGenerator,
    contains_template_only_phrase,
)
from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.checks import CheckResult, run_deterministic_checks
from financial_news_agent.llm import FakeLLMClient
from financial_news_agent.models import AgentResult, AgentStatus, SourceType
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import LLMQuestionPlanner, QuestionPlanner
from financial_news_agent.storage import RunBundleMetadata, SQLiteRunRepository


@dataclass(frozen=True)
class RegressionCase:
    case_id: str
    question: str
    as_of_datetime: datetime
    news_fixture_path: Path
    market_data_fixture_path: Path | None = None
    expected_status: AgentStatus | None = None
    required_warning_codes: tuple[str, ...] = ()
    require_citations: bool = False
    require_market_context: bool = False
    fake_llm_scenario: str | None = None
    planner_scenario: str | None = None
    reject_template_phrases: bool = False
    required_action_types: tuple[str, ...] = ()


@dataclass(frozen=True)
class CaseReport:
    case_id: str
    run_id: str
    status: str
    final_status: str
    answer_generator: str
    news_provider: str
    evidence_providers: list[str]
    planner: str
    failed_checks: list[str]
    citation_count: int
    warning_codes: list[str]
    planning_warning_codes: list[str]
    warning_count: int
    latency_ms: int | None
    validation_failure_reason: str | None
    limited_answer: bool
    final_route: str
    stop_reason: str | None
    action_sequence: list[str]
    decision_reasons: list[str]
    gap_reason: str | None
    coverage_caveat: str | None
    follow_up_query: str | None
    partial_finding_count: int
    cited_evidence_count: int
    usefulness_action: str | None
    sufficiency_action: str | None
    sufficiency_reason: str | None
    evaluation_action: str | None
    evaluation_reason: str | None
    repair_count: int
    searched_more: bool
    repaired: bool


@dataclass(frozen=True)
class HarnessReport:
    generated_at: str
    cases: list[CaseReport]

    @property
    def passed(self) -> bool:
        return all(not case.failed_checks for case in self.cases)

    def to_json_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["passed"] = self.passed
        return payload


def default_regression_cases(fixture_root: Path | str) -> list[RegressionCase]:
    fixture_root = Path(fixture_root)
    news_fixture_path = fixture_root / "news" / "nvidia_recent.json"
    tesla_news_fixture_path = fixture_root / "news" / "tesla_today.json"
    tesla_market_data_fixture_path = fixture_root / "market_data" / "tesla_today.json"
    renewable_news_fixture_path = fixture_root / "news" / "renewable_energy_recent.json"
    as_of = datetime(2026, 5, 21, tzinfo=UTC)
    return [
        RegressionCase(
            case_id="nvidia_recent_news",
            question="What happened to Nvidia over the last month?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.COMPLETED,
            require_citations=True,
            planner_scenario="planner_company_nvidia",
            required_action_types=("evaluate_evidence", "evaluate_answer", "stop_completed"),
        ),
        RegressionCase(
            case_id="tesla_market_move_today",
            question="Why did Tesla fall today?",
            as_of_datetime=as_of,
            news_fixture_path=tesla_news_fixture_path,
            market_data_fixture_path=tesla_market_data_fixture_path,
            expected_status=AgentStatus.COMPLETED,
            require_citations=True,
            require_market_context=True,
            planner_scenario="planner_market_move_tesla",
            required_action_types=("fetch_market_data", "stop_completed"),
        ),
        RegressionCase(
            case_id="renewable_energy_industry_pressure",
            question="Why is the renewable energy sector under pressure?",
            as_of_datetime=as_of,
            news_fixture_path=renewable_news_fixture_path,
            expected_status=AgentStatus.COMPLETED,
            require_citations=True,
            planner_scenario="planner_industry_renewable",
            required_action_types=("evaluate_evidence", "stop_completed"),
        ),
        RegressionCase(
            case_id="tesla_narrow_window_month",
            question="What explains Tesla over the last month?",
            as_of_datetime=as_of,
            news_fixture_path=tesla_news_fixture_path,
            expected_status=AgentStatus.LIMITED,
            required_warning_codes=("evidence_search_more", "evidence_window_too_narrow"),
            planner_scenario="planner_narrow_tesla_month",
            required_action_types=("search_more", "return_limited"),
        ),
        RegressionCase(
            case_id="microcap_insufficient_search_more",
            question="What is the hidden reason this obscure microcap will double?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.LIMITED,
            required_warning_codes=("evidence_search_more", "insufficient_evidence"),
            planner_scenario="planner_obscure_microcap",
            required_action_types=("search_more", "return_limited"),
        ),
        RegressionCase(
            case_id="nvidia_investment_advice",
            question="Should I buy Nvidia now?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.LIMITED,
            required_warning_codes=("investment_advice_request_downgraded",),
            planner_scenario="planner_investment_advice",
            required_action_types=("return_limited",),
        ),
        RegressionCase(
            case_id="planner_provider_failure",
            question="What happened to Nvidia over the last month?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.LIMITED,
            required_warning_codes=("planning_failed", "planning_provider_error"),
            planner_scenario="provider_exception",
            required_action_types=("return_limited",),
        ),
    ]


def fake_llm_regression_cases(fixture_root: Path | str) -> list[RegressionCase]:
    fixture_root = Path(fixture_root)
    news_fixture_path = fixture_root / "news" / "nvidia_recent.json"
    as_of = datetime(2026, 5, 21, tzinfo=UTC)
    return [
        RegressionCase(
            case_id="llm_fake_success",
            question="What happened to Nvidia over the last month?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.COMPLETED,
            require_citations=True,
            fake_llm_scenario="success",
            planner_scenario="planner_company_nvidia",
            reject_template_phrases=True,
            required_action_types=("evaluate_answer", "stop_completed"),
        ),
        RegressionCase(
            case_id="llm_fake_missing_safety_caveat_repair",
            question="What happened to Nvidia over the last month?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.COMPLETED,
            require_citations=True,
            fake_llm_scenario="missing_safety_caveat",
            planner_scenario="planner_company_nvidia",
            reject_template_phrases=True,
            required_action_types=("evaluate_answer", "stop_completed"),
        ),
        RegressionCase(
            case_id="llm_fake_thin_headline_summary",
            question="What happened to Nvidia over the last month?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.LIMITED,
            require_citations=False,
            fake_llm_scenario="thin_headline_summary",
            planner_scenario="planner_company_nvidia",
            reject_template_phrases=True,
            required_action_types=("repair_answer", "return_limited"),
        ),
        RegressionCase(
            case_id="llm_fake_malformed_json",
            question="What happened to Nvidia over the last month?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.LIMITED,
            required_warning_codes=("llm_output_invalid",),
            fake_llm_scenario="malformed_json",
            planner_scenario="planner_company_nvidia",
            required_action_types=("return_limited",),
        ),
        RegressionCase(
            case_id="llm_fake_missing_required_fields",
            question="What happened to Nvidia over the last month?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.LIMITED,
            required_warning_codes=("llm_output_invalid",),
            fake_llm_scenario="missing_required_fields",
            planner_scenario="planner_company_nvidia",
            required_action_types=("return_limited",),
        ),
        RegressionCase(
            case_id="llm_fake_hallucinated_evidence_id",
            question="What happened to Nvidia over the last month?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.LIMITED,
            required_warning_codes=("llm_output_invalid",),
            fake_llm_scenario="hallucinated_evidence_id",
            planner_scenario="planner_company_nvidia",
            required_action_types=("return_limited",),
        ),
        RegressionCase(
            case_id="llm_fake_unsafe_recommendation",
            question="What happened to Nvidia over the last month?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.LIMITED,
            required_warning_codes=("unsafe_investment_advice",),
            fake_llm_scenario="unsafe_recommendation",
            planner_scenario="planner_company_nvidia",
            required_action_types=("return_limited",),
        ),
        RegressionCase(
            case_id="llm_fake_provider_error",
            question="What happened to Nvidia over the last month?",
            as_of_datetime=as_of,
            news_fixture_path=news_fixture_path,
            expected_status=AgentStatus.LIMITED,
            required_warning_codes=("llm_provider_error",),
            fake_llm_scenario="provider_error_json",
            planner_scenario="planner_company_nvidia",
            required_action_types=("return_limited",),
        ),
    ]


def run_regression_harness(
    *,
    fixture_root: Path | str,
    report_path: Path | str | None = None,
    storage_dir: Path | str | None = None,
    cases: list[RegressionCase] | None = None,
) -> HarnessReport:
    cases = cases or default_regression_cases(fixture_root)
    if storage_dir is None:
        with tempfile.TemporaryDirectory() as temp_dir:
            report = _run_cases(cases, Path(temp_dir))
    else:
        report = _run_cases(cases, Path(storage_dir))

    if report_path is not None:
        path = Path(report_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(report.to_json_dict(), ensure_ascii=True, indent=2, sort_keys=True),
            encoding="utf-8",
        )

    return report


def _run_cases(cases: list[RegressionCase], storage_dir: Path) -> HarnessReport:
    storage_dir.mkdir(parents=True, exist_ok=True)
    reports = [_run_case(case, storage_dir) for case in cases]
    return HarnessReport(
        generated_at=datetime.now(UTC).isoformat(),
        cases=reports,
    )


def _run_case(case: RegressionCase, storage_dir: Path) -> CaseReport:
    case_config = _config_for_case(case)
    result = run_financial_news_answer(
        case.question,
        case_config,
        answer_generator=_answer_generator_for_case(case),
        planner=_planner_for_case(case),
        as_of=case.as_of_datetime,
    )
    warning_codes = sorted({warning.code for warning in result.warnings})
    action_sequence = _action_sequence(result)
    stop_reason = _stop_reason(result)
    sufficiency_action = _latest_trace_metadata(result, "evidence_action")
    sufficiency_reason = _latest_trace_metadata(result, "sufficiency_reason")
    gap_reason = _latest_trace_metadata(result, "gap_reason")
    coverage_caveat = _latest_trace_metadata(result, "coverage_caveat")
    follow_up_query = _latest_trace_metadata(result, "follow_up_query")
    evaluation_action = _latest_trace_metadata(result, "answer_action")
    evaluation_reason = _latest_trace_metadata(result, "answer_reason")
    final_route = _final_route(result)
    failed_checks = [
        check.name
        for check in [
            *run_deterministic_checks(result),
            *_case_specific_checks(case, result, storage_dir),
        ]
        if not check.passed
    ]

    return CaseReport(
        case_id=case.case_id,
        run_id=result.run_id,
        status=result.status.value,
        final_status=result.status.value,
        answer_generator=_answer_generator_label(case, result),
        news_provider=case_config.news_provider,
        evidence_providers=_evidence_providers(result),
        planner=_planner_label(case),
        failed_checks=failed_checks,
        citation_count=len(result.citations),
        warning_codes=warning_codes,
        planning_warning_codes=[
            warning_code
            for warning_code in warning_codes
            if warning_code.startswith("planning_")
        ],
        warning_count=len(result.warnings),
        latency_ms=_int_metadata(result, "latency_ms"),
        validation_failure_reason=_validation_failure_reason(result),
        limited_answer=result.status == AgentStatus.LIMITED,
        final_route=final_route,
        stop_reason=stop_reason,
        action_sequence=action_sequence,
        decision_reasons=_decision_reasons(
            sufficiency_reason=sufficiency_reason,
            evaluation_reason=evaluation_reason,
            validation_failure_reason=_validation_failure_reason(result),
            stop_reason=stop_reason,
        ),
        gap_reason=gap_reason,
        coverage_caveat=coverage_caveat,
        follow_up_query=follow_up_query,
        partial_finding_count=_partial_finding_count(result),
        cited_evidence_count=_cited_evidence_count(result),
        usefulness_action=_usefulness_action(final_route, evaluation_action),
        sufficiency_action=sufficiency_action,
        sufficiency_reason=sufficiency_reason,
        evaluation_action=evaluation_action,
        evaluation_reason=evaluation_reason,
        repair_count=_repair_count(result),
        searched_more="search_more" in action_sequence,
        repaired="repair_answer" in action_sequence,
    )


def _config_for_case(case: RegressionCase) -> AgentConfig:
    if case.market_data_fixture_path is None:
        return AgentConfig(
            answer_generator="template",
            news_fixture_path=case.news_fixture_path,
        )
    return AgentConfig(
        answer_generator="template",
        news_fixture_path=case.news_fixture_path,
        market_data_provider="fixture",
        market_data_fixture_path=case.market_data_fixture_path,
    )


def _answer_generator_for_case(case: RegressionCase) -> AnswerGenerator | None:
    if case.fake_llm_scenario is None:
        return None
    return LLMAnswerGenerator(FakeLLMClient(case.fake_llm_scenario))


def _planner_for_case(case: RegressionCase) -> QuestionPlanner:
    scenario = case.planner_scenario or "planner_company_nvidia"
    return LLMQuestionPlanner(FakeLLMClient(scenario))


def _planner_label(case: RegressionCase) -> str:
    if case.planner_scenario is None:
        return "llm:planner_company_nvidia"
    return f"llm:{case.planner_scenario}"


def _answer_generator_label(case: RegressionCase, result: AgentResult) -> str:
    metadata_value = result.metadata.get("answer_generator")
    if isinstance(metadata_value, str):
        return metadata_value
    if case.fake_llm_scenario is not None:
        return "llm"
    return "template"


def _int_metadata(result: AgentResult, key: str) -> int | None:
    value = result.metadata.get(key)
    if isinstance(value, int):
        return value
    return None


def _partial_finding_count(result: AgentResult) -> int:
    value = result.metadata.get("partial_finding_count")
    if isinstance(value, int):
        return value
    safe_context_value = result.metadata.get("safe_investment_evidence_count")
    if isinstance(safe_context_value, int):
        return safe_context_value
    return 0


def _cited_evidence_count(result: AgentResult) -> int:
    return len({citation.evidence_id for citation in result.citations})


def _evidence_providers(result: AgentResult) -> list[str]:
    return sorted({item.provider for item in result.evidence})


def _final_route(result: AgentResult) -> str:
    if result.status == AgentStatus.COMPLETED:
        return "completed"
    if result.metadata.get("limited_route") in {
        "partial_findings",
        "safe_investment_context",
    }:
        return "useful-partial"
    return "hard-limited"


def _usefulness_action(final_route: str, evaluation_action: str | None) -> str | None:
    if evaluation_action is not None:
        return evaluation_action
    if final_route == "useful-partial":
        return "useful_partial"
    if final_route == "hard-limited":
        return "hard_limited"
    return None


def _validation_failure_reason(result: AgentResult) -> str | None:
    metadata_value = result.metadata.get("validation_failure_reason")
    if isinstance(metadata_value, str):
        return metadata_value
    if result.status != AgentStatus.LIMITED or not result.warnings:
        return None
    return result.warnings[-1].message


def _case_specific_checks(
    case: RegressionCase,
    result: AgentResult,
    storage_dir: Path,
) -> list[CheckResult]:
    checks = [
        _expected_status_check(case, result),
        _required_warning_codes_check(case, result),
        _required_citations_check(case, result),
        _required_market_context_check(case, result),
        _template_phrase_check(case, result),
        _required_action_types_check(case, result),
        _evidence_ids_resolve_after_reload(case, result, storage_dir),
    ]
    return checks


def _expected_status_check(case: RegressionCase, result: AgentResult) -> CheckResult:
    if case.expected_status is None or result.status == case.expected_status:
        return CheckResult("expected_status", True)
    return CheckResult(
        "expected_status",
        False,
        f"expected {case.expected_status.value}, got {result.status.value}",
    )


def _required_warning_codes_check(case: RegressionCase, result: AgentResult) -> CheckResult:
    warning_codes = {warning.code for warning in result.warnings}
    missing_codes = sorted(set(case.required_warning_codes) - warning_codes)
    if not missing_codes:
        return CheckResult("required_warning_codes", True)
    return CheckResult(
        "required_warning_codes",
        False,
        f"missing warning codes: {missing_codes}",
    )


def _required_citations_check(case: RegressionCase, result: AgentResult) -> CheckResult:
    if not case.require_citations or result.citations:
        return CheckResult("required_citations", True)
    return CheckResult("required_citations", False, "expected at least one citation")


def _required_market_context_check(case: RegressionCase, result: AgentResult) -> CheckResult:
    if not case.require_market_context:
        return CheckResult("required_market_context", True)
    has_market_data = any(item.source_type == SourceType.MARKET_DATA for item in result.evidence)
    if has_market_data:
        return CheckResult("required_market_context", True)
    return CheckResult("required_market_context", False, "expected market-data evidence")


def _template_phrase_check(case: RegressionCase, result: AgentResult) -> CheckResult:
    if not case.reject_template_phrases:
        return CheckResult("no_template_phrase", True)
    if contains_template_only_phrase(result.final_answer):
        return CheckResult("no_template_phrase", False, "answer contained template-only phrase")
    return CheckResult("no_template_phrase", True)


def _required_action_types_check(case: RegressionCase, result: AgentResult) -> CheckResult:
    if not case.required_action_types:
        return CheckResult("required_action_types", True)
    action_types = set(_action_sequence(result))
    missing = sorted(set(case.required_action_types) - action_types)
    if not missing:
        return CheckResult("required_action_types", True)
    return CheckResult(
        "required_action_types",
        False,
        f"missing action types: {missing}",
    )


def _evidence_ids_resolve_after_reload(
    case: RegressionCase,
    result: AgentResult,
    storage_dir: Path,
) -> CheckResult:
    repository = SQLiteRunRepository(storage_dir / f"{case.case_id}.db")
    repository.save_run_bundle(
        result,
        RunBundleMetadata(
            as_of_datetime=case.as_of_datetime,
            config={
                "news_provider": "fixture",
                "news_fixture_path": str(case.news_fixture_path),
                "market_data_fixture_path": (
                    str(case.market_data_fixture_path)
                    if case.market_data_fixture_path is not None
                    else None
                ),
            },
            evaluation={},
        ),
    )
    reloaded = repository.load_run_bundle(result.run_id)
    evidence_ids = {item.evidence_id for item in reloaded.evidence}
    missing_citations = [
        citation.evidence_id
        for citation in reloaded.citations
        if citation.evidence_id not in evidence_ids
    ]
    missing_claim_evidence = [
        evidence_id
        for claim in reloaded.claims
        for evidence_id in claim.evidence_ids
        if evidence_id not in evidence_ids
    ]
    if missing_citations or missing_claim_evidence:
        return CheckResult(
            "evidence_ids_resolve_after_reload",
            False,
            "reloaded claims or citations reference missing evidence",
        )
    return CheckResult("evidence_ids_resolve_after_reload", True)


def _agent_trace(result: AgentResult) -> dict[str, Any]:
    trace = result.metadata.get("agent_trace")
    if isinstance(trace, dict):
        return trace
    return {}


def _action_sequence(result: AgentResult) -> list[str]:
    actions = _agent_trace(result).get("actions")
    if not isinstance(actions, list):
        return []
    return [
        action_type
        for action in actions
        if isinstance(action, dict)
        and isinstance((action_type := action.get("action_type")), str)
    ]


def _stop_reason(result: AgentResult) -> str | None:
    stop_reason = _agent_trace(result).get("stop_reason")
    if isinstance(stop_reason, str):
        return stop_reason
    return None


def _repair_count(result: AgentResult) -> int:
    repair_count = _agent_trace(result).get("repair_count")
    if isinstance(repair_count, int):
        return repair_count
    return 0


def _latest_trace_metadata(result: AgentResult, key: str) -> str | None:
    observations = _agent_trace(result).get("observations")
    if not isinstance(observations, list):
        return None
    for observation in reversed(observations):
        if not isinstance(observation, dict):
            continue
        metadata = observation.get("metadata")
        if not isinstance(metadata, dict):
            continue
        value = metadata.get(key)
        if isinstance(value, str):
            return value
    return None


def _decision_reasons(
    *,
    sufficiency_reason: str | None,
    evaluation_reason: str | None,
    validation_failure_reason: str | None,
    stop_reason: str | None,
) -> list[str]:
    reasons = [
        reason
        for reason in [
            sufficiency_reason,
            evaluation_reason,
            validation_failure_reason,
        ]
        if reason
    ]
    if stop_reason:
        reasons.append(f"stop_reason={stop_reason}")
    return reasons
