from datetime import UTC, datetime

from fastapi.testclient import TestClient

from financial_news_agent import api
from financial_news_agent.models import (
    AgentResult,
    AgentStatus,
    AnswerClaim,
    Citation,
    ClaimType,
    EvidenceItem,
    RunWarning,
    SourceType,
    SupportLevel,
)


def test_health_endpoint_returns_ok() -> None:
    client = TestClient(api.app)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "financial-news-agent"}


def test_answer_endpoint_serializes_agent_result(monkeypatch) -> None:
    async def fake_runner(question: str) -> AgentResult:
        assert question == "What happened to Nvidia over the last month?"
        return _agent_result()

    monkeypatch.setattr(api, "run_live_answer", fake_runner)
    client = TestClient(api.app)

    response = client.post(
        "/api/answers",
        json={"question": " What happened to Nvidia over the last month? "},
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["run_id"] == "run_api_test"
    assert payload["status"] == "completed"
    assert payload["route"] == "completed"
    assert payload["final_answer"] == "Nvidia rose on cited AI infrastructure demand."
    assert payload["evidence"][0]["evidence_id"] == "ev_001_news"
    assert payload["claims"][0]["claim_id"] == "claim_001"
    assert payload["claims"][0]["evidence_ids"] == ["ev_001_news"]
    assert payload["warnings"][0]["code"] == "news_provider_empty_results"
    assert payload["citations"][0]["evidence_id"] == "ev_001_news"
    assert payload["trace"]["actions"][0]["action_type"] == "search_news"


def test_answer_endpoint_rejects_blank_question() -> None:
    client = TestClient(api.app)

    response = client.post("/api/answers", json={"question": "   "})

    assert response.status_code == 422


def test_answer_endpoint_hides_unhandled_exception_detail(monkeypatch) -> None:
    async def fake_runner(question: str) -> AgentResult:
        raise RuntimeError("secret provider token leaked")

    monkeypatch.setattr(api, "run_live_answer", fake_runner)
    client = TestClient(api.app)

    response = client.post("/api/answers", json={"question": "Why did Tesla fall today?"})

    assert response.status_code == 500
    assert response.json() == {"detail": "Financial news answer failed."}
    assert "secret provider token" not in response.text


def _agent_result() -> AgentResult:
    now = datetime(2026, 5, 26, 12, 0, tzinfo=UTC)
    evidence = EvidenceItem(
        evidence_id="ev_001_news",
        run_id="run_api_test",
        source_type=SourceType.NEWS,
        provider="google_news_rss",
        title="Nvidia AI infrastructure demand expands",
        url_or_uri="https://example.test/nvidia",
        published_at=now,
        retrieved_at=now,
        excerpt="Nvidia demand rose with AI infrastructure spending.",
        raw_payload_hash="a" * 64,
    )
    claim = AnswerClaim(
        claim_id="claim_001",
        claim_text="Nvidia demand rose with AI infrastructure spending.",
        claim_type=ClaimType.FACT,
        evidence_ids=["ev_001_news"],
        confidence=0.8,
    )
    citation = Citation(
        citation_id="citation_001",
        claim_id="claim_001",
        evidence_id="ev_001_news",
        support_level=SupportLevel.DIRECT,
    )
    warning = RunWarning(
        code="news_provider_empty_results",
        message="One live provider returned no results.",
        provider="marketaux",
    )
    return AgentResult(
        run_id="run_api_test",
        question="What happened to Nvidia over the last month?",
        status=AgentStatus.COMPLETED,
        final_answer="Nvidia rose on cited AI infrastructure demand.",
        evidence=[evidence],
        claims=[claim],
        citations=[citation],
        warnings=[warning],
        metadata={
            "agent_trace": {
                "actions": [
                    {
                        "action_id": "act_001",
                        "action_type": "search_news",
                        "reason": "Find recent Nvidia news.",
                        "metadata": {},
                        "created_at": now.isoformat(),
                    }
                ],
                "observations": [],
                "stop_reason": "completed",
                "repair_count": 0,
            }
        },
        created_at=now,
        completed_at=now,
    )
