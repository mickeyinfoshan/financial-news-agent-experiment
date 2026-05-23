# LLM Answer Generation Stage 6 Audit: Safety, Telemetry, And Persistence Hardening

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/llm-answer-generation/stages/stage-6-safety-telemetry-and-persistence-hardening-plan.md`](../completed/llm-answer-generation/stages/stage-6-safety-telemetry-and-persistence-hardening-plan.md)
- Track: [`../completed/llm-answer-generation/tracks/stage-6-safety-telemetry-and-persistence-hardening.md`](../completed/llm-answer-generation/tracks/stage-6-safety-telemetry-and-persistence-hardening.md)
- Stage commit: `276c18c feat(stage-6): harden llm safety telemetry persistence`

## Result

LLM Answer Generation Stage 6 passed. The implementation adds deterministic safety blocklist
checks, LLM run metadata, prompt hash/version fields, token usage metadata, and artifact JSON
reload without adding new database tables, an LLM critic, entailment scoring, or investment
recommendation support.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add seeded safety blocklist checks | Passed | `evaluation/checks.py` expands `DISALLOWED_INVESTMENT_ADVICE_PATTERNS` with the planned categories. |
| Add tests for each safety category | Passed | `tests/unit/test_llm_citation_safety_checks.py` parametrizes the seeded recommendation-like patterns. |
| Persist prompt version and template hash | Passed | `answering/llm.py` records `prompt_version` and `prompt_template_hash` in result metadata. |
| Persist ordered prompted and omitted evidence IDs | Passed | `_llm_run_metadata` records `prompted_evidence_ids` and `omitted_evidence_ids` from `PromptBuildResult`. |
| Persist provider/model/latency/retry/token metadata in run artifact metadata | Passed | `_llm_run_metadata` records provider, model, latency, retry count, and token usage; `storage/sqlite.py` writes `run_metadata` to artifact JSON. |
| Ensure persisted LLM run bundles reload with metadata intact | Passed | `SQLiteRunRepository.load_run_bundle` restores metadata from artifact JSON; integration test asserts reloaded metadata. |
| Keep artifact JSON as storage mechanism unless query pressure appears | Passed | `storage/schema.py` is not changed in this stage; metadata is stored under artifact JSON `run_metadata`. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| LLM critic as primary gate | Not found. |
| Claim-level natural language entailment scoring | Not found. |
| New database tables unless artifact JSON becomes insufficient | Not found; schema table set is unchanged. |
| Investment recommendation support | Not found; generated unsafe recommendation-like answers become limited. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Recommendation-like generated answers return limited results before live promotion | Passed | `LLMAnswerGenerator._result_from_draft` runs `no_disallowed_investment_advice` before completed result construction; test asserts `unsafe_investment_advice`. |
| Prompt version and template hash can be inspected after reload | Passed | `test_llm_run_metadata_is_saved_to_artifact_and_reloaded` asserts reloaded `prompt_version`; prompt hash is also included in result metadata tests. |
| Prompted and omitted evidence ID lists are persisted | Passed | `test_prompt_version_metadata.py` asserts ordered prompted and omitted evidence IDs in result metadata. |
| Token usage can be present or null without failing the run | Passed | `test_unknown_token_usage_is_persisted_as_null_fields` asserts null token fields; metadata test covers concrete token counts. |
| Template fallback still satisfies deterministic checks | Passed | `DegradingAnswerGenerator` preserves template fallback and annotates `degraded_from_llm`; existing deterministic checks remain part of the pipeline. |

## Deviation Notes

No deviation found.
