# Staged Execution Plan: LLM Answer Generation

Status: draft

Created on: 2026-05-21

Related plan: [`llm-answer-generation-iteration-plan.md`](llm-answer-generation-iteration-plan.md)

## 1. Principle

Replace template-built completed answers with LLM-generated answers in small, testable stages.

Each stage should produce one of these outcomes:

- a narrower generation boundary,
- a deterministic offline proof of the LLM path,
- a real-provider integration behind the same boundary,
- or a regression check that prevents unsupported generated answers.

Do not let "use an LLM" weaken the existing audit contract. The LLM can draft the answer, but the
application still owns validation, citations, safety fallback, persistence, and tests.

## 2. Stage Overview

| Stage | Name | Outcome |
|---|---|---|
| 0 | Baseline Contract Inventory | Current answer, pipeline, storage, and checks are mapped before code movement |
| 1 | Answer Generator Boundary | Pipeline calls an `AnswerGenerator` interface instead of direct template functions |
| 2 | Template Generator Migration | Existing behavior lives behind `TemplateAnswerGenerator` with tests unchanged |
| 3 | LLM Draft Contract and Fake Client | Fake LLM output can become a validated `AgentResult` offline |
| 4 | Prompt Assembly and Output Validation | Prompt builder, evidence compaction, JSON parsing, and limited-answer failures are hardened |
| 5 | Real LLM Provider Client | One async provider can generate cited answers behind `LLMClient` |
| 6 | Citation and Safety Hardening | Generated answers fail closed when claims, citations, or advice language are unsafe |
| 7 | LLM Evaluation Harness | Offline fake-LLM cases and opt-in live cases report LLM-specific failure modes |
| 8 | Promotion and Documentation | LLM becomes the configured completed-answer path; template remains fallback/test support |

## 3. Stage 0: Baseline Contract Inventory

Goal: document exactly what must survive before touching the answer path.

Implement:

- inventory current call flow from `run_financial_news_answer_async` to `build_cited_answer`,
- list current `AgentResult`, `AnswerClaim`, `Citation`, and `RunWarning` invariants,
- list current deterministic checks and storage reload expectations,
- identify phrases and answer shapes that prove the output is still template-generated,
- create a short migration note that later stages can use as a checklist.

Suggested files:

```text
docs/notes/llm-answer-generation-contract-inventory.md
```

Do not implement:

- new LLM code,
- provider configuration,
- prompt templates,
- model dependencies.

Exit criteria:

- the note names every current traceability invariant that must remain true,
- the note identifies the template-only phrases tests should later reject,
- no runtime behavior changes.

## 4. Stage 1: Answer Generator Boundary

Goal: make answer generation replaceable without changing output behavior.

Implement:

- `AnswerGenerationContext` containing run ID, question, plan metadata, evidence, and warnings,
- `AnswerGenerator` protocol or abstract base,
- pipeline selection point for an answer generator,
- config field for `FINANCIAL_ANSWER_GENERATOR`,
- validation that unsupported generator names fail clearly.

Suggested files:

```text
src/financial_news_agent/answering/base.py
src/financial_news_agent/answering/__init__.py
src/financial_news_agent/config.py
src/financial_news_agent/pipeline.py
tests/unit/test_answer_generator_selection.py
```

Do not implement:

- an LLM provider,
- prompt construction,
- output JSON parsing,
- changed answer wording.

Exit criteria:

- pipeline no longer directly depends on a single successful-answer function,
- `FINANCIAL_ANSWER_GENERATOR=template` is accepted,
- unsupported generator names raise a clear configuration error,
- current integration tests still pass.

## 5. Stage 2: Template Generator Migration

Goal: preserve the old behavior as an explicit fallback and test helper.

Implement:

- move current cited-answer construction into `TemplateAnswerGenerator`,
- keep `build_limited_answer` as the shared fallback path,
- preserve claim IDs, citation IDs, warning behavior, and market-context handling,
- add tests proving template output matches the pre-migration behavior for fixture cases.

Suggested files:

