# LLM Answer Generation Stage 3 Audit: Fake LLM And Early Evaluation

Status: partial

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/llm-answer-generation/stages/stage-3-fake-llm-and-early-evaluation-plan.md`](../completed/llm-answer-generation/stages/stage-3-fake-llm-and-early-evaluation-plan.md)
- Track: [`../completed/llm-answer-generation/tracks/stage-3-fake-llm-and-early-evaluation.md`](../completed/llm-answer-generation/tracks/stage-3-fake-llm-and-early-evaluation.md)
- Stage commit: `6ff5b16 feat(stage-3): add fake llm answer path`

## Result

LLM Answer Generation Stage 3 is partial. The offline fake LLM path, draft validation, fail-closed
limited answers, and initial regression cases were implemented, but the stage plan's
`max_answer_chars from config` decision was not implemented as configuration.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add `LLMClient`, `LLMRequest`, and `LLMResponse` | Passed | `src/financial_news_agent/llm/base.py` defines all three contracts. |
| Add draft models and validators | Passed | `src/financial_news_agent/answering/llm.py` defines `LLMAnswerDraft`, `LLMSupportedClaimDraft`, and validators. |
| Add deterministic `FakeLLMClient` with required scenarios | Passed | `src/financial_news_agent/llm/fake.py` implements `success`, `malformed_json`, `partial_json`, `missing_required_fields`, `hallucinated_evidence_id`, `unsafe_recommendation`, `provider_error_json`, `provider_exception`, and `template_phrase_leak`. |
| Add `LLMAnswerGenerator` that accepts an injected client | Passed | `LLMAnswerGenerator.__init__` accepts `client: LLMClient`; pipeline also accepts an injected `answer_generator`. |
| Convert validated draft output into `AgentResult`, `AnswerClaim`, and `Citation` | Passed | `LLMAnswerGenerator._result_from_draft` builds completed `AgentResult`, fact/caveat claims, and citations. |
| Add first fake-client regression cases to the harness | Passed | `evaluation/harness.py` adds `fake_llm_regression_cases` and fake LLM case routing. |
| Enforce answer length via `max_answer_chars` from config | Partial | `LLMAnswerGenerator` has a constructor parameter defaulting to `2400`, but `AgentConfig` has no `max_answer_chars` setting in this commit. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Live provider calls | Not found. |
| Retry logic | Not found. |
| Confidence scores from the LLM | Not found; confidence values are assigned by code. |
| LLM-provided claim types | Not found; generated claims are mapped to code-owned claim types. |
| LLM-as-judge scoring | Not found. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Fake LLM path can complete without API keys or network access | Passed | `test_pipeline_can_use_fake_llm_answer_generator` injects `LLMAnswerGenerator(FakeLLMClient("success"))`. |
| Regression coverage starts in this stage | Passed | `fake_llm_regression_cases` adds success and failure-mode cases to the harness. |
| `pytest` and `ruff check .` pass | Track-recorded only | Track records pytest and ruff results; this audit does not use test reruns as pass evidence. |

## Deviation Notes

- The plan states: `answer_markdown` must not exceed `max_answer_chars` from config, defaulting to
  2400 characters.
- The implementation enforces a `max_answer_chars` limit, but it is an `LLMAnswerGenerator`
  constructor argument rather than an `AgentConfig` field.
- Because this is a plan decision rather than a later-stage feature, this stage is marked
  `partial`. Audit progression continues by user instruction.

## Iteration Impact Assessment

Impact on continued iteration: low, not a current blocker.

This is a historical stage-order deviation rather than a live product gap. Later implementation
adds `llm_max_answer_chars` to `AgentConfig`, maps it into the LLM runtime config, and passes
`llm_config.max_answer_chars` into `LLMAnswerGenerator` from the pipeline. Continuing work can rely
on configurable answer-length enforcement in the current codebase.

Residual risk: when reasoning about the archived Stage 3 commit in isolation, it should not be
treated as proof that runtime config already controlled answer length. Future answer-generation or
agentic repair iterations should preserve the current config path when refactoring generator
construction.
