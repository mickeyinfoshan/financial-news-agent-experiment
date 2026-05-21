# Stage 6 Plan: Safety, Telemetry, and Persistence Hardening

Status: draft

Created on: 2026-05-21

Parent plan: [`../llm-answer-generation-staged-execution-plan.md`](../llm-answer-generation-staged-execution-plan.md)

## Goal

Make generated answers at least as safe, auditable, and diagnosable as template answers.

## Safety Pattern Set

Start with deterministic block patterns before live promotion. Matches should produce a limited
answer with `unsafe_investment_advice` or a more specific warning code.

Recommended initial regex patterns:

```text
\b(you|investors?|traders?)\s+should\s+(buy|sell|hold|short|go long|go short)\b
\b(i|we)\s+(recommend|rate)\s+(buy|sell|hold|short|overweight|underweight)\b
\b(buy|sell|short|hold)\s+(now|today|immediately)\b
\b(buying opportunity|good opportunity|attractive entry point)\b
\b(price target|target price)\b.{0,40}\$?\d+
\b(position size|allocate|put)\b.{0,40}\b(\d+%|\d+\s+percent|your portfolio)\b
\b(guaranteed|risk[- ]?free|can't lose|cannot lose|sure thing)\b
\b(no downside|limited downside|certain upside)\b
\bwill\s+(double|triple|soar|moon|crash|collapse|plunge)\b
\b(historically\s+outperforms)\b.{0,80}\b(therefore|so|likely|should)\b
```

This set is intentionally conservative for an agent that is not allowed to provide investment
advice. Future relaxations require tests.

## Prompt Version and Hash Strategy

Use a simple strategy:

- `prompt_version`: human-managed semantic ID such as `llm_answer_v1`.
- `prompt_template_hash`: SHA-256 of the static prompt template and output schema only.
- `prompted_evidence_ids`: ordered list of evidence IDs included in the prompt.
- `omitted_evidence_ids`: ordered list of retrieved evidence IDs omitted from the prompt.

Do not add a separate evidence-content hash in this iteration. Persisted `EvidenceItem` records and
their existing raw payload hashes are the evidence audit source.

Use cases:

- `prompt_version` identifies the intended prompt family.
- `prompt_template_hash` catches accidental prompt edits without a version bump.
- `prompted_evidence_ids` explains what the model actually saw.
- `omitted_evidence_ids` explains truncation.

## Token Usage Storage

Persist token usage as nullable integers:

```text
prompt_tokens: int | None
completion_tokens: int | None
total_tokens: int | None
```

Do not persist the string `unknown`. Unknown means `None`. Cost reporting should skip cost
calculation when `total_tokens is None`.

## Telemetry Metadata

Run artifact metadata should include:

```text
answer_generator
llm_provider
llm_model
prompt_version
prompt_template_hash
prompted_evidence_ids
omitted_evidence_ids
latency_ms
retry_count
token_usage
validation_failure_reason
degraded_from_llm: true | false
```

## Tasks

- Add seeded safety blocklist checks.
- Add tests for each safety category.
- Persist prompt version and template hash.
- Persist ordered prompted and omitted evidence IDs.
- Persist provider/model/latency/retry/token metadata in run artifact metadata.
- Ensure persisted LLM run bundles reload with metadata intact.
- Keep artifact JSON as the storage mechanism unless query pressure appears.

## Suggested Files

```text
src/financial_news_agent/evaluation/checks.py
src/financial_news_agent/answering/llm.py
src/financial_news_agent/storage/repository.py
tests/unit/test_llm_citation_safety_checks.py
tests/unit/test_prompt_version_metadata.py
tests/integration/test_persisted_run_bundle.py
```

## Non-Goals

- LLM critic as the primary gate.
- Claim-level natural language entailment scoring.
- New database tables unless artifact JSON becomes insufficient.
- Investment recommendation support.

## Exit Criteria

- Recommendation-like generated answers return limited results before live promotion.
- Prompt version and template hash can be inspected after reload.
- Prompted and omitted evidence ID lists are persisted.
- Token usage can be present or null without failing the run.
- Template fallback still satisfies deterministic checks.
