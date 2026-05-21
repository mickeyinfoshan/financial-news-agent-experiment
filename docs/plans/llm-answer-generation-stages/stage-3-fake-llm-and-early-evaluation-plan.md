# Stage 3 Plan: Fake LLM and Early Evaluation

Status: draft

Created on: 2026-05-21

Parent plan: [`../llm-answer-generation-staged-execution-plan.md`](../llm-answer-generation-staged-execution-plan.md)

## Goal

Prove that minimal LLM-style structured output can become a valid `AgentResult` without network
access, and start LLM regression coverage immediately.

## Draft Contract

Use the smallest useful draft model:

```text
LLMAnswerDraft
  answer_markdown: str
  supported_claims: list[LLMSupportedClaimDraft]
  caveats: list[str]

LLMSupportedClaimDraft
  claim_text: str
  evidence_ids: list[str]
```

Do not ask the LLM for confidence scores or claim types in this stage.

## Caveat Semantics

- `caveats` are user-visible limitations about the answer, usually caused by evidence gaps.
- Examples: "The available evidence does not include management guidance" or "Market data was not
  available for this run."
- Caveats are not provider errors, validation errors, or safety warnings. Those remain
  `RunWarning` records.
- In completed answers, validated caveats become `AnswerClaim(claim_type = CAVEAT)` with no
  evidence IDs and may be appended to a short `Caveats:` section if missing from the markdown.
- In limited answers, caveats can be included in the limited-answer reason context.
- Caveats are capped at three items and 200 characters each. Overlong caveats invalidate the draft.

## Fake Client Design

- `FakeLLMClient` is scenario-driven and deterministic.
- The same scenario plus same `LLMRequest` returns the same `LLMResponse`.
- The success scenario should inspect the request for included evidence IDs and use the first valid
  evidence ID in the generated answer.
- Tests select scenarios explicitly; no random behavior is allowed.

Required scenarios:

```text
success
malformed_json
partial_json
missing_required_fields
hallucinated_evidence_id
unsafe_recommendation
provider_error_json
provider_exception
template_phrase_leak
```

## Validation Decisions

- `answer_markdown` must not exceed `max_answer_chars` from config. Default: 2400 characters.
- Overlong answers are rejected with `llm_answer_too_long`; do not truncate accepted answers because
  truncation can break citations.
- The union of `supported_claims[*].evidence_ids` must exactly match the set of evidence markers
  extracted from `answer_markdown`.
- Every `supported_claim.claim_text` should be present in normalized form in `answer_markdown`.
- Empty `supported_claims` can only produce a limited answer.

## Tasks

- Add `LLMClient`, `LLMRequest`, and `LLMResponse`.
- Add draft models and validators.
- Add deterministic `FakeLLMClient` with required scenarios.
- Add `LLMAnswerGenerator` that accepts an injected client.
- Convert validated draft output into `AgentResult`, `AnswerClaim`, and `Citation`.
- Add first fake-client regression cases to the existing harness.

## Suggested Files

```text
src/financial_news_agent/llm/base.py
src/financial_news_agent/llm/fake.py
src/financial_news_agent/llm/__init__.py
src/financial_news_agent/answering/llm.py
src/financial_news_agent/evaluation/harness.py
tests/unit/test_llm_answer_generator_fake.py
tests/unit/test_fake_llm_client.py
tests/integration/test_llm_answer_path_fake.py
tests/integration/test_regression_harness.py
```

## Tests

- Success scenario produces a completed non-template answer.
- Supported claims generate citations that resolve to evidence.
- Claim evidence IDs and markdown evidence markers match exactly as sets.
- Malformed, partial, missing-field, provider-error, and hallucinated-ID outputs return limited
  answers with structured warnings.
- Unsafe recommendation output returns a limited answer.
- Offline regression report distinguishes provider, parsing, validation, and safety failures.

## Non-Goals

- Live provider calls.
- Retry logic.
- Confidence scores.
- LLM-provided claim types.
- LLM-as-judge scoring.

## Exit Criteria

- The fake LLM path can complete without API keys or network access.
- Regression coverage starts in this stage.
- `pytest` and `ruff check .` pass.
