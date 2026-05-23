# LLM Answer Generation Stage 4 Audit: Prompt, Ranking, And Validation

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/llm-answer-generation/stages/stage-4-prompt-ranking-and-validation-plan.md`](../completed/llm-answer-generation/stages/stage-4-prompt-ranking-and-validation-plan.md)
- Track: [`../completed/llm-answer-generation/tracks/stage-4-prompt-ranking-and-validation.md`](../completed/llm-answer-generation/tracks/stage-4-prompt-ranking-and-validation.md)
- Stage commit: `d1bb6b2 feat(stage-4): add llm prompt ranking and validation`

## Result

LLM Answer Generation Stage 4 passed. The implementation adds deterministic prompt assembly,
formula-backed evidence ranking, truncation metadata, minimum-viable-evidence gating, conflict
hints, and stricter output validation without adding real provider credentials, retry behavior,
new tables, or broad prompt variants.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Implement prompt builder with version, policy, schema, citation rules, evidence records, omitted metadata, and conflict hints | Passed | `src/financial_news_agent/answering/prompts.py` defines `build_llm_prompt` and `_prompt_payload` with these fields. |
| Implement evidence scorer and deterministic tiebreakers | Passed | `rank_evidence`, `_score_evidence`, and `_ranking_key` implement the documented formula and ordering. |
| Implement per-item excerpt selection | Passed | `capped_excerpt` normalizes whitespace, prefers matching paragraphs/sentences, and clips excerpts. |
| Implement minimum viable evidence gate | Passed | `_minimum_viable_evidence` checks news count, ticker/entity match, and included excerpt length; `LLMAnswerGenerator.generate_answer` returns limited before client calls when non-viable. |
| Implement exact claim-marker validation | Passed | `_validate_draft` requires claim evidence IDs to exactly match answer markdown evidence markers. |
| Add tests for ranking, truncation, omitted IDs, conflict hints, and answer length | Passed | `test_evidence_ranking.py`, `test_llm_prompt_builder.py`, and `test_llm_output_validation.py` cover those behaviors. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Real provider credentials | Not found. |
| Provider retry behavior | Not found. |
| New database tables | Not found in the stage commit file list. |
| Broad prompt variants per provider | Not found. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Evidence ranking is deterministic and formula-backed | Passed | `test_evidence_ranking_uses_formula_and_tiebreakers` asserts ordering and score components. |
| Minimum viable evidence is enforced before LLM calls | Passed | `test_llm_generator_returns_limited_before_call_when_minimum_evidence_missing` asserts the client is not called. |
| Oversized evidence creates warnings and omitted evidence metadata | Passed | `test_prompt_builder_records_omitted_evidence_when_truncated` asserts omitted IDs, warning code, and truncation reason. |
| Contradictory evidence hints are included when cue pairs are detected | Passed | `test_prompt_builder_includes_schema_metadata_and_conflict_hints` asserts raised/lowered conflict metadata. |
| Invalid marker/claim mismatches cannot produce `AgentStatus.COMPLETED` | Passed | `test_llm_generator_rejects_claim_marker_mismatch` and unsupported bracket reference coverage return limited results. |

## Deviation Notes

No deviation found.
