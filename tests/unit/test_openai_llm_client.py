from types import SimpleNamespace

import httpx
import pytest
from openai import APIConnectionError, APIStatusError, APITimeoutError

from financial_news_agent.config import LLMConfig
from financial_news_agent.llm import LLMProviderError, LLMRequest, OpenAILLMClient


def test_openai_llm_client_maps_success_response_with_usage() -> None:
    sdk_client = FakeOpenAIClient(
        completion=_completion(
            content='{"answer_markdown":"ok"}',
            model="gpt-test",
            usage=SimpleNamespace(
                prompt_tokens=11,
                completion_tokens=7,
                total_tokens=18,
            ),
            request_id="req_123",
        )
    )
    client = OpenAILLMClient(
        LLMConfig(model="gpt-test"),
        sdk_client=sdk_client,
        clock=_clock([0.0, 0.25]),
    )

    response = client.generate_json(_request())

    assert sdk_client.create_calls[0]["model"] == "gpt-test"
    assert sdk_client.create_calls[0]["response_format"] == {"type": "json_object"}
    assert "json" in sdk_client.create_calls[0]["messages"][0]["content"]
    assert sdk_client.create_calls[0]["messages"][1]["content"] == "prompt"
    assert response.content == '{"answer_markdown":"ok"}'
    assert response.provider == "openai"
    assert response.model == "gpt-test"
    assert response.token_usage.prompt_tokens == 11
    assert response.token_usage.completion_tokens == 7
    assert response.token_usage.total_tokens == 18
    assert response.metadata["latency_seconds"] == 0.25
    assert response.metadata["sdk_max_retries"] == 2
    assert response.metadata["request_id"] == "req_123"


def test_openai_llm_client_creates_sdk_client_with_base_url_and_retry_config(
    monkeypatch,
) -> None:
    monkeypatch.setenv("FINANCIAL_LLM_API_KEY", "test-key")
    captured: dict = {}

    def client_factory(**kwargs):
        captured.update(kwargs)
        return FakeOpenAIClient(
            completion=_completion(content='{"answer_markdown":"ok"}')
        )

    client = OpenAILLMClient(
        LLMConfig(
            model="gpt-test",
            base_url="https://example.test/v1",
            timeout_seconds=12,
            max_retries=4,
        ),
        client_factory=client_factory,
        clock=_clock([0.0, 0.1]),
    )

    client.generate_json(_request())

    assert captured == {
        "api_key": "test-key",
        "base_url": "https://example.test/v1",
        "timeout": 12,
        "max_retries": 4,
    }


def test_openai_llm_client_requires_api_key(monkeypatch) -> None:
    monkeypatch.delenv("FINANCIAL_LLM_API_KEY", raising=False)

    client = OpenAILLMClient(LLMConfig())

    with pytest.raises(LLMProviderError, match="FINANCIAL_LLM_API_KEY is not set"):
        client.generate_json(_request())


@pytest.mark.parametrize(
    "sdk_error",
    [
        APITimeoutError(request=httpx.Request("POST", "https://example.test/v1")),
        APIConnectionError(request=httpx.Request("POST", "https://example.test/v1")),
        APIStatusError(
            "rate limited",
            response=httpx.Response(
                429,
                request=httpx.Request("POST", "https://example.test/v1"),
                headers={"x-request-id": "req_error"},
            ),
            body={"error": {"message": "rate limited"}},
        ),
    ],
)
def test_openai_llm_client_wraps_sdk_errors(sdk_error) -> None:
    client = OpenAILLMClient(
        LLMConfig(model="gpt-test", max_retries=3),
        sdk_client=FakeOpenAIClient(error=sdk_error),
        clock=_clock([0.0, 0.2]),
    )

    with pytest.raises(LLMProviderError) as excinfo:
        client.generate_json(_request())

    assert excinfo.value.provider == "openai"
    assert excinfo.value.model == "gpt-test"
    assert excinfo.value.metadata["error_type"] == type(sdk_error).__name__
    assert excinfo.value.metadata["sdk_max_retries"] == 3
    assert excinfo.value.metadata["latency_seconds"] == 0.2


def test_openai_llm_client_keeps_unknown_usage_as_none() -> None:
    client = OpenAILLMClient(
        LLMConfig(),
        sdk_client=FakeOpenAIClient(
            completion=_completion(content='{"answer_markdown":"ok"}', usage=None)
        ),
        clock=_clock([0.0, 0.1]),
    )

    response = client.generate_json(_request())

    assert response.token_usage.prompt_tokens is None
    assert response.token_usage.completion_tokens is None
    assert response.token_usage.total_tokens is None


class FakeOpenAIClient:
    def __init__(self, *, completion=None, error: Exception | None = None) -> None:
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )
        self.completion = completion
        self.error = error
        self.create_calls: list[dict] = []

    def _create(self, **kwargs):
        self.create_calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.completion


def _completion(
    *,
    content: str,
    model: str = "gpt-test",
    usage=None,
    request_id: str | None = None,
):
    completion = SimpleNamespace(
        id="chatcmpl_test",
        model=model,
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=content),
            )
        ],
        usage=usage,
    )
    if request_id is not None:
        completion._request_id = request_id
    return completion


def _request() -> LLMRequest:
    return LLMRequest(
        question="What happened to Nvidia?",
        prompt="prompt",
        evidence_ids=("ev_001",),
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
