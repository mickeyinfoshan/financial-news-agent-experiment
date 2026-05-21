# Stage 5 Track: Real Provider and Degradation

Status: implemented

Updated on: 2026-05-22

Plan: [`../plans/llm-answer-generation-stages/stage-5-real-provider-and-degradation-plan.md`](../plans/llm-answer-generation-stages/stage-5-real-provider-and-degradation-plan.md)

## Scope

This stage connects one OpenAI-compatible provider path behind the existing answer-generator
contract and adds automatic degradation to the template generator after repeated provider-call
failures. The live path remains opt-in; offline tests use `httpx.MockTransport`, fake clients, and
skipped live smoke tests when credentials are absent.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Add structured LLM provider config | Done | `LLMConfig`, `AgentConfig.llm_config` |
| Add typed optional token usage | Done | `TokenUsage`, `LLMResponse.token_usage` |
| Implement OpenAI-compatible provider client | Done | `src/financial_news_agent/llm/openai_compatible.py` |
| Add retry/backoff and `Retry-After` handling | Done | `tests/unit/test_openai_compatible_llm_client.py` |
| Add provider failure metadata and latency warnings | Done | `LLMProviderError.metadata`, `llm_latency_target_exceeded` |
| Add degradation state and template routing | Done | `DegradingAnswerGenerator`, `ProviderFailureState` |
| Wire `FINANCIAL_ANSWER_GENERATOR=llm` through pipeline config | Done | `_answer_generator_from_config` |
| Add opt-in live LLM smoke test and notes | Done | `tests/integration/live/test_live_llm_answer_generator.py`, `docs/notes/live-llm-provider-notes.md` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Configured live run can use the real provider path | Ready | Live smoke test is present and skipped without `FINANCIAL_LLM_API_KEY`. |
| Missing credentials skip live tests and fail closed in manual runs | Verified | Live test skip reason is explicit; configured pipeline returns `llm_provider_error`. |
| Timeout, rate-limit, invalid JSON, and provider exceptions degrade safely | Verified | Provider retries transient failures; answer generator fail-closes provider/output errors. |
| Repeated provider failures trigger cooldown and skip live calls | Verified | Degradation unit test asserts cooldown routing and skipped primary calls. |
| Offline tests pass without network access | Verified | All provider tests use fake clients or `httpx.MockTransport`. |

## Verification

Commands run on 2026-05-22:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_openai_compatible_llm_client.py tests/unit/test_llm_provider_degradation.py tests/unit/test_answer_generator_selection.py tests/unit/test_llm_answer_generator_fake.py tests/integration/test_llm_answer_path_fake.py tests/integration/live/test_live_llm_answer_generator.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
uv --cache-dir .uv-cache run python -c '<inline script checking docs/**/*.md relative links>'
```

Results:

- targeted pytest: 22 passed, 1 skipped,
- full pytest: 72 passed, 2 skipped,
- ruff: all checks passed,
- whitespace check: passed,
- docs markdown link check: `BROKEN_COUNT=0`.

## Deferred

Stage 5 intentionally does not add multiple live providers, provider ranking, streaming responses,
secret persistence, cost dashboards, or persistent prompt/token telemetry. Broader safety and
persistence hardening remain Stage 6 work.
