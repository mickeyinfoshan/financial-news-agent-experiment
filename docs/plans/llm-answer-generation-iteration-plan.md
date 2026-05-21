# LLM Answer Generation Iteration Plan

Status: draft

Created on: 2026-05-21

Updated on: 2026-05-21 after plan review

## 1. Goal

The next major iteration should replace template-built completed answers with real LLM-generated
answers. The LLM should produce the user-facing narrative, while the application still owns the
audit and safety contract:

- every factual claim is tied to persisted evidence,
- every citation resolves to an evidence item,
- answer text uses a defined citation marker format,
- unsupported or unsafe requests return a limited answer,
- deterministic checks remain the final quality gate.

The success condition is that `build_cited_answer` is no longer the normal completed-answer path
when LLM mode is configured. Template generation remains available only as offline fallback and
test support.

## 2. Current State

The MVP already has the right skeleton for this change:

- `pipeline.py` retrieves news and optional market data, normalizes evidence, then calls
  `build_cited_answer` or `build_limited_answer`.
- `answering.py` currently constructs final answers with deterministic strings.
- `models.py` already has `AgentResult`, `AnswerClaim`, `Citation`, and `EvidenceItem` models.
- `evaluation/checks.py` validates citation resolution, fact evidence, and unsafe investment
  advice patterns.

The existing tests are the migration contract. Do not add a separate documentation-only inventory
stage before refactoring; if a behavior matters, protect it with tests.

## 3. Non-Goals

Keep this iteration focused. Do not introduce these unless the LLM answer path creates a concrete
need:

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
  -> ranked answer context assembly
  -> answer generator
  -> structured output validation
  -> deterministic quality gate
  -> completed or limited AgentResult
```

Introduce two narrow boundaries:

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
quality-gate fallback, provider selection, and automatic degradation.

## 5. Citation Format

Use one citation format in generated markdown from the first LLM stage:

```text
The company reported strong AI infrastructure demand. [ev_001]
Export-control uncertainty remains a risk. [ev_002][ev_003]
```

Rules:

- citations are inline square-bracket evidence ID markers,
- each marker must exactly match an `EvidenceItem.evidence_id`,
- multiple evidence IDs appear as adjacent markers,
- raw URLs and provider source IDs are not citation markers,
- numeric footnotes such as `[1]` are out of scope for this iteration,
- completed LLM answers must include at least one cited factual sentence.

The UI can later render these markers differently, but the first implementation should keep the
stored answer text simple and auditable.

## 6. LLM Output Contract

Start with the smallest useful structured contract. Do not ask the LLM for uncalibrated confidence
scores or claim taxonomy until there is a concrete consumer for those fields.

Proposed draft model:

```text
LLMAnswerDraft
  answer_markdown: str
  supported_claims: list[LLMSupportedClaimDraft]
  caveats: list[str]

LLMSupportedClaimDraft
  claim_text: str
  evidence_ids: list[str]
```

Application mapping:

- `supported_claims` become `AnswerClaim(claim_type = fact)`,
- `evidence_ids` become `Citation` records after validation,
- `caveats` are user-visible evidence limitations, not provider warnings; completed answers map
  them to `AnswerClaim(claim_type = caveat)` and limited answers may include them in the reason
  context,
- prompt/version/provider metadata is stored outside the LLM's claim draft.

Validation rules:

- every supported claim requires at least one evidence ID,
- every evidence ID must exist in the current run,
- the set of claim evidence IDs must exactly match the set of `[evidence_id]` markers in
  `answer_markdown`,
- every bracketed evidence marker in `answer_markdown` must resolve to included evidence,
- every supported claim's normalized text must appear in `answer_markdown`,
- `answer_markdown` must not exceed `max_answer_chars` from config; default is 2400 characters,
- valid JSON with missing required fields is invalid output,
- partial JSON, provider error payloads, and schema mismatches become limited answers with
  structured warnings,
- final answer text must pass the financial-safety checks.

The final `AgentResult` should still use the existing `AnswerClaim` and `Citation` models. The LLM
does not get to invent the persistence contract.

## 7. Evidence Ranking and Truncation

The evidence payload limit is a total prompt-budget limit, not a random cut.

Initial ranking formula:

```text
score =
  50 * ticker_match
  + 30 * entity_match
  + 15 * title_match
  + recency_score
  + source_type_score
  + provider_diversity_score
