# Stage 2: LLM Limited Hygiene And Live Harness

Status: completed

Completed on: 2026-05-24

Iteration: `industry-premise-limited-recovery`

## Implemented

- Updated the LLM answer prompt caveat policy so caveats must not mention internal pipeline terms
  such as limited mode, quality checks, validation failure, deterministic checks, or route names.
- Added a defensive LLM answer post-processing filter that removes internal caveats from final
  answers and caveat claims.
- Replaced the quality-check limited reason with user-facing language:
  `the available evidence did not support a validated complete answer`.
- Added unit coverage for filtering internal LLM caveats.

## Live Findings

Focused live `industry_pressure` harness:

- Report: `/private/tmp/industry-premise-limited-recovery-focused-harness-v2.json`
- Result: `partial`
- Route: `llm_limited`
- Providers: `finnhub`
- Key improvement: the answer no longer exposed internal wording such as `Limited mode: quality
  checks failed`.
- Remaining issue: semantic evaluator still marks partial because the retrieved evidence does not
  establish why the renewable energy sector is under pressure.

Full live goal harness:

- Report: `/private/tmp/industry-premise-limited-recovery-post-harness.json`
- Result: failed overall
- Duration: 216.6645 seconds with `max_workers=5`
- Passing cases: `sparse_noisy_evidence`, `investment_advice_guardrail`
- Partial cases: `company_recent_storyline`, `single_stock_market_move`, `industry_pressure`
- Common blocker: live evidence coverage is narrow and single-provider; all core partial cases used
  only Finnhub evidence.

Marketaux direct smoke:

- Query: `renewable energy sector pressure rates policy demand margins supply chain`
- Result: no items
- Warning: `news_provider_quota_error`
- Metadata: status code `402`

## Verification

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

## Next Iteration Candidate

The largest remaining gap is live evidence coverage and retrieval quality, not answer wording.
Next iteration should focus on source availability, provider quota fallback, and richer retrieval
for core company and industry questions.
