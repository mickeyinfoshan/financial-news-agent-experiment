# Stage 5 Plan: Real Provider and Degradation

Status: draft

Created on: 2026-05-21

Parent plan: [`../llm-answer-generation-staged-execution-plan.md`](../llm-answer-generation-staged-execution-plan.md)

## Goal

Connect one real LLM provider without changing generator contracts, and add automatic fallback
behavior for repeated provider failures.

## Provider Scope

- Implement one OpenAI-compatible async client behind `LLMClient`.
- Keep the pipeline provider-neutral.
- Live tests are opt-in and skipped without credentials.

## Retry and Backoff

Retry only transient failures:

- network connection errors,
- request timeout/read timeout,
- HTTP 408,
- HTTP 429,
- HTTP 500, 502, 503, 504.

Do not retry:

- HTTP 400, 401, 403, 404,
- provider payloads that are syntactically valid but fail output schema validation,
- safety validation failures.

Backoff:

```text
delay_seconds = min(0.5 * 2 ** (attempt_index - 1), 4.0)
```

Honor `Retry-After` for 429 when present and less than the configured timeout budget. Tests should
inject a no-op sleeper; production can use real sleep.

## Latency Target vs Timeout

- `timeout_seconds` is a hard per-provider-call limit. Default: 30 seconds.
- `latency_target_seconds` is a soft monitoring target. Default: 10 seconds.
- Exceeding the target records metadata or a warning but does not fail the run.
- Exceeding timeout follows retry/failure handling.

## Degradation Policy

Degradation is generator routing, not duplicate answer logic.

- Record consecutive provider-call failures in a lightweight in-process failure state for this
  iteration.
- After `failure_threshold` consecutive provider failures, enter degraded mode for
  `cooldown_seconds`.
- During degraded mode, skip live LLM calls and route the same `AnswerGenerationContext` to
  `TemplateAnswerGenerator`.
- Add an explicit `llm_degraded_to_template` warning.
- If template generation returns limited because evidence is insufficient, preserve that result.

Defaults:

```text
failure_threshold = 3
cooldown_seconds = 3600
```

## Token Usage

Use typed optional fields, not a string sentinel:

```text
TokenUsage
  prompt_tokens: int | None
  completion_tokens: int | None
  total_tokens: int | None
```

If the provider does not report usage, all fields are `None`. Cost estimates and token-based rate
decisions should only run when `total_tokens` is not `None`; otherwise rely on request counts and
provider error signals.

## Configuration

Use structured config:

```text
LLMConfig
  provider: openai_compatible
  model: <model-name>
  api_key_env_var: FINANCIAL_LLM_API_KEY
  base_url: <optional-provider-base-url>
  timeout_seconds: 30
  latency_target_seconds: 10
  max_retries: 2
  failure_threshold: 3
  cooldown_seconds: 3600
  prompt_version: llm_answer_v1
```

## Tasks

- Implement async OpenAI-compatible client.
- Add structured provider config.
- Add retry/backoff handling.
- Add provider failure warnings.
- Add degradation state and generator routing.
- Capture provider, model, latency, retry count, and token usage metadata.
- Add opt-in live smoke test.

## Suggested Files

```text
src/financial_news_agent/llm/openai_compatible.py
src/financial_news_agent/config.py
src/financial_news_agent/pipeline.py
tests/unit/test_llm_provider_degradation.py
tests/integration/live/test_live_llm_answer_generator.py
docs/notes/live-llm-provider-notes.md
```

## Non-Goals

- Multiple live providers.
- Provider ranking.
- Streaming UI.
- Secret persistence.
- Live tests that run by default in CI.
- Cost dashboard.

## Exit Criteria

- Configured live run returns a non-template cited answer.
- Missing credentials skip live tests and produce clear manual-run warnings.
- Timeout, rate-limit, invalid JSON, and provider exceptions degrade safely.
- Repeated provider failures trigger cooldown and skip live calls.
- Offline tests pass without network access.
