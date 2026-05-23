# LLM Answer Generation Stage 1 Audit: Generator Boundary And Citation Contract

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/llm-answer-generation/stages/stage-1-generator-boundary-and-citation-contract-plan.md`](../completed/llm-answer-generation/stages/stage-1-generator-boundary-and-citation-contract-plan.md)
- Track: [`../completed/llm-answer-generation/tracks/stage-1-generator-boundary-and-citation-contract.md`](../completed/llm-answer-generation/tracks/stage-1-generator-boundary-and-citation-contract.md)
- Stage commit: `f5406c7 feat(stage-1): add answer generator boundary`

## Result

LLM Answer Generation Stage 1 passed. The implementation adds the answer-generator boundary and
deterministic citation marker contract without adding LLM clients, prompts, JSON parsing, or
template wording changes.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add `AnswerGenerationContext` | Passed | `src/financial_news_agent/answering/base.py` defines `AnswerGenerationContext`. |
| Add `AnswerGenerator` protocol | Passed | `src/financial_news_agent/answering/base.py` defines `AnswerGenerator`. |
| Add generator selection in the pipeline | Passed | `pipeline.py` calls `_answer_generator_from_config` and then `answer_generator.generate_answer(...)`. |
| Add `answer_generator` config with supported value `template` | Passed | `AgentConfig.answer_generator` defaults to `template`; `_answer_generator_from_config` returns `TemplateAnswerGenerator`. |
| Add validation for unsupported generator names | Passed | `_answer_generator_from_config` raises `ValueError("unsupported answer_generator: ...")`; unit test covers `llm`. |
| Add citation marker extraction helper | Passed | `evaluation/checks.py` defines `extract_evidence_markers`. |
| Add deterministic check that bracketed evidence markers resolve | Passed | `evaluation/checks.py` defines `answer_citation_markers_resolve` and includes it in `run_deterministic_checks`. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| LLM clients | Not found. |
| Prompt construction | Not found. |
| JSON output parsing | Not found. |
| Changing template answer wording | Not found; the template implementation was moved behind `TemplateAnswerGenerator` without changing the answer text contract. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Pipeline depends on `AnswerGenerator`, not a single concrete answer function | Passed | `pipeline.py` uses an `AnswerGenerator` selected from config and invokes `generate_answer`. |
| Citation marker format is documented and tested | Passed | Stage plan documents `[evidence_id]`; `test_answer_citation_markers.py` covers extraction, numeric footnotes, raw URLs, unknown IDs, and known IDs. |
| Current integration tests still pass | Track-recorded only | Track records full test pass; this audit does not use test reruns as pass evidence. |

## Deviation Notes

No deviation found.
