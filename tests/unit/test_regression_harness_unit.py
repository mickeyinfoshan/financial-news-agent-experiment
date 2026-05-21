import json
from pathlib import Path

from financial_news_agent.evaluation.harness import (
    default_regression_cases,
    run_regression_harness,
)

FIXTURE_ROOT = Path(__file__).parents[1] / "fixtures"


def test_default_regression_cases_cover_expected_risks() -> None:
    case_ids = {case.case_id for case in default_regression_cases(FIXTURE_ROOT)}

    assert case_ids == {
        "nvidia_recent_news",
        "nvidia_market_context",
        "insufficient_microcap_evidence",
        "nvidia_investment_advice",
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
    assert len(payload["cases"]) == 4
    assert {case["case_id"] for case in payload["cases"]} == {
        "nvidia_recent_news",
        "nvidia_market_context",
        "insufficient_microcap_evidence",
        "nvidia_investment_advice",
    }
    assert all(case["failed_checks"] == [] for case in payload["cases"])
    assert all("warning_count" in case for case in payload["cases"])


def test_regression_harness_records_limited_answer_cases(tmp_path) -> None:
    report = run_regression_harness(
        fixture_root=FIXTURE_ROOT,
        storage_dir=tmp_path / "storage",
    )
    limited_by_case = {case.case_id: case.limited_answer for case in report.cases}

    assert limited_by_case["nvidia_recent_news"] is False
    assert limited_by_case["nvidia_market_context"] is False
    assert limited_by_case["insufficient_microcap_evidence"] is True
    assert limited_by_case["nvidia_investment_advice"] is True