```text
src/financial_news_agent/answering/template.py
src/financial_news_agent/answering/__init__.py
tests/unit/test_template_answer_generator.py
tests/integration/test_news_proof_slice.py
tests/integration/test_market_context.py
```

Do not implement:

- fake LLM behavior,
- real LLM client behavior,
- changed storage schema,
- new regression harness metrics.

Exit criteria:

- existing fixture smoke answer remains byte-for-byte equivalent or intentionally documented,
- market data still produces citeable claims,
- insufficient evidence still returns a limited answer,
- `pytest` and `ruff check .` pass.

## 6. Stage 3: LLM Draft Contract and Fake Client

Goal: prove that LLM-style structured output can become a valid `AgentResult` without network
access.

Implement:

- `LLMClient` protocol,
- `LLMRequest` and `LLMResponse`,
- `LLMAnswerDraft`, `LLMClaimDraft`, and `LLMWarningDraft`,
- deterministic `FakeLLMClient`,
- `LLMAnswerGenerator` that accepts an injected fake client,
- draft-to-`AgentResult` conversion with generated claim and citation IDs.

Suggested files:

```text
src/financial_news_agent/llm/base.py
src/financial_news_agent/llm/fake.py
src/financial_news_agent/llm/__init__.py
src/financial_news_agent/answering/llm.py
tests/unit/test_llm_answer_generator_fake.py
tests/integration/test_llm_answer_path_fake.py
```

Do not implement:

- live provider calls,
- retry logic,
- model pricing or cost dashboards,
- LLM-as-judge scoring.

Exit criteria:

- fake LLM output produces a completed result with non-template answer text,
- factual fake claims generate citations that resolve to evidence,
- fake malformed JSON returns a limited answer with an `llm_output_invalid` warning,
- no tests require API keys or network access.

## 7. Stage 4: Prompt Assembly and Output Validation

Goal: make the prompt and parser strict enough that provider output can fail closed.

Implement:

- prompt builder for question, plan metadata, policy, schema, and compact evidence records,
- configurable `FINANCIAL_LLM_MAX_EVIDENCE_CHARS`,
- deterministic evidence truncation with a warning,
- JSON parsing that rejects unknown or missing required fields,
- validation that all evidence IDs in draft claims exist in the run,
- validation that factual claims have evidence and caveats can remain uncited.

Suggested files:

```text
src/financial_news_agent/answering/prompts.py
src/financial_news_agent/answering/llm.py
src/financial_news_agent/config.py
tests/unit/test_llm_prompt_builder.py
tests/unit/test_llm_output_validation.py
```

Do not implement:

- real provider credentials,
- provider retry behavior,
- changes to persisted table count,
- broad prompt variants per provider.

Exit criteria:

- prompt snapshots or assertions prove the evidence IDs are included,
- oversized evidence creates a truncation warning,
- hallucinated evidence IDs produce a limited answer,
- unsafe or invalid drafts cannot produce `AgentStatus.COMPLETED`.

## 8. Stage 5: Real LLM Provider Client

Goal: connect one real LLM provider without changing the pipeline or generator contracts.

Implement:

- async provider client behind `LLMClient`,
- config for provider, model, API key, optional base URL, timeout, and retries,
- bounded retries for timeout and transient provider failures,
- structured provider warnings for missing key, timeout, rate limit, and invalid response,
- usage metadata capture for model, latency, retry count, and token usage when available,
- opt-in live smoke test skipped without credentials.

Suggested files:

```text
src/financial_news_agent/llm/openai_compatible.py
src/financial_news_agent/config.py
tests/integration/live/test_live_llm_answer_generator.py
docs/notes/live-llm-provider-notes.md
```

Do not implement:

- multiple live providers,
- provider ranking,
- streaming UI,
- secret persistence,
- live tests that run by default in CI.

Exit criteria:

- configured live run returns a non-template, cited answer,
- missing credentials skip live tests and return a clear warning in manual runs,
- provider failures degrade to limited answers,
- offline tests still pass without network access.

## 9. Stage 6: Citation and Safety Hardening

Goal: make generated answers at least as safe and auditable as template answers.

Implement:

