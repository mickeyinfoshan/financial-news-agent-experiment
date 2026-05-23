# LLM Answer Generation Stage 5 Audit: Real Provider And Degradation

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/llm-answer-generation/stages/stage-5-real-provider-and-degradation-plan.md`](../completed/llm-answer-generation/stages/stage-5-real-provider-and-degradation-plan.md)
- Track: [`../completed/llm-answer-generation/tracks/stage-5-real-provider-and-degradation.md`](../completed/llm-answer-generation/tracks/stage-5-real-provider-and-degradation.md)
- Stage commit range: `1c67867 feat(stage-5): add live llm provider degradation` plus `11cf404 fix(stage-5): use official openai sdk provider` and `a51c619 fix(stage-5): tighten llm prompt output contract`

## Result

LLM Answer Generation Stage 5 passed. The final stage state uses one OpenAI SDK provider behind
`LLMClient`, structured configuration, SDK timeout/retry settings, typed token usage, and
template degradation routing without adding multiple providers, provider ranking, streaming UI,
secret persistence, or a cost dashboard.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Implement one OpenAI SDK client behind `LLMClient` | Passed | `src/financial_news_agent/llm/openai.py` defines `OpenAILLMClient` using the official `openai.OpenAI` SDK. |
| Pass `base_url` through the official SDK | Passed | `OpenAILLMClient._client` passes `base_url=self.config.base_url`; `test_openai_llm_client_creates_sdk_client_with_base_url_and_retry_config` asserts it. |
| Keep the pipeline provider-neutral | Passed | `pipeline.py` still selects an `AnswerGenerator`; `llm` mode builds a generator behind the same interface. |
| Keep live tests opt-in and skipped without credentials | Passed | `tests/integration/live/test_live_llm_answer_generator.py` skips when `FINANCIAL_LLM_API_KEY` is absent. |
| Delegate retry to OpenAI SDK via `max_retries` | Passed | `OpenAILLMClient._client` passes `max_retries`; tests assert the configured value. |
| Add timeout and latency target handling | Passed | `LLMConfig` includes `timeout_seconds` and `latency_target_seconds`; `OpenAILLMClient` passes timeout and records latency metadata. |
| Add degradation state and generator routing | Passed | `answering/degradation.py` defines `ProviderFailureState` and `DegradingAnswerGenerator`. |
| Add `llm_degraded_to_template` warning | Passed | `_degraded_warning` emits `llm_degraded_to_template` with cooldown metadata. |
| Add typed optional token usage | Passed | `llm/base.py` defines `TokenUsage`; `OpenAILLMClient` maps SDK usage fields or leaves them `None`. |
| Add structured provider config | Passed | `config.py` defines `LLMConfig` and `AgentConfig.llm_config`. |
| Capture provider, model, latency, retry count, and token usage metadata | Passed | `OpenAILLMClient.generate_json` returns `LLMResponse(provider, model, token_usage, metadata)` with latency and SDK retry metadata. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Multiple live providers | Not found; only OpenAI provider is supported. |
| Provider ranking | Not found. |
| Streaming UI | Not found. |
| Secret persistence | Not found. |
| Live tests that run by default in CI | Not found; live test is skipped without credentials. |
| Cost dashboard | Not found. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Configured live run returns a non-template cited answer | Ready / opt-in | The live smoke test configures `answer_generator="llm"` and asserts completed, cited, non-template output when credentials exist. |
| Missing credentials skip live tests and produce clear manual-run warnings | Passed | Live test has an explicit skip reason; `test_llm_answer_generator_missing_key_fails_closed` asserts `llm_provider_error`. |
| Timeout, rate-limit, invalid JSON, and provider exceptions degrade safely | Passed | `test_openai_llm_client_wraps_sdk_errors` covers SDK timeout/connection/status errors; LLM answer generator fail-closes invalid output. |
| Repeated provider failures trigger cooldown and skip live calls | Passed | `test_degrading_generator_enters_cooldown_after_repeated_provider_failures` asserts cooldown state, template output, and skipped live call metadata. |
| Offline tests pass without network access | Track-recorded only | Track records offline test results; this audit does not use test reruns as pass evidence. |

## Deviation Notes

The initial `1c67867` implementation used an OpenAI-compatible hand-written client, then
`11cf404` replaced it with the official OpenAI SDK. The audit uses the amended Stage 5 final state
because the track explicitly records that amendment.
