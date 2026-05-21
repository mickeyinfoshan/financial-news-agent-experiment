# Live LLM Provider Notes

Updated on: 2026-05-22

Stage 5 adds one OpenAI SDK provider path behind the existing answer-generator contract. The live
path is opt-in and remains off by default. `FINANCIAL_LLM_BASE_URL` is passed to the official SDK's
`base_url` argument for custom endpoints.

## Manual Smoke Test

Set the live provider environment and run the opt-in smoke test:

```text
FINANCIAL_ANSWER_GENERATOR=llm
FINANCIAL_LLM_API_KEY=<provider-key>
FINANCIAL_LLM_MODEL=<provider-model>
uv --cache-dir .uv-cache run --extra dev pytest tests/integration/live/test_live_llm_answer_generator.py
```

Optional settings:

```text
FINANCIAL_LLM_BASE_URL=https://api.openai.com/v1
FINANCIAL_LLM_TIMEOUT_SECONDS=30
FINANCIAL_LLM_LATENCY_TARGET_SECONDS=10
FINANCIAL_LLM_MAX_RETRIES=2
FINANCIAL_LLM_FAILURE_THRESHOLD=3
FINANCIAL_LLM_COOLDOWN_SECONDS=3600
```

## Failure Behavior

The OpenAI SDK handles provider-call retry behavior according to `FINANCIAL_LLM_MAX_RETRIES`.
Invalid model output and safety failures are not retried by the provider client; they fail closed in
the answer generator.

After repeated provider-call failures, the degrading generator enters a cooldown window and routes
the prepared `AnswerGenerationContext` to `TemplateAnswerGenerator`. The fallback adds an
`llm_degraded_to_template` warning so the run remains auditable.

If token usage is absent from the provider response, `prompt_tokens`, `completion_tokens`, and
`total_tokens` remain `None`. Cost and token-based throttling should only use token totals when
`total_tokens` is present.