- generate `Citation` objects only from validated claim evidence maps,
- add a deterministic check that completed LLM answers have at least one cited factual claim,
- add a deterministic check that cited evidence IDs appear in claim maps and answer text markers,
- expand disallowed recommendation patterns based on observed LLM phrasing,
- add warnings for unsupported forecasts and overconfident causal language,
- store a prompt hash or compact prompt trace in run metadata or artifact JSON.

Suggested files:

```text
src/financial_news_agent/evaluation/checks.py
src/financial_news_agent/answering/llm.py
src/financial_news_agent/storage/repository.py
tests/unit/test_llm_citation_safety_checks.py
tests/integration/test_persisted_run_bundle.py
```

Do not implement:

- an LLM critic as the primary gate,
- claim-level natural language entailment scoring,
- new database tables unless the existing artifact JSON is insufficient,
- investment recommendation support.

Exit criteria:

- unsupported factual claims fail the quality gate,
- recommendation-like generated answers return limited results,
- persisted LLM runs reload with evidence, claims, citations, warnings, and prompt hash intact,
- template fallback still satisfies the same deterministic checks.

## 10. Stage 7: LLM Evaluation Harness

Goal: make LLM-specific regressions visible before promoting the LLM path.

Implement:

- fake-LLM regression cases for success, insufficient evidence, unsafe advice, malformed output,
  hallucinated evidence IDs, and provider error,
- optional live-provider evaluation mode,
- report fields for generator, provider, model, status, warning codes, citation count, latency,
  token usage, and failure reason,
- assertion that completed LLM answers do not contain template-only phrases,
- docs for offline and live evaluation commands.

Suggested files:

```text
src/financial_news_agent/evaluation/harness.py
tests/unit/test_regression_harness_unit.py
tests/integration/test_regression_harness.py
tests/integration/live/test_live_llm_regression_harness.py
docs/plans/evaluation-harness-design.md
```

Do not implement:

- LangSmith datasets,
- cost dashboard,
- human review queue,
- broad benchmark suite.

Exit criteria:

- offline harness runs deterministically without API keys,
- report separates retrieval, provider, parsing, validation, and safety failures,
- completed LLM outputs are proven non-template,
- live evaluation remains opt-in and skipped by default.

## 11. Stage 8: Promotion and Documentation

Goal: make LLM answer generation the normal configured behavior while keeping offline development
stable.

Implement:

- update README examples for template, fake LLM, and live LLM modes,
- document environment variables and safe defaults,
- switch intended live configuration to `FINANCIAL_ANSWER_GENERATOR=llm`,
- keep template mode for offline regression and emergency fallback,
- update this plan with completion evidence,
- move completed track documents under `docs/completed/` when the iteration finishes.

Suggested files:

```text
README.md
docs/plans/llm-answer-generation-iteration-plan.md
docs/plans/llm-answer-generation-staged-execution-plan.md
docs/completed/
```

Do not implement:

- deleting template support,
- making live credentials mandatory for local tests,
- changing the agent into an investment-advice product.

Exit criteria:

- documented live configuration uses LLM generation for completed answers,
- offline tests remain deterministic,
- docs clearly state that template generation is fallback/test behavior,
- final verification records `pytest` and `ruff check .` results.

## 12. Standard Checks

Run after each implementation stage:

```text
pytest
ruff check .
```

Run live checks only when credentials are explicitly available:

```text
pytest tests/integration/live
```

Live-provider checks must stay opt-in and skipped by default when credentials are missing.

## 13. Revisit Triggers

Add richer machinery only when a real pressure appears.

Add a second LLM provider when:

- one provider-specific failure blocks live usage,
- the `LLMClient` contract has stabilized,
- tests can prove both providers satisfy the same output contract.

Add an LLM critic when:

- deterministic checks catch syntax but miss real support problems,
- there are stored prompt/output traces to inspect,
- the critic is additive and cannot override hard citation failures.

Add new persistence tables when:

- prompt/output metadata must be queried across many runs,
- artifact JSON becomes too painful to inspect,
- retention rules differ from the parent run bundle.

Add graph orchestration when:

- repair loops are active,
- retry and fallback paths become difficult to test in plain code,
- graph traces would clarify real debugging pain.
