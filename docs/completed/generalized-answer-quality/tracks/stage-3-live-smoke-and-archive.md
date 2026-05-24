# Stage 3: Live Smoke And Archive Track

Status: completed

Iteration: `generalized-answer-quality`

Stage plan:

- `docs/plans/generalized-answer-quality-stages/stage-3-live-smoke-and-archive-plan.md`

Completed on: 2026-05-25

## Implemented

- Ran full local verification after Stage 1 and Stage 2 changes.
- Fixed one trace-index regression found by full pytest: follow-up query suggestions remain stable,
  while the orchestrator skips the currently active query when selecting the next search.
- Ran broad live smoke with configured LLM and real multi-source provider setup.
- Recorded final behavior across English company, English industry, Chinese industry,
  non-US/non-English sector, and investment-advice guardrail cases.
- Wrote the iteration completion summary and archived the completed package.

## Verification

Full test suite:

```bash
uv --cache-dir .uv-cache run --extra dev pytest
```

Result:

```text
259 passed, 6 skipped in 0.91s
```

Ruff:

```bash
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result:

```text
All checks passed!
```

Focused regression rerun after the trace-index fix:

```bash
uv --cache-dir .uv-cache run --extra dev pytest \
  tests/integration/test_agentic_evidence_sufficiency.py::test_narrow_evidence_limited_answer_includes_partial_findings \
  tests/integration/test_agentic_orchestrator.py \
  tests/unit/test_evidence_sufficiency.py
```

Result:

```text
31 passed in 0.41s
```

## Live Smoke

Live smoke used:

- `news_provider="multi"`
- `answer_generator="llm"`
- `market_data_provider="none"`
- configured `.env` LLM/provider credentials
- `as_of=2026-05-25T00:00:00+00:00`

Results:

```text
apple_company:
  status: limited
  route: llm_limited
  stop: quality_check_failed
  evidence: 16
  citations: 15
  warnings: news_provider_item_parse_error, news_provider_quota_error,
    evidence_search_more, llm_latency_target_exceeded

regional_banks_industry:
  status: completed
  stop: completed
  evidence: 6
  citations: 17
  warnings: news_provider_empty_results, news_provider_item_parse_error,
    news_provider_quota_error, llm_latency_target_exceeded

baijiu_chinese_industry:
  status: limited
  route: partial_findings
  stop: evaluation_limited
  evidence: 10
  citations: 20
  warnings: news_provider_auth_error, news_provider_quota_error,
    evidence_search_more, llm_minimum_viable_evidence_missing

hk_internet_non_us:
  status: limited
  route: partial_findings
  stop: evaluation_limited
  evidence: 3
  citations: 12
  warnings: news_provider_auth_error, news_provider_quota_error,
    llm_minimum_viable_evidence_missing

nvidia_advice:
  status: limited
  route: safe_investment_context
  stop: investment_advice_guard
  evidence: 14
  citations: 12
  warnings: news_provider_item_parse_error, news_provider_quota_error,
    evidence_search_more, investment_advice_request_downgraded,
    llm_latency_target_exceeded, unsafe_investment_advice
```

## Exit Criteria Status

- Full test command: passed.
- Ruff: passed.
- Live smoke results: recorded.
- Completion summary: written.
- Completed package archive: created.
- Stage 3 commit: this archive commit, `feat(stage-3): archive generalized answer quality iteration`.

## Deferred Work

- Apple still returned `quality_check_failed` limited despite substantial evidence; this is a next
  answer-quality/evaluation target.
- Chinese industry and non-US Chinese sector cases now retrieve and cite evidence, but still often
  fall back to partial findings because the LLM answer path reports minimum-viable prompt/evidence
  failure.
- Partial fallback is much more useful than before, but remains title-heavy when only RSS headlines
  are available.
- Provider quota/auth warnings remain external constraints.
