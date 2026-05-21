# LLM Answer Generation Iteration Plan

Status: draft

Created on: 2026-05-21

## 1. Goal

The next major iteration should replace template-built answers with real LLM-generated answers.
The LLM should produce the user-facing narrative, while the system still enforces the existing
traceability contract:

- every factual claim is tied to persisted evidence,
- every citation resolves to an evidence item,
- unsupported or unsafe requests return a limited answer,
- deterministic checks remain the final quality gate.

This iteration is not just "calling an LLM somewhere." The success condition is that
`build_cited_answer` is no longer the normal answer path for completed runs.

## 2. Current State

The MVP already has the right skeleton for this change:

- `pipeline.py` retrieves news and optional market data, normalizes evidence, then calls
  `build_cited_answer` or `build_limited_answer`.
- `answering.py` currently constructs final answers with deterministic strings.
- `models.py` already has `AgentResult`, `AnswerClaim`, `Citation`, and `EvidenceItem` models.
- `evaluation/checks.py` validates citation resolution, fact evidence, and unsafe investment
  advice patterns.

The main gap is that answer generation is not yet a replaceable component. The template builder is
mixed directly into the pipeline as the only successful answer path.

## 3. Non-Goals

Keep this iteration focused. Do not introduce these unless they become required by the LLM answer
path:

- LangGraph or multi-agent routing,
- KMS retrieval,
- a full provider marketplace,
- LLM-as-judge scoring as the only quality gate,
- broad financial modeling or recommendations,
- automatic trading or buy/sell/hold advice.

## 4. Target Architecture

The target flow should be:

```text
question
  -> question plan
  -> news and market evidence retrieval
  -> evidence normalization
  -> answer context assembly
  -> LLM answer generator
  -> structured output validation
  -> deterministic quality gate
  -> completed or limited AgentResult
```

Introduce a narrow generation boundary:

```text
AnswerGenerator
  generate_answer(context: AnswerGenerationContext) -> AgentResult

LLMClient
  generate_json(request: LLMRequest) -> LLMResponse
```

Suggested modules:

```text
src/financial_news_agent/answering/
  __init__.py
  base.py
  template.py
  llm.py
  prompts.py

src/financial_news_agent/llm/
  __init__.py
  base.py
  fake.py
  openai_compatible.py
```

The generator owns answer construction. The pipeline owns retrieval, safety pre-checks,
quality-gate fallback, and provider selection.

## 5. LLM Output Contract

The LLM must return structured JSON that can be validated before becoming an `AgentResult`.

Proposed draft model:

```text
LLMAnswerDraft
  answer_markdown: str
  claims: list[LLMClaimDraft]
  warnings: list[LLMWarningDraft]

LLMClaimDraft
  claim_text: str
  claim_type: fact | inference | forecast | caveat
  evidence_ids: list[str]
  confidence: float

LLMWarningDraft
  code: str
  message: str
```

Validation rules:

- factual claims require at least one evidence ID,
- every evidence ID must exist in the current run,
- generated citations must not refer to source URLs directly unless they map through evidence IDs,
- forecasts and inferences must use uncertainty language,
- final answer must not include disallowed investment advice,
- output parsing failures become a limited answer with an `llm_output_invalid` warning.

The final `AgentResult` should still use the existing `AnswerClaim` and `Citation` models. The LLM
does not get to invent the final persistence contract.

## 6. Prompting Strategy

Use one carefully bounded answer-generation prompt. The prompt should provide:

- the user question,
- the planned entity and tickers,
- the answer policy,
- evidence records as compact JSON,
- required output schema,
- explicit citation rules,
- explicit prohibited behavior.

The prompt should tell the LLM to:

- answer only from supplied evidence,
- cite evidence IDs in every factual claim,
- separate facts from cautious interpretation,
- mention evidence gaps instead of filling them,
- avoid investment recommendations,
- keep the answer concise.

Do not ask the model to fetch sources or browse. Retrieval remains the pipeline's job.

## 7. Implementation Stages

The detailed staged implementation table lives in
[`llm-answer-generation-staged-execution-plan.md`](llm-answer-generation-staged-execution-plan.md).
The stages below are the strategic summary; use the staged execution plan for file-level tasks,
non-goals, and exit criteria.

### Stage 1: Make Answer Generation Replaceable

Create the `AnswerGenerator` interface and move the current deterministic builder behind a
`TemplateAnswerGenerator`.

Tasks:

- add `AnswerGenerationContext` for question, run ID, plan metadata, evidence, and warnings,
- move current `build_cited_answer` behavior into the template generator,
- keep `build_limited_answer` available as the common fallback builder,
- add config for `FINANCIAL_ANSWER_GENERATOR=template|llm`,
- default to `template` until the LLM path is validated.

