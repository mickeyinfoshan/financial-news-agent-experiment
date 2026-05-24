# Stage 2: Answer Loop And Partial Quality Track

Status: completed

Iteration: `generalized-answer-quality`

Stage plan:

- `docs/plans/generalized-answer-quality-stages/stage-2-answer-loop-and-partial-quality-plan.md`

Completed on: 2026-05-25

## Implemented

- Stopped `llm_minimum_viable_evidence_missing` from causing repeated search-more when the
  orchestrator already has evidence, even if the LLM limited result itself omits evidence.
- Broadened the answer-evaluation fallback from only `sufficient` evidence to already available
  `sufficient` or `partial` evidence.
- Preserved the existing fail-closed behavior for LLM provider failures; no LLM fallback was added.
- Added non-English topic labels for partial fallback answers so Chinese evidence does not collapse
  to generic "the cited developments" language.
- Updated the LLM answer prompt to `llm_answer_v5` with calibrated wording for thin or headline-level
  evidence, reducing broad dominance phrasing in completed answers.
- Added focused regression coverage for:
  - minimum-viable LLM limited results that omit evidence,
  - non-English partial answer topic labels,
  - prompt version and prompt policy metadata.

## Exit Criteria Status

- Evidence plus `llm_minimum_viable_evidence_missing` now stops as limited/useful partial, not
  `max_steps_exceeded`: passed.
- Search-more is not repeated when the answer generator cannot use already available evidence:
  passed.
- Limited/partial answers with Chinese evidence include concrete cited findings and Chinese topic
  labels instead of generic filler: passed.
- Focused tests and ruff: passed.
- Stage track record: completed in this file.

## Verification

```bash
uv --cache-dir .uv-cache run --extra dev pytest \
  tests/integration/test_agentic_orchestrator.py \
  tests/unit/test_agent_evaluation_policy.py \
  tests/unit/test_template_answer_generator.py \
  tests/unit/test_llm_prompt_builder.py \
  tests/unit/test_prompt_version_metadata.py \
  tests/integration/test_persisted_run_bundle.py
```

Result:

```text
59 passed in 0.52s
```

```bash
uv --cache-dir .uv-cache run --extra dev ruff check \
  src/financial_news_agent/agent/orchestrator.py \
  src/financial_news_agent/agent/evaluation.py \
  src/financial_news_agent/answering/template.py \
  src/financial_news_agent/answering/prompts.py \
  src/financial_news_agent/config.py \
  tests/integration/test_agentic_orchestrator.py \
  tests/unit/test_agent_evaluation_policy.py \
  tests/unit/test_template_answer_generator.py \
  tests/unit/test_llm_prompt_builder.py \
  tests/unit/test_prompt_version_metadata.py \
  tests/integration/test_persisted_run_bundle.py
```

Result:

```text
All checks passed!
```

Live multi-source + configured LLM smoke for the previous max-step case:

```text
STATUS limited ROUTE partial_findings STOP evaluation_limited
EVIDENCE 4 CITATIONS 16
WARNINGS ['news_provider_auth_error', 'news_provider_quota_error', 'llm_minimum_viable_evidence_missing']
ACTION search_news 港股互联网板块 follow_up= None strategy= local_language_focus
```

## Deferred Work

- Partial fallback answers are now concrete, but can still be title-heavy when only headline-level
  RSS evidence is available.
- Stage 3 should run the full test suite, ruff, and broader live smoke across English company,
  English industry, Chinese industry, non-US/non-English sector, and investment-advice guardrail.
- Provider quota/auth warnings remain real external constraints and are not solved by this stage.
