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
    assert len(payload["cases"]) == 5
    assert {case["case_id"] for case in payload["cases"]} == {
        "nvidia_recent_news",
        "tesla_market_move_today",
        "renewable_energy_industry_pressure",
        "nvidia_investment_advice",
        "planner_provider_failure",
    }
    assert all(case["failed_checks"] == [] for case in payload["cases"])
    assert all("answer_generator" in case for case in payload["cases"])
    assert all("citation_count" in case for case in payload["cases"])
    assert all("warning_count" in case for case in payload["cases"])
    assert all("warning_codes" in case for case in payload["cases"])
    assert all("planner" in case for case in payload["cases"])
    assert all("planning_warning_codes" in case for case in payload["cases"])
    assert all("latency_ms" in case for case in payload["cases"])
    assert all("validation_failure_reason" in case for case in payload["cases"])


def test_regression_harness_records_limited_answer_cases(tmp_path) -> None:
    report = run_regression_harness(
        fixture_root=FIXTURE_ROOT,
        storage_dir=tmp_path / "storage",
    )
    limited_by_case = {case.case_id: case.limited_answer for case in report.cases}

    assert limited_by_case["nvidia_recent_news"] is False
    assert limited_by_case["tesla_market_move_today"] is False
    assert limited_by_case["renewable_energy_industry_pressure"] is False
    assert limited_by_case["nvidia_investment_advice"] is True
    assert limited_by_case["planner_provider_failure"] is True


def test_fake_llm_regression_cases_cover_initial_llm_failures() -> None:
    case_ids = {case.case_id for case in fake_llm_regression_cases(FIXTURE_ROOT)}

    assert case_ids == {
        "llm_fake_success",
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
    unsafe_case = next(
        case for case in report.cases if case.case_id == "llm_fake_unsafe_recommendation"
    )

    assert success_case.answer_generator == "llm"
    assert success_case.citation_count == 3
    assert success_case.validation_failure_reason is None
    assert unsafe_case.validation_failure_reason is not None
