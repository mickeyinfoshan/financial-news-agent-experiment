# Stage 3 Track: Fake LLM and Early Evaluation

Status: implemented

Updated on: 2026-05-21

Plan: [`../../../plans/llm-answer-generation-stages/stage-3-fake-llm-and-early-evaluation-plan.md`](../../../plans/llm-answer-generation-stages/stage-3-fake-llm-and-early-evaluation-plan.md)

## Scope

This stage implements the first offline LLM answer path without a live provider. A deterministic
`FakeLLMClient` can now feed `LLMAnswerGenerator`, which parses a minimal JSON draft, validates
claim-to-marker citations, maps supported claims into `AgentResult`, and fails closed to limited
answers for provider, parsing, validation, template-leak, and safety failures.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Add `LLMClient`, `LLMRequest`, and `LLMResponse` | Done | `src/financial_news_agent/llm/base.py` |
| Add deterministic `FakeLLMClient` scenarios | Done | `src/financial_news_agent/llm/fake.py` |
| Add LLM draft models and validators | Done | `src/financial_news_agent/answering/llm.py` |
| Add `LLMAnswerGenerator` with injected client | Done | `src/financial_news_agent/answering/llm.py` |
| Convert validated draft output into `AgentResult` | Done | `src/financial_news_agent/answering/llm.py` |
| Add pipeline injection point for custom answer generators | Done | `src/financial_news_agent/pipeline.py` |
| Add fake LLM regression cases | Done | `src/financial_news_agent/evaluation/harness.py` |
| Add LLM package README | Done | `src/financial_news_agent/llm/README.md` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Fake LLM path can complete without API keys or network access | Verified | Pipeline integration test uses `LLMAnswerGenerator(FakeLLMClient("success"))`. |
| Success scenario produces completed non-template output | Verified | Unit and integration tests assert the answer lacks template-only phrases. |
| Supported claims generate resolving citations | Verified | Unit tests assert claim evidence IDs and citation evidence IDs. |
| Claim evidence IDs and markdown markers match exactly | Verified | `LLMAnswerGenerator` validates exact set equality before completion. |
| Malformed, partial, missing-field, provider-error, and hallucinated-ID outputs fail closed | Verified | Unit tests cover required fake scenarios. |
| Unsafe recommendation output returns limited answer | Verified | Pipeline quality gate downgrades the unsafe fake response. |
| Regression harness starts covering LLM failures | Verified | `fake_llm_regression_cases` cover success and initial failure modes. |

## Verification

Commands run on 2026-05-21:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_fake_llm_client.py tests/unit/test_llm_answer_generator_fake.py tests/integration/test_llm_answer_path_fake.py tests/unit/test_regression_harness_unit.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- targeted pytest: 18 passed,
- full pytest: 53 passed, 1 skipped,
- ruff: all checks passed.

## Deferred

Stage 3 intentionally does not add live provider calls, retry logic, confidence scores,
LLM-provided claim types, or LLM-as-judge scoring. Prompt ranking and stricter prompt assembly
remain Stage 4 work.