Acceptance:

- all current tests pass unchanged,
- the pipeline can select an answer generator through config,
- no live LLM key is required for CI.

### Stage 2: Add LLM Generator with Fake Client

Implement `LLMAnswerGenerator` against an injected `LLMClient`, but first use a deterministic fake
client in tests.

Tasks:

- define `LLMRequest`, `LLMResponse`, and `LLMClient`,
- build the prompt from `AnswerGenerationContext`,
- parse JSON into `LLMAnswerDraft`,
- convert the draft into `AgentResult`,
- map parse, schema, timeout, and provider errors into limited answers.

Acceptance:

- fixture-backed tests prove the final answer is generated from fake LLM output,
- tests fail if the final answer still contains template-only phrases such as
  `Fixture-backed answer for:`,
- invalid fake LLM output produces a limited answer and warning.

### Stage 3: Connect a Real LLM Provider

Add the first real provider behind `LLMClient`. Keep the integration provider-neutral at the
pipeline boundary.

Tasks:

- add environment config for provider name, model, API key, base URL, timeout, and max retries,
- implement one async provider client,
- record token usage, model name, latency, and retry count in run warnings or metadata,
- ensure secrets are never persisted or printed,
- add a live smoke test skipped unless the required API key is present.

Acceptance:

- one manual live run returns a non-template, cited answer,
- provider failure falls back to a limited answer,
- offline tests still pass without network access.

### Stage 4: Harden Citations and Safety

LLM output needs stricter post-processing than the template path.

Tasks:

- require all generated factual claims to resolve to evidence IDs,
- generate `Citation` objects from the validated claim evidence map,
- add a check that each cited evidence ID appears in the rendered answer or claim map,
- add answer-level safety checks for recommendation language,
- add a max evidence payload size and truncation warning,
- preserve a concise prompt trace or prompt hash for debugging.

Acceptance:

- unsupported factual claims are rejected before completion,
- unsafe recommendation phrasing produces a limited answer,
- truncated evidence produces an explicit warning,
- the persisted run remains auditable through evidence, claims, and citations.

### Stage 5: Upgrade the Evaluation Harness

Extend the current regression harness so the LLM path has measurable behavior.

Tasks:

- add fake-LLM regression cases for successful, insufficient, unsafe, and malformed-output runs,
- add an optional live-provider evaluation mode,
- track status, warning count, citation count, model, latency, token usage, and failure reason,
- add a regression assertion that completed LLM answers are not identical to template output,
- document how to run offline and live evaluations.

Acceptance:

- offline evaluation is deterministic,
- live evaluation is opt-in and skipped without credentials,
- reports show whether a failure came from retrieval, provider call, parsing, validation, or safety.

### Stage 6: Promote LLM as the Normal Completed Path

After the fake and live paths are stable, switch the intended production path to LLM generation.

Tasks:

- update README usage examples,
- document required environment variables,
- keep template generation as an offline fallback and test helper,
- update plan status and archive completed implementation tracks.

Acceptance:

- default local fixture tests remain deterministic,
- configured live runs use LLM generation for completed answers,
- template answer generation is no longer described as the product behavior.

## 8. Configuration Draft

Suggested environment variables:

```text
FINANCIAL_ANSWER_GENERATOR=template|llm
FINANCIAL_LLM_PROVIDER=openai_compatible
FINANCIAL_LLM_MODEL=<model-name>
FINANCIAL_LLM_API_KEY=<secret>
FINANCIAL_LLM_BASE_URL=<optional-provider-base-url>
FINANCIAL_LLM_TIMEOUT_SECONDS=30
FINANCIAL_LLM_MAX_RETRIES=2
FINANCIAL_LLM_MAX_EVIDENCE_CHARS=12000
```

The config should allow tests to inject a fake client directly so unit tests do not depend on
environment variables.

## 9. Definition of Done

This iteration is complete when:

- the successful answer path can call a real LLM provider,
- generated answers are not template strings,
- every completed answer still has validated claims and citations,
- provider, parsing, and safety failures degrade to limited answers,
- offline tests run without credentials,
- at least one skipped-live test documents the real provider path,
- docs explain how to run template, fake LLM, and live LLM modes.

## 10. Main Risks

- The LLM may produce fluent unsupported claims. Mitigation: schema validation plus deterministic
  citation checks before `AgentResult` completion.
- The prompt may grow too large as evidence expands. Mitigation: evidence compaction and explicit
  truncation warnings.
- Live provider tests may become flaky. Mitigation: keep them opt-in and use fake-client regression
  tests for CI.
- The generated answer may cite evidence IDs mechanically without real support. Mitigation: add a
  later citation-support judge only after deterministic checks and human-readable traces are useful.
