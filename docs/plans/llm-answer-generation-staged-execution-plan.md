# Staged Execution Plan: LLM Answer Generation

Status: draft

Created on: 2026-05-21

Updated on: 2026-05-21 after plan review

Related plan: [`llm-answer-generation-iteration-plan.md`](llm-answer-generation-iteration-plan.md)

Detailed stage plans: [`llm-answer-generation-stages/`](llm-answer-generation-stages/README.md)

## 1. Principle

Replace template-built completed answers with LLM-generated answers in small, testable stages.

Each stage should produce one of these outcomes:

- a narrower generation boundary,
- a deterministic offline proof of the LLM path,
- a real-provider integration behind the same boundary,
- or a regression check that prevents unsupported generated answers.

Do not add a documentation-only inventory stage. The existing tests are the contract; if a behavior
must survive the refactor, protect it with a test.

## 2. Stage Overview

| Stage | Plan | Outcome |
|---|---|---|
| 1 | [Generator Boundary and Citation Contract](llm-answer-generation-stages/stage-1-generator-boundary-and-citation-contract-plan.md) | Pipeline calls a replaceable generator and citation markers are defined |
| 2 | [Template Generator Migration](llm-answer-generation-stages/stage-2-template-generator-migration-plan.md) | Existing behavior lives behind `TemplateAnswerGenerator` as fallback/test support |
| 3 | [Fake LLM and Early Evaluation](llm-answer-generation-stages/stage-3-fake-llm-and-early-evaluation-plan.md) | Minimal LLM draft contract works offline and regression cases start immediately |
| 4 | [Prompt, Ranking, and Validation](llm-answer-generation-stages/stage-4-prompt-ranking-and-validation-plan.md) | Prompt assembly, evidence ranking/truncation, and fail-closed parsing are deterministic |
| 5 | [Real Provider and Degradation](llm-answer-generation-stages/stage-5-real-provider-and-degradation-plan.md) | One async provider works behind `LLMClient` with automatic degradation |
| 6 | [Safety, Telemetry, and Persistence Hardening](llm-answer-generation-stages/stage-6-safety-telemetry-and-persistence-hardening-plan.md) | LLM outputs remain auditable, safe, and diagnosable after reload |
| 7 | [Promotion and Documentation](llm-answer-generation-stages/stage-7-promotion-and-documentation-plan.md) | LLM becomes the configured completed-answer path; template remains fallback/test support |

## 3. Clarified Blocking Decisions

The detailed stage plans resolve the implementation blockers called out in review:

- Stage 3 defines `caveats`, fake-client determinism, max answer length, and claim-marker matching.
- Stage 4 defines the evidence ranking formula, tiebreakers, minimum viable evidence, per-item
  excerpt cap, omitted evidence metadata, and contradiction hints.
- Stage 5 defines transient failure classes, retry backoff, latency target versus timeout, token
  usage null semantics, and cooldown routing.
- Stage 6 defines safety regex patterns and the simplified prompt version/hash persistence model.

## 4. Standard Checks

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

## 5. Revisit Triggers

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
