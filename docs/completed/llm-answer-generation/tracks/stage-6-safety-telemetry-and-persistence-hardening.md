# Stage 6 Track: Safety, Telemetry, and Persistence Hardening

Status: implemented

Updated on: 2026-05-22

Plan: [`../../../plans/llm-answer-generation-stages/stage-6-safety-telemetry-and-persistence-hardening-plan.md`](../../../plans/llm-answer-generation-stages/stage-6-safety-telemetry-and-persistence-hardening-plan.md)

## Scope

This stage hardens the LLM answer path before promotion. Generated answers now pass a broader
deterministic investment-advice blocklist, unsafe LLM drafts return limited answers with a specific
warning code, and successful or failed LLM attempts carry prompt/provider/token metadata that can be
saved and reloaded through the existing artifact JSON mechanism.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Add seeded safety blocklist checks | Done | `DISALLOWED_INVESTMENT_ADVICE_PATTERNS` |
| Add tests for each safety category | Done | `tests/unit/test_llm_citation_safety_checks.py` |
| Return limited results for unsafe generated answers | Done | `unsafe_investment_advice` warning path |
| Persist prompt version and template hash | Done | `prompt_template_hash`, LLM result metadata |
| Persist prompted and omitted evidence IDs | Done | `prompted_evidence_ids`, `omitted_evidence_ids` metadata |
| Persist provider/model/latency/retry/token metadata | Done | `AgentResult.metadata` for LLM runs |
| Reload persisted LLM metadata | Done | artifact JSON `run_metadata` reload path |
| Preserve table shape | Done | no new database tables |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Recommendation-like generated answers return limited results before live promotion | Verified | Unsafe LLM drafts now return `AgentStatus.LIMITED` with `unsafe_investment_advice`. |
| Prompt version and template hash can be inspected after reload | Verified | Reloaded run metadata includes `prompt_version` and `prompt_template_hash`. |
| Prompted and omitted evidence ID lists are persisted | Verified | Metadata tests assert ordered prompted and omitted ID lists. |
| Token usage can be present or null without failing the run | Verified | Unit tests cover concrete token counts and all-null token usage. |
| Template fallback still satisfies deterministic checks | Verified | Existing degradation and regression harness tests continue to pass. |

## Verification

Commands run on 2026-05-22:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_llm_citation_safety_checks.py tests/unit/test_prompt_version_metadata.py tests/unit/test_llm_answer_generator_fake.py tests/unit/test_llm_provider_degradation.py tests/unit/test_regression_harness_unit.py tests/integration/test_llm_answer_path_fake.py tests/integration/test_persisted_run_bundle.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
uv --cache-dir .uv-cache run python -c '<inline script checking docs/**/*.md relative links>'
```

Results:

- targeted pytest: 39 passed.
- full pytest: 91 passed, 2 skipped.
- ruff: all checks passed.
- whitespace check: passed.
- docs markdown link check: `BROKEN_COUNT=0`.

## Deferred

Stage 6 intentionally does not add claim-level entailment scoring, an LLM critic, cost dashboards,
or normalized telemetry tables. Those should wait until the artifact JSON path becomes difficult to
inspect or query.
