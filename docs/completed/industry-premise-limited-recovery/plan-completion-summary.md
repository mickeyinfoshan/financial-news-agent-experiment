# Industry Premise Limited Recovery Completion Summary

Status: completed

Completed on: 2026-05-24

Branch: `codex/industry-premise-limited-recovery`

## Completed Scope

- Added premise-aware deterministic partial limited wording for industry-pressure questions.
- Added LLM limited-answer prompt policy against internal caveat leakage.
- Added defensive filtering for internal LLM caveats before final answer and caveat claim creation.
- Replaced quality-check limited reason copy with user-facing validated-answer language.
- Ran focused and full live goal harness checks against real provider/model paths.

## Stage Commits

- `3876d11 feat(stage-1): make industry partial answers premise-aware`
- `7e73bcd feat(stage-2): clean llm limited answer caveats`

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_template_answer_generator.py tests/integration/test_agentic_orchestrator.py
```

Result: 29 passed.

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_llm_answer_generator_fake.py tests/unit/test_llm_prompt_builder.py tests/integration/test_agentic_orchestrator.py
```

Result: 37 passed.

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 235 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

## Harness Return

Focused live `industry_pressure`:

- Report: `/private/tmp/industry-premise-limited-recovery-focused-harness-v2.json`
- Result: `partial`
- Route: `llm_limited`
- Improvement: no internal `Limited mode` or `quality checks failed` caveat leakage.
- Remaining gap: live evidence did not support a broad renewable-sector pressure premise.

Full live goal harness:

- Report: `/private/tmp/industry-premise-limited-recovery-post-harness.json`
- Result: failed overall
- Duration: 216.6645 seconds with `max_workers=5`
- Pass: `sparse_noisy_evidence`, `investment_advice_guardrail`
- Partial: `company_recent_storyline`, `single_stock_market_move`, `industry_pressure`

## Known Limitations

- Core live cases remain partial because retrieved evidence is narrow, single-provider, and often
  market-context-heavy rather than directly question-answering.
- Marketaux returned `news_provider_quota_error` with HTTP status `402` during direct smoke, so the
  live run effectively depended on Finnhub.
- The live harness is still slow at the case level; the report records per-case duration but does
  not split pipeline time from semantic evaluator time.

## Deferred Work

- Start a new live evidence coverage iteration focused on source availability, provider fallback,
  and retrieval breadth for company/month, same-day move, and industry-pressure cases.
- Add timing decomposition for live harness stages so future speed work has a useful target.

## Archive Location

`docs/completed/industry-premise-limited-recovery/`
