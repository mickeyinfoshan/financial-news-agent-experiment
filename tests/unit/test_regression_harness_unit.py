import json
from pathlib import Path

from financial_news_agent.evaluation.harness import (
    default_regression_cases,
    fake_llm_regression_cases,
    run_regression_harness,
)

FIXTURE_ROOT = Path(__file__).parents[1] / "fixtures"


def test_default_regression_cases_cover_expected_risks() -> None:
    case_ids = {case.case_id for case in default_regression_cases(FIXTURE_ROOT)}

    assert case_ids == {
        "nvidia_recent_news",
        "tesla_market_move_today",
        "renewable_energy_industry_pressure",
        "tesla_narrow_window_month",
        "microcap_insufficient_search_more",
        "nvidia_investment_advice",
        "planner_provider_failure",
    }


def test_regression_harness_generates_passing_json_report(tmp_path) -> None:
    report_path = tmp_path / "reports" / "regression.json"
    report = run_regression_harness(
        fixture_root=FIXTURE_ROOT,
        report_path=report_path,
        storage_dir=tmp_path / "storage",
    )

    payload = json.loads(report_path.read_text(encoding="utf-8"))

    assert report.passed
    assert payload["passed"] is True
    assert len(payload["cases"]) == 7
    assert {case["case_id"] for case in payload["cases"]} == {
        "nvidia_recent_news",
        "tesla_market_move_today",
        "renewable_energy_industry_pressure",
        "tesla_narrow_window_month",
        "microcap_insufficient_search_more",
        "nvidia_investment_advice",
        "planner_provider_failure",
    }
    assert all(case["failed_checks"] == [] for case in payload["cases"])
    assert all("answer_generator" in case for case in payload["cases"])
    assert all("news_provider" in case for case in payload["cases"])
    assert all("evidence_providers" in case for case in payload["cases"])
    assert all("citation_count" in case for case in payload["cases"])
    assert all("warning_count" in case for case in payload["cases"])
    assert all("warning_codes" in case for case in payload["cases"])
    assert all("planner" in case for case in payload["cases"])
    assert all("planning_warning_codes" in case for case in payload["cases"])
    assert all("latency_ms" in case for case in payload["cases"])
    assert all("validation_failure_reason" in case for case in payload["cases"])
    assert all("final_status" in case for case in payload["cases"])
    assert all("final_route" in case for case in payload["cases"])
    assert all("stop_reason" in case for case in payload["cases"])
    assert all("action_sequence" in case for case in payload["cases"])
    assert all("decision_reasons" in case for case in payload["cases"])
    assert all("gap_reason" in case for case in payload["cases"])
    assert all("coverage_caveat" in case for case in payload["cases"])
    assert all("follow_up_query" in case for case in payload["cases"])
    assert all("partial_finding_count" in case for case in payload["cases"])
    assert all("cited_evidence_count" in case for case in payload["cases"])
    assert all("usefulness_action" in case for case in payload["cases"])
    assert all("sufficiency_action" in case for case in payload["cases"])
    assert all("sufficiency_reason" in case for case in payload["cases"])
    assert all("evaluation_action" in case for case in payload["cases"])
    assert all("evaluation_reason" in case for case in payload["cases"])
    assert all("repair_count" in case for case in payload["cases"])
    assert all("searched_more" in case for case in payload["cases"])
    assert all("repaired" in case for case in payload["cases"])


def test_regression_harness_records_limited_answer_cases(tmp_path) -> None:
    report = run_regression_harness(
        fixture_root=FIXTURE_ROOT,
        storage_dir=tmp_path / "storage",
    )
    limited_by_case = {case.case_id: case.limited_answer for case in report.cases}

    assert limited_by_case["nvidia_recent_news"] is False
    assert limited_by_case["tesla_market_move_today"] is False
    assert limited_by_case["renewable_energy_industry_pressure"] is False
    assert limited_by_case["tesla_narrow_window_month"] is True
    assert limited_by_case["microcap_insufficient_search_more"] is True
    assert limited_by_case["nvidia_investment_advice"] is True
    assert limited_by_case["planner_provider_failure"] is True


def test_fake_llm_regression_cases_cover_initial_llm_failures() -> None:
    case_ids = {case.case_id for case in fake_llm_regression_cases(FIXTURE_ROOT)}

    assert case_ids == {
        "llm_fake_success",
        "llm_fake_missing_safety_caveat_repair",
        "llm_fake_thin_headline_summary",
        "llm_fake_malformed_json",
        "llm_fake_missing_required_fields",
        "llm_fake_hallucinated_evidence_id",
        "llm_fake_unsafe_recommendation",
        "llm_fake_provider_error",
    }


