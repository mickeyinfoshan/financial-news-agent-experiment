import pytest

from financial_news_agent.llm import FakeLLMClient, LLMProviderError, LLMRequest


def test_fake_llm_success_is_deterministic_and_uses_first_evidence_id() -> None:
    request = LLMRequest(
        question="What happened to Nvidia?",
        prompt="prompt",
        evidence_ids=("ev_001_news", "ev_002_news"),
        max_answer_chars=2400,
    )
    client = FakeLLMClient("success")

    first = client.generate_json(request)
    second = client.generate_json(request)

    assert first == second
    assert first.provider == "fake"
    assert '"ev_001_news"' in first.content
    assert "ev_002_news" not in first.content


def test_fake_llm_provider_exception_scenario_raises_provider_error() -> None:
    request = LLMRequest(
        question="What happened to Nvidia?",
        prompt="prompt",
        evidence_ids=("ev_001_news",),
        max_answer_chars=2400,
    )

    with pytest.raises(LLMProviderError, match="fake provider exception"):
        FakeLLMClient("provider_exception").generate_json(request)


def test_fake_llm_rejects_unknown_scenario() -> None:
    request = LLMRequest(
        question="What happened to Nvidia?",
        prompt="prompt",
        evidence_ids=("ev_001_news",),
        max_answer_chars=2400,
    )

    with pytest.raises(ValueError, match="unsupported fake LLM scenario"):
        FakeLLMClient("unknown").generate_json(request)
