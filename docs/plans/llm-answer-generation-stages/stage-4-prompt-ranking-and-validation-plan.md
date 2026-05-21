# Stage 4 Plan: Prompt, Ranking, and Validation

Status: draft

Created on: 2026-05-21

Parent plan: [`../llm-answer-generation-staged-execution-plan.md`](../llm-answer-generation-staged-execution-plan.md)

## Goal

Make prompt assembly, evidence ranking, truncation, and output validation deterministic enough that
real provider output can fail closed.

## Evidence Ranking Formula

Rank each evidence item with this deterministic score:

```text
score =
  50 * ticker_match
  + 30 * entity_match
  + 15 * title_match
  + recency_score
  + source_type_score
  + provider_diversity_score
```

Definitions:

- `ticker_match = 1` when any planned ticker appears in evidence metadata, title, or excerpt as an
  exact case-insensitive token; otherwise `0`.
- `entity_match = 1` when the normalized planned entity name appears in title or excerpt;
  otherwise `0`.
- `title_match = 1` when the ticker or entity appears in the title; otherwise `0`.
- `recency_score = round(20 * (1 - min(age_days, window_days) / window_days), 4)`, where
  `age_days` is measured from `as_of` to `published_at` or `retrieved_at`, and `window_days` is at
  least `1`.
- `source_type_score = 5` for news, `3` for market data, and `0` for other source types.
- `provider_diversity_score = round(10 / provider_candidate_count, 4)`, where
  `provider_candidate_count` is the number of candidate evidence items from the same provider.

Tiebreakers:

```text
1. higher score
2. newer published_at/retrieved_at
3. source_type order: news, market_data, kms
4. provider name ascending
5. evidence_id ascending
```

## Minimum Viable Evidence

The LLM completed-answer path requires all of the following after ranking and truncation:

- at least `plan.minimum_evidence_count` included news evidence items,
- if the plan has tickers or a specific entity name, at least one included news item with
  `ticker_match = 1` or `entity_match = 1`,
- at least 300 included evidence excerpt characters after per-item caps,
- no safety pre-check requiring an immediate limited answer.

If these conditions fail, return a limited answer before calling the LLM. Market data is useful
context but cannot satisfy the news-evidence minimum by itself.

## Excerpt and Payload Limits

Defaults:

```text
max_excerpt_chars = 800
max_answer_chars = 2400
max_evidence_chars = 12000
```

Excerpt selection:

- Normalize whitespace first.
- Prefer the first paragraph containing a planned ticker or entity.
- If no paragraph matches, prefer the first sentence containing a planned ticker or entity.
- If no sentence matches, use the beginning of the excerpt.
- Clip at the nearest sentence boundary before `max_excerpt_chars` when possible.
- Add `...` only when clipping occurred.

Apply per-item excerpt caps before enforcing the total evidence payload cap.

## Omitted Evidence Metadata

Prompt metadata should include:

```text
omitted_evidence_count
omitted_evidence_ids
truncation_reason
```

The prompt must also say: omitted evidence IDs are shown only for audit context; the model must not
cite or infer from omitted evidence.

## Contradictory Evidence Handling

Do not rely only on a vague prompt instruction. Add deterministic possible-conflict hints.

Initial conflict detection is cue-based and conservative:

- group evidence by source type and planned entity/ticker match,
- scan titles and capped excerpts for opposite cue pairs:
  `raised/lowered`, `increase/decrease`, `beat/miss`, `strong/weak demand`,
  `expansion/cut`, `margin expansion/margin compression`,
- when opposing cues appear in different evidence items, add a `possible_conflicts` prompt section
  listing both evidence IDs and cue labels.

The prompt should instruct the LLM to name conflicts only when supported by shown evidence and to
cite both sides. Broad semantic contradiction detection is deferred.

## Output Validation

- Parse JSON with strict models that reject unknown and missing required fields.
- Reject provider error payloads even if they are valid JSON.
- Extract `[evidence_id]` markers from `answer_markdown`.
- The marker set must exactly equal the union of `supported_claims[*].evidence_ids`.
- Every marker must resolve to current included evidence.
- Every supported claim must have at least one evidence ID.
- Every supported claim's normalized text must appear in `answer_markdown`.
- `answer_markdown` over `max_answer_chars` is invalid; return limited answer with
  `llm_answer_too_long`.

## Tasks

- Implement prompt builder with prompt version, policy, schema, citation rules, evidence records,
  omitted evidence metadata, and possible conflict hints.
- Implement evidence scorer and deterministic tiebreakers.
- Implement per-item excerpt selection.
- Implement minimum viable evidence gate.
- Implement exact claim-marker validation.
- Add tests for ranking, truncation, omitted IDs, conflict hints, and answer length.

## Suggested Files

```text
src/financial_news_agent/answering/prompts.py
src/financial_news_agent/answering/llm.py
src/financial_news_agent/config.py
tests/unit/test_llm_prompt_builder.py
tests/unit/test_evidence_ranking.py
tests/unit/test_llm_output_validation.py
```

## Non-Goals

- Real provider credentials.
- Provider retry behavior.
- New database tables.
- Broad prompt variants per provider.

## Exit Criteria

- Evidence ranking is deterministic and formula-backed.
- Minimum viable evidence is enforced before LLM calls.
- Oversized evidence creates warnings and omitted evidence metadata.
- Contradictory evidence hints are included when cue pairs are detected.
- Invalid marker/claim mismatches cannot produce `AgentStatus.COMPLETED`.