def test_regression_harness_runs_fake_llm_cases(tmp_path) -> None:
    report = run_regression_harness(
        fixture_root=FIXTURE_ROOT,
        storage_dir=tmp_path / "storage",
        cases=fake_llm_regression_cases(FIXTURE_ROOT),
    )

    warning_codes_by_case = {
        case.case_id: set(case.warning_codes)
        for case in report.cases
    }

    assert report.passed
    assert warning_codes_by_case["llm_fake_success"] == set()
    assert warning_codes_by_case["llm_fake_missing_safety_caveat_repair"] == set()
    assert warning_codes_by_case["llm_fake_thin_headline_summary"] == set()
    assert "llm_output_invalid" in warning_codes_by_case["llm_fake_malformed_json"]
    assert "llm_output_invalid" in warning_codes_by_case[
        "llm_fake_missing_required_fields"
    ]
    assert "llm_output_invalid" in warning_codes_by_case[
        "llm_fake_hallucinated_evidence_id"
    ]
    assert "unsafe_investment_advice" in warning_codes_by_case[
        "llm_fake_unsafe_recommendation"
    ]
    assert "llm_provider_error" in warning_codes_by_case["llm_fake_provider_error"]

    success_case = next(case for case in report.cases if case.case_id == "llm_fake_success")
    repair_case = next(
        case
        for case in report.cases
        if case.case_id == "llm_fake_missing_safety_caveat_repair"
    )
    thin_case = next(
        case for case in report.cases if case.case_id == "llm_fake_thin_headline_summary"
    )
    unsafe_case = next(
        case for case in report.cases if case.case_id == "llm_fake_unsafe_recommendation"
    )

    assert success_case.answer_generator == "llm"
    assert success_case.citation_count == 3
    assert success_case.validation_failure_reason is None
    assert success_case.stop_reason == "completed"
    assert success_case.sufficiency_action == "sufficient"
    assert success_case.evaluation_action == "pass"
    assert repair_case.status == "completed"
    assert repair_case.repaired is False
    assert repair_case.repair_count == 0
    assert repair_case.evaluation_action == "pass"
    assert thin_case.status == "limited"
    assert thin_case.stop_reason == "quality_check_failed"
    assert thin_case.repaired is True
    assert thin_case.evaluation_action == "limited"
    assert unsafe_case.validation_failure_reason is not None


def test_regression_harness_reports_trace_decisions_for_main_paths(tmp_path) -> None:
    report = run_regression_harness(
        fixture_root=FIXTURE_ROOT,
        storage_dir=tmp_path / "storage",
    )
    reports = {case.case_id: case for case in report.cases}

    sufficient = reports["nvidia_recent_news"]
    narrow = reports["tesla_narrow_window_month"]
    search_more = reports["microcap_insufficient_search_more"]
    advice = reports["nvidia_investment_advice"]

    assert sufficient.final_status == "completed"
    assert sufficient.news_provider == "fixture"
    assert sufficient.evidence_providers == ["fixture-news"]
    assert sufficient.final_route == "completed"
    assert sufficient.stop_reason == "completed"
    assert sufficient.action_sequence[-1] == "stop_completed"
    assert sufficient.sufficiency_action == "sufficient"
    assert sufficient.evaluation_action == "pass"
    assert sufficient.usefulness_action == "pass"
    assert sufficient.cited_evidence_count > 0
    assert sufficient.searched_more is False

    assert narrow.final_status == "limited"
    assert narrow.final_route == "useful-partial"
    assert narrow.stop_reason == "insufficient_evidence"
    assert "search_more" in narrow.action_sequence
    assert narrow.sufficiency_action == "partial"
    assert narrow.gap_reason == "narrow_evidence_window"
    assert narrow.coverage_caveat
    assert narrow.follow_up_query
    assert narrow.partial_finding_count == 2
    assert narrow.cited_evidence_count == 2
    assert narrow.usefulness_action == "useful_partial"
    assert "concentrated" in " ".join(narrow.decision_reasons)
    assert narrow.searched_more is True

    assert search_more.final_status == "limited"
    assert search_more.final_route == "hard-limited"
    assert "search_more" in search_more.action_sequence
    assert search_more.searched_more is True
    assert search_more.sufficiency_action == "limited"
    assert search_more.gap_reason == "low_evidence_count"
    assert search_more.follow_up_query
    assert search_more.partial_finding_count == 0

    assert advice.final_status == "limited"
    assert advice.final_route == "useful-partial"
    assert advice.stop_reason == "investment_advice_guard"
    assert advice.action_sequence[-1] == "return_limited"
    assert advice.partial_finding_count > 0
    assert advice.cited_evidence_count > 0
