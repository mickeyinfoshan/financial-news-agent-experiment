import json

import httpx
import pytest

from financial_news_agent.config import LLMConfig
from financial_news_agent.llm import LLMProviderError, LLMRequest, OpenAICompatibleLLMClient


def test_openai_compatible_client_retries_429_with_retry_after(monkeypatch) -> None:
    monkeypatch.setenv("FINANCIAL_LLM_API_KEY", "test-key")
    calls = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(
                429,
                headers={"Retry-After": "1.25"},
                json={"error": {"message": "rate limited"}},
            )
        payload = {
            "model": "test-model",
            "choices": [{"message": {"content": '{"answer_markdown":"ok"}'}}],
            "usage": {
                "prompt_tokens": 11,
                "completion_tokens": 7,
                "total_tokens": 18,
            },
        }
        return httpx.Response(200, json=payload)

    client = OpenAICompatibleLLMClient(
        LLMConfig(model="test-model", max_retries=2),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleeper=delays.append,
        clock=_clock([0.0, 0.2]),
    )

    response = client.generate_json(_request())

    assert calls == 2
    assert delays == [1.25]
    assert response.content == '{"answer_markdown":"ok"}'
    assert response.provider == "openai_compatible"
    assert response.model == "test-model"
    assert response.token_usage.prompt_tokens == 11
    assert response.token_usage.completion_tokens == 7
    assert response.token_usage.total_tokens == 18
    assert response.metadata["retry_count"] == 1
    assert response.metadata["http_status"] == 200


def test_openai_compatible_client_retries_transient_request_errors(monkeypatch) -> None:
    monkeypatch.setenv("FINANCIAL_LLM_API_KEY", "test-key")
    calls = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ReadTimeout("read timed out", request=request)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"answer_markdown":"ok"}'}}]},
        )

    client = OpenAICompatibleLLMClient(
        LLMConfig(max_retries=1),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleeper=delays.append,
        clock=_clock([0.0, 0.1]),
    )

    response = client.generate_json(_request())

    assert calls == 2
    assert delays == [0.5]
    assert response.token_usage.total_tokens is None
    assert response.metadata["retry_count"] == 1


def test_openai_compatible_client_does_not_retry_nontransient_http(
    monkeypatch,
) -> None:
    monkeypatch.setenv("FINANCIAL_LLM_API_KEY", "test-key")
    calls = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(400, json={"error": {"message": "bad request"}})

    client = OpenAICompatibleLLMClient(
        LLMConfig(max_retries=2),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleeper=delays.append,
        clock=_clock([0.0, 0.1]),
    )

    with pytest.raises(LLMProviderError) as excinfo:
        client.generate_json(_request())

    assert calls == 1
    assert delays == []
    assert excinfo.value.metadata["http_status"] == 400
    assert excinfo.value.metadata["retry_count"] == 0


def test_openai_compatible_client_requires_api_key(monkeypatch) -> None:
    monkeypatch.delenv("FINANCIAL_LLM_API_KEY", raising=False)

    client = OpenAICompatibleLLMClient(LLMConfig())

    with pytest.raises(LLMProviderError, match="FINANCIAL_LLM_API_KEY is not set"):
        client.generate_json(_request())


def test_openai_compatible_client_sends_json_object_request(monkeypatch) -> None:
    monkeypatch.setenv("FINANCIAL_LLM_API_KEY", "test-key")
    captured_payload: dict | None = None

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_payload
        captured_payload = json.loads(request.content)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"answer_markdown":"ok"}'}}]},
        )

    client = OpenAICompatibleLLMClient(
        LLMConfig(model="test-model"),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        clock=_clock([0.0, 0.1]),
    )

    client.generate_json(_request())

    assert captured_payload is not None
    assert captured_payload["model"] == "test-model"
    assert captured_payload["response_format"] == {"type": "json_object"}
    assert captured_payload["messages"][1]["content"] == "prompt"


def _request() -> LLMRequest:
    return LLMRequest(
        question="What happened to Nvidia?",
        prompt="prompt",
        evidence_ids=("ev_001",),
        max_answer_chars=2400,
        metadata={"run_id": "run-1"},
    )


def _clock(values: list[float]):
    iterator = iter(values)
    last = values[-1]

    def now() -> float:
        nonlocal last
        try:
            last = next(iterator)
        except StopIteration:
            pass
        return last

    return now