```

Ties break by newer timestamp, source type order, provider name, then evidence ID. The exact signal
definitions live in the Stage 4 plan.

Initial prompt-budget defaults:

```text
max_excerpt_chars = 800
max_answer_chars = 2400
max_evidence_chars = 12000
```

Excerpt selection prefers the first paragraph or sentence containing the planned ticker/entity,
then falls back to the beginning of the excerpt. Apply per-item excerpt caps before enforcing the
total evidence payload cap.

Prompt metadata includes `omitted_evidence_count`, `omitted_evidence_ids`, and
`truncation_reason`. Omitted IDs are audit metadata only; the LLM must not cite or infer from
omitted evidence.

Minimum viable evidence for an LLM completed answer means:

- at least `plan.minimum_evidence_count` included news evidence items,
- at least one included news item matching the planned ticker/entity when the plan has one,
- at least 300 included evidence excerpt characters,
- no safety pre-check requiring a limited answer.

If the ranked payload cannot include the minimum viable evidence for the question, return a limited
answer instead of asking the LLM to infer across missing context.

## 8. Prompting Strategy

Use one versioned answer-generation prompt. The prompt should provide:

- prompt version,
- user question,
- planned entity and tickers,
- requested time window and `as_of`,
- citation marker format,
- answer policy,
- compact ranked evidence records,
- omitted evidence count when truncated,
- possible contradiction hints generated from conservative cue pairs,
- required output schema,
- explicit prohibited behavior.

The prompt should tell the LLM to:

- answer only from supplied evidence,
- cite evidence IDs inline using `[evidence_id]`,
- handle prompted contradiction hints by naming the conflict and citing both sides,
- order narrative by importance, with dates included where timing matters,
- synthesize across sources only when the same point is supported by evidence,
- mention evidence gaps instead of filling them,
- avoid recommendations, suitability claims, guarantees, target prices, or position sizing,
- keep the answer concise.

Do not ask the model to fetch sources or browse. Retrieval remains the pipeline's job. Entity
disambiguation remains in question planning; if the plan cannot identify the entity confidently,
the LLM path should receive a limited-answer context rather than guessing.

## 9. Evaluation Strategy

Evaluation starts with the fake-client stage, not after the provider is complete.

The first LLM regression cases should cover:

- successful cited fake answer,
- malformed or partial JSON,
- valid JSON with missing fields,
- provider-style error payload returned as JSON,
- hallucinated evidence IDs,
- unsafe recommendation language,
- insufficient evidence,
- output that still contains template-only phrases.

Live-provider evaluation remains opt-in. Offline fake-client cases are the CI contract.

## 10. Operational Strategy

The LLM path needs basic production guardrails before promotion:

- soft latency target for a single LLM answer run,
- hard timeout per provider call,
- max prompt evidence payload size,
- optional per-run cost metadata when token usage is available,
- model name and prompt version recorded with each generated answer,
- automatic degradation to template or limited-answer mode after repeated provider failures,
- cooldown before retrying a degraded provider,
- provider rate-limit warnings that do not crash the pipeline.

The initial automatic degradation policy should be simple: after a configured number of consecutive
LLM provider failures, skip live LLM calls for a configured cooldown window and use the template
fallback or limited-answer path with an explicit warning.

Retries apply only to transient failures: network errors, timeouts, HTTP 408, HTTP 429, and HTTP
5xx. Backoff starts at 0.5 seconds and doubles per attempt, capped at 4 seconds.

Token usage is diagnostic metadata in this iteration, not a billing dashboard. If a provider does
not return tokens, use nullable integer fields with `None` values rather than a string sentinel.

## 11. Configuration Draft

Use structured configuration objects, with environment variables as deployment overrides. Avoid
spreading provider settings as unrelated top-level fields.

Suggested shape:

```text
AgentConfig
  answer_generator: template | llm
  llm: LLMConfig

LLMConfig
  provider: openai_compatible
  model: <model-name>
  api_key_env_var: FINANCIAL_LLM_API_KEY
  base_url: <optional-provider-base-url>
  timeout_seconds: 30
  latency_target_seconds: 10
  max_retries: 2
  max_evidence_chars: 12000
  max_excerpt_chars: 800
  max_answer_chars: 2400
  failure_threshold: 3
  cooldown_seconds: 3600
  prompt_version: llm_answer_v1
```

Tests should be able to inject fake clients and config objects directly, without relying on
environment variables.

## 12. Implementation Stages

The detailed staged implementation table lives in
[`llm-answer-generation-staged-execution-plan.md`](llm-answer-generation-staged-execution-plan.md).
Each stage also has its own detailed draft plan under
[`llm-answer-generation-stages/`](llm-answer-generation-stages/README.md). Use those files for
file-level tasks, non-goals, exact formulas, and exit criteria.

Strategic summary:

| Stage | Name | Outcome |
|---|---|---|
| 1 | Generator Boundary and Citation Contract | Pipeline calls a replaceable generator and the citation marker format is fixed |
| 2 | Template Generator Migration | Existing behavior is preserved as explicit fallback/test support |
| 3 | Fake LLM and Early Evaluation | Minimal LLM draft contract works offline and regression cases start immediately |
| 4 | Prompt, Ranking, and Validation | Prompt assembly, evidence ranking/truncation, and fail-closed parsing are implemented |
| 5 | Real Provider and Degradation | One live provider works behind `LLMClient` with automatic degradation |
| 6 | Safety, Telemetry, and Persistence Hardening | LLM outputs remain auditable, safe, and diagnosable after reload |
| 7 | Promotion and Documentation | LLM is the documented completed-answer path while template remains fallback |

## 13. Definition of Done

This iteration is complete when:

- the successful answer path can call a real LLM provider,
- generated answers are not template strings,
- completed LLM answers use `[evidence_id]` citation markers,
- every completed answer still has validated claims and citations,
- provider, parsing, validation, safety, and repeated-failure cases degrade safely,
- offline fake-client tests run without credentials,
- at least one skipped-live test documents the real provider path,
- prompt version, model, provider, latency, and token usage when available are captured,
- docs explain how to run template, fake LLM, and live LLM modes.

## 14. Main Risks

- The LLM may produce fluent unsupported claims. Mitigation: minimal schema validation plus
  deterministic citation checks before `AgentResult` completion.
- The prompt may drop relevant evidence. Mitigation: deterministic evidence ranking, per-item
  excerpt caps, total payload cap, and explicit truncation warnings.
- Live provider tests may become flaky. Mitigation: keep them opt-in and use fake-client regression
  tests for CI.
- The generated answer may cite evidence IDs mechanically without real support. Mitigation: keep
  answer text, claim map, and evidence records inspectable; add a later citation-support judge only
  after deterministic checks and traces are useful.
- Provider behavior or model versions may change. Mitigation: store prompt version, model, provider,
  and validation failure reason with each run.
