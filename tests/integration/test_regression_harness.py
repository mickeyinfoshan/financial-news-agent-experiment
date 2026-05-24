from pathlib import Path

from financial_news_agent.evaluation.harness import run_regression_harness

FIXTURE_ROOT = Path(__file__).parents[1] / "fixtures"


def test_small_regression_harness_catches_no_failures(tmp_path) -> None:
    report = run_regression_harness(
        fixture_root=FIXTURE_ROOT,
        report_path=tmp_path / "regression-report.json",
        storage_dir=tmp_path / "storage",
    )

    assert report.passed
    assert all(not case.failed_checks for case in report.cases)
    assert all(case.action_sequence for case in report.cases)
    assert {case.final_status for case in report.cases} == {"completed", "limited"}
    assert any(case.searched_more for case in report.cases)
