# Stage 4 Track: Prompt, Ranking, and Validation

Status: implemented

Updated on: 2026-05-21

Plan: [`../../../plans/llm-answer-generation-stages/stage-4-prompt-ranking-and-validation-plan.md`](../../../plans/llm-answer-generation-stages/stage-4-prompt-ranking-and-validation-plan.md)

## Scope

This stage makes the fake/offline LLM answer path deterministic at the prompt boundary. Prompt
assembly now ranks evidence with a documented formula, caps excerpts before total payload
truncation, records omitted evidence metadata, adds conservative possible-conflict hints, gates LLM
calls on minimum viable evidence, and validates answer markdown markers exactly against supported
claim evidence IDs.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Add formula-backed evidence ranking and deterministic tiebreakers | Done | `src/financial_news_agent/answering/prompts.py`, `tests/unit/test_evidence_ranking.py` |
| Add per-item excerpt selection and caps | Done | `capped_excerpt`, `PromptBuilderConfig.max_excerpt_chars` |
| Add total evidence payload truncation with omitted IDs | Done | `build_llm_prompt`, `tests/unit/test_llm_prompt_builder.py` |
| Add minimum viable evidence gate before LLM calls | Done | `LLMAnswerGenerator.generate_answer`, `tests/unit/test_llm_output_validation.py` |
| Add prompt version, policy, schema, citation rules, and conflict hints | Done | `build_llm_prompt`, `possible_conflicts` payload |
| Enforce exact claim-to-marker citation validation | Done | `_validate_draft`, `tests/unit/test_llm_output_validation.py` |
| Enforce max answer length with a specific warning | Done | `LLMAnswerTooLongError`, `llm_answer_too_long` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Evidence ranking is deterministic and formula-backed | Verified | Unit test asserts ordering, score components, and tiebreak behavior. |
| Minimum viable evidence is enforced before LLM calls | Verified | Unit test asserts the client is not called when evidence is too thin. |
| Oversized evidence creates warnings and omitted evidence metadata | Verified | Prompt builder test asserts omitted IDs and truncation reason. |
| Contradictory evidence hints are included when cue pairs are detected | Verified | Prompt builder test asserts raised/lowered conflict metadata. |
| Invalid marker/claim mismatches cannot produce `AgentStatus.COMPLETED` | Verified | Output validation tests cover mismatched IDs and unsupported bracket refs. |

## Verification

Commands run on 2026-05-21:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_evidence_ranking.py tests/unit/test_llm_prompt_builder.py tests/unit/test_llm_output_validation.py tests/unit/test_llm_answer_generator_fake.py tests/integration/test_llm_answer_path_fake.py tests/unit/test_regression_harness_unit.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
uv --cache-dir .uv-cache run python -c '<inline script checking docs/**/*.md relative links>'
```

Results:

- targeted pytest: 24 passed,
- full pytest: 62 passed, 1 skipped,
- ruff: all checks passed.
- whitespace check: passed,
- docs markdown link check: `BROKEN_COUNT=0`.

## Deferred

Stage 4 intentionally does not add live provider credentials, provider retry/backoff logic,
cooldown degradation, safety blocklist enforcement, or persistent prompt/token metadata. Those
remain later stages.
