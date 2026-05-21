from datetime import UTC, datetime

from financial_news_agent.evaluation.checks import (
    answer_citation_markers_resolve,
    extract_evidence_markers,
)
from financial_news_agent.models import AgentResult, AgentStatus, EvidenceItem, SourceItem


def test_extract_evidence_markers_preserves_order() -> None:
    text = "First claim [ev_001_source-a] second claim [ev_002_source-b][ev_003_source-c]."

    assert extract_evidence_markers(text) == [
        "ev_001_source-a",
        "ev_002_source-b",
        "ev_003_source-c",
    ]


def test_numeric_footnote_marker_fails_validation() -> None:
    result = _result_with_answer("Nvidia announced supply updates. [1]")

    check = answer_citation_markers_resolve(result)

    assert check.passed is False
    assert check.name == "answer_citation_markers_resolve"
    assert "unsupported citation markers: ['1']" in check.message


def test_raw_url_marker_fails_validation() -> None:
    result = _result_with_answer("Nvidia announced supply updates. [https://example.com/source]")

    check = answer_citation_markers_resolve(result)

    assert check.passed is False
    assert "unsupported citation markers: ['https://example.com/source']" in check.message


def test_unknown_evidence_marker_fails_validation() -> None:
    result = _result_with_answer("Nvidia announced supply updates. [ev_missing]")

    check = answer_citation_markers_resolve(result)

    assert check.passed is False
    assert "missing evidence markers: ['ev_missing']" in check.message


def test_known_evidence_markers_pass_validation() -> None:
    evidence = _evidence("source-a")
    result = AgentResult(
        run_id="run-1",
        question="What happened to Nvidia?",
        status=AgentStatus.COMPLETED,
        final_answer=f"Nvidia announced supply updates. [{evidence.evidence_id}]",
        evidence=[evidence],
    )

    assert answer_citation_markers_resolve(result).passed is True


def _result_with_answer(final_answer: str) -> AgentResult:
    return AgentResult(
        run_id="run-1",
        question="What happened to Nvidia?",
        status=AgentStatus.COMPLETED,
        final_answer=final_answer,
        evidence=[_evidence("source-a")],
    )


def _evidence(source_id: str) -> EvidenceItem:
    source = SourceItem(
        source_id=source_id,
        provider="fixture",
        title="Nvidia supply update",
        retrieved_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt="Nvidia described supply availability for a new accelerator.",
        raw_payload={"id": source_id},
    )
    return EvidenceItem.from_source(
        source,
        run_id="run-1",
        evidence_id=f"ev_001_{source_id}",
    )
